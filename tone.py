"""Función 24: tono según la hora. De noche Her habla más bajo, más lento y con calma;
de día, más directa y al grano. Cambia la voz (volumen y velocidad) y le avisa al cerebro."""
import re
from datetime import datetime

# (desde, hasta, nombre, volumen, velocidad, indicación para el cerebro)
MOODS = [
    (0, 7, "noche", 0.55, 0.92, "Es de noche: hablá bajito, con calma y frases suaves; nada de euforia."),
    (7, 9, "mañana", 0.8, 0.97, "Es temprano: tono tranquilo y amable, sin apurar."),
    (9, 20, "día", 1.0, 1.03, "Es de día: sé directa y al grano, con energía."),
    (20, 22, "tarde", 0.85, 1.0, "Está terminando el día: tono relajado y cálido."),
    (22, 24, "noche", 0.55, 0.92, "Es de noche: hablá bajito, con calma y frases suaves; nada de euforia."),
]


def now(at=None):
    h = (at or datetime.now()).hour
    return next(m for m in MOODS if m[0] <= h < m[1])


# TRAER 9 (WHISPER_ON/OFF del viejo): "hablá bajito" / "hablá normal", a cualquier hora.
WHISPER_ON = re.compile(r"\bhabl[aá](me)? (m[aá]s )?(bajito|bajo|despacito|en voz baja)\b|\bmodo susurro\b|^(?:\w+,\s*)?susurr[aá](me)?\b", re.I)
WHISPER_OFF = re.compile(r"\bhabl[aá](me)? (normal|m[aá]s fuerte|fuerte)\b|\bsal[ií] del modo susurro\b|\bsin susurrar\b", re.I)
WHISPER = (0.4, 0.92, "Ale pidió que hables bajito: frases cortas, suaves y en calma.")
whisper = False


def volume(at=None):
    return WHISPER[0] if whisper else now(at)[3]


def speed(at=None):
    return WHISPER[1] if whisper else now(at)[4]


def hint(at=None):
    return WHISPER[2] if whisper else now(at)[5]


def handle(text):
    global whisper
    if WHISPER_OFF.search(text):
        whisper = False
        return "Listo, vuelvo a hablar normal.", None
    if WHISPER_ON.search(text):
        whisper = True
        return "Dale, te hablo bajito.", None
    return None, None
