"""Catálogo 31: acompañamiento durante actividades largas.

"acompañame mientras estudio" / "voy a trabajar 2 horas" / "me pongo a entrenar" / "voy a cocinar":
- estudiar o trabajar: bloques de 25 minutos con pausa de 5 (te avisa al terminar cada uno y al volver);
- entrenar: cada 10 minutos te recuerda tomar agua; cocinar o algo libre: cada 30 minutos te dice cuánto llevás;
- si dijiste cuánto tiempo, te avisa cuando se cumple;
- "¿cuánto llevo?", "pausa" / "sigo", "terminé" (resumen: tiempo total y bloques).
Mientras tanto, el cerebro sabe qué estás haciendo (contesta más corto y no te distrae).
Queda anotado en her.db para el balance de la semana."""
import re
import sqlite3
import threading
import time

import chats

KINDS = {"estudi": ("estudiar", "focus"), "trabaj": ("trabajar", "focus"), "program": ("programar", "focus"), "leer": ("leer", "focus"),
         "entren": ("entrenar", "train"), "gimnasio": ("entrenar", "train"), "correr": ("correr", "train"),
         "cocin": ("cocinar", "free"), "limpi": ("limpiar", "free"), "orden": ("ordenar", "free")}
START = re.compile(r"^(?:\w+,\s*)?(?:acompa[ñn][aá]me (?:mientras|a) |voy a (?:ponerme a )?|me pongo a |arranco a |empiezo a )"
                   r"(?P<what>[\wáéíóúñ]+)(?:\s+(?:un rato|(?:por |durante )?(?P<n>\d+|una|dos|tres|media)\s*(?P<u>horas?|hs|minutos?|min)))?(?:\s.*)?[.!]*$", re.I)
VOS = {"estudiar": "estudiás", "trabajar": "trabajás", "programar": "programás", "leer": "leés", "entrenar": "entrenás",
       "correr": "corrés", "cocinar": "cocinás", "limpiar": "limpiás", "ordenar": "ordenás"}
HOWLONG = re.compile(r"\bcu[aá]nto (?:llevo|hace que (?:estoy|arranqu[eé])|tiempo llevo)\b", re.I)
PAUSE = re.compile(r"^(?:\w+,\s*)?(?:pausa|hago una pausa|par[oó] un rato|descanso)[.!]*$", re.I)
RESUME = re.compile(r"^(?:\w+,\s*)?(?:sigo|vuelvo|ya volv[ií]|retomo|segu[ií]mos)[.!]*$", re.I)
END = re.compile(r"^(?:\w+,\s*)?(?:termin[eé]|listo,? termin[eé]|ya est[aá]|fin|cort[oó] ac[aá]|dej[oó] ac[aá])(?: de (?P<what>[\wáéíóúñ]+))?[.!]*$", re.I)
FOCUS_S, BREAK_S, TRAIN_S, FREE_S = 25 * 60, 5 * 60, 10 * 60, 30 * 60
NUM = {"una": 1, "dos": 2, "tres": 3, "media": 0.5}

s = {"what": None, "kind": None, "start": 0.0, "paused": 0.0, "pause_at": None, "goal": None, "blocks": 0, "next": None, "phase": None}
say = None


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, what TEXT, start REAL, secs REAL, blocks INTEGER)")
    return con


