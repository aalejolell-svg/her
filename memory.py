"""Función 15: recordar datos que le contás (nombres, gustos, planes). Todo en her.db (local).
Dos caminos: "acordate que..." lo guarda Her sola; y en la charla, el cerebro marca lo que vale
recordar con una línea "RECORDAR: ..." que se guarda y no se dice en voz alta."""
import logging
import re
import sqlite3
from pathlib import Path

import confirm

log = logging.getLogger("memory")

DB = Path(__file__).parent / "her.db"
MAX_IN_PROMPT = 150   # datos que ve el cerebro al arrancar (los más nuevos)
TAG = re.compile(r"\s*RECORDAR:\s*(.+?)\s*$", re.M | re.I)   # Qwen a veces lo pone en la misma línea
EXPLICIT = re.compile(r"^(?:\w+,\s*)?(?:acord[aá]te|record[aá]|no te olvides|anot[aá]|guard[aá]|sab[eé])"
                      r"(?: de)? que\s+(.+?)[.!]*$", re.I)
INSTRUCTION = ("Cuando ale te cuente algo de su vida que valga recordar (nombres, gustos, planes, fechas, cómo "
               "está), agregá al final de tu respuesta, en una línea aparte, «RECORDAR: <el dato, corto, en "
               "tercera persona>». Esa línea no se dice en voz alta. No repitas datos que ya sabés.")


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, text TEXT, "
                "created TEXT DEFAULT CURRENT_TIMESTAMP, private INTEGER DEFAULT 0)")
    cols = [c[1] for c in con.execute("PRAGMA table_info(facts)")]
    if "private" not in cols:   # base de antes de privacidad
        con.execute("ALTER TABLE facts ADD COLUMN private INTEGER DEFAULT 0")
    if "replaced_by" not in cols:   # catálogo 123: el dato que lo contradijo
        con.execute("ALTER TABLE facts ADD COLUMN replaced_by INTEGER")
    return con


def add(text, private=False):
    import chats
    if chats.paused:   # TRAER 8: "no guardes nada"
        return False
    text = text.strip().rstrip(".")
    if not text:
        return False
    with _db() as con:
        if con.execute("SELECT 1 FROM facts WHERE lower(text) = lower(?)", (text,)).fetchone():
            # catálogo 127: si era por un tiempo y lo vuelve a decir, vale de nuevo desde hoy
            con.execute("UPDATE facts SET created = CURRENT_TIMESTAMP WHERE lower(text) = lower(?)", (text,))
            return False
        cur = con.execute("INSERT INTO facts (text, private) VALUES (?, ?)", (text, int(private)))
        import contradict
        live = con.execute("SELECT id, text FROM facts WHERE replaced_by IS NULL AND id != ?", (cur.lastrowid,)).fetchall()
        old = contradict.replaced_by(text, live)
        con.executemany("UPDATE facts SET replaced_by = ? WHERE id = ?", [(cur.lastrowid, i) for i in old])
    if old:
        log.info(f"Dato actualizado: {[t for i, t in live if i in old]} → {text!r}")
    log.info(f"Recuerdo nuevo{' (privado)' if private else ''}: {text!r}")
    return True


def facts(private=None, include_expired=False):
    """Todos, o solo los privados (True) / solo los que puede ver Claude (False).
    Catálogo 127: los que eran por un tiempo ("mañana tengo parcial") y ya vencieron no salen, salvo include_expired."""
    import expiry
    where = "" if private is None else f" WHERE private = {int(private)}"
    with _db() as con:
        rows = con.execute(f"SELECT id, text, created, replaced_by FROM facts{where} ORDER BY id").fetchall()
    return [(i, t) for i, t, c, r in rows if include_expired or (r is None and not expiry.expired(t, c))]


def prompt_block():
    """Para el system prompt: la instrucción y lo que ya sabe de ale (sin lo privado: esto va a Claude)."""
    known = facts(private=False)[-MAX_IN_PROMPT:]
    block = INSTRUCTION
    if known:
        import expiry
        with _db() as con:   # catálogo 127: a lo que es por un tiempo, la fecha en que lo dijo ("mañana" ¿de cuándo?)
            when = dict(con.execute("SELECT id, created FROM facts").fetchall())
        dated = lambda i, t: f"{t} (lo dijo el {expiry._created(when.get(i)):%d/%m})" if expiry.valid_days(t) and expiry._created(when.get(i)) else t
        block += " Lo que ya sabés de ale: " + "; ".join(dated(i, t) for i, t in known) + "."
    return block


def private_block():
    """Solo para Qwen (local): lo privado que sabe de ale."""
    known = facts(private=True)
    return ("Datos privados de ale (solo los sabés vos, en su PC): " + "; ".join(t for _, t in known) + ".") if known else ""


def mark_last_private():
    """'Eso es privado': el último recuerdo guardado pasa a privado."""
    with _db() as con:
        row = con.execute("SELECT id, text FROM facts ORDER BY id DESC LIMIT 1").fetchone()
        if row:
            con.execute("UPDATE facts SET private = 1 WHERE id = ?", (row[0],))
    log.info(f"Marcado privado: {row}")
    return row


