"""Función 28: que la charla madure. Una vez por semana, Her repasa lo que charlaron (sin lo privado)
y anota qué aprendió de cómo charlar con ale: qué le causa gracia, qué temas le gustan, cuánto quiere
que le hable, qué evitar, chistes internos. Esa nota entra en su forma de ser desde el arranque siguiente,
así cada semana la charla es un poco distinta. Todo en her.db; se hace en segundo plano."""
import logging
import threading
import time
from datetime import datetime, timedelta

import chats
import memory

log = logging.getLogger("growth")

EVERY_DAYS = 7
MIN_TURNS = 30      # turnos de ale desde la última nota: con menos, no hay nada nuevo que aprender
MAX_LINES = 300


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS growth (id INTEGER PRIMARY KEY, "
                "created TEXT DEFAULT CURRENT_TIMESTAMP, text TEXT)")
    return con


def latest():
    """(cuándo, texto) de la última nota, o None."""
    with _db() as con:
        row = con.execute("SELECT created, text FROM growth ORDER BY id DESC LIMIT 1").fetchone()
    return (datetime.fromisoformat(row[0]), row[1]) if row else None


def prompt_block():
    note = latest()
    return f"Lo que fuiste aprendiendo de cómo charlar con ale (se renueva cada semana): {note[1]}" if note else ""


def _turns_since(since):
    with _db() as con:
        return con.execute("SELECT who, text FROM turns WHERE private = 0 AND ts > ? ORDER BY id",
                           (since.strftime("%Y-%m-%d %H:%M:%S"),)).fetchall()


def due(now=None):
    """¿Toca una nota nueva? Devuelve los turnos a repasar o None."""
    now = now or datetime.utcnow()   # SQLite guarda en UTC
    note = latest()
    if note and now - note[0] < timedelta(days=EVERY_DAYS):
        return None
    turns = _turns_since(note[0] if note else now - timedelta(days=EVERY_DAYS))
    if sum(1 for who, _ in turns if who == "ale") < MIN_TURNS:
        return None
    return turns


def update(turns):
    t = time.perf_counter()
    before = latest()
    known = "; ".join(x for _, x in memory.facts(private=False)[-60:])
    lines = [f"{'ale' if w == 'ale' else 'vos'}: {x}" for w, x in turns][-MAX_LINES:]
    prompt = ("Sos una compañera de voz que charla todos los días con ale, en español rioplatense. "
              + (f"Lo que habías aprendido hasta ahora: {before[1]}\n" if before else "")
              + (f"Datos que sabés de ale: {known}\n" if known else "")
              + "Estas fueron sus últimas charlas:\n" + "\n".join(lines) +
              "\n\nAnotá, para vos misma, qué aprendiste de CÓMO charlar con ale: qué le causa gracia, qué "
              "temas le entusiasman, si prefiere respuestas cortas o que le preguntes, qué conviene evitar, "
              "chistes o referencias que ya son de ustedes, y algo nuevo para probar esta semana. Si ya "
              "tenías notas, actualizalas (no repitas lo que ya no sirve). Máximo 5 frases cortas, en "
              "segunda persona («a ale le gusta que…», «probá…»), sin títulos, listas ni datos de salud, plata "
              "o intimidad. Solo el texto.")
    text = chats._ask_claude(prompt, 60)
    if text:
        with _db() as con:
            con.execute("INSERT INTO growth (text) VALUES (?)", (text,))
        log.info(f"Nota de la semana ({(time.perf_counter() - t) * 1000:.0f} ms): {text!r}")
    return text


def catch_up():
    """En segundo plano al arrancar: si pasó una semana y hubo charla, escribe la nota nueva."""
    def work():
        try:
            turns = due()
            if turns:
                update(turns)
        except Exception as e:
            log.warning(f"Nota de la semana falló ({e})")
    threading.Thread(target=work, daemon=True).start()
