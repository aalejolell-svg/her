"""Nivel 5: órdenes de voz para la pantalla ("ocultá los subtítulos", "cambiá de forma"...).
Lo que elegís queda guardado en her.db y se le vuelve a mandar a la pantalla cada vez que Her arranca."""
import json
import logging
import re

import chats
import ui_bus

log = logging.getLogger("screen")

SUBS_OFF = re.compile(r"(ocult[aá]|escond[eé]|sac[aá]|apag[aá]|quit[aá]) (los |el )?subt[ií]tulos?", re.I)
FRAMES_OFF = re.compile(r"(sac[aá]|apag[aá]|quit[aá]) (el )?marco", re.I)
FRAMES_ON = re.compile(r"(pon[eé]|prend[eé]|volv[eé] a poner) (el )?marco", re.I)
SUBS_ON = re.compile(r"(mostr[aá]|pon[eé]|volv[eé] a poner|prend[eé]) (los |el )?subt[ií]tulos?", re.I)


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    return con


def get(key, default):
    with _db() as con:
        row = con.execute("SELECT value FROM settings WHERE key = ?", ("ui_" + key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(key, value):
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("ui_" + key, json.dumps(value)))


def sync():
    """Al arrancar: la pantalla recupera lo que elegiste."""
    ui_bus.send("subtitles", on=get("subtitles", True))
    ui_bus.send("frames", on=get("frames", True))


def handle(text):
    t = text.strip("¡¿ ")
    if SUBS_OFF.search(t):
        put("subtitles", False)
        ui_bus.send("subtitles", on=False)
        return "Listo, sin subtítulos.", None
    for rx, on in ((FRAMES_OFF, False), (FRAMES_ON, True)):
        if rx.search(t):
            put("frames", on)
            ui_bus.send("frames", on=on)
            return ("Listo, marco Jarvis en las ventanas." if on else "Listo, las ventanas vuelven a su marco de siempre."), None
    if SUBS_ON.search(t):
        put("subtitles", True)
        ui_bus.send("subtitles", on=True)
        return "Listo, subtítulos prendidos.", None
    return None, None
