"""TRAER 31 (del Jarvis viejo, h2/rutinas): rutinas, macros y comandos propios.
- Crear: "cuando diga modo estudio, abrí Spotify, poné lofi en YouTube y bajá el volumen"
- Usar: "modo estudio" (la frase sola) → hace cada paso con las órdenes de Her y te cuenta.
- Con horario: "todos los días a las 8, decime las noticias" / "los lunes a las 9 hacé modo estudio"
  / "de lunes a viernes a las 7:30, ¿qué hago primero?"
- Al arrancar: "cuando arranques, decime qué tengo hoy".
- Por programa (catálogo 156-171): "cuando abra Steam, bajá el volumen a 20" / "cuando cierre Zoom, poné lofi en YouTube"
  (cada vez; se fija cada 20 s).
- Ver y borrar: "¿qué rutinas tengo?", "borrá la rutina modo estudio" (pregunta antes),
  "¿qué rutinas corrieron hoy?" (historial). Todo en her.db.
Cada paso pasa por las mismas órdenes locales de Her: no hace nada que no harías vos por voz."""
import json
import logging
import re
import sqlite3
import threading
import time
from datetime import datetime

import chats
import confirm

log = logging.getLogger("routines")

DAYS = {"lunes": 0, "martes": 1, "miércoles": 2, "miercoles": 2, "jueves": 3, "viernes": 4, "sábado": 5, "sabado": 5, "domingo": 6}
MAKE = re.compile(r"^(?:\w+,\s*)?cuando (?:te )?diga\s+[«\"']?(?P<name>[\w ]{2,40}?)[»\"']?\s*,\s*(?P<steps>.+)$", re.I)
ON_START = re.compile(r"^(?:\w+,\s*)?(?:cuando arranques|al arrancar|cada vez que arranques)\s*,\s*(?P<steps>.+)$", re.I)
TIMED = re.compile(r"^(?:\w+,\s*)?(?P<days>todos los d[ií]as|de lunes a viernes|los fines de semana|(?:los |el )?(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bados?|domingos?)"
                   r"(?:(?:,| y) (?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bados?|domingos?))*)\s+a las\s+(?P<h>\d{1,2})(?:[:.](?P<m>\d{2}))?"
                   r"(?:\s*(?:de la|a la)\s*(?P<ampm>mañana|tarde|noche))?\s*,\s*(?P<steps>.+)$", re.I)
AWAY = re.compile(r"^(?:\w+,\s*)?cuando (?:no est[eé]|me vaya|me levante|no toque nada)(?: (?:por|durante|m[aá]s de) (?P<n>\d+|cinco|diez|quince|veinte|treinta) minutos)?\s*,\s*(?P<steps>.+)$", re.I)
BACK = re.compile(r"^(?:\w+,\s*)?cuando (?:vuelva|regrese|est[eé] de vuelta)\s*,\s*(?P<steps>.+)$", re.I)
APP = re.compile(r"^(?:\w+,\s*)?(?:cuando|cada vez que|siempre que)\s+(?P<ev>abra|abro|cierre|cierro|se abra|se cierre|arranque|arranco)\s+(?:el |la )?"
                 r"(?P<app>[\w.+\- ]{2,30}?)\s*,\s*(?P<steps>.+)$", re.I)   # catálogo 156-171: disparo por programa
WORDS = {"cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30}
LIST = re.compile(r"\bqu[eé] rutinas tengo\b|\bmis rutinas\b|\bqu[eé] comandos (propios|m[ií]os) tengo\b", re.I)
DELETE = re.compile(r"^(?:\w+,\s*)?(?:borr[aá]|elimin[aá]|sac[aá])\s+la rutina\s+(?:de\s+)?(?P<name>.+?)[.!]*$", re.I)
HISTORY = re.compile(r"\bqu[eé] rutinas (corrieron|se hicieron|hiciste) hoy\b", re.I)
SPLIT = re.compile(r"\s*,\s*(?:y\s+)?|\s+y\s+(?=(?:abr|cerr|pon|baj|sub|dec|mostr|mand|pas|busc|le[eé]|sac|hac|ma[xn]|apag|silenci|paus|segu|anot|agreg|copi|apret|guard|mov|orden|cambi|prend|traeme|reanud|qu[eé] |cu[aá]nt))", re.I)

run_local = None   # her.py: función que hace una orden local y devuelve la respuesta (o None)
say = print        # her.py: la voz de Her (para las rutinas con horario)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS routines (name TEXT PRIMARY KEY, steps TEXT, trigger TEXT, last REAL DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS routine_runs (at REAL, name TEXT, done INTEGER, total INTEGER)")
    return con


def steps_of(text):
    steps = [s.strip(" .") for s in SPLIT.split(text) if s and s.strip(" .")]
    return [re.sub(r"^(?:hac[eé]|ejecut[aá]|corr[eé])\s+", "", s, flags=re.I) if s.lower().startswith(("hacé ", "hace ", "ejecutá", "corré")) else s
            for s in steps]


def save(name, steps, trigger):
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO routines (name, steps, trigger) VALUES (?, ?, ?)",
                    (name.lower().strip(), json.dumps(steps, ensure_ascii=False), json.dumps(trigger)))


