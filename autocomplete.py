"""Catálogo 103: autocompletar órdenes a medias.

"recordame que llame a Juan" (¿cuándo?) → "a las 5" → queda "recordame a las 5 que llame a Juan".
"poné una alarma" → "¿a qué hora?" → "7 y media". "poné un timer" → "¿de cuánto?" → "10 minutos".
"agregá a la lista de compras" → "¿qué agrego?" → "yerba". "abrí" → "¿qué abro?" → "Spotify". Etc.
La respuesta tiene que llegar en 40 s y ser corta; si decís otra cosa larga, se olvida la pregunta y sigue normal.
"nada" / "dejá" la cancela."""
import re
import time

WAIT_S = 40
MAX_WORDS = 9
WHEN = re.compile(r"\b(?:a las?|en \d+|en un[ao]?|ma[ñn]ana|hoy|esta (?:noche|tarde)|pasado|el (?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)|"
                  r"dentro de|de ac[aá] a|\d{1,2}(?::\d{2})?\s*(?:hs|horas)?\b)", re.I)
CANCEL = re.compile(r"^(?:nada|dej[aá](?:lo)?|olvidate|no import[aá]|cancel[aá]|ninguno|ninguna)[.!]*$", re.I)


def _hour(ans):
    return ans if re.match(r"^(?:a las?|en|dentro|ma[ñn]ana|hoy|esta)\b", ans, re.I) else f"a las {ans}"


RULES = [   # (orden a medias, pregunta, cómo se arma con la respuesta)
    (re.compile(r"^(?:\w+,\s*)?(?P<v>record[aá]me|avis[aá]me)\s+(?:que\s+|de\s+)(?P<what>.+?)[.!]*$", re.I),
     "¿Cuándo te lo recuerdo?", lambda m, a: f"{m.group('v')} {_hour(a)} que {m.group('what')}"),
    (re.compile(r"^(?:\w+,\s*)?(?:pon[eé](?:me)?|configur[aá]|activ[aá])\s+una alarma[.!]*$", re.I),
     "¿A qué hora?", lambda m, a: f"poné una alarma {_hour(a)}"),
    (re.compile(r"^(?:\w+,\s*)?(?:pon[eé](?:me)?|arranc[aá])\s+un (?P<k>timer|temporizador)[.!]*$", re.I),
     "¿De cuánto?", lambda m, a: f"poné un timer de {a.removeprefix('de ')}"),
    (re.compile(r"^(?:\w+,\s*)?(?:agreg[aá]|sum[aá]|pon[eé])\s+(?:algo\s+)?a la lista(?P<l>\s+de\s+[\wáéíóú]+)?[.!]*$", re.I),
     "¿Qué agrego?", lambda m, a: f"agregá {a} a la lista{m.group('l') or ' de compras'}"),
    (re.compile(r"^(?:\w+,\s*)?anot[aá](?:me)?\s+un (?:pendiente|tarea)\s*:?[.!]*$", re.I),
     "¿Qué anoto?", lambda m, a: f"anotá un pendiente: {a}"),
    (re.compile(r"^(?:\w+,\s*)?abr[ií](?:me)?[.!]*$", re.I), "¿Qué abro?", lambda m, a: f"abrí {a}"),
    (re.compile(r"^(?:\w+,\s*)?cerr[aá](?:me)?[.!]*$", re.I), "¿Qué cierro?", lambda m, a: f"cerrá {a}"),
    (re.compile(r"^(?:\w+,\s*)?busc[aá](?:me)?\s+(?:el|un)\s+archivo[.!]*$", re.I), "¿Cómo se llama el archivo?", lambda m, a: f"buscá el archivo {a}"),
    (re.compile(r"^(?:\w+,\s*)?cre[aá](?:me)?\s+una carpeta[.!]*$", re.I), "¿Cómo la llamo, y dónde? (si no me decís, va al escritorio)",
     lambda m, a: f"creá una carpeta {a}"),
    (re.compile(r"^(?:\w+,\s*)?le promet[ií]\s+a\s+(?P<who>[\wáéíóú]+)[.!]*$", re.I), "¿Qué le prometiste?",
     lambda m, a: f"le prometí a {m.group('who')} {a}"),
]

pending = {"build": None, "match": None, "at": 0.0}


def handle(text):
    t = text.strip(" ¡¿")
    for rx, question, build in RULES:
        if (m := rx.match(t)) and not (question.startswith("¿Cuándo") and WHEN.search(m.group("what"))):
            pending.update(build=build, match=m, at=time.time())
            return question, None
    return None, None


def complete(text):
    """Si había una pregunta pendiente y esto parece la respuesta, devuelve la orden completa; si no, el texto igual."""
    build, m = pending["build"], pending["match"]
    if not build:
        return text
    pending.update(build=None, match=None)
    ans = text.strip(" ¡¿.!")
    if time.time() - pending["at"] > WAIT_S or len(ans.split()) > MAX_WORDS or not ans:
        return text
    if CANCEL.match(ans):
        return "__autocomplete_cancel__"
    return build(m, ans)
