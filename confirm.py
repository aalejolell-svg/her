"""Función 13: pedir confirmación antes de algo importante ("¿Cierro Discord?" -> "sí" / "no").
La pregunta queda pendiente para la próxima frase; si decís otra cosa o pasan 20 s, se olvida."""
import logging
import re
import time

log = logging.getLogger("confirm")

TIMEOUT_S = 20
YES = re.compile(r"^(s[ií]|dale|ok|okey|de una|obvio|claro|bueno|hacelo|confirmo|por favor|"
                 r"cerr[aá]l[oa]s?|borr[aá]l[oa]s?|and[aá])\b", re.I)
NO = re.compile(r"^(no|dej[aá]|mejor no|ni loco|esper[aá]|par[aá]|cancel[aá])\b", re.I)

_pending = None   # (pregunta, acción, vence)


def ask(question, action):
    """Deja pendiente `action` (devuelve la respuesta a decir) y devuelve la pregunta para Her."""
    global _pending
    _pending = (question, action, time.time() + TIMEOUT_S)
    log.info(f"Pregunta: {question!r}")
    return question


def handle(text):
    """Si hay una pregunta pendiente y esto es sí/no, la resuelve: (respuesta, None). Si no, (None, None)."""
    global _pending
    if _pending is None:
        return None, None
    question, action, expires = _pending
    _pending = None
    t = text.strip().lstrip("¡¿")
    if time.time() > expires:
        log.info(f"Venció sin respuesta: {question!r}")
        return None, None
    if YES.match(t):
        log.info(f"Confirmado: {question!r}")
        result = action()   # texto, o (texto, algo para después de decirlo)
        return result if isinstance(result, tuple) else (result, None)
    if NO.match(t):
        log.info(f"No confirmado: {question!r}")
        return "Dale, lo dejo como está.", None
    log.info(f"Otra cosa en vez de sí/no, olvido: {question!r}")
    return None, None
