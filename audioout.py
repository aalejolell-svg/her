"""Catálogo 54 y 151: elegir la salida de audio.
"¿por dónde sale el sonido?" / "¿qué salidas de audio tengo?" → la actual y las que hay.
"pasá el sonido a los auriculares" / "poné el audio en el monitor" / "sacá el sonido por la JBL" → la cambia
(la de Windows, para todo). Se elige por palabras del nombre; si hay dudas, pregunta cuál."""
import re
import unicodedata

from pycaw.utils import AudioUtilities as A

ASK = re.compile(r"\bpor d[oó]nde sale el (sonido|audio)\b|\bqu[eé] salidas? de audio\b|\bqu[eé] (parlantes|auriculares) (tengo|uso|est[aá]n)\b", re.I)
SET = re.compile(r"\b(?:pas[aá]|pon[eé]|cambi[aá]|sac[aá]|mand[aá])\s+(?:el\s+)?(?:sonido|audio)\s+(?:a|al|en|por|para)\s+(?:los |las |el |la )?(?P<to>.+?)[.!?]*$", re.I)
ALIASES = {"auriculares": ["auricular", "headset", "headphone", "quantum", "chat", "game"],
           "parlantes": ["altavoces", "speaker", "parlante"], "monitor": ["nvidia", "hdmi", "displayport", "phl", "g24"]}


def _plain(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def outputs():
    return [d for d in A.GetAllDevices() if d.id.startswith("{0.0.0.") and str(d.state).endswith("Active")]


def current():
    return A.GetSpeakers()


def _short(name):
    return re.sub(r"\s*\((?:NVIDIA )?High Definition Audio(?: Device)?\)", "", name).strip()


def match(words, devs):
    w = _plain(words)
    keys = set(re.findall(r"\w{2,}", w))
    for k, extra in ALIASES.items():
        if k.rstrip("s") in w:
            keys |= set(extra)
    scored = sorted(((sum(1 for k in keys if k in _plain(d.FriendlyName)), d) for d in devs), key=lambda x: -x[0])
    if not scored or scored[0][0] == 0:
        return None, []
    best = [d for s, d in scored if s == scored[0][0]]
    return (best[0], []) if len(best) == 1 else (None, best)


def handle(text):
    t = text.strip(" ¡¿")
    if ASK.search(t):
        now = current()
        others = [_short(d.FriendlyName) for d in outputs() if d.FriendlyName != now.FriendlyName]
        return f"Ahora sale por {_short(now.FriendlyName)}." + (f" También tenés: {', '.join(others)}." if others else ""), None
    if m := SET.search(t):
        import audiodev   # misma elección que "hablame por…" (auriculares = el Game, no el Chat)
        name, names = audiodev.match(m.group("to"), "out")
        by = {d.FriendlyName: d for d in outputs()}
        dev, doubt = by.get(name), [by[n] for n in names if n in by]
        if name is None and not names:
            dev, doubt = match(m.group("to"), outputs())
        if doubt:
            return "¿Cuál? " + ", ".join(_short(d.FriendlyName) for d in doubt[:4]) + ".", None
        if not dev:
            return None, None   # "poné el audio en YouTube" no es una salida
        if dev.FriendlyName == current().FriendlyName:
            return f"Ya sale por {_short(dev.FriendlyName)}.", None
        A.SetDefaultDevice(dev.id)
        return f"Listo, el sonido sale por {_short(dev.FriendlyName)}.", None
    return None, None
