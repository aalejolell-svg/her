"""Función 14: despedirse y modo "no molestar". Her escucha siempre (todavía sin palabra clave):
en una llamada o charlando con alguien, "no molestes" la calla hasta que le digas "volvé".
Las alarmas, timers y recordatorios que pediste suenan igual: los pediste vos."""
import logging
import re
import threading
from datetime import datetime

import greeting

log = logging.getLogger("presence")

GOODBYE = re.compile(r"^(?:\w+,\s*)?(chau|chao|adi[oó]s|nos vemos|hasta (ma[ñn]ana|luego|despu[eé]s|la vuelta)|"
                     r"me voy( a dormir| a acostar)?|me voy yendo)\b", re.I)
DND = re.compile(r"no (me )?molest|modo no molestar|c[aá]llate un rato|no hables|d[eé]jame tranquil|"
                 r"estoy en (una )?(llamada|reuni[oó]n)", re.I)
WAKE = re.compile(r"\b(volv[eé]|ya pod[eé]s (hablar|volver)|despert[aá]te|sal[ií] del (modo )?no molestar|"
                  r"est[aá]s ah[ií]|te necesito)\b", re.I)
HELLO = re.compile(r"^(?:\w+,\s*)?(hola|buen d[ií]a|buenas)\b", re.I)   # al volver después de despedirse

SILENCE_FOR = re.compile(r"\b(c[aá]llate|silencio|no hables|no me hables|hac[eé] silencio)\b.*?"
                         r"\b(?:por |durante )?(media hora|una hora|un rato|\d+|un|una|dos|tres|cinco|diez|quince|veinte|treinta)"
                         r"\s*(minutos?|min|horas?)?\b", re.I)
NUM = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30}
_timer = None


def silence_seconds(text):
    """Segundos pedidos en "callate 10 minutos" / "silencio media hora", o None."""
    m = SILENCE_FOR.search(text)
    if not m:
        return None
    amount, unit = m.group(2).lower(), (m.group(3) or "").lower()
    if amount == "media hora":
        return 1800
    if amount == "una hora":
        return 3600
    if amount == "un rato":
        return 900
    n = int(amount) if amount.isdigit() else NUM.get(amount)
    if not n or not unit:
        return None
    return n * (3600 if unit.startswith("hora") else 60)


def _wake_up():
    global state
    if state == "dnd":
        state = "awake"
        log.info("Terminó el silencio pedido")


state = "awake"   # awake | sleep (después de "chau") | dnd (no molestar)


def ignoring(text):
    """True si Her está callada y esto no es para despertarla: no contesta nada."""
    if state == "awake":
        return False
    return not (WAKE.search(text) or (state == "sleep" and HELLO.match(text.strip("¡¿ "))))


def handle(text):
    """Despedida, no molestar y volver: (respuesta, None). Si no, (None, None)."""
    global state
    t = text.strip("¡¿ ")
    if state != "awake":   # si llegó acá es porque ignoring() dio False: la están despertando
        log.info(f"Vuelve de {state}: {text!r}")
        back = greeting.greeting() if state == "sleep" else "¡Acá estoy de nuevo!"   # volviste: saludo según la hora
        state = "awake"
        return back, None
    if (secs := silence_seconds(t)) is not None:   # TRAER 1: silencio por un rato (del Jarvis viejo)
        global _timer
        state = "dnd"
        if _timer:
            _timer.cancel()
        _timer = threading.Timer(secs, _wake_up)
        _timer.daemon = True
        _timer.start()
        mins = secs // 60
        when = f"{mins // 60} hora{'s' if mins >= 120 else ''}" if mins % 60 == 0 else f"{mins} minutos"
        log.info(f"Silencio por {secs} s")
        return f"Dale, me callo {when}. Si me necesitás antes, decime «volvé».", None
    if DND.search(t):
        state = "dnd"
        log.info("Modo no molestar")
        return "Dale, no te molesto. Decime «volvé» cuando quieras.", None
    if GOODBYE.match(t):
        state = "sleep"
        h = datetime.now().hour
        log.info("Despedida")
        if h >= 20 or h < 5 or re.search(r"dormir|acostar", t, re.I):
            return "Chau, Ale. Que descanses.", None
        return "Chau, Ale. Acá quedo; decime «hola» cuando vuelvas.", None
    return None, None
