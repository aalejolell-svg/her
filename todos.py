"""TRAER 29 (del Jarvis viejo, h2/agenda): pendientes con prioridad y "¿qué hago primero?".
"anotá un pendiente: llamar al banco, es urgente" / "agregá a mis pendientes estudiar análisis para el viernes"
"¿qué pendientes tengo?" → la lista.  "¿qué hago primero?" → lo vencido, lo urgente y lo que vence antes,
y avisa si tenés algo agendado en las próximas 2 horas.  "ya hice lo de llamar al banco" / "tachá estudiar" → listo.
Todo en her.db (local)."""
import logging
import re
import sqlite3
import time
import unicodedata
from datetime import datetime, timedelta

import chats
import reminders

log = logging.getLogger("todos")

DAYS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]
ADD = re.compile(r"^(?:\w+,\s*)?(?:anot[aá](?:me)?|agreg[aá](?:me)?|sum[aá](?:me)?|pon[eé](?:me)?)\s+"
                 r"(?:un |una |como |de |el )?(?:pendiente|tarea|a (?:mis |los )?pendientes|en (?:mis |los )?pendientes)\s*[:,]?\s*(?P<x>.+)$", re.I)
LIST = re.compile(r"\bqu[eé] (pendientes|tareas) tengo\b|\bqu[eé] tengo (?:de )?pendientes?\b|\b(mis|los) pendientes\b\??$|\bqu[eé] me falta hacer\b", re.I)
FIRST = re.compile(r"\bqu[eé] (hago|deber[ií]a hacer|me conviene hacer) primero\b|\bpor d[oó]nde empiezo\b|\bqu[eé] es lo m[aá]s urgente\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:ya hice|ya termin[eé]|termin[eé]|tach[aá](?:me)?|list[oa]|hecho)\s+(?:con\s+)?(?:lo de\s+|el pendiente\s+|la tarea\s+)?(?P<x>.+?)[.!]*$", re.I)
PRIO = re.compile(r"[,.]?\s*\b(?:es\s+)?(urgente|importante|prioritari[oa]|con prioridad)\b[,.]?", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY, text TEXT, prio INTEGER DEFAULT 0, "
                "due REAL, created REAL, done REAL)")
    return con


def _plain(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def due_of(text, now=None):
    """(fecha límite o None, texto sin la fecha). Entiende hoy, mañana, pasado mañana, el viernes, el 3 de diciembre."""
    now = now or datetime.now()
    t = _plain(text)
    end = lambda d: datetime(d.year, d.month, d.day, 23, 59)
    rx = [(r"\s*\b(?:para\s+)?(?:hoy)\b", lambda m: end(now)),
          (r"\s*\b(?:para\s+)?pasado manana\b", lambda m: end(now + timedelta(days=2))),
          (r"\s*\b(?:para\s+)?manana\b", lambda m: end(now + timedelta(days=1))),
          (r"\s*\b(?:para\s+)?(?:el\s+|este\s+)?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)\b",
           lambda m: end(now + timedelta(days=(DAYS.index(m.group(1)) - now.weekday()) % 7 or 7))),
          (r"\s*\b(?:para\s+)?(?:el\s+)?(\d{1,2}) de (" + "|".join(MONTHS) + r")\b",
           lambda m: end(datetime(now.year + (MONTHS.index(m.group(2)) + 1 < now.month), MONTHS.index(m.group(2)) + 1, int(m.group(1)))))]
    for pat, fn in rx:
        if m := re.search(pat, t):
            # se corta en el texto original por posición (mismo largo: NFKD sin tildes conserva letras)
            return fn(m), (text[:m.start()] + text[m.end():]).strip(" ,.:")
    return None, text


def add(text, now=None):
    prio = 2 if re.search(r"urgente", text, re.I) else 1 if PRIO.search(text) else 0
    clean = PRIO.sub("", text).strip(" ,.:")
    due, clean = due_of(clean, now)
    with _db() as con:
        con.execute("INSERT INTO todos (text, prio, due, created) VALUES (?, ?, ?, ?)",
                    (clean, prio, due.timestamp() if due else None, time.time()))
    log.info(f"Pendiente nuevo (prioridad {prio})")
    return clean, prio, due


def pending():
    with _db() as con:
        return con.execute("SELECT id, text, prio, due, created FROM todos WHERE done IS NULL").fetchall()


def ordered(now=None):
    now = (now or datetime.now()).timestamp()
    late = lambda r: r[3] is not None and r[3] < now
    return sorted(pending(), key=lambda r: (not late(r), -r[2], r[3] if r[3] is not None else 9e12, r[4]))


def _when(due, now=None):
    if due is None:
        return ""
    now = now or datetime.now()
    d = datetime.fromtimestamp(due)
    if d < now:
        return " (vencido)"
    days = (d.date() - now.date()).days
    return {0: " (para hoy)", 1: " (para mañana)"}.get(days, f" (para el {DAYS[d.weekday()].replace('miercoles', 'miércoles').replace('sabado', 'sábado')})")


def _prio(p):
    return {2: ", urgente", 1: ", importante"}.get(p, "")


def find(spoken):
    want = set(re.findall(r"\w{3,}", _plain(spoken)))
    best, score = None, 0
    for r in pending():
        have = set(re.findall(r"\w{3,}", _plain(r[1])))
        s = len(want & have) / max(1, len(want))
        if s > score:
            best, score = r, s
    return best if score >= 0.5 else None


def handle(text, now=None):
    t = text.strip(" ¡¿")
    if m := ADD.match(t):
        clean, prio, due = add(m.group("x"), now)
        return f"Anotado: {clean}{_prio(prio)}{_when(due.timestamp() if due else None, now)}.", None
    if FIRST.search(t):
        rows = ordered(now)
        if not rows:
            return "No tenés pendientes. ¡Libre!", None
        first = rows[0]
        out = f"Primero: {first[1]}{_when(first[3], now)}{_prio(first[2])}."
        if len(rows) > 1:
            out += f" Después: {rows[1][1]}."
        soon = [(w, m_) for _, w, k, m_ in reminders.pending() if k != "timer" and 0 <= (w - (now or datetime.now())).total_seconds() <= 7200]
        if soon:
            out += f" Ojo, a las {soon[0][0]:%H:%M} tenés {soon[0][1] or 'una alarma'}."
        return out, None
    if LIST.search(t):
        rows = ordered(now)
        if not rows:
            return "No tenés pendientes.", None
        return f"Tenés {len(rows)}: " + "; ".join(f"{r[1]}{_when(r[3], now)}{_prio(r[2])}" for r in rows[:6]) + ".", None
    if m := DONE.match(t):
        r = find(m.group("x"))
        if not r:
            return None, None   # "listo, gracias" no es un pendiente
        with _db() as con:
            con.execute("UPDATE todos SET done = ? WHERE id = ?", (time.time(), r[0]))
        left = len(pending())
        return f"Tachado: {r[1]}. " + ((f"Te quedan {left}." if left > 1 else "Te queda uno.") if left else "¡No te queda nada!"), None
    return None, None
