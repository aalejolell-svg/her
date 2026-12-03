"""Catálogo 108: avisos condicionales ("si pasa X, avisame").

- "avisame si la CPU pasa del 90", "si la RAM pasa 85 por ciento avisame"
- "avisame si me quedan menos de 50 gigas en el disco"
- "avisame si la placa de video pasa los 80 grados"
- "avisame cuando se cierre Steam", "decime cuando se abra Discord"
- "avisame si mañana llueve" (lo mira con el pronóstico, hasta que termina ese día)
Cada aviso suena una sola vez. "¿qué avisos tengo?", "cancelá los avisos". Solo avisa: no hace nada por su cuenta."""
import logging
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import chats

log = logging.getLogger("conditions")

TICK_S = 30
WEATHER_EVERY_S = 1800
LEAD = r"^(?:\w+,\s*)?(?:avis[aá]me|decime|avis[aá]|cont[aá]me)\s+(?:si|cuando)\s+(?P<c>.+?)[.!]*$"
TRAIL = r"^(?:\w+,\s*)?(?:si|cuando)\s+(?P<c>.+?),?\s+(?:avis[aá]me|decime|avis[aá])[.!]*$"
CPU = re.compile(r"\b(?:la )?(?P<k>cpu|procesador|ram|memoria)\b.*?\b(?:pasa|supera|llega a|est[aá] (?:arriba|por encima) de)\s+(?:de\s+|del\s+|el\s+|los\s+)?(?P<n>\d+)", re.I)
DISK = re.compile(r"\b(?:me quedan?|queda|hay|tengo|tiene)\s+menos de\s+(?P<n>\d+)\s*(?:gigas|gb|g)\b", re.I)
GPU = re.compile(r"\b(?:la )?(?:placa(?: de video)?|gpu|grafica|gráfica)\b.*?\b(?:pasa|supera|llega a)\s+(?:de\s+|los\s+|el\s+)?(?P<n>\d+)", re.I)
APP = re.compile(r"\bse (?P<how>cierre|abra|cierra|abre)\s+(?:el\s+|la\s+)?(?P<app>[\w .]+?)$|\btermine\s+(?:el\s+|la\s+)?(?P<app2>[\w .]+?)$", re.I)
RAIN = re.compile(r"\b(?P<d>hoy|ma[ñn]ana|pasado ma[ñn]ana)\b.*\bllueve\b|\bllueve\b.*\b(?P<d2>hoy|ma[ñn]ana|pasado ma[ñn]ana)\b", re.I)
LIST = re.compile(r"\bqu[eé] avisos (?:tengo|hay|pusiste)\b|\bmis avisos\b", re.I)
CANCEL = re.compile(r"\b(?:cancel[aá]|borr[aá]|sac[aá])(?:me)? (?:los|todos los|el) avisos?\b", re.I)
NAMES = {"cpu": "la CPU", "procesador": "la CPU", "ram": "la RAM", "memoria": "la RAM"}

say = None


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS conditions (id INTEGER PRIMARY KEY, kind TEXT, arg TEXT, n REAL, "
                "said TEXT, created REAL, until REAL, fired REAL)")
    return con


def parse(c):
    """(tipo, argumento, número, hasta, cómo decirlo) o None."""
    c = c.strip()
    if m := CPU.search(c):
        k = "cpu" if m.group("k").lower() in ("cpu", "procesador") else "ram"
        return k, None, float(m.group("n")), None, f"{NAMES[m.group('k').lower()]} pasa del {m.group('n')} %"
    if m := DISK.search(c):
        return "disk", "C:\\", float(m.group("n")), None, f"te quedan menos de {m.group('n')} gigas en C"
    if m := GPU.search(c):
        return "gpu", None, float(m.group("n")), None, f"la placa de video pasa los {m.group('n')} grados"
    if m := RAIN.search(c):
        word = (m.group("d") or m.group("d2")).lower().replace("ñ", "n")
        day = date.today() + timedelta(days={"hoy": 0, "manana": 1, "pasado manana": 2}[word])
        until = datetime.combine(day, datetime.max.time()).timestamp()
        return "rain", day.isoformat(), 50, until, f"llueve {'hoy' if word == 'hoy' else 'mañana' if word == 'manana' else 'pasado mañana'}"
    if m := APP.search(c):
        shown = (m.group("app") or m.group("app2")).strip()
        opens = (m.group("how") or "").lower().startswith("abr")
        return ("app_open" if opens else "app_close"), shown.lower(), None, None, f"se {'abrió' if opens else 'cerró'} {shown}"
    return None