def extract(answer, private=False):
    """Guarda las líneas RECORDAR del cerebro y devuelve la respuesta sin ellas."""
    import privacy   # acá: privacy usa memory
    for fact in TAG.findall(answer):
        fact = re.sub(r"\s*\([^)]*\)\s*$", "", fact)   # "(dato ya conocido...)": notas del cerebro, no datos
        new = _words(fact)
        if any(len(new & _words(t)) >= 0.7 * len(new) for _, t in facts()):
            log.info(f"Ya lo sabía, no lo repito: {fact!r}")
            continue
        add(fact, private or privacy.is_private(fact))
    return TAG.sub("", answer).strip()


# Función 20: ver, editar y borrar lo que recuerda (por voz; editar y ver todo: python memoria.py)
WHAT_DO_YOU_KNOW = re.compile(r"qu[eé] (sab[eé]s|record[aá]s|te acord[aá]s) de m[ií]|qu[eé] ten[eé]s guardado", re.I)
FORGET_ALL = re.compile(r"(olv[ií]d[aá]te|borr[aá]) (de )?todo lo que (sab[eé]s|record[aá]s)", re.I)
FORGET = re.compile(r"^(?:\w+,\s*)?(?:olv[ií]d[aá]te|borr[aá]|sac[aá])(?: de)?(?: lo de| que| eso de)?\s+(.+?)[.!]*$", re.I)
_notes = []   # avisos para el cerebro: ya tiene en su contexto lo que se borró


def delete(ids):
    with _db() as con:
        con.executemany("DELETE FROM facts WHERE id = ?", [(i,) for i in ids])
    log.info(f"Recuerdos borrados: {ids}")


def edit(fact_id, text):
    with _db() as con:
        con.execute("UPDATE facts SET text = ? WHERE id = ?", (text, fact_id))
    log.info(f"Recuerdo {fact_id} editado: {text!r}")


def _words(text):
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) > 3}


def find(spoken):
    """El recuerdo que más palabras comparte con lo dicho, o None."""
    want = _words(spoken)
    scored = [(len(want & _words(t)), i, t) for i, t in facts(include_expired=True)]
    best = max(scored, default=(0, None, None))
    return best[1:] if best[0] else None


YOU = {"mi": "tu", "mis": "tus", "me": "te", "yo": "vos", "conmigo": "con vos", "soy": "sos", "estoy": "estás",
       "tengo": "tenés", "voy": "vas", "quiero": "querés", "puedo": "podés", "trabajo": "trabajás", "vivo": "vivís"}


def spoken(fact):
    """Para decírselo a ale: 'ale dijo: mi perro se llama Toto' -> 'tu perro se llama Toto'."""
    if not fact.startswith("ale dijo: "):
        return fact
    return re.sub(r"\w+", lambda m: YOU.get(m.group(0).lower(), m.group(0)), fact.removeprefix("ale dijo: "))


def take_notes():
    """Lo que el cerebro tiene que dejar de saber (se manda una vez, con el próximo mensaje)."""
    notes, _notes[:] = list(_notes), []
    return notes


def _forget(ids, texts):
    delete(ids)
    _notes.append("ale te pidió olvidar esto, ya no lo sabés ni lo menciones: " + "; ".join(texts))
    return "Listo, me lo olvidé." if len(ids) == 1 else f"Listo, me olvidé de {len(ids)} cosas."


def handle(text):
    """Guardar ("acordate que..."), ver ("¿qué sabés de mí?") y borrar ("olvidate de...") recuerdos."""
    t = text.strip("¡¿ ")
    if FORGET_ALL.search(t):
        known = facts(include_expired=True)
        if not known:
            return "No tengo nada guardado de vos.", None
        return confirm.ask(f"¿Me olvido de las {len(known)} cosas que sé de vos?",
                           lambda: _forget([i for i, _ in known], [x for _, x in known])), None
    if WHAT_DO_YOU_KNOW.search(t):
        known = facts()
        if not known:
            return "Todavía no sé nada de vos. ¡Contame!", None
        recent = "; ".join(spoken(x) for _, x in known[-8:])
        more = f" Y {len(known) - 8} cosas más; las ves todas con memoria punto pai." if len(known) > 8 else ""
        if len(known) == 1:
            return f"Sé una cosa: {recent}.", None
        return f"Sé {len(known)} cosas. Las últimas: {recent}.{more}", None
    if m := FORGET.match(t):
        hit = find(m.group(1))
        if not hit:
            return None, None   # no es un recuerdo: puede ser otra cosa ("borrá el timer" ya se atendió antes)
        fact_id, fact = hit
        return confirm.ask(f"¿Me olvido de esto: {spoken(fact)}?", lambda: _forget([fact_id], [fact])), None
    if m := EXPLICIT.match(t):
        import privacy
        add("ale dijo: " + m.group(1), privacy.is_private(t))
        return "Listo, me lo acuerdo.", None
    return None, None
