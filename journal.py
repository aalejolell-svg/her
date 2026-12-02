"""Función 17: bitácora diaria automática de lo que hicimos. Al arrancar, los días anteriores con charla
y sin bitácora se resumen en segundo plano (Claude aparte, no demora a Her). Todo queda en her.db.
"¿Qué hicimos ayer?" la lee; "¿qué hicimos hoy?" resume el día en el momento."""
import logging
import re
import threading
import time
from datetime import date, datetime, timedelta

import chats

log = logging.getLogger("journal")

DAYS_BACK = 7   # al arrancar, se completan como mucho los últimos 7 días
ASK = re.compile(r"qu[eé] hicimos|bit[aá]cora|de qu[eé] (hablamos|charlamos)", re.I)
WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
WEEKDAY_NUM = {"lunes": 0, "martes": 1, "miércoles": 2, "miercoles": 2, "jueves": 3, "viernes": 4,
               "sábado": 5, "sabado": 5, "domingo": 6}


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS journal (day TEXT PRIMARY KEY, text TEXT)")
    return con


def _turns_of(day):
    """Turnos de un día (en hora local; SQLite guarda UTC)."""
    with _db() as con:
        rows = con.execute("SELECT who, text FROM turns WHERE date(ts, 'localtime') = ? AND private = 0 ORDER BY id",
                           (day.isoformat(),)).fetchall()
    return [f"{'ale' if w == 'ale' else 'vos'}: {t}" for w, t in rows]


def summarize(day):
    lines = _turns_of(day)
    if not lines:
        return None
    t = time.perf_counter()
    when = "de hoy" if day == date.today() else f"del {day:%d/%m/%Y}"
    prompt = (f"Sos una compañera de voz que lleva una bitácora con ale. Esta fue la charla {when}:\n"
              + "\n".join(lines[-200:]) +
              "\n\nEscribí la bitácora de ese día en 2 o 3 frases para leérsela a ale en voz alta: en primera "
              "persona del plural y hablándole de vos («hablamos de tu entrevista...», «pusimos un timer...»), "
              "en español rioplatense, sin decir la fecha ni «ayer»/«hoy». Solo el texto, sin títulos ni listas.")
    text = chats._ask_claude(prompt, 40)
    if text:
        with _db() as con:
            con.execute("INSERT OR REPLACE INTO journal (day, text) VALUES (?, ?)", (day.isoformat(), text))
        log.info(f"Bitácora {day} ({(time.perf_counter() - t) * 1000:.0f} ms): {text!r}")
    return text


def catch_up():
    """En segundo plano: los días anteriores con charla y sin bitácora."""
    def work():
        today = date.today()
        with _db() as con:
            done = {r[0] for r in con.execute("SELECT day FROM journal")}
            days = [r[0] for r in con.execute("SELECT DISTINCT date(ts, 'localtime') FROM turns")]
        for d in sorted(days):
            day = date.fromisoformat(d)
            if d not in done and today - timedelta(days=DAYS_BACK) <= day < today:
                try:
                    summarize(day)
                except Exception as e:
                    log.warning(f"Bitácora {d} falló ({e})")
    threading.Thread(target=work, daemon=True).start()


def _which_day(text):
    t = text.lower()
    today = date.today()
    if "anteayer" in t:
        return today - timedelta(days=2)
    if "ayer" in t:
        return today - timedelta(days=1)
    for name, n in WEEKDAY_NUM.items():
        if name in t:
            back = (today.weekday() - n) % 7 or 7   # el último lunes, etc.
            return today - timedelta(days=back)
    return today


def handle(text):
    """'¿Qué hicimos ayer?': lee la bitácora de ese día. (respuesta, None) o (None, None)."""
    if not ASK.search(text):
        return None, None
    day = _which_day(text)
    with _db() as con:
        row = con.execute("SELECT text FROM journal WHERE day = ?", (day.isoformat(),)).fetchone()
    when = "hoy" if day == date.today() else "ayer" if day == date.today() - timedelta(days=1) else \
        f"el {WEEKDAYS[day.weekday()]} {day.day}"
    if row and day != date.today():
        return row[0], None
    text = summarize(day)   # hoy (o un día que no se resumió): se hace ahora
    return (text or f"No tengo nada anotado de {when}."), None
