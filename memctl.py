"""TRAER 8 (del Jarvis viejo: FORGET_LAST, PAUSE_MEMORY, RESUME_MEMORY, SAVE_CONVERSATION).
"olvidá lo último" → borra el último recuerdo y el último intercambio de la charla.
"no guardes nada" / "esto no lo guardes" → mientras tanto, Her no guarda recuerdos ni la charla.
"ya podés guardar" → vuelve a guardar.
"guardá esta charla" → la charla de esta sesión queda como texto en her/charlas/ (local, no se sube)."""
import logging
import re
from datetime import datetime
from pathlib import Path

import chats
import memory

log = logging.getLogger("memctl")

FORGET_LAST = re.compile(r"^(?:\w+,\s*)?(olv[ií]d[aá](te)?|borr[aá]) (de )?(lo [uú]ltimo|eso [uú]ltimo|lo que (te )?acabo de decir)[.!]*$", re.I)
PAUSE = re.compile(r"\bno (guardes|anotes|recuerdes) nada\b|\b(esto|eso) no lo (guardes|anotes)\b|\bpaus[aá] (la )?memoria\b|"
                   r"\bmodo inc[oó]gnito\b", re.I)
RESUME = re.compile(r"\bya pod[eé]s (guardar|anotar|recordar)\b|\bvolv[eé] a (guardar|recordar|anotar)\b|"
                    r"\b(reanud[aá]|activ[aá]) (la )?memoria\b|\bsal[ií] del modo inc[oó]gnito\b", re.I)
SAVE = re.compile(r"\bguard[aá](me)? (esta|la) (charla|conversaci[oó]n)\b", re.I)
OUT = Path(__file__).with_name("charlas")


def forget_last():
    with memory._db() as con:
        row = con.execute("SELECT id, text FROM facts WHERE created >= datetime('now', '-15 minutes') "
                          "ORDER BY id DESC LIMIT 1").fetchone()   # solo algo recién aprendido, nunca un recuerdo viejo
    with chats._db() as con:
        turns = con.execute("SELECT id FROM turns WHERE session = ? ORDER BY id DESC LIMIT 2", (chats.SESSION,)).fetchall()
        con.executemany("DELETE FROM turns WHERE id = ?", turns)
    if row:
        memory.delete([row[0]])
    return row[1] if row else None


def save_chat():
    with chats._db() as con:
        rows = con.execute("SELECT who, text FROM turns WHERE session = ? ORDER BY id", (chats.SESSION,)).fetchall()
    if not rows:
        return None
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{datetime.now():%Y-%m-%d %H-%M}.txt"
    path.write_text("\n".join(f"{'Ale' if w == 'ale' else 'Her'}: {t}" for w, t in rows), encoding="utf-8")
    return path


def handle(text):
    t = text.strip(" ¡¿")
    if FORGET_LAST.match(t):
        fact = forget_last()
        log.info("Olvidé lo último")
        return ("Listo, me olvidé de eso." if fact else "Listo, borré lo último que charlamos."), None
    if RESUME.search(t):
        chats.paused = False
        log.info("Memoria activa")
        return "Dale, vuelvo a guardar lo que charlamos.", None
    if PAUSE.search(t):
        chats.paused = True
        log.info("Memoria en pausa")
        return "Dale, no guardo nada de lo que digamos hasta que me digas «ya podés guardar».", None
    if SAVE.search(t):
        path = save_chat()
        if not path:
            return "Todavía no charlamos nada en esta sesión.", None
        return f"Listo, guardé esta charla en la carpeta charlas, como {path.stem}.", None
    return None, None
