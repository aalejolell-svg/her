"""Función 24: tono según la hora. De noche Her habla más bajo, más lento y con calma;
de día, más directa y al grano. Cambia la voz (volumen y velocidad) y le avisa al cerebro."""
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


def volume(at=None):
    return now(at)[3]


def speed(at=None):
    return now(at)[4]


def hint(at=None):
    return now(at)[5]
