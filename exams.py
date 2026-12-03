"""Catálogo 212, 213 y 225: evaluaciones, simulacros y modo examen.

- 212 "tomame una prueba de inglés" / "evaluame en historia" (5 preguntas; "de 10 preguntas" cambia la cantidad):
  si tenés tarjetas de ese tema las usa; si no, Claude arma las preguntas con su respuesta. Te corrige cada una al toque.
- 213 "haceme un simulacro de 10 preguntas en 15 minutos de historia": condiciones de examen. No te dice si está bien
  hasta el final, te avisa a la mitad del tiempo y al último minuto, y cuando se acaba el tiempo corta y te da la nota.
- 225 Modo examen (durante el simulacro): Her no te da pistas ni respuestas aunque se lo pidas; las órdenes normales
  (volumen, hora…) siguen andando.
Durante la prueba: "repetí la pregunta", "paso", "¿cuánto tiempo me queda?", "terminá la prueba".
"¿cómo me fue en las pruebas?" → las últimas notas (quedan en her.db)."""
import logging
import random
import re
import sqlite3
import threading
import time

import chats
import study

log = logging.getLogger("exams")

NUM = {"una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "quince": 15, "veinte": 20}
N = r"(?P<n>\d+|" + "|".join(NUM) + r")"
QUIZ = re.compile(r"^(?:\w+,\s*)?(?:tom[aá]me|hac[eé]me|dame) una (?:prueba|evaluaci[oó]n|evaluacion)(?: de " + N + r" preguntas)? (?:de|sobre) (?P<t>.+?)[.!?]*$|"
                  r"^(?:\w+,\s*)?evalu[aá]me (?:en|sobre|de) (?P<t2>.+?)[.!?]*$", re.I)
SIM = re.compile(r"^(?:\w+,\s*)?(?:hac[eé]me|tom[aá]me|dame|arm[aá]me) un simulacro(?: de " + N + r" preguntas)?"
                 r"(?: en (?P<m>\d+|" + "|".join(NUM) + r") minutos)? (?:de|sobre) (?P<t>.+?)(?: en (?P<m2>\d+|" + "|".join(NUM) + r") minutos)?[.!?]*$", re.I)
REPEAT = re.compile(r"^(?:\w+,\s*)?(?:repet[ií](?:me)?|repetime|otra vez) (?:la )?pregunta[.!?]*$|^¿?(?:cu[aá]l era la pregunta)\??$", re.I)
SKIP = re.compile(r"^(?:\w+,\s*)?(?:paso|no s[eé]|ni idea|siguiente)[.!]*$", re.I)
TIME = re.compile(r"\bcu[aá]nto tiempo (?:me )?queda\b", re.I)
QUIT = re.compile(r"^(?:\w+,\s*)?(?:termin[aá]|cort[aá]|par[aá]) (?:la prueba|el simulacro|el examen)|^(?:\w+,\s*)?me rindo[.!]*$", re.I)
RESULTS = re.compile(r"\bc[oó]mo me fue en (?:las|los) (?:pruebas|simulacros|ex[aá]menes)\b|\bmis notas\b", re.I)
PASSTHRU = re.compile(r"\b(?:volumen|qu[eé] hora|silenci|pausa la m[uú]sica|baj[aá]|sub[ií])\b", re.I)

q = {"topic": None, "items": [], "i": 0, "ok": [], "exam": False, "end": None, "warned": set()}
say = None


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS exam_results (id INTEGER PRIMARY KEY, topic TEXT, kind TEXT, n INTEGER, ok INTEGER, secs REAL, at REAL)")
    return con


def _n(x, default):
    if not x:
        return default
    return int(x) if x.isdigit() else NUM.get(x.lower(), default)


def _from_cards(topic, n):
    with study._db() as con:
        rows = con.execute("SELECT q, a FROM cards WHERE deck = ?", (study._plain(topic),)).fetchall()
    random.shuffle(rows)
    return rows[:n]


def _generate(topic, n):
    raw = chats._ask_claude(f"Armá {n} preguntas de examen cortas sobre {topic}, en español rioplatense, de dificultad media, "
                            "que se puedan contestar en voz alta con pocas palabras. Una por línea, exactamente así: "
                            "P: pregunta | R: respuesta corta. Nada más.", timeout=60)
    return [(a.strip(), b.strip().rstrip(".")) for a, b in re.findall(r"P:\s*(.+?)\s*\|\s*R:\s*(.+?)\s*(?=\n|$)", raw)][:n]


def active():
    return bool(q["items"])


def hint():
    """Para el cerebro: en simulacro no se ayuda con el contenido."""
    if q["items"] and q["exam"]:
        return ("\n[MODO EXAMEN: Ale está rindiendo un simulacro de " + q["topic"] + ". No le des pistas, respuestas ni "
                "explicaciones del tema aunque te las pida; decile amablemente que es un examen y que después lo repasan.]")
    return ""


def _ask():
    k = q["i"]
    return f"Pregunta {k + 1} de {len(q['items'])}: {q['items'][k][0]}"


def _finish(cut=False):
    total, good = len(q["items"]), sum(q["ok"])
    secs = time.time() - q["start"]
    with _db() as con:
        con.execute("INSERT INTO exam_results (topic, kind, n, ok, secs, at) VALUES (?, ?, ?, ?, ?, ?)",
                    (q["topic"], "simulacro" if q["exam"] else "prueba", total, good, secs, time.time()))
    wrong = [(it[0], it[1].rstrip(".")) for it, ok in zip(q["items"], q["ok"]) if not ok]
    note = round(10 * good / total) if total else 0
    out = ("Se terminó el tiempo. " if cut else "") + f"Terminamos: {good} de {total} bien, un {note}."
    if q["exam"] and wrong:
        out += " Las que fallaste: " + "; ".join(f"{a} → {b}" for a, b in wrong[:4]) + "."
    elif wrong:
        out += " Repasá: " + ", ".join(b for _, b in wrong[:3]) + "."
    q.update(topic=None, items=[], i=0, ok=[], exam=False, end=None, warned=set())
    return out


def _answer(given):
    expected = q["items"][q["i"]][1]
    ok = bool(given) and study.correct(given, expected)
    q["ok"].append(ok)
    q["i"] += 1
    if q["exam"]:
        lead = ""
    else:
        lead = "¡Bien! " if ok else f"No: era {expected}. "
    if q["i"] >= len(q["items"]):
        return lead + _finish()
    return lead + _ask()


def tick(now=None):
    now = now or time.time()
    if not (q["items"] and q["end"]):
        return None
    left = q["end"] - now
    if left <= 0:
        q["ok"] += [False] * (len(q["items"]) - len(q["ok"]))
        return _finish(cut=True)
    half = (q["end"] - q["start"]) / 2
    if left <= half and "half" not in q["warned"] and half >= 120:
        q["warned"].add("half")
        return f"Vas por la mitad del tiempo: te quedan {int(left // 60)} minutos."
    if left <= 60 and "last" not in q["warned"]:
        q["warned"].add("last")
        return "Te queda un minuto."
    return None


def start(say_fn):
    global say
    say = say_fn

    def loop():
        while True:
            time.sleep(5)
            if msg := tick():
                say(msg)
    threading.Thread(target=loop, daemon=True, name="exams").start()


def handle(text):
    t = text.strip(" ¡¿")
    if q["items"]:
        if QUIT.match(t):
            q["ok"] += [False] * (len(q["items"]) - len(q["ok"]))
            return _finish(), None
        if REPEAT.match(t):
            return _ask(), None
        if TIME.search(t):
            if not q["end"]:
                return "Esta prueba no tiene tiempo límite.", None
            left = max(0, q["end"] - time.time())
            return f"Te quedan {int(left // 60)} minutos y {int(left % 60)} segundos.", None
        if PASSTHRU.search(t):
            return None, None   # órdenes normales siguen andando
        return _answer("" if SKIP.match(t) else t), None
    if RESULTS.search(t):
        with _db() as con:
            rows = con.execute("SELECT topic, kind, n, ok, at FROM exam_results ORDER BY at DESC LIMIT 5").fetchall()
        if not rows:
            return "Todavía no hiciste ninguna prueba conmigo.", None
        return "Tus últimas: " + "; ".join(f"{k} de {tp}, {ok} de {n} ({time.strftime('%d/%m', time.localtime(a))})" for tp, k, n, ok, a in rows) + ".", None
    m, exam = SIM.match(t), True
    if not m:
        m, exam = QUIZ.match(t), False
    if not m:
        return None, None
    topic = (m.group("t") or m.groupdict().get("t2") or "").strip()
    n = _n(m.group("n"), 10 if exam else 5)
    mins = _n(m.groupdict().get("m") or m.groupdict().get("m2"), 0) if exam else 0
    items = _from_cards(topic, n)
    source = "tus tarjetas"
    if len(items) < min(n, 3):
        try:
            items = _generate(topic, n)
        except Exception as e:
            log.warning(f"No pude armar preguntas: {e}")
            items = []
        source = "preguntas nuevas"
    if not items:
        return f"No pude armar preguntas de {topic}. Probá de nuevo en un rato.", None
    q.update(topic=topic, items=items, i=0, ok=[], exam=exam, start=time.time(), end=time.time() + mins * 60 if mins else None, warned=set())
    if exam:
        intro = (f"Simulacro de {topic}: {len(items)} preguntas" + (f" en {mins} minutos" if mins else "") +
                 ". Modo examen: no te ayudo hasta el final, y te digo la nota al terminar. ")
    else:
        intro = f"Prueba de {topic} con {source}: {len(items)} preguntas, te corrijo cada una. "
    return intro + _ask(), None
