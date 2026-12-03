"""Catálogo 243: compromisos con otras personas.

- "le prometí a Juan mandarle el TP el viernes" / "me comprometí con Sofi a pagarle mañana" /
  "quedé con mamá en llamarla el domingo".
- "¿qué compromisos tengo?" / "¿qué le prometí a Juan?".
- "ya le mandé el TP a Juan" / "cumplí con Sofi" → cumplido.
- El día que vence te lo recuerda a la mañana (o cuando arranca Her, si fue más tarde), una vez."""
import logging
import re
import sqlite3
import threading
import time
from datetime import datetime

import chats
import todos

log = logging.getLogger("promises")

MORNING = 9
NEW = re.compile(r"^(?:\w+,\s*)?(?:le prome?t[ií]\s+a|me compromet[ií]\s+con|qued[eé]\s+con)\s+(?P<who>(?:mi |la |el )?[A-ZÁÉÍÓÚÑ]?[\wáéíóúñ]+)"
                 r"\s+(?:a\s+|en\s+|que\s+)?(?P<what>.+?)[.!]*$", re.I)
LIST = re.compile(r"\bqu[eé] compromisos tengo\b|\bmis compromisos\b|\bqu[eé] (?:le )?promet[ií] a (?P<who>\w+)\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:cumpl[ií] con|ya (?:le |la |lo )?\w+[eé]?\s.*?\b(?:a|con)) (?P<who>(?:mi |la |el )?[\wáéíóúñ]+)[.!]*$", re.I)

say = None


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS promises (id INTEGER PRIMARY KEY, who TEXT, what TEXT, due REAL, created REAL, "
                "done REAL, told TEXT)")
    return con


def _norm_who(w):
    w = re.sub(r"^(?:mi |la |el )", "", w.strip(), flags=re.I)
    return w[:1].upper() + w[1:]


def open_promises(who=None):
    with _db() as con:
        rows = con.execute("SELECT id, who, what, due FROM promises WHERE done IS NULL ORDER BY COALESCE(due, 9e12)").fetchall()
    return [r for r in rows if not who or r[1].lower() == _norm_who(who).lower()]


def _line(r, now=None):
    return f"con {r[1]}: {r[2]}{todos._when(r[3], now)}"


def handle(text):
    t = text.strip(" ¡¿")
    if m := LIST.search(t):
        rows = open_promises(m.group("who"))
        if not rows:
            return ("No le prometiste nada pendiente." if m.group("who") else "No tenés compromisos pendientes."), None
        return ("Te comprometiste " + "; ".join(_line(r) for r in rows) + "."), None
    if m := NEW.match(t):
        who = _norm_who(m.group("who"))
        due, what = todos.due_of(m.group("what"))
        what = what.strip(" ,.")
        if len(what) < 3:
            return None, None
        with _db() as con:
            con.execute("INSERT INTO promises (who, what, due, created) VALUES (?, ?, ?, ?)",
                        (who, what, due.timestamp() if due else None, time.time()))
        return f"Anotado: con {who}, {what}{todos._when(due.timestamp() if due else None)}. Te lo recuerdo.", None
    if m := DONE.match(t):
        rows = open_promises(m.group("who"))
        if not rows:
            return None, None
        with _db() as con:
            con.execute("UPDATE promises SET done = ? WHERE id = ?", (time.time(), rows[0][0]))
        more = f" Con {rows[0][1]} te queda otro." if len(rows) > 1 else ""
        return f"Bien ahí, cumpliste con {rows[0][1]}: {rows[0][2]}.{more}", None
    return None, None


def due_today(now=None):
    """Compromisos que vencen hoy (o ya vencieron) y no se avisaron hoy."""
    now = now or datetime.now()
    today = now.date().isoformat()
    end = datetime(now.year, now.month, now.day, 23, 59, 59).timestamp()
    with _db() as con:
        return con.execute("SELECT id, who, what, due FROM promises WHERE done IS NULL AND due IS NOT NULL AND due <= ? "
                           "AND COALESCE(told, '') != ?", (end, today)).fetchall()


def start(say_fn, quiet=lambda: False):
    global say
    say = say_fn

    def loop():
        while True:
            now = datetime.now()
            if now.hour >= MORNING and not quiet():
                try:
                    rows = due_today(now)
                    if rows:
                        with _db() as con:
                            con.executemany("UPDATE promises SET told = ? WHERE id = ?", [(now.date().isoformat(), r[0]) for r in rows])
                        late = [r for r in rows if r[3] < now.timestamp() - 86400]
                        say("Hoy tenés compromisos: " + "; ".join(_line(r, now) for r in rows) + "." +
                            (" Alguno ya está vencido." if late else ""))
                except Exception as e:
                    log.warning(f"No pude revisar los compromisos ({e})")
            time.sleep(120)
    threading.Thread(target=loop, daemon=True, name="promises").start()
