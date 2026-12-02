"""Función 25: silencio elegante. Si Her pregunta algo y ale no contesta, no insiste: no repite la
pregunta, no reclama respuesta, y por un rato no le habla por iniciativa propia (lo usa la función 27).
Si ale vuelve a hablar de otra cosa, se sigue con eso como si nada."""
import logging
import time

log = logging.getLogger("silence")

UNANSWERED_S = 25        # si ale tarda más que esto en volver a hablar, la pregunta quedó sin respuesta
BACK_OFF_S = 30 * 60     # después de un silencio así, nada de iniciativa por media hora

_asked_at = None         # cuándo terminó Her una respuesta que era pregunta
_quiet_until = 0.0


def her_said(text, at=None):
    global _asked_at
    _asked_at = (at or time.time()) if text.rstrip().endswith("?") else None


def ale_speaks(at=None):
    """Al llegar un turno de ale: si la pregunta de Her quedó colgada, una nota para el cerebro (o "")."""
    global _asked_at, _quiet_until
    now = at or time.time()
    note = ""
    if _asked_at is not None and now - _asked_at > UNANSWERED_S:
        mins = round((now - _asked_at) / 60)
        log.info(f"Su pregunta quedó sin respuesta ({now - _asked_at:.0f} s): no insiste")
        note = (f"\n[Silencio: tu última pregunta quedó sin respuesta (ale volvió a hablar "
                f"{'recién después de un rato' if mins < 2 else f'{mins} minutos después'}). No la repitas, "
                "no reclames respuesta ni le preguntes si está: seguí con lo que dice ahora.]")
        _quiet_until = max(_quiet_until, _asked_at + BACK_OFF_S)
    _asked_at = None
    return note


def went_quiet(at=None):
    """Para la iniciativa (27): ¿Her preguntó y ale no contestó todavía, o hace poco que lo dejó sin respuesta?"""
    now = at or time.time()
    if _asked_at is not None and now - _asked_at > UNANSWERED_S:
        return True
    return now < _quiet_until
