"""TRAER 10 (del Jarvis viejo, h2/contexto): entender órdenes cortas por lo que pasó recién.
- Después de tocar el volumen: "más" / "un poco más" / "más fuerte" / "menos" siguen subiendo o bajando.
  "Más" a secas sigue en la misma dirección ("bajá el volumen" + "más" = bajar más).
- Corregir la última orden: "abrí Spotify" → "no, Discord" = "abrí Discord" (también cerrar, mostrar,
  maximizar y YouTube). Vale por 60 segundos; después, "más" o "no, X" vuelven a ser charla común."""
import re
import time

WINDOW_S = 60
LOUDER = re.compile(r"^(?:y\s+)?(?:(?:un poco|un toque|todav[ií]a|a[uú]n)\s+)?m[aá]s(?:\s+(?:fuerte|alto))?(?:\s+todav[ií]a)?[.!]*$", re.I)
SOFTER = re.compile(r"^(?:y\s+)?(?:(?:un poco|un toque)\s+)?(?:menos|m[aá]s (?:bajo|despacio|suave))[.!]*$", re.I)
CORRECTION = re.compile(r"^no[,\s]+(?:no[,\s]+)?(?:mejor\s+|era\s+|quise decir\s+)?(?:el |la |a )?"
                        r"(?P<x>[\w.+-]+(?: [\w.+-]+){0,2})[.!]*$", re.I)
NOT_A_NAME = {"gracias", "dale", "nada", "nunca", "ahora", "todavia", "todavía", "deja", "dejá", "pasa", "importa",
              "hace falta", "se", "esta bien", "está bien", "ya", "listo", "perdon", "perdón", "pasa nada",
              "te preocupes", "estoy seguro", "se puede", "sé", "creo", "sabía", "sabia", "es así", "es asi"}
# Verbo con el que se repite la orden corregida: lo que el comando original empezaba diciendo.
VERB = re.compile(r"^(?:\w+,\s*)?(abr[ií](?:me)?|cerr[aá](?:me)?|mostr[aá](?:me)?|tra[eé](?:me)?|maximiz[aá]|minimiz[aá])\s", re.I)

_last = {"kind": None, "text": "", "up": True, "at": 0.0}


def note(module, text):
    """Lo llama her.py cuando una orden local salió bien."""
    t = text.strip(" ¡¿").lower()
    now = time.time()
    if module == "media" and re.search(r"volumen|m[aá]s (fuerte|alto|bajo|despacio)", t):
        up = not re.search(r"baj[aá]|bajo|despacio|menos", t)
        _last.update(kind="volume", text=t, up=up, at=now)
    elif module in ("apps", "winmove") and VERB.match(t):
        _last.update(kind="command", text=text.strip(" ¡¿"), at=now)
    elif module == "youtube":
        _last.update(kind="youtube", text=text.strip(" ¡¿"), at=now)
    elif module != "context":
        _last.update(kind=None)


def rewrite(text):
    """La orden completa que quiso decir, o el mismo texto si no hay contexto."""
    t = text.strip(" ¡¿").lower()
    if not _last["kind"] or time.time() - _last["at"] > WINDOW_S:
        return text
    if _last["kind"] == "volume" and (LOUDER.match(t) or SOFTER.match(t)):
        if SOFTER.match(t):
            up = False
        elif t.rstrip(".!").endswith(("fuerte", "alto")):
            up = True
        else:
            up = _last["up"]
        return "subí el volumen" if up else "bajá el volumen"
    m = CORRECTION.match(t)
    if m and m.group("x").lower() not in NOT_A_NAME:
        new = m.group("x")
        if _last["kind"] == "command" and (v := VERB.match(_last["text"])):
            return f"{v.group(1)} {new}"
        if _last["kind"] == "youtube":
            return f"poné {new} en YouTube"
    return text
