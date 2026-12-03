"""TRAER 30 (del Jarvis viejo, study/): tarjetas de estudio con repetición espaciada.
"agregá una tarjeta de historia: ¿cuándo fue la Revolución de Mayo? respuesta: 1810"
"armame 5 tarjetas de biología sobre la fotosíntesis" → las arma Qwen (local).
"repasemos historia" → Her pregunta, vos contestás y ella corrige (por palabras clave, sin modelo) y programa el
próximo repaso (SM-2). "No sé" o "paso" cuenta como no sabida. "Terminamos" corta el repaso.
"¿cómo vengo con historia?" → cuántas dominás, cuántas tocan hoy y cuál cuesta más. Todo en her.db."""
import logging
import re
import sqlite3
import time
import unicodedata

import chats

log = logging.getLogger("study")

DAY = 86400
IDLE_S = 300
ADD = re.compile(r"^(?:\w+,\s*)?(?:agreg[aá]|sum[aá]|anot[aá]|cre[aá])\s+una tarjeta(?: de (?P<deck>[\w ]{2,30}?))?\s*:\s*(?P<q>.+?)\s*(?:respuesta|rta)\s*:\s*(?P<a>.+)$", re.I)
MAKE = re.compile(r"^(?:\w+,\s*)?(?:arm[aá]|hac[eé]|cre[aá]|gener[aá])(?:me)?\s+(?P<n>\d+|una|dos|tres|cuatro|cinco|diez)?\s*tarjetas"
                  r"(?: de (?P<deck>[\w ]{2,30}?))?\s+(?:sobre|de|del tema)\s+(?P<topic>.+?)[.!]*$", re.I)
REVIEW = re.compile(r"^(?:\w+,\s*)?(?:repasemos|repas[aá]|tomame|preguntame|estudiemos)\s+(?:las tarjetas de\s+|lo de\s+)?(?P<deck>[\w ]{2,30}?)[.!?]*$", re.I)
PROGRESS = re.compile(r"\bc[oó]mo (?:vengo|voy) con\s+(?:las tarjetas de\s+)?(?P<deck>[\w ]{2,30}?)[.!?]*$", re.I)
STOP = re.compile(r"^(?:\w+,\s*)?(terminamos|basta|cortemos|fin del repaso|dejemos ac[aá]|no quiero (estudiar|repasar) m[aá]s)[.!]*$", re.I)
SKIP = re.compile(r"^(no s[eé]|paso|ni idea|no me acuerdo|siguiente)[.!]*$", re.I)
NUM = {"una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "diez": 10}
STOPWORDS = {"el", "la", "los", "las", "de", "del", "en", "un", "una", "y", "que", "es", "fue", "por", "con", "a", "al", "se"}
brain = None   # lo pone her.py
session = None   # {"deck", "queue": [ids], "card": (id, q, a), "ok", "bad", "at"}


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY, deck TEXT, q TEXT, a TEXT, ease REAL DEFAULT 2.5, "
                "reps INTEGER DEFAULT 0, interval REAL DEFAULT 0, due REAL DEFAULT 0, lapses INTEGER DEFAULT 0)")
    return con


def _plain(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c)).strip(" ¿?¡!.")


def add(deck, q, a):
    with _db() as con:
        con.execute("INSERT INTO cards (deck, q, a) VALUES (?, ?, ?)", (_plain(deck or "general"), q.strip(), a.strip()))


def correct(given, answer):
    want = {w for w in re.findall(r"\w+", _plain(answer)) if w not in STOPWORDS}
    got = {w for w in re.findall(r"\w+", _plain(given)) if w not in STOPWORDS}
    if not want:
        return _plain(given) == _plain(answer)
    return len(want & got) / len(want) >= 0.5


def grade(card_id, ok, now=None):
    """SM-2 simplificado: bien → el intervalo crece con la facilidad; mal → vuelve a mañana."""
    now = now or time.time()
    with _db() as con:
        ease, reps, interval, lapses = con.execute("SELECT ease, reps, interval, lapses FROM cards WHERE id = ?", (card_id,)).fetchone()
        if ok:
            reps += 1
            interval = 1 if reps == 1 else 3 if reps == 2 else round(interval * ease, 1)
            ease = min(3.0, ease + 0.1)
        else:
            reps, interval, lapses, ease = 0, 1, lapses + 1, max(1.3, ease - 0.2)
        con.execute("UPDATE cards SET ease=?, reps=?, interval=?, due=?, lapses=? WHERE id=?",
                    (ease, reps, interval, now + interval * DAY, lapses, card_id))


