"""Catálogo 12: elegir herramienta cuando la orden viene con otras palabras.

Si decís una orden (verbo de acción: "poneme…", "mostrame…", "cambiá…") y ningún módulo la entiende, Haiku la reescribe
como una frase de las que Her sí conoce (los ejemplos del panel, con lo concreto cambiado) y Her la hace, diciendo qué
entendió: «Entendí "abrí la calculadora": …». Si no corresponde a ninguna herramienta, sigue a la charla como siempre.
Lo riesgoso igual pasa por Permisos (pregunta antes). Solo se usa en órdenes que no entendió nadie: no suma latencia
a la charla común."""
import logging
import re

import chats

log = logging.getLogger("toolpick")

IMPERATIVE = re.compile(r"^(?:\w+,\s*)?(?:abr[ií]|abrime|cerr[aá]|pon[eé]|poneme|ponele|sub[ií]|baj[aá]|mand[aá]|mostr[aá]|mostrame|busc[aá]|buscame|"
                        r"sac[aá]|sacame|hac[eé]|haceme|prend[eé]|apag[aá]|cambi[aá]|pas[aá]|orden[aá]|anot[aá]|agreg[aá]|record[aá]me|avis[aá]me|"
                        r"toc[aá]|reproduc[ií]|silenci[aá]|activ[aá]|desactiv[aá]|minimiz[aá]|maximiz[aá]|copi[aá]|escrib[ií]|le[eé]me|fijate|"
                        r"revis[aá]|limpi[aá]|guard[aá]|arranc[aá]|par[aá]|frena|deten[eé]|quit[aá]|sacá|met[eé]|llev[aá]|tra[eé]|traeme|dej[aá]|"
                        r"pasame|decime cu[aá]nto)\b", re.I)
NONE = "NINGUNA"
_busy = {"on": False}


ACTIONS = ["agregá pan y leche a la lista de compras", "recordame mañana a las 9 que llame a mamá", "poné un timer de 10 minutos",
           "poné una alarma a las 7", "subí el volumen", "bajá el volumen a 20", "silenciá", "abrí Spotify", "cerrá Chrome",
           "pausá la música", "pasá el tema", "¿qué pendientes tengo?", "anotá un pendiente: pagar la luz", "¿qué clima hace?",
           "¿qué hora es?", "recordá que me gusta el mate amargo", "buscá el archivo presupuesto", "sacá una captura"]


def examples():
    import control
    return ACTIONS + [v[2] for v in control.TOOLS.values() if v[2]]


def rewrite(text):
    """Frase equivalente que Her entiende, o None. Solo para órdenes que nadie entendió."""
    if _busy["on"] or not IMPERATIVE.match(text.strip(" ¡¿")) or len(text.split()) > 25:
        return None
    ex = "\n".join(f"- {e}" for e in examples())
    try:
        out = chats._ask_claude(
            f"Her es una asistente de voz que entiende frases como estas (son ejemplos: lo concreto se puede cambiar):\n{ex}\n\n"
            f"Ale dijo: «{text}». Si pide una de esas acciones, reescribilo como UNA frase al estilo de los ejemplos, con lo "
            f"concreto de Ale (nombres, números, programas), usando el verbo y las palabras del ejemplo, no las de Ale (Her no entendió las de Ale). Si no corresponde a ninguna acción de la lista, respondé {NONE}. "
            "Respondé solo la frase o " + NONE + ".", timeout=8)
    except Exception as e:
        log.warning(f"No pude elegir herramienta: {e}")
        return None
    out = out.strip().strip('"«»').splitlines()[0].strip() if out.strip() else ""
    if not out or NONE in out.upper() or out.lower() == text.lower() or len(out) > 160:
        return None
    log.info(f"Herramienta: {text!r} → {out!r}")
    return out


def run(text, local_command):
    alt = rewrite(text)
    if not alt:
        return None, None
    _busy["on"] = True
    try:
        answer, after = local_command(alt)
    finally:
        _busy["on"] = False
    if not answer:
        return None, None
    return f"Entendí «{alt}». {answer}", after
