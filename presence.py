"""Función 14: despedirse y modo "no molestar". Her escucha siempre (todavía sin palabra clave):
en una llamada o charlando con alguien, "no molestes" la calla hasta que le digas "volvé".
Las alarmas, timers y recordatorios que pediste suenan igual: los pediste vos."""
import logging
import re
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
