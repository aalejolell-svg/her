"""MOTOR 1 · Formas del núcleo (MOTORES.md): el lenguaje corporal del núcleo del HUD, del lado de Her.

El HUD (hud/scene/state/coreGesture.ts + render/ParticleCore.ts) hace todo en la GPU; acá solo se deciden y se mandan
órdenes chiquitas por ui_bus ("core"). Cualquier módulo puede usarlas: shape, mood, flash, look, sleep, alert, assemble, dance.

Funciones del motor:
1 forma por estado (esfera en reposo, anillo al escuchar, rueda al pensar, pulso al hablar, columna al ejecutar; eso lo
  hace solo el HUD con el estado) · 2 cara según su ánimo (sale de lo que va diciendo) · 3 destello dorado en los chistes y
  las risas · 4 mira hacia la ventana que se abre o pasa al frente · 5 respira y se achica cuando no estás (sin tocar la
  compu 10 min, o después de «chau») · 6 se arma desde pedazos al arrancar · 7 alerta roja con lo urgente · 8 baila con
  la música (solo, cuando hay espectro).
Frases: «mostrame tus formas», «hacé un anillo», «poné cara de sorpresa», «mirá a la derecha», «alerta roja»,
«armate de nuevo», «andá a dormir», «bailá»."""
import ctypes
import ctypes.wintypes as wt
import logging
import re
import threading
import time

import ui_bus

log = logging.getLogger("core")

SHAPES = {"esfera": "sphere", "bola": "sphere", "anillo": "ring", "aro": "ring", "rueda": "wheel", "engranaje": "wheel",
          "columna": "column", "pilar": "column", "hélice": "column", "helice": "column", "pulso": "pulse", "ondas": "pulse", "onda": "pulse"}
MOODS = {"feliz": "happy", "contenta": "happy", "alegre": "happy", "sonrisa": "happy", "curiosa": "curious", "curiosidad": "curious",
         "tranquila": "calm", "calma": "calm", "preocupada": "worried", "preocupación": "worried", "triste": "sad", "tristeza": "sad",
         "pícara": "playful", "picara": "playful", "traviesa": "playful", "cansada": "tired", "sueño": "tired", "sorpresa": "surprised",
         "sorprendida": "surprised", "asombro": "surprised", "ternura": "tender", "tierna": "tender", "orgullosa": "proud", "orgullo": "proud",
         "seria": "neutral", "normal": "neutral", "nada": "neutral"}
SAY = {"sphere": "esfera", "ring": "anillo", "wheel": "rueda", "column": "columna", "pulse": "pulso"}
FACE_SAY = {"happy": "feliz", "curious": "curiosa", "calm": "tranquila", "worried": "preocupada", "sad": "triste", "playful": "pícara",
            "tired": "cansada", "surprised": "sorprendida", "tender": "con ternura", "proud": "orgullosa", "neutral": "normal"}

DEMO = re.compile(r"\b(?:mostrame|ens[eé][ñn]ame|hac[eé]me ver) (?:tus|las) formas\b|\bcambi[aá] de forma\b", re.I)
SHAPE = re.compile(r"\b(?:hac[eé](?:te)?|pon[eé]te (?:en forma de|como)|transform[aá]te en|form[aá]) (?:un |una |en )?(?P<s>esfera|bola|anillo|aro|rueda|engranaje|columna|pilar|h[eé]lice|pulso|ondas?)\b", re.I)
FACE = re.compile(r"\b(?:pon[eé]|hac[eé]|mostrame)(?: una)? (?:cara|carita) (?:de |)(?P<m>[a-záéíóúñ]+)", re.I)
LOOK = re.compile(r"\bmir[aá] (?:para |hacia |a )?(?:la |el )?(?P<d>derecha|izquierda|arriba|abajo|ac[aá]|al frente)\b", re.I)
RED = re.compile(r"^(?:\w+,\s*)?(?:prob[aá] (?:la )?)?alerta roja[.!]*$", re.I)
RED_OFF = re.compile(r"\b(?:sac[aá]|apag[aá]|cort[aá]) (?:la )?alerta\b|\bfin de la alerta\b", re.I)
ASSEMBLE = re.compile(r"\b(?:arm[aá]te|rearm[aá]te|reconstru[ií]te) de nuevo\b|\breinici[aá] (?:el|tu) n[uú]cleo\b|\bdesarm[aá]te\b", re.I)
SLEEP = re.compile(r"^(?:\w+,\s*)?(?:and[aá] a dormir|dormite|a dormir)[.!]*$", re.I)
DANCE = re.compile(r"^(?:\w+,\s*)?(?:bail[aá]|pon[eé]te a bailar)(?: (?:un poco|con la m[uú]sica))?[.!]*$", re.I)
NO_DANCE = re.compile(r"\b(?:dej[aá]|par[aá]) de bailar\b", re.I)

