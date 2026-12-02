"""TRAER 5 (del Jarvis viejo, SELF_WHO / SELF_CAPS / SELF_HOW): "¿quién sos?", "¿qué podés hacer?",
"¿cómo funcionás?". Respuestas fijas y ciertas (no inventadas por el cerebro), al instante."""
import re

WHO = re.compile(r"^(?:\w+,\s*)?¿?(?:y )?(?:vos )?(?:qui[eé]n|qu[eé]) (?:sos|eres)( vos)?\??$", re.I)
CAPS = re.compile(r"\bqu[eé] (?:pod[eé]s|puedes|sab[eé]s) hacer\b|\bqu[eé] cosas (?:pod[eé]s|sab[eé]s)\b|"
                  r"\bpara qu[eé] serv[ií]s\b|\bqu[eé] te puedo pedir\b", re.I)
HOW = re.compile(r"\bc[oó]mo (?:funcion[aá]s|trabaj[aá]s|est[aá]s hecha)\b|\bqu[eé] modelo (?:us[aá]s|sos)\b", re.I)

WHO_TEXT = ("Soy Her, tu compañera de voz. Vivo en tu compu: te escucho, charlo con vos, me acuerdo de lo que me "
            "contás y te doy una mano con la PC. Lo privado no sale de acá.")
CAPS_TEXT = ("Puedo charlar y acordarme de vos; poner alarmas, timers y recordatorios, y avisarte antes; abrir, cerrar "
             "y mover programas entre monitores; buscar y abrir archivos y ordenar Descargas; manejar el volumen, la "
             "música y YouTube; leerte las notificaciones; explicarte un error que tengas en pantalla; decirte cómo "
             "está la compu; y llevar una bitácora del día. Pedime lo que quieras y si no sé, te digo.")
HOW_TEXT = ("Te escucho con Whisper en tu placa de video; las órdenes cortas las resuelvo sola al toque; para charlar "
            "uso Claude, y si tarda o el tema es privado, Qwen, que corre en tu PC. Hablo con Kokoro, también local. "
            "Lo que recuerdo está en una base en tu disco.")


def handle(text):
    t = text.strip(" ¡")
    if HOW.search(t):
        return HOW_TEXT, None
    if CAPS.search(t):
        return CAPS_TEXT, None
    if WHO.match(t):
        return WHO_TEXT, None
    return None, None
