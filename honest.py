"""Función 31: modo "charla honesta" sin filtro, solo si ale lo pide. Her deja de endulzar: dice lo que
piensa de verdad, marca contradicciones y lo que ve que esquivás, con respeto y cariño pero sin vueltas.
Se prende con "modo charla honesta" / "sé honesta conmigo" / "decime la verdad sin filtro", y se apaga con
"modo normal" / "ya está, volvé a ser como siempre", o solo después de 30 minutos sin charla."""
import logging
import re
import time

log = logging.getLogger("honest")

ON = re.compile(r"(modo|charla) (charla )?honest|s[eé] honesta|sin filtro|decime la verdad|hablame claro|"
                r"no me endulces|sin vueltas", re.I)
OFF = re.compile(r"modo normal|(sal[ií]|termin[aá]|cort[aá]) (del |el |con el )?(modo|charla) honest|"
                 r"volv[eé] a ser (como siempre|vos)|ya est[aá],? (volv[eé]|basta)|basta de honestidad", re.I)
IDLE_S = 30 * 60
HINT = ("[Modo charla honesta (ale lo pidió): decile lo que pensás de verdad aunque no le guste. Sin endulzar ni "
        "festejar, sin «¡qué lindo!» ni frases hechas; marcá contradicciones, lo que ves que esquiva y lo que "
        "harías vos. Con respeto y cariño, sin crueldad ni sermones. Podés usar hasta cuatro frases.]")

_since = None   # cuándo se usó por última vez (None = apagado)


def active(now=None):
    global _since
    now = now or time.time()
    if _since is not None and now - _since > IDLE_S:
        log.info("Charla honesta: se apaga sola (30 min sin charla)")
        _since = None
    return _since is not None


def hint():
    """Para el mensaje al cerebro ("" si está apagado). Cada uso renueva los 30 minutos."""
    global _since
    if not active():
        return ""
    _since = time.time()
    return "\n" + HINT


def handle(text):
    global _since
    t = text.strip("¡¿ ")
    if OFF.search(t) and active():
        _since = None
        log.info("Charla honesta: apagada")
        return "Listo, vuelvo a ser la de siempre.", None
    if ON.search(t) and not OFF.search(t):
        was = active()
        _since = time.time()
        log.info("Charla honesta: prendida")
        if was or "?" in t or len(t.split()) > 7:
            return None, None   # ya estaba, o vino con una pregunta: que conteste el cerebro, sin filtro
        return "Dale. Charla honesta: te digo lo que pienso de verdad, sin endulzarlo. Cuando quieras volver, decime «modo normal».", None
    return None, None
