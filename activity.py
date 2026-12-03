"""Catálogo 259: registro de actividad (en qué programas estuviste y cuánto).

Cada 15 s mira qué programa está al frente (solo el nombre del programa: nunca el título de la ventana
ni lo que hay adentro) y, si tocaste el teclado o el mouse en los últimos 2 minutos, le suma ese rato.
Queda en her.db por día. "¿en qué estuve hoy?", "¿cuánto estuve en Chrome hoy?", "¿cuánto usé la compu ayer?"."""
import ctypes
import logging
import re
import sqlite3
import threading
import time
from collections import Counter
from datetime import date, timedelta

import chats

log = logging.getLogger("activity")

TICK_S = 15
FLUSH_S = 300
IDLE_S = 120
NAMES = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "code": "VS Code", "spotify": "Spotify", "discord": "Discord",
         "explorer": "el Explorador", "windowsterminal": "la terminal", "winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint",
         "steam": "Steam", "notepad": "el Bloc de notas", "whatsapp": "WhatsApp", "obs64": "OBS", "vlc": "VLC"}
SKIP = {"lockapp", "searchhost", "shellexperiencehost", "startmenuexperiencehost", "applicationframehost", ""}

TODAY = re.compile(r"\ben qu[eé] (?:estuve|anduve|pas[eé] el tiempo)(?: (?P<d>hoy|ayer))?\b|\bregistro de actividad\b|\bqu[eé] (?:programas )?us[eé] (?P<d2>hoy|ayer)\b", re.I)
APP = re.compile(r"\bcu[aá]nto (?:tiempo )?(?:estuve|pas[eé]|us[eé])\s+(?:en\s+|el\s+|la\s+)?(?P<app>(?!la compu|la pc)[\w .]+?)\s*(?P<d>hoy|ayer)?\??$", re.I)
TOTAL = re.compile(r"\bcu[aá]nto (?:tiempo )?(?:us[eé]|estuve en|estuve con) (?:la compu|la pc|la computadora)\s*(?P<d>hoy|ayer)?\b", re.I)

_acc = Counter()   # (día, programa) → segundos sin guardar
_lock = threading.Lock()


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS activity (day TEXT, app TEXT, secs REAL, PRIMARY KEY (day, app))")
    return con


def foreground_app():
    import psutil
    user32 = ctypes.windll.user32
    h = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower().removesuffix(".exe")
    except Exception:
        return ""


def flush():
    with _lock:
        rows, _acc_copy = list(_acc.items()), None
        _acc.clear()
    if rows:
        with _db() as con:
            con.executemany("INSERT INTO activity VALUES (?, ?, ?) ON CONFLICT(day, app) DO UPDATE SET secs = secs + excluded.secs",
                            [(d, a, s) for (d, a), s in rows])


def tick(app, idle):
    if idle < IDLE_S and app not in SKIP:
        with _lock:
            _acc[(date.today().isoformat(), app)] += TICK_S


def start(idle_fn):
    def loop():
        last = time.time()
        while True:
            try:
                tick(foreground_app(), idle_fn())
                if time.time() - last >= FLUSH_S:
                    flush()
                    last = time.time()
            except Exception as e:
                log.warning(f"Registro de actividad: {e}")
            time.sleep(TICK_S)
    threading.Thread(target=loop, daemon=True, name="activity").start()


def usage(day):
    flush()
    with _db() as con:
        return con.execute("SELECT app, secs FROM activity WHERE day = ? ORDER BY secs DESC", (day.isoformat(),)).fetchall()


def _dur(s):
    m = int(s // 60)
    if m < 1:
        return "menos de un minuto"
    h, m = divmod(m, 60)
    return (f"{h} h" + (f" {m} min" if m else "")) if h else f"{m} min"


def _name(app):
    return NAMES.get(app, app.capitalize())


def _day(word):
    return date.today() - timedelta(days=1) if (word or "").lower() == "ayer" else date.today()


def handle(text):
    t = text.strip(" ¡¿")
    if m := TOTAL.search(t):
        d = _day(m.group("d"))
        rows = usage(d)
        total = sum(s for _, s in rows)
        return (f"{'Hoy' if d == date.today() else 'Ayer'} usaste la compu {_dur(total)} (contando solo cuando la estabas tocando)."
                if rows else "No tengo registro de ese día."), None
    if m := TODAY.search(t):
        d = _day(m.group("d") or m.group("d2"))
        rows = usage(d)
        if not rows:
            return "No tengo registro de ese día todavía.", None
        top = [f"{_name(a)} {_dur(s)}" for a, s in rows[:5]]
        total = sum(s for _, s in rows)
        return f"{'Hoy' if d == date.today() else 'Ayer'} estuviste {_dur(total)} en la compu: " + ", ".join(top) + ".", None
    if m := APP.search(t):
        want = m.group("app").strip().lower()
        d = _day(m.group("d"))
        rows = usage(d)
        hit = [(a, s) for a, s in rows if want in a or want in _name(a).lower() or a in want.replace(" ", "")]
        if not rows:
            return None, None
        if not hit:
            return (f"{'Hoy' if d == date.today() else 'Ayer'} no te vi en {m.group('app').strip()}." if any(want in v.lower() for v in NAMES.values()) or len(want) > 3 else None), None
        return f"{'Hoy' if d == date.today() else 'Ayer'} estuviste {_dur(sum(s for _, s in hit))} en {_name(hit[0][0])}.", None
    return None, None
