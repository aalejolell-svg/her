"""Catálogo 413: modo seguro.

Para cuando algo anda raro, le prestás la compu a alguien o querés que Her no toque nada:
- "modo seguro" / "entrá en modo seguro" (o arrancar con `python her.py --seguro`) → Her charla, responde, cuenta,
  busca y lee, pero NO abre ni cierra programas, no mueve/edita/crea/borra archivos, no cambia volumen, pantallas,
  luces ni ajustes, no apaga, no corre scripts, no manda misiones ni hace nada sin preguntar (todo lo que pide
  permiso queda prohibido). Queda anotado en la auditoría.
- "salí del modo seguro" / "modo normal completo" → vuelve todo.
- "¿estás en modo seguro?" → te dice.
Se guarda: si Her se reinicia, sigue en modo seguro hasta que lo saques."""
import re
import sys

# lo que toca la compu, archivos, programas o ajustes (el resto charla, lee o anota en la memoria de Her)
BLOCKED = {"ajedrez", "office", "versions", "scripts", "emailer", "calevents", "research", "missions", "desktop", "screen",
           "cooling", "nightly", "power", "procs", "startup", "displays", "rgb", "routines", "conditions", "youtube",
           "audiodev", "audioout", "mediasort", "media", "tidy", "editfiles", "makefiles", "fileops", "winmove", "keys",
           "shot", "apps", "clip", "backup", "memctl", "contextual", "audionotes", "toolpick", "creative_save"}

ON = re.compile(r"^(?:\w+,\s*)?(?:entr[aá] en |pas[aá] a |pon[eé]te en |activ[aá] el )?modo seguro[.!]*$", re.I)
OFF = re.compile(r"^(?:\w+,\s*)?(?:sal[ií] del modo seguro|desactiv[aá] el modo seguro|sac[aá] el modo seguro|modo normal completo)[.!]*$", re.I)
ASK = re.compile(r"\best[aá]s en modo seguro\b|\bmodo seguro (?:est[aá] )?(?:activado|prendido)\b", re.I)


def active():
    import control
    return bool(control.fast_get("safe_mode", False))


def blocks(module):
    return active() and module in BLOCKED


def refusal():
    return "Estoy en modo seguro: no toco programas, archivos ni ajustes. Si querés que lo haga, decime «salí del modo seguro»."


def hint():
    """Para el cerebro: en modo seguro no puede decir que hizo algo en la compu."""
    if not active():
        return ""
    return ("\n(Ahora estás en MODO SEGURO: no podés abrir, cerrar, crear, mover, borrar ni cambiar nada en la compu. Si Ale te "
            "pide una acción así, decile que estás en modo seguro y que diga «salí del modo seguro»; nunca digas que lo hiciste.)")


def boot_flag():
    """`python her.py --seguro` → arranca en modo seguro."""
    if any(a in ("--seguro", "--safe") for a in sys.argv[1:]):
        import control
        control._put("safe_mode", True)
        return True
    return False


def handle(text):
    import control
    t = text.strip(" ¡¿?")
    if ON.match(t):
        if active():
            return "Ya estoy en modo seguro.", None
        control._put("safe_mode", True)
        return ("Listo, modo seguro: charlo, respondo y leo, pero no toco programas, archivos, volumen ni ajustes, y lo que "
                "pide permiso queda prohibido. Para salir, «salí del modo seguro»."), None
    if OFF.match(t):
        if not active():
            return "No estaba en modo seguro.", None
        control._put("safe_mode", False)
        return "Salí del modo seguro: vuelvo a hacer todo como antes, con los permisos de siempre.", None
    if ASK.search(t):
        return ("Sí, estoy en modo seguro." if active() else "No, estoy en modo normal."), None
    return None, None
