"""Función 40: luces RGB por voz, con OpenRGB (gratis, tools/ OpenRGB portable).
"poné las luces en rojo", "luces azules", "apagá las luces", "prendé las luces", "luces como el núcleo".
Her habla con el servidor SDK de OpenRGB (127.0.0.1:6742). Si OpenRGB no está abierto con el servidor,
lo dice en vez de fingir que cambió algo."""
import logging
import re

log = logging.getLogger("rgb")

COLORS = {"rojo": (255, 0, 0), "roja": (255, 0, 0), "verde": (0, 255, 0), "azul": (0, 60, 255),
          "celeste": (0, 207, 255), "cyan": (0, 207, 255), "blanco": (255, 255, 255), "blanca": (255, 255, 255),
          "violeta": (138, 92, 255), "morado": (138, 92, 255), "lila": (180, 120, 255), "rosa": (255, 60, 160),
          "naranja": (255, 110, 0), "amarillo": (255, 200, 0), "amarilla": (255, 200, 0), "dorado": (255, 179, 107),
          "núcleo": (0, 207, 255), "nucleo": (0, 207, 255), "jarvis": (0, 207, 255)}
_plural = {k + "s": v for k, v in COLORS.items() if k[-1] in "aeo"} | {"azules": COLORS["azul"], "rojas": COLORS["rojo"]}
WORD = re.compile(r"\b(luces|luz|led|leds|rgb)\b", re.I)
OFF = re.compile(r"\b(apag[aá]|apagar|sac[aá])\b", re.I)
ON = re.compile(r"\b(prend[eé]|prender|encend[eé])\b", re.I)
PORT = 6742


def color_in(text):
    t = text.lower()
    for name, rgb in {**COLORS, **_plural}.items():
        if re.search(rf"\b{name}\b", t):
            return name, rgb
    return None, None


def _set(rgb):
    """Pone todos los dispositivos en un color. Devuelve cuántos cambió, o None si no hay OpenRGB."""
    import socket
    from openrgb import OpenRGBClient
    from openrgb.utils import RGBColor
    try:   # aviso rápido si no está abierto (el cliente tarda 1 s en rendirse)
        socket.create_connection(("127.0.0.1", PORT), timeout=0.2).close()
    except OSError:
        return None
    try:
        client = OpenRGBClient("127.0.0.1", PORT, "Her")
    except (OSError, TimeoutError) as e:
        log.info(f"OpenRGB no responde ({e})")
        return None
    try:
        for dev in client.devices:
            try:
                dev.set_mode("static")
            except (ValueError, IndexError):
                pass   # algunos solo tienen modo directo
            dev.set_color(RGBColor(*rgb))
        return len(client.devices)
    finally:
        client.disconnect()


def handle(text):
    if not WORD.search(text):
        return None, None
    name, rgb = color_in(text)
    if OFF.search(text):
        name, rgb = "apagadas", (0, 0, 0)
    elif not rgb and ON.search(text):
        name, rgb = "celeste", COLORS["celeste"]
    if not rgb:
        return None, None
    n = _set(rgb)
    if n is None:
        return "No puedo tocar las luces: OpenRGB no está abierto con el servidor prendido.", None
    if n == 0:
        return "OpenRGB está abierto, pero no encontró luces para controlar.", None
    log.info(f"Luces: {name} {rgb} en {n} dispositivos")
    return ("Listo, apagué las luces." if rgb == (0, 0, 0) else f"Listo, luces en {name}."), None
