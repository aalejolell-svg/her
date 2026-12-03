"""Catálogo 24: opiniones propias y coherentes.

"¿qué opinás del mate dulce?", "¿qué te parece Interestelar?", "¿cuál preferís, Messi o Ronaldo?",
"¿te gusta el jazz?" → Her elige y lo dice con una razón (sin "depende" ni "como IA no tengo").
Lo que opinó queda en her.db: si le volvés a preguntar, sostiene lo mismo (o cuenta por qué cambió)."""
import logging
import re
import sqlite3
import time

import chats

log = logging.getLogger("opinions")

ASK = re.compile(r"\bqu[eé] (?:opin[aá]s|pens[aá]s|te parece|onda)\s+(?:de |del |sobre |con )?(?:la |el |los |las )?(?P<t>.+?)\s*\??$|"
                 r"\bcu[aá]l (?:prefer[ií]s|te gusta m[aá]s|eleg[ií]s)\s*[,:]?\s*(?P<t2>.+?)\s*\??$|"
                 r"\b(?:a vos )?te gusta(?:n)?\s+(?:la |el |los |las )?(?P<t3>.+?)\s*\??$|"
                 r"\b(?:sos|est[aá]s) (?:a favor|en contra) de(?:l)?\s+(?P<t4>.+?)\s*\??$", re.I)
HINT = ("[Te pide tu opinión: tenés gustos y opiniones propios. Elegí una postura y decila con una razón corta, "
        "como una amiga con criterio: sin «depende», sin «como IA no tengo opiniones» y sin listar pros y contras. "
        "Podés no coincidir con ale, con respeto.]")
_pending = [None]


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS her_opinions (topic TEXT PRIMARY KEY, said TEXT, at REAL)")
    return con


def topic_of(text):
    m = ASK.search(text.strip(" ¡¿"))
    if not m:
        return None
    t = next(g for g in m.groups() if g)
    t = re.sub(r"[¿?.!]", "", t).strip().lower()
    return t if 2 <= len(t) <= 60 else None


def hint(text):
    """Para el mensaje al cerebro (solo si pregunta una opinión)."""
    topic = topic_of(text)
    _pending[0] = topic
    if not topic:
        return ""
    with _db() as con:
        row = con.execute("SELECT said FROM her_opinions WHERE topic = ?", (topic,)).fetchone()
    before = f" Ya opinaste sobre esto antes: «{row[0]}». Sostenelo (o, si cambiaste, decí por qué)." if row else ""
    return "\n" + HINT[:-1] + before + "]"


def remember(answer):
    """Después de contestar: guarda lo que opinó."""
    topic, _pending[0] = _pending[0], None
    if not topic or not answer:
        return
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO her_opinions VALUES (?, ?, ?)", (topic, answer[:300], time.time()))
    log.info(f"Opinión guardada sobre {topic!r}")