# Su ánimo, a partir de lo que dice (frase por frase, mientras habla). El orden importa: lo más marcado primero.
CUES = [
    ("playful", re.compile(r"\b[jJ]a(?:ja)+\b|\b[jJ]e(?:je)+\b|\bchiste\b|\bjod(?:a|o|iendo)\b|😏|😜", re.I)),
    ("surprised", re.compile(r"\b(?:guau|wow|uau|no te puedo creer|en serio\?|posta\?|no sab[ií]a)\b|¡¿", re.I)),
    ("sad", re.compile(r"\b(?:lo siento|qu[eé] pena|lamento|qu[eé] triste|me duele)\b", re.I)),
    ("worried", re.compile(r"\b(?:cuidado|ojo con|me preocupa|uy|ups|no pude|fall[oó]|error|peligro)\b", re.I)),
    ("tender", re.compile(r"\b(?:te abrazo|ac[aá] estoy|te entiendo|tranqui|no est[aá]s solo|cuidate|descans[aá])\b", re.I)),
    ("proud", re.compile(r"\b(?:lo logr[eé]|lo logramos|qued[oó] (?:genial|perfecto)|bien ah[ií])\b", re.I)),
    ("happy", re.compile(r"\b(?:qu[eé] bueno|me encanta|genial|buen[ií]simo|felicitaciones|qu[eé] lindo|me alegra|b[aá]rbaro)\b|😄|😊", re.I)),
    ("curious", re.compile(r"\b(?:interesante|contame|mir[aá] vos|me pregunto|qu[eé] onda)\b", re.I)),
]
JOKE = re.compile(r"\b[jJ]a(?:ja)+\b|\b[jJ]e(?:je)+\b|\bchiste\b|😂|🤣", re.I)
IDEA = re.compile(r"\b(?:se me ocurre|tengo una idea|idea:|¿y si)\b", re.I)
URGENT = re.compile(r"\b(?:urgente|alarma|bater[ií]a (?:baja|cr[ií]tica)|temperatura|se est[aá] (?:quemando|recalentando)|"
                    r"muy caliente|cr[ií]tic[oa]|ya mismo|tarde para|empieza en (?:1|un|5|cinco) min)", re.I)

state = {"sleeping": False, "away": False}
IDLE_SLEEP_S = 600   # sin tocar mouse ni teclado 10 min = "no estás"


def send(op, **kw):
    ui_bus.send("core", op=op, **kw)


def shape(name, ms=15000):
    send("shape", shape=name, ms=ms)


def mood(name, ms=25000):
    send("mood", mood=name, ms=ms)


def flash(kind="joke"):
    send("flash", kind=kind)


def look(x, y, ms=2600):
    """x, y entre -1 y 1 (derecha y arriba positivos)."""
    send("look", x=max(-1.0, min(1.0, x)), y=max(-1.0, min(1.0, y)), ms=ms)


def sleep(on):
    state["sleeping"] = bool(on)
    send("sleep", on=bool(on))


def alert(on=True, ms=8000):
    send("alert", on=on, ms=ms)


def assemble():
    send("assemble")


def dance(on=True):
    send("dance", on=on)


def mood_of(text):
    for name, rx in CUES:
        if rx.search(text or ""):
            return name
    return None


def sentence(s):
    """Lo llama speak.py por cada frase que va a decir: destello en el chiste y cara según lo que dice. <1 ms."""
    if JOKE.search(s):
        flash("joke")
    elif IDEA.search(s):
        flash("idea")
    if m := mood_of(s):
        mood(m, 12000)


def react(text, answer):
    """Al terminar un turno: se despierta si dormía y deja la cara del final un rato."""
    if state["sleeping"]:
        sleep(False)
    if m := mood_of(answer):
        mood(m, 20000)


