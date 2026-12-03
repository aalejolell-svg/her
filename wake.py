"""TRAER 36 (del Jarvis viejo): palabra de activación.
"activá la palabra clave" / "solo contestame si me decís Jarvis" → Her escucha todo, pero solo contesta lo hablado
que empieza (o termina) con «Jarvis» o «Her». Después de contestar queda atenta 20 segundos para seguir la charla
sin repetirlo. "desactivá la palabra clave" vuelve a lo normal. Lo escrito siempre pasa. Queda guardado en her.db."""
import re
import time

import screen

NAME = r"(?:jarvis|yarvis|charvis|jarvi|harvis|her)"
CALL = re.compile(rf"^\W*(?:(?:oye|ey|hey|che|hola)\s*,?\s*)?{NAME}\b[\s,.:!?¡¿]*|[\s,]+{NAME}\W*$", re.I)
ON = re.compile(r"\b(activ[aá]|prend[eé]|us[aá]) (la )?palabra (clave|de activaci[oó]n)\b|"
                r"\bs[oó]lo (contestame|respondeme|hablame) si (te|me) (digo|dec[ií]s) (jarvis|her)\b", re.I)
STATUS = re.compile(r"\bte tengo que (?:llamar|nombrar|decir) (?:por tu nombre|jarvis|her)\b|\bc[oó]mo est[aá] la palabra (?:clave|de activaci[oó]n)\b", re.I)
OFF = re.compile(r"\b(desactiv[aá]|apag[aá]|sac[aá]|no uses) (la )?palabra (clave|de activaci[oó]n)\b|"
                 r"\bcontest[aá](me)? (todo|siempre) sin (que te diga )?(jarvis|her|nombre)\b", re.I)
FOLLOW_S = 20
_last = [0.0]


def enabled():
    return bool(screen.get("wake_word", False))


def gate(text, spoken, now=None):
    """Lo que Her debe atender: el texto sin la palabra clave, o None si no era para ella."""
    now = now or time.time()
    stripped = CALL.sub("", text).strip() if CALL.search(text) else None
    if not spoken or not enabled():
        return stripped or text
    if stripped is not None or now - _last[0] < FOLLOW_S or OFF.search(text):
        _last[0] = now
        return stripped or text
    return None


def answered(now=None):
    _last[0] = now or time.time()


def handle(text):
    if CALL.search(text) and not CALL.sub("", text).strip():   # solo el nombre: "¿Jarvis?"
        return "¿Sí?", None
    if OFF.search(text):
        screen.put("wake_word", False)
        return "Listo, te contesto todo sin que me nombres.", None
    if ON.search(text):
        screen.put("wake_word", True)
        return "Dale: de ahora en más solo contesto si me decís «Jarvis» o «Her».", None
    if STATUS.search(text):
        on = screen.get("wake_word", False)
        return ("Sí: ahora solo contesto si me decís «Jarvis» o «Her». Para cambiarlo: «desactivá la palabra clave»." if on else
                "No: te contesto todo sin que me nombres. Si querés que solo conteste al nombrarme: «activá la palabra clave»."), None
    return None, None