def all_routines():
    with _db() as con:
        return [(n, json.loads(s), json.loads(t), last) for n, s, t, last in con.execute("SELECT name, steps, trigger, last FROM routines")]


def run(name, steps, depth=0):
    """Hace cada paso con las órdenes locales; una rutina puede llamar a otra (hasta 3 niveles)."""
    said, done = [], 0
    for step in steps:
        sub = next((r for r in all_routines() if r[0] == step.lower().strip()), None)
        if sub and depth < 3:
            out = run(sub[0], sub[1], depth + 1)
        else:
            out = run_local(step) if run_local else None
        if out:
            said.append(out)
            done += 1
        else:
            said.append(f"(«{step}» no lo pude hacer sola)")
    with _db() as con:
        con.execute("INSERT INTO routine_runs VALUES (?, ?, ?, ?)", (time.time(), name, done, len(steps)))
        con.execute("UPDATE routines SET last = ? WHERE name = ?", (time.time(), name))
    log.info(f"Rutina {name!r}: {done}/{len(steps)}")
    return " ".join(said)


def _days(text):
    t = text.lower()
    if "todos" in t:
        return list(range(7))
    if "lunes a viernes" in t:
        return [0, 1, 2, 3, 4]
    if "fines de semana" in t:
        return [5, 6]
    return sorted({d for k, d in DAYS.items() if re.search(rf"\b{k}s?\b", t)})


def describe(trigger):
    if trigger["type"] == "voice":
        return "por voz"
    if trigger["type"] == "start":
        return "al arrancar"
    if trigger["type"] == "away":
        return f"sin vos {trigger['min']} minutos"
    if trigger["type"] == "back":
        return "cuando volvés"
    if trigger["type"] in ("open", "close"):
        return f"cuando {'abrís' if trigger['type'] == 'open' else 'cerrás'} {trigger['app']}"
    names = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábados", "domingos"]
    d = trigger["days"]
    when = "todos los días" if len(d) == 7 else "de lunes a viernes" if d == [0, 1, 2, 3, 4] else ", ".join(names[i] for i in d)
    return f"{when} a las {trigger['h']}:{trigger['m']:02d}"


def handle(text):
    t = text.strip(" ¡¿")
    if m := MAKE.match(t):
        name, steps = m.group("name").strip(), steps_of(m.group("steps"))
        save(name, steps, {"type": "voice"})
        return f"Listo. Cuando digas «{name}», hago: {'; '.join(steps)}.", None
    if m := ON_START.match(t):
        steps = steps_of(m.group("steps"))
        save(f"al arrancar {int(time.time())}", steps, {"type": "start"})
        return f"Listo, cada vez que arranque: {'; '.join(steps)}.", None
    if m := AWAY.match(t):   # TRAER 32: sin teclado ni mouse un rato
        n = m.group("n")
        mins = int(n) if (n or "").isdigit() else WORDS.get((n or "diez").lower(), 10)
        steps = steps_of(m.group("steps"))
        save(f"sin vos {mins} min: {steps[0]}"[:60], steps, {"type": "away", "min": mins})
        return f"Listo: cuando no toques nada por {mins} minutos, {'; '.join(steps)}.", None
    if m := APP.match(t):
        kind = "close" if m.group("ev").lower().endswith(("cierre", "cierro")) else "open"
        app = m.group("app").strip()
        steps = steps_of(m.group("steps"))
        if all(re.fullmatch(r"(?:avis[aá]me|dec[ií]me|avis[aá]|cont[aá]me)(?: algo)?", x.strip(" .!"), re.I) for x in steps):
            import conditions   # "cuando se abra Discord, avisame" es un aviso (catálogo 108), no una rutina
            return conditions.handle(f"avisame cuando se {'abra' if kind == 'open' else 'cierre'} {app}")
        save(f"{'al abrir' if kind == 'open' else 'al cerrar'} {app}: {steps[0]}"[:60], steps, {"type": kind, "app": app})
        return f"Listo: cada vez que {'abras' if kind == 'open' else 'cierres'} {app}, {'; '.join(steps)}.", None
    if m := BACK.match(t):
        steps = steps_of(m.group("steps"))
        save(f"al volver: {steps[0]}"[:60], steps, {"type": "back"})
        return f"Listo: cuando vuelvas, {'; '.join(steps)}.", None
    if m := TIMED.match(t):
        h, mi = int(m.group("h")), int(m.group("m") or 0)
        if (m.group("ampm") or "").lower() in ("tarde", "noche") and h < 12:
            h += 12
        days = _days(m.group("days"))
        if not days or h > 23 or mi > 59:
            return None, None
        steps = steps_of(m.group("steps"))
        trig = {"type": "time", "days": days, "h": h, "m": mi}
        save(f"{describe(trig)}: {steps[0]}"[:60], steps, trig)
        return f"Listo: {describe(trig)}, {'; '.join(steps)}".rstrip("?.") + ".", None
    if LIST.search(t):
        rs = all_routines()
        if not rs:
            return "No tenés rutinas. Probá: «cuando diga modo estudio, abrí Spotify y bajá el volumen».", None
        return "Tus rutinas: " + "; ".join(f"«{n}» ({describe(tr)})" if tr["type"] == "voice" else f"{describe(tr)}: {', '.join(s)}"
                                          for n, s, tr, _ in rs[:8]) + ".", None
    if HISTORY.search(t):
        start = datetime.now().replace(hour=0, minute=0, second=0).timestamp()
        with _db() as con:
            rows = con.execute("SELECT at, name, done, total FROM routine_runs WHERE at >= ? ORDER BY at", (start,)).fetchall()
        if not rows:
            return "Hoy no corrió ninguna rutina.", None
        return "Hoy: " + "; ".join(f"a las {datetime.fromtimestamp(a):%H:%M}, {n} ({d} de {tot})" for a, n, d, tot in rows) + ".", None
    if m := DELETE.match(t):
        want = m.group("name").lower().strip()
        hit = next((r for r in all_routines() if r[0] == want or want in r[0]), None)
        if not hit:
            return f"No tengo una rutina «{want}».", None

        def do():
            with _db() as con:
                con.execute("DELETE FROM routines WHERE name = ?", (hit[0],))
            return f"Listo, borré la rutina {hit[0]}."
        return confirm.ask(f"¿Borro la rutina {hit[0]}?", do), None
    key = t.lower().strip(" .!?")
    for name, steps, trig, _ in all_routines():
        if trig["type"] == "voice" and key == name:
            return run(name, steps), None
    return None, None


