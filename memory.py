"""Función 15: recordar datos que le contás (nombres, gustos, planes). Todo en her.db (local).
Dos caminos: "acordate que..." lo guarda Her sola; y en la charla, el cerebro marca lo que vale
recordar con una línea "RECORDAR: ..." que se guarda y no se dice en voz alta."""
import logging
import re
import sqlite3
from pathlib import Path

log = logging.getLogger("memory")

DB = Path(__file__).parent / "her.db"
MAX_IN_PROMPT = 150   # datos que ve el cerebro al arrancar (los más nuevos)
TAG = re.compile(r"^\s*RECORDAR:\s*(.+?)\s*$", re.M | re.I)
EXPLICIT = re.compile(r"^(?:\w+,\s*)?(?:acord[aá]te|record[aá]|no te olvides|anot[aá]|guard[aá]|sab[eé])"
                      r"(?: de)? que\s+(.+?)[.!]*$", re.I)
INSTRUCTION = ("Cuando ale te cuente algo de su vida que valga recordar (nombres, gustos, planes, fechas, cómo "
               "está), agregá al final de tu respuesta, en una línea aparte, «RECORDAR: <el dato, corto, en "
               "tercera persona>». Esa línea no se dice en voz alta. No repitas datos que ya sabés.")


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, text TEXT, "
                "created TEXT DEFAULT CURRENT_TIMESTAMP)")
    return con


def add(text):
    text = text.strip().rstrip(".")
    if not text:
        return False
    with _db() as con:
        if con.execute("SELECT 1 FROM facts WHERE lower(text) = lower(?)", (text,)).fetchone():
            return False
        con.execute("INSERT INTO facts (text) VALUES (?)", (text,))
    log.info(f"Recuerdo nuevo: {text!r}")
    return True


def facts():
    with _db() as con:
        return con.execute("SELECT id, text FROM facts ORDER BY id").fetchall()


def prompt_block():
    """Para el system prompt: la instrucción y lo que ya sabe de ale."""
    known = facts()[-MAX_IN_PROMPT:]
    block = INSTRUCTION
    if known:
        block += " Lo que ya sabés de ale: " + "; ".join(t for _, t in known) + "."
    return block


def extract(answer):
    """Guarda las líneas RECORDAR del cerebro y devuelve la respuesta sin ellas."""
    for fact in TAG.findall(answer):
        add(fact)
    return TAG.sub("", answer).strip()


def handle(text):
    """'Acordate que mi hermana se llama Sofía': lo guarda sin pasar por el cerebro."""
    m = EXPLICIT.match(text.strip("¡¿ "))
    if not m:
        return None, None
    add("ale dijo: " + m.group(1))
    return "Listo, me lo acuerdo.", None
