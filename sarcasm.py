"""TRAER 6 (del Jarvis viejo, SARCASM_SET): nivel de sarcasmo por voz, de 0 a 100.
"sarcasmo al 70", "subí el sarcasmo", "bajá el sarcasmo", "sin sarcasmo", "¿cuánto sarcasmo tenés?".
Queda guardado en her.db y se le suma al pedido al cerebro como una pista corta (no cambia la latencia)."""
import logging
import re

import screen

log = logging.getLogger("sarcasm")

WORD = re.compile(r"\bsarcas(mo|tica|tico)\b|\biron[ií]a\b", re.I)
ASK = re.compile(r"\bcu[aá]nto sarcasmo\b|\bqu[eé] nivel de sarcasmo\b", re.I)
DEFAULT = 20
_cache = []


def level():
    if not _cache:
        _cache.append(int(screen.get("sarcasm", DEFAULT)))
    return _cache[0]


def parse(text, current):
    t = text.lower()
    if m := re.search(r"\b(\d{1,3})\s*(%|por ?ciento)?", t):
        return max(0, min(100, int(m.group(1))))
    if re.search(r"\b(sin|apag[aá]|cero|nada de|sac[aá])\b", t):
        return 0
    if re.search(r"\b(a full|al m[aá]ximo|m[aá]ximo|todo el)\b", t):
        return 100
    if re.search(r"\b(m[aá]s|sub[ií]|aument[aá])\b", t):
        return min(100, current + 25)
    if re.search(r"\b(menos|baj[aá]|un poco|poquito)\b", t):
        return max(0, current - 25)
    return None


def hint():
    n = level()
    if n <= 5:
        return "\n[Sarcasmo: 0. Nada de ironía; hablá directo y amable.]"
    if n < 40:
        return ""   # el tono de siempre
    if n < 75:
        return f"\n[Sarcasmo: {n}/100. Podés usar ironía y chicanas suaves, con cariño.]"
    return f"\n[Sarcasmo: {n}/100. Sé bien sarcástica e irónica, con humor ácido pero nunca hiriente.]"


def handle(text):
    if not WORD.search(text):
        return None, None
    if ASK.search(text):
        return f"Tengo el sarcasmo al {level()}.", None
    new = parse(text, level())
    if new is None:
        return None, None
    screen.put("sarcasm", new)
    _cache[:] = [new]
    log.info(f"Sarcasmo: {new}")
    if new == 0:
        return "Listo, cero sarcasmo.", None
    if new >= 90:
        return f"Sarcasmo al {new}. Ah, qué gran idea, seguro que no te vas a arrepentir.", None
    return f"Listo, sarcasmo al {new}.", None