def _future(said):
    """'se abrió Discord' → 'cuando se abra Discord'; 'la CPU pasa del 90 %' → 'si la CPU pasa del 90 %'."""
    if said.startswith(("se abrió", "se cerró")):
        return "cuando " + said.replace("se abrió", "se abra", 1).replace("se cerró", "se cierre", 1)
    return "si " + said


def add(c):
    p = parse(c)
    if not p:
        return None
    kind, arg, n, until, said = p
    if kind == "app_close" and not _running(arg):
        return f"Ahora no veo {said.removeprefix('se cerró ')} abierto: no tendría qué avisarte."
    with _db() as con:
        con.execute("INSERT INTO conditions (kind, arg, n, said, created, until) VALUES (?, ?, ?, ?, ?, ?)",
                    (kind, arg, n, said, time.time(), until))
    log.info(f"Aviso condicional: {kind} {arg} {n}")
    return f"Dale, te aviso {_future(said)}."


def _running(app):
    import psutil
    app = app.replace(" ", "")
    for p in psutil.process_iter(["name"]):
        name = (p.info["name"] or "").lower().removesuffix(".exe")
        if app in name or (len(name) > 3 and name in app):
            return True
    return False


def _rain_prob(day):
    import world
    place = world.place_of(world.CITY)
    data = world._get("https://api.open-meteo.com/v1/forecast", {"latitude": place["latitude"], "longitude": place["longitude"],
                      "timezone": "auto", "forecast_days": 3, "daily": "precipitation_probability_max"})
    days = dict(zip(data["daily"]["time"], data["daily"]["precipitation_probability_max"]))
    return days.get(day)


def check(now=None, readings=None):
    """Evalúa los avisos activos; devuelve lo que hay que decir. `readings` permite probar con valores dados."""
    import psutil
    now = now or time.time()
    r = readings or {}
    out = []
    with _db() as con:
        rows = con.execute("SELECT id, kind, arg, n, said, until FROM conditions WHERE fired IS NULL").fetchall()
    for cid, kind, arg, n, said, until in rows:
        if until and now > until:
            with _db() as con:
                con.execute("UPDATE conditions SET fired = -1 WHERE id = ?", (cid,))   # venció sin pasar
            continue
        try:
            if kind == "cpu":
                hit = r.get("cpu", psutil.cpu_percent(interval=0.5)) > n
            elif kind == "ram":
                hit = r.get("ram", psutil.virtual_memory().percent) > n
            elif kind == "disk":
                hit = r.get("disk", psutil.disk_usage(arg).free / 1e9) < n
            elif kind == "gpu":
                import cooling
                hit = (r.get("gpu") or cooling.gpu()["temp"] or 0) > n
            elif kind == "app_open":
                hit = r.get("app", _running(arg))
            elif kind == "app_close":
                hit = not r.get("app", _running(arg))
            elif kind == "rain":
                if "rain" not in r and now - _last_weather.get(cid, 0) < WEATHER_EVERY_S:
                    continue
                _last_weather[cid] = now
                prob = r.get("rain", _rain_prob(arg))
                hit = prob is not None and prob >= n
                said = f"{said}: {prob} % de probabilidad" if hit else said
            else:
                continue
        except Exception as e:
            log.warning(f"Aviso {kind}: {e}")
            continue
        if hit:
            with _db() as con:
                con.execute("UPDATE conditions SET fired = ? WHERE id = ?", (now, cid))
            out.append(f"Te aviso: {said}.")
    return out


_last_weather = {}


def start(say_fn):
    global say
    say = say_fn

    def loop():
        while True:
            time.sleep(TICK_S)
            for msg in check():
                say(msg)
    threading.Thread(target=loop, daemon=True, name="conditions").start()


def handle(text):
    t = text.strip(" ¡¿")
    if LIST.search(t):
        with _db() as con:
            rows = con.execute("SELECT said FROM conditions WHERE fired IS NULL ORDER BY id").fetchall()
        return ("Te aviso " + "; ".join(_future(x) for x, in rows) + "." if rows else "No tengo avisos puestos."), None
    if CANCEL.search(t):
        with _db() as con:
            n = con.execute("UPDATE conditions SET fired = -2 WHERE fired IS NULL").rowcount
        return (f"Listo, saqué {n} aviso{'s' if n != 1 else ''}." if n else "No había avisos puestos."), None
    m = re.match(LEAD, t, re.I) or re.match(TRAIL, t, re.I)
    if not m:
        return None, None
    answer = add(m.group("c"))
    return (answer, None) if answer else (None, None)