def due_cards(deck, now=None):
    now = now or time.time()
    with _db() as con:
        return con.execute("SELECT id, q, a FROM cards WHERE deck = ? AND due <= ? ORDER BY due, id", (_plain(deck), now)).fetchall()


def _next():
    if not session["queue"]:
        return None
    session["card"] = session["queue"].pop(0)
    return session["card"][1]


def _finish():
    global session
    s, session = session, None
    total = s["ok"] + s["bad"]
    return f"Terminamos. Sabías {s['ok']} de {total}." + (" Las que fallaste vuelven mañana." if s["bad"] else " ¡Impecable!")


def handle(text, now=None):
    global session
    t = text.strip(" ¡¿")
    if session and time.time() - session["at"] > IDLE_S:
        session = None
    if session:   # en pleno repaso, todo lo que digas es una respuesta
        session["at"] = time.time()
        if STOP.match(t):
            return _finish(), None
        cid, q, a = session["card"]
        ok = not SKIP.match(t) and correct(t, a)
        grade(cid, ok, now)
        session["ok" if ok else "bad"] += 1
        said = "¡Bien!" if ok else f"La respuesta era: {a}."
        nxt = _next()
        return (f"{said} Siguiente: {nxt}" if nxt else f"{said} {_finish()}"), None
    if m := ADD.match(t):
        add(m.group("deck"), m.group("q"), m.group("a"))
        return f"Tarjeta agregada{' a ' + m.group('deck') if m.group('deck') else ''}.", None
    if m := MAKE.match(t):
        n = int(m.group("n")) if (m.group("n") or "").isdigit() else NUM.get((m.group("n") or "cinco").lower(), 5)
        topic, deck = m.group("topic"), m.group("deck") or m.group("topic")
        raw, _ = brain.ask_local(f"Armá {min(n, 10)} tarjetas de estudio sobre {topic}, en español. Una por línea, exactamente así: "
                                 f"P: pregunta corta | R: respuesta de pocas palabras. Nada más.")
        made = 0
        # Qwen a veces pone "P: … | R: …" en una línea y a veces la R en la línea siguiente
        for mm in re.finditer(r"P:\s*(.+?)\s*(?:\||\n)\s*R:\s*(.+?)\s*(?=\n|$)", raw):
            add(deck, mm.group(1).strip(), mm.group(2).strip())
            made += 1
        return (f"Listo, armé {made} tarjetas de {deck}. Decime «repasemos {deck}» cuando quieras." if made
                else "No me salieron las tarjetas, probá de nuevo."), None
    if m := REVIEW.match(t):
        deck = m.group("deck")
        cards = due_cards(deck, now)
        if not cards:
            with _db() as con:
                total = con.execute("SELECT count(*) FROM cards WHERE deck = ?", (_plain(deck),)).fetchone()[0]
            return (f"No te toca repasar nada de {deck} hoy." if total else f"No tengo tarjetas de {deck}."), None
        session = {"deck": deck, "queue": list(cards), "card": None, "ok": 0, "bad": 0, "at": time.time()}
        return f"Dale, {len(cards)} tarjeta{'s' if len(cards) > 1 else ''} de {deck}. Primera: {_next()}", None
    if m := PROGRESS.search(t):
        deck = _plain(m.group("deck"))
        with _db() as con:
            rows = con.execute("SELECT q, reps, interval, due, lapses FROM cards WHERE deck = ?", (deck,)).fetchall()
        if not rows:
            return None, None
        known = sum(1 for r in rows if r[2] >= 7)
        today = sum(1 for r in rows if r[3] <= (now or time.time()))
        hard = max(rows, key=lambda r: r[4])
        out = f"De {len(rows)} tarjetas de {m.group('deck')}, dominás {known} y hoy te tocan {today}."
        return out + (f" La que más cuesta: {hard[0]}" if hard[4] else ""), None
    return None, None