def idle_seconds():
    """Segundos sin teclado ni mouse (GetLastInputInfo de Windows)."""
    import ctypes

    class LII(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    lii = LII(ctypes.sizeof(LII), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    keyboard = (ctypes.windll.kernel32.GetTickCount() - lii.dwTime) / 1000
    import initiative   # hablarle a Her también es estar
    return min(keyboard, time.time() - (initiative._last_activity or 0))


def start():
    """Corre lo de "al arrancar" y vigila las rutinas con horario."""
    def loop():
        for name, steps, trig, _ in all_routines():
            if trig["type"] == "start":
                out = run(name, steps)
                if out:
                    say(out)
        seen, seen_on = set(), set()   # programas vigilados y cuáles estaban abiertos la vuelta anterior
        away_done = set()   # rutinas "sin vos" que ya corrieron en esta ausencia
        was_away = False
        while True:
            now = datetime.now()
            idle_min = idle_seconds() / 60
            for name, steps, trig, _ in all_routines():
                if trig["type"] == "away" and idle_min >= trig["min"] and name not in away_done:
                    away_done.add(name)
                    was_away = True
                    out = run(name, steps)
                    log.info(f"Sin vos {idle_min:.0f} min: {out}")   # no se dice: no estás
            if idle_min < 1 and was_away:
                was_away = False
                away_done.clear()
                for name, steps, trig, _ in all_routines():
                    if trig["type"] == "back":
                        out = run(name, steps)
                        if out:
                            say(out)
            watched = {trig["app"] for _, _, trig, _ in all_routines() if trig["type"] in ("open", "close")}
            if watched:
                import conditions
                running = {a for a in watched if conditions._running(a.lower())}
                for name, steps, trig, _ in all_routines():
                    if trig["type"] not in ("open", "close") or trig["app"] not in seen:
                        continue
                    was, now_on = trig["app"] in seen_on, trig["app"] in running
                    if (trig["type"] == "open" and now_on and not was) or (trig["type"] == "close" and was and not now_on):
                        out = run(name, steps)
                        log.info(f"Disparo {trig['type']} {trig['app']}: {out}")
                        if out:
                            say(out)
                seen.clear(); seen.update(watched)
                seen_on.clear(); seen_on.update(running)
            for name, steps, trig, last in all_routines():
                if trig["type"] != "time" or now.weekday() not in trig["days"]:
                    continue
                due = now.replace(hour=trig["h"], minute=trig["m"], second=0, microsecond=0)
                if 0 <= (now - due).total_seconds() < 120 and time.time() - last > 300:
                    out = run(name, steps)
                    if out:
                        say(out)
            time.sleep(20)
    threading.Thread(target=loop, daemon=True).start()
