"""Catálogo 238: viajes (itinerario, valija, documentos y cuenta regresiva).

- "me voy de viaje a Córdoba del 15 al 20 de enero" → anota el viaje y te avisa el día antes
- "para el viaje llevar pasaporte, cargador y protector solar" → lista «viaje a Córdoba» (la misma de catálogo 236)
- "ya guardé el cargador" → lo tacha; "¿qué me falta llevar?"
- "el 16 en Córdoba: subir al Champaquí" → itinerario por día; "¿cómo es el itinerario del viaje?"
- "¿cuánto falta para el viaje?" / "¿qué viajes tengo?"
- El día antes, a la mañana: "Mañana viajás a Córdoba. Te falta guardar: …" (y si estás a menos de una semana, el
  pronóstico se pide como siempre: "¿qué clima va a hacer en Córdoba?")."""
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import chats
import lists

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MO = "(?P<m>" + "|".join(MONTHS) + ")"
NEW = re.compile(r"^(?:\w+,\s*)?(?:me voy|nos vamos|viajo|viajamos) (?:de viaje |de vacaciones )?a (?P<to>[A-ZÁÉÍÓÚÑ][\wáéíóúñ ]+?) "
                 r"(?:del|desde el) (?P<d1>\d{1,2})(?: de (?P<m1>" + "|".join(MONTHS) + r"))? (?:al|hasta el) (?P<d2>\d{1,2}) de " + MO + r"[.!]*$")
