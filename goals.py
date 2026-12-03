"""Catálogo 232: objetivos con progreso y ritmo.

- "mi objetivo es leer 12 libros este año" / "nuevo objetivo: bajar 5 kilos para marzo" /
  "quiero ahorrar 300 mil pesos para diciembre" (meta con número, unidad y fecha, todo opcional).
- "avancé 2 libros" / "ya leí 3 libros" / "sumá 50 mil al ahorro" / "llevo 4 kilos".
- "¿cómo voy con mis objetivos?" → avance y si vas al ritmo para llegar a la fecha.
- "cumplí el objetivo de leer" / "borrá el objetivo de ahorrar" (pregunta antes)."""
import logging
import re
import sqlite3
import time
import unicodedata
from datetime import datetime, timedelta

import chats
import confirm
import todos

log = logging.getLogger("goals")

WORDS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
         "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20, "treinta": 30, "cincuenta": 50, "cien": 100}
NUM = r"(\d+(?:[.,]\d+)?|" + "|".join(WORDS) + r")(?:\s+(mil|millones?))?"
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

NEW = re.compile(r"^(?:\w+,\s*)?(?:mi (?:nuevo )?objetivo es|nuevo objetivo\s*:?|(?:me propongo|me pongo como objetivo|quiero lograr)\s*:?)\s+(?P<g>.+?)[.!]*$", re.I)
NEW_WANT = re.compile(r"^(?:\w+,\s*)?(?:quiero|me gustar[ií]a)\s+(?P<g>(?:leer|bajar|ahorrar|correr|aprender|escribir|terminar|juntar|hacer|estudiar)\b.+?\b"
                      r"(?:para|antes de|este|esta|en)\b.+?)[.!]*$", re.I)
HOW = re.compile(r"\bc[oó]mo (?:voy|vengo) con (?:mis |los |el |la )?(?:objetivos?|metas?)\b|\bmis objetivos\b|\bqu[eé] objetivos tengo\b", re.I)
PROGRESS = re.compile(r"^(?:\w+,\s*)?(?P<verb>avanc[eé]|sum[aá]|agreg[aá]|llevo|ya (?:le[ií]|baj[eé]|ahorr[eé]|corr[ií]|hice|escrib[ií]|junt[eé]|llevo|tengo))\s+"
                      + NUM.replace("(\d", "(?P<n>\d", 1).replace("(?:\s+(mil", "(?:\s+(?P<mult>mil", 1) + r"\s*(?P<rest>.*?)[.!]*$", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:cumpl[ií]|logr[eé]|termin[eé]) (?:el |mi )?(?:objetivo|meta) (?:de )?(?P<q>.+?)[.!]*$", re.I)
DROP = re.compile(r"^(?:\w+,\s*)?(?:borr[aá]|sac[aá]|abandon[aá]|dej[aá]) (?:el |mi )?(?:objetivo|meta) (?:de )?(?P<q>.+?)[.!]*$", re.I)
STOP = {"de", "la", "el", "los", "las", "un", "una", "para", "este", "esta", "año", "mes", "al", "en", "a", "mi", "mis", "que"}


def _plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def _num(n, mult=None):
    v = WORDS.get(n.lower()) if n.lower() in WORDS else float(n.replace(".", "").replace(",", ".") if n.count(".") and len(n.split(".")[-1]) == 3 else n.replace(",", "."))
    if mult:
        v *= 1000 if mult == "mil" else 1_000_000
    return float(v)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY, text TEXT, target REAL, unit TEXT, done REAL DEFAULT 0, "
                "deadline REAL, created REAL, finished REAL)")
    return con


