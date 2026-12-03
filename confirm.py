"""Función 13: pedir confirmación antes de algo importante ("¿Cierro Discord?" -> "sí" / "no").
La pregunta queda pendiente para la próxima frase; si decís otra cosa o pasan 20 s, se olvida."""
import itertools
import logging
import re
import time

import ui_bus

log = logging.getLogger("confirm")

TIMEOUT_S = 20
YES = re.compile(r"^(s[ií]|dale|ok|okey|de una|obvio|claro|bueno|hacelo|confirmo|por favor|"
                 r"cerr[aá]l[oa]s?|borr[aá]l[oa]s?|and[aá])\b", re.I)
NO = re.compile(r"^(no|dej[aá]|mejor no|ni loco|esper[aá]|par[aá]|cancel[aá])\b", re.I)

_pending = None   # (pregunta, acción, vence)


def ask(question, action):
    """Deja pendiente `action` (devuelve la respuesta a decir) y devuelve la pregunta para Her."""
    global _pending
    import control   # TRAER 43: permisos del panel Ajustes
    module = control.caller_module()
    rule = control.decision(module)
    if rule == "deny":
        log.info(f"Prohibido en Permisos ({module}): {question!r}")
        return "Eso lo tenés prohibido en Permisos. Si querés, cambialo en Ajustes del HUD."
    if rule == "allow":
        log.info(f"Permitido sin preguntar ({module}): {question!r}")
        result = action()
        if isinstance(result, tuple):
            result, after = result
            if after:
                control.run_later(after)
        return result
    _end("expired")   # si había otra pendiente, se cae
    _pending = (question, action, time.time() + TIMEOUT_S)
    _shown.append(f"c{int(time.time() * 1000)}-{next(_seq)}")
    ui_bus.send("confirm", id=_shown[-1], text=question, expires=int((time.time() + TIMEOUT_S) * 1000))   # TRAER 26
    log.info(f"Pregunta: {question!r}")
    return question


_shown = []   # id de la pregunta que está en pantalla
_seq = itertools.count()


def _end(decision):
    """TRAER 26: saca la pregunta del HUD (approved / denied / expired)."""
    if _shown:
        ui_bus.send("confirm_end", id=_shown.pop(), decision=decision)


def handle(text):
    """Si hay una pregunta pendiente y esto es sí/no, la resuelve: (respuesta, None). Si no, (None, None)."""
    global _pending
    if _pending is None:
        return None, None
    question, action, expires = _pending
    _pending = None
    t = text.strip().lstrip("¡¿")
    if time.time() > expires:
        _end("expired")
        log.info(f"Venció sin respuesta: {question!r}")
        return None, None
    if YES.match(t):
        log.info(f"Confirmado: {question!r}")
        _end("approved")
        result = action()   # texto, o (texto, algo para después de decirlo)
        return result if isinstance(result, tuple) else (result, None)
    if NO.match(t):
        log.info(f"No confirmado: {question!r}")
        _end("denied")
        return "Dale, lo dejo como está.", None
    log.info(f"Otra cosa en vez de sí/no, olvido: {question!r}")
    _end("expired")
    return None, None