PACK = re.compile(r"^(?:\w+,\s*)?(?:para el viaje|en la valija|para la valija) (?:tengo que |hay que )?(?:llevar|meter|pon[eé]|agreg[aá])\s*:?\s*(?P<x>.+?)[.!]*$", re.I)
PACKED = re.compile(r"^(?:\w+,\s*)?ya (?:guard[eé]|met[ií]|empaqu[eé]|puse en la valija)\s+(?:el |la |los |las )?(?P<x>.+?)[.!]*$", re.I)
LEFT = re.compile(r"\bqu[eé] me falta (?:llevar|guardar|empacar|meter)\b|\bc[oó]mo va la valija\b", re.I)
PLAN = re.compile(r"^(?:\w+,\s*)?el (?P<d>\d{1,2})(?: de " + MO + r")? en (?P<to>[A-ZÁÉÍÓÚÑ][\wáéíóúñ ]+?)\s*:\s*(?P<x>.+?)[.!]*$")
ITIN = re.compile(r"\bc[oó]mo es el itinerario\b|\bqu[eé] (?:hacemos|hago|tengo planeado) en el viaje\b|\bitinerario del viaje\b", re.I)
LEFT_DAYS = re.compile(r"\bcu[aá]nto (?:falta|queda) para (?:el viaje|las vacaciones|irme)\b|\bqu[eé] viajes tengo\b", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS trips (id INTEGER PRIMARY KEY, dest TEXT, start TEXT, end TEXT, told TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS trip_plan (trip INTEGER, day TEXT, what TEXT, at REAL)")
    return con


def _date(d, m, today):
    mo = MONTHS.index(m.lower()) + 1
    y = today.year + ((mo, int(d)) < (today.month, today.day))
    return date(y, mo, int(d))


def current(today=None):
    """El próximo viaje (o el que está en curso)."""
    today = today or date.today()
    with _db() as con:
        return con.execute("SELECT id, dest, start, end FROM trips WHERE end >= ? ORDER BY start LIMIT 1", (today.isoformat(),)).fetchone()


def _bag(trip):
    return f"viaje a {trip[1].lower()}"


def handle(text, today=None):
    today = today or date.today()
    t = text.strip(" ¡¿")
    if m := NEW.match(t):
        try:
            end = _date(m.group("d2"), m.group("m"), today)
            start = _date(m.group("d1"), m.group("m1") or m.group("m"), today)
        except ValueError:
            return None, None
        if start > end:
            start = start.replace(year=start.year - 1)
        dest = m.group("to").strip()
        with _db() as con:
            con.execute("INSERT INTO trips (dest, start, end) VALUES (?, ?, ?)", (dest, start.isoformat(), end.isoformat()))
        n = (end - start).days + 1
        return (f"¡Qué bueno! Anotado: {dest}, del {start.day}/{start.month} al {end.day}/{end.month} ({n} días). Faltan {(start - today).days} días. "
                "Decime «para el viaje llevar …» y te armo la valija."), None
    trip = current(today)
    if not trip:
        if PACK.match(t) or LEFT.search(t) or ITIN.search(t) or LEFT_DAYS.search(t):
            return "No tengo ningún viaje anotado. Decime «me voy a … del … al …».", None
        return None, None
    tid, dest, start, end = trip
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    if m := PACK.match(t):
        new = lists.add(_bag(trip), lists._items(m.group("x")))
        return (f"Sumé a la valija: {lists._join(new)}. Van {len(lists.items(_bag(trip)))}." if new else "Eso ya estaba en la valija."), None
    if (m := PACKED.match(t)) and lists.items(_bag(trip)):
        gone = lists.remove(_bag(trip), lists._items(m.group("x")))
        if not gone:
            return None, None
        left = lists.items(_bag(trip))
        return f"Listo: {lists._join(gone)}." + (f" Te falta: {lists._join(left)}." if left else " ¡Valija completa!"), None
    if LEFT.search(t):
        left = lists.items(_bag(trip))
        return (f"Para {dest} te falta: {lists._join(left)}." if left else f"No te falta nada para {dest} (o no me dijiste qué llevar)."), None
    if (m := PLAN.match(t)) and m.group("to").strip().lower() == dest.lower():
        try:
            d = _date(m.group("d"), m.group("m") or MONTHS[start.month - 1], today)
        except ValueError:
            return None, None
        if not (start <= d <= end):
            return f"El {d.day}/{d.month} no estás en {dest}: el viaje es del {start.day}/{start.month} al {end.day}/{end.month}.", None
        with _db() as con:
            con.execute("INSERT INTO trip_plan (trip, day, what, at) VALUES (?, ?, ?, ?)", (tid, d.isoformat(), m.group("x"), time.time()))
        return f"Anotado para el {d.day}/{d.month} en {dest}: {m.group('x')}.", None
    if ITIN.search(t):
        with _db() as con:
            rows = con.execute("SELECT day, what FROM trip_plan WHERE trip = ? ORDER BY day, at", (tid,)).fetchall()
        if not rows:
            return f"Para {dest} todavía no armamos itinerario. Decime «el {start.day} en {dest}: …».", None
        by = {}
        for d, w in rows:
            by.setdefault(d, []).append(w)
        return f"Itinerario de {dest}: " + "; ".join(f"el {date.fromisoformat(d).day}/{date.fromisoformat(d).month}, {', '.join(ws)}" for d, ws in by.items()) + ".", None
    if LEFT_DAYS.search(t):
        if start <= today:
            return f"¡Ya estás de viaje en {dest}! Volvés el {end.day}/{end.month}.", None
        k = (start - today).days
        return f"Faltan {k} día{'s' if k != 1 else ''} para {dest} (salís el {start.day}/{start.month}).", None
    return None, None


def day_before(today=None):
    today = today or date.today()
    trip = current(today)
    if not trip or date.fromisoformat(trip[2]) - today != timedelta(days=1):
        return None
    with _db() as con:
        if con.execute("SELECT told FROM trips WHERE id = ?", (trip[0],)).fetchone()[0] == today.isoformat():
            return None
        con.execute("UPDATE trips SET told = ? WHERE id = ?", (today.isoformat(), trip[0]))
    left = lists.items(_bag(trip))
    return f"Mañana viajás a {trip[1]}." + (f" Te falta guardar: {lists._join(left)}." if left else "") + " Acordate el documento."


def start(say, quiet=lambda: False):
    def loop():
        while True:
            if datetime.now().hour >= 9 and not quiet() and (msg := day_before()):
                say(msg)
            time.sleep(900)
    threading.Thread(target=loop, daemon=True, name="trips").start()