def deadline_of(text, now=None):
    """(fecha o None, texto sin la fecha): este año, fin de mes, para marzo, en 3 meses, y lo de todos.due_of."""
    now = now or datetime.now()
    t = _plain(text)
    rx = [(r"\s*\b(?:para |antes de )?(?:este ano|fin de ano|fines de ano)\b", lambda m: datetime(now.year, 12, 31, 23, 59)),
          (r"\s*\b(?:para |antes de )?(?:este mes|fin de mes)\b",
           lambda m: (datetime(now.year + now.month // 12, now.month % 12 + 1, 1) - timedelta(minutes=1))),
          (r"\s*\b(?:para |antes de |en )?(" + "|".join(MONTHS) + r")\b",
           lambda m: _month_end(now, MONTHS.index(m.group(1)) + 1)),
          (r"\s*\ben (\d+|" + "|".join(WORDS) + r") (meses|semanas)\b",
           lambda m: now + timedelta(days=_num(m.group(1)) * (30 if m.group(2) == "meses" else 7)))]
    for pat, fn in rx:
        if m := re.search(pat, t):
            return fn(m), (text[:m.start()] + text[m.end():]).strip(" ,.")
    d, rest = todos.due_of(text, now)
    return d, rest


def _month_end(now, month):
    year = now.year + (month < now.month)
    return datetime(year + month // 12, month % 12 + 1, 1) - timedelta(minutes=1)


def _parse_goal(g):
    deadline, g = deadline_of(g)
    target = unit = None
    if m := re.search(r"\b" + NUM + r"\s+(?:de\s+)?(?P<u>[a-záéíóúñ]+)", g, re.I):
        target, unit = _num(m.group(1), m.group(2)), m.group("u").lower()
    return g.strip(), target, unit, deadline


def goals(active=True):
    with _db() as con:
        q = "SELECT id, text, target, unit, done, deadline, created FROM goals" + (" WHERE finished IS NULL" if active else "")
        return con.execute(q + " ORDER BY id").fetchall()


def find(spoken):
    stem = lambda txt: {w[:5] for w in re.findall(r"\w+", _plain(txt)) if w not in STOP and len(w) > 2}   # ahorro ≈ ahorrar
    words = stem(spoken)
    best = sorted(((len(words & stem(g[1] + " " + (g[3] or ""))), g) for g in goals()), key=lambda x: -x[0])
    return best[0][1] if best and best[0][0] else None


def _fmt(v):
    v = round(v, 1)
    if v >= 1000 and v == int(v):
        return f"{int(v):,}".replace(",", ".")
    return str(int(v)) if v == int(v) else str(v).replace(".", ",")


def status(g, now=None):
    now = now or time.time()
    gid, text, target, unit, done, deadline, created = g
    s = f"«{text}»"
    if target:
        pct = min(100, done / target * 100)
        s += f": {_fmt(done)} de {_fmt(target)} {unit} ({pct:.0f} %)"
        if deadline and deadline > created:
            frac = min(1, (now - created) / (deadline - created))
            expected = target * frac
            if done >= target:
                s += ", cumplido"
            elif deadline < now:
                s += ", ya venció la fecha"
            elif frac < 0.05 and done == 0:
                s += ", recién arrancás"
            elif done + 1e-9 >= expected * 0.9:
                s += ", vas al ritmo"
            else:
                left_days = max(1, (deadline - now) / 86400)
                s += f", vas atrás: para llegar te faltan {_fmt(target - done)} en {left_days:.0f} días"
    elif deadline:
        s += f", para el {datetime.fromtimestamp(deadline):%d/%m}"
    return s


def handle(text):
    t = text.strip(" ¡¿")
    if HOW.search(t):
        gs = goals()
        if not gs:
            return "No tenés objetivos. Decime «mi objetivo es…» y lo sigo.", None
        return "Tus objetivos: " + "; ".join(status(g) for g in gs) + ".", None
    if m := NEW.match(t) or NEW_WANT.match(t):
        g, target, unit, deadline = _parse_goal(m.group("g"))
        with _db() as con:
            con.execute("INSERT INTO goals (text, target, unit, deadline, created) VALUES (?, ?, ?, ?, ?)",
                        (g, target, unit, deadline.timestamp() if deadline else None, time.time()))
        extra = (f" Meta: {_fmt(target)} {unit}" if target else "") + (f", para el {deadline:%d/%m/%Y}" if deadline else "")
        return f"Anotado tu objetivo: {g}.{extra + '.' if extra else ''} Contame cuando avances.", None
    if m := DONE.match(t):
        g = find(m.group("q"))
        if not g:
            return None, None
        with _db() as con:
            con.execute("UPDATE goals SET finished = ?, done = COALESCE(target, done) WHERE id = ?", (time.time(), g[0]))
        return f"¡Bien ahí! Objetivo cumplido: {g[1]}.", None
    if m := DROP.match(t):
        g = find(m.group("q"))
        if not g:
            return "No encuentro ese objetivo.", None
        def do():
            with _db() as con:
                con.execute("DELETE FROM goals WHERE id = ?", (g[0],))
            return f"Listo, saqué el objetivo «{g[1]}»."
        return confirm.ask(f"¿Saco el objetivo «{g[1]}»?", do), None
    if m := PROGRESS.match(t):
        amount = _num(m.group("n"), m.group("mult"))
        rest = m.group("rest")
        g = find(rest + " " + m.group("verb")) or (goals()[0] if len(goals()) == 1 else None)
        if not g or not g[2]:
            return None, None   # "llevo 3 horas acá" no es un objetivo
        absolute = re.match(r"(?i)llevo|ya ", m.group("verb")) is not None
        new = amount if absolute else g[4] + amount
        with _db() as con:
            con.execute("UPDATE goals SET done = ? WHERE id = ?", (new, g[0]))
        g = (*g[:4], new, *g[5:])
        cheer = " ¡Lo lograste!" if new >= g[2] else ""
        return f"Anotado. {status(g)}.{cheer}", None
    return None, None