def urgent(text):
    """Avisos: lo urgente (alarma, batería, temperatura, ya mismo) prende la alerta roja."""
    if URGENT.search(text or ""):
        alert(True, 9000)
        return True
    return False


def _core_monitor():
    import displays, screen
    mons = displays.monitors()
    if not mons:
        return None
    return mons[-1] if screen.get("core_monitor", "left") == "right" and len(mons) > 1 else mons[0]


def look_screen(x, y, mon=None, ms=2600):
    """Mira hacia un punto de la pantalla (coordenadas de Windows), desde el monitor donde está el núcleo."""
    mon = mon or _core_monitor()
    if not mon:
        return
    cx, cy = mon["x"] + mon["w"] / 2, mon["y"] + mon["h"] / 2
    dx, dy = (x - cx) / mon["w"], (cy - y) / mon["h"]
    # Afuera de su monitor: mira hacia ese lado con todo; adentro, proporcional.
    look(dx * 1.6 if abs(dx) <= 0.5 else (1 if dx > 0 else -1), dy * 1.6, ms)


# --- vigía de fondo: ventanas nuevas (mira) y si estás o no (duerme) ---
user32 = ctypes.windll.user32


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


def idle_seconds():
    li = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000


def _title(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return buf.value


def _watch():
    last, mon, mon_t = None, None, 0
    while True:
        time.sleep(0.5)
        try:
            if time.time() - mon_t > 60:
                mon, mon_t = _core_monitor(), time.time()
            hwnd = user32.GetForegroundWindow()
            if hwnd and hwnd != last:
                last = hwnd
                title = _title(hwnd)
                r = wt.RECT()
                if title and not title.startswith("Her —") and user32.GetWindowRect(hwnd, ctypes.byref(r)):
                    look_screen((r.left + r.right) / 2, (r.top + r.bottom) / 2, mon)
            away = idle_seconds() > IDLE_SLEEP_S
            if away != state["away"]:
                state["away"] = away
                log.info("No estás: el núcleo se duerme" if away else "Volviste: el núcleo se despierta")
                sleep(away)
        except Exception as e:   # el vigía nunca tira abajo a Her
            log.debug(f"vigía del núcleo: {e}")


def start():
    threading.Thread(target=_watch, daemon=True, name="core-watch").start()


def _demo():
    for s in ("ring", "wheel", "column", "pulse"):
        shape(s, 2600)
        time.sleep(2.6)
    shape("sphere", 1)


def handle(text):
    t = text.strip(" ¡¿?")
    if DEMO.search(t):
        threading.Thread(target=_demo, daemon=True).start()
        return "Mirá el núcleo: anillo, rueda, columna, pulso… y vuelvo a la esfera.", None
    if m := SHAPE.search(t):
        s = SHAPES[m.group("s").lower()]
        shape(s, 20000)
        return f"Listo, me hago {'una' if s in ('sphere', 'wheel', 'column') else 'un'} {SAY[s]} un rato.", None
    if m := FACE.search(t):
        word = m.group("m").lower()
        name = MOODS.get(word)
        if not name:
            return "Puedo poner cara feliz, curiosa, tranquila, preocupada, triste, pícara, cansada, de sorpresa, de ternura u orgullosa.", None
        mood(name, 20000)
        return f"¿Así? Cara {FACE_SAY[name]}.", None
    if m := LOOK.search(t):
        d = m.group("d").lower()
        x, y = {"derecha": (1, 0), "izquierda": (-1, 0), "arriba": (0, 1), "abajo": (0, -1)}.get(d, (0, 0))
        look(x, y, 4000)
        return "Ahí miro.", None
    if RED_OFF.search(t):
        alert(False)
        return "Alerta apagada.", None
    if RED.match(t):
        alert(True, 6000)
        return "Alerta roja de prueba: así me pongo cuando algo es urgente.", None
    if ASSEMBLE.search(t):
        assemble()
        return "Me desarmo… y me vuelvo a armar.", None
    if SLEEP.match(t):
        sleep(True)
        return "Me hago chiquita y respiro despacio. Hablame y me despierto.", None
    if NO_DANCE.search(t):
        dance(False)
        return "Listo, me quedo quieta.", None
    if DANCE.match(t):
        dance(True)
        return "¡Dale! Poné música y bailo con ella.", None
    return None, None
