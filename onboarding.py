"""Función 19: charla de presentación la primera vez, para conocer a ale. Her pregunta de a una cosa
(a qué se dedica, qué le gusta...) y guarda cada dato en la memoria (función 15). Se da por hecha
cuando ale contestó unas cuantas preguntas; hasta entonces, cada arranque la retoma."""
import logging

import chats

log = logging.getLogger("onboarding")

DONE_AFTER = 6   # respuestas de ale en la presentación para darla por hecha
INTRO = ("Hola, Ale. Soy tu compañera de voz, y es la primera vez que charlamos, así que me gustaría "
         "conocerte un poco. Para arrancar: ¿a qué te dedicás?")
INSTRUCTION = ("Es tu primera charla con ale: estás conociéndolo. Ya le preguntaste a qué se dedica. Hacé una "
               "sola pregunta por vez (qué le gusta hacer, qué música escucha, qué come, con quién vive, qué "
               "espera de vos), reaccioná con calidez a cada respuesta y guardá cada dato con RECORDAR. Después "
               "de unas seis preguntas, cerrá la presentación con algo lindo y seguí charlando normal.")


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    return con


def pending():
    """True si la presentación todavía no se hizo."""
    if check_done():   # ya charlaron bastante (ej. una base de antes de esta función)
        return False
    with _db() as con:
        return not con.execute("SELECT 1 FROM settings WHERE key = 'met'").fetchone()


def check_done():
    """Después de cada turno: si ya contestó bastante, la presentación queda hecha."""
    with _db() as con:
        answers = con.execute("SELECT count(*) FROM turns WHERE who = 'ale'").fetchone()[0]
        if answers >= DONE_AFTER:
            con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('met', datetime('now'))")
            log.info(f"Presentación hecha ({answers} respuestas)")
            return True
    return False