def _mins(secs):
    m = int(secs // 60)
    if m < 1:
        return "menos de un minuto"
    h, m = divmod(m, 60)
    return (f"{h} h" + (f" {m} min" if m else "")) if h else f"{m} minuto{'s' if m != 1 else ''}"


def elapsed(now=None):
    now = now or time.time()
    paused = s["paused"] + ((now - s["pause_at"]) if s["pause_at"] else 0)
    return now - s["start"] - paused


def begin(what, kind, goal=None, now=None):
    now = now or time.time()
    s.update(what=what, kind=kind, start=now, paused=0.0, pause_at=None, goal=goal, blocks=0, phase="focus" if kind == "focus" else None,
             next=now + {"focus": FOCUS_S, "train": TRAIN_S, "free": FREE_S}[kind])


def tick(now=None):
    """Lo que hay que decir ahora (o None). Lo llama el hilo cada 20 s; se puede probar con `now`."""
    now = now or time.time()
    if not s["what"] or s["pause_at"]:
        return None
    if s["goal"] and elapsed(now) >= s["goal"]:
        msg = f"Ya cumpliste las {_mins(s['goal'])} de {s['what']}. ¿Terminás o seguís?"
        s["goal"] = None
        return msg
    if s["next"] and now >= s["next"]:
        if s["kind"] == "focus":
            if s["phase"] == "focus":
                s["blocks"] += 1
                s.update(phase="break", next=now + BREAK_S)
                return f"Llevás {s['blocks'] * 25} minutos de {s['what']}: pausa de 5. Parate, tomá agua."
            s.update(phase="focus", next=now + FOCUS_S)
            return "Listo la pausa: otros 25 minutos. Dale."
        if s["kind"] == "train":
            s["next"] = now + TRAIN_S
            return f"Llevás {_mins(elapsed(now))}: tomá un poco de agua."
        s["next"] = now + FREE_S
        return f"Llevás {_mins(elapsed(now))} de {s['what']}."
    return None


def finish(now=None):
    now = now or time.time()
    secs = elapsed(now)
    with _db() as con:
        con.execute("INSERT INTO sessions (what, start, secs, blocks) VALUES (?, ?, ?, ?)", (s["what"], s["start"], secs, s["blocks"]))
    what, blocks = s["what"], s["blocks"]
    s.update(what=None, kind=None, next=None, pause_at=None)
    return f"¡Bien ahí! {_mins(secs).capitalize()} de {what}" + (f", {blocks} bloque{'s' if blocks != 1 else ''} de 25" if blocks else "") + "."


def hint():
    if not s["what"]:
        return ""
    return f"\n[Ale está {'en pausa de' if s['pause_at'] else 'en medio de'} {s['what']} hace {_mins(elapsed())}: contestá corto y no lo distraigas.]"


def handle(text):
    t = text.strip(" ¡¿")
    if s["what"]:
        if HOWLONG.search(t):
            return f"Llevás {_mins(elapsed())} de {s['what']}" + (" (en pausa)" if s["pause_at"] else "") + ".", None
        if PAUSE.match(t) and not s["pause_at"]:
            s["pause_at"] = time.time()
            return "Pausa. Decime «sigo» cuando vuelvas.", None
        if RESUME.match(t) and s["pause_at"]:
            s["paused"] += time.time() - s["pause_at"]
            s["pause_at"] = None
            return f"Dale, seguimos con {s['what']}.", None
        if END.match(t):
            return finish(), None
    if m := START.match(t):
        word = m.group("what").lower()
        hit = next((v for k, v in KINDS.items() if word.startswith(k)), None)
        if not hit:
            return None, None
        goal = None
        if m.group("n"):
            n = NUM.get(m.group("n").lower()) or float(m.group("n"))
            goal = n * (3600 if m.group("u").lower().startswith("h") else 60)
        begin(*hit, goal=goal)
        plan = {"focus": "Te aviso cada 25 minutos para una pausa de 5.", "train": "Cada 10 minutos te recuerdo tomar agua.",
                "free": "Cada media hora te digo cuánto llevás."}[hit[1]]
        return f"Dale, te acompaño mientras {VOS.get(hit[0], 'tanto')}. " + plan + \
               (f" Y te aviso a las {_mins(goal)}." if goal else "") + " Decime «terminé» cuando termines.", None
    return None, None


def start(say_fn):
    global say
    say = say_fn

    def loop():
        while True:
            time.sleep(20)
            if msg := tick():
                say(msg)
    threading.Thread(target=loop, daemon=True, name="companion").start()
