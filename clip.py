"""TRAER 11 (del Jarvis viejo, system.clipboard.read/write): portapapeles por voz.
"¿qué copié?" / "leeme el portapapeles" → lo lee (si es largo, el comienzo).
"copiá: nos vemos a las 8" / "copiame esto al portapapeles: …" → lo deja copiado.
"copiá lo que dijiste" → copia la última respuesta de Her.
Lo que lee queda privado (no va a Claude)."""
import ctypes
import ctypes.wintypes as wt
import logging
import re

log = logging.getLogger("clip")
user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
user32.GetClipboardData.restype = wt.HANDLE
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [wt.HGLOBAL]
kernel32.GlobalUnlock.argtypes = [wt.HGLOBAL]
kernel32.GlobalAlloc.restype = wt.HGLOBAL
user32.SetClipboardData.argtypes = [wt.UINT, wt.HANDLE]
CF_UNICODETEXT = 13

READ = re.compile(r"\bqu[eé] (copi[eé]|tengo copiado|hay en el portapapeles)\b|\ble[eé](me)? (el|lo del) portapapeles\b|"
                  r"\ble[eé](me)? lo que copi[eé]\b", re.I)
WRITE = re.compile(r"^(?:\w+,\s*)?copi[aá](?:me)?(?: esto)?(?: (?:al|en el) portapapeles)?\s*[:,]\s*(?P<x>.+)$", re.I)
COPY_SAID = re.compile(r"^(?:\w+,\s*)?copi[aá](?:me)? (lo que (dijiste|me dijiste)|tu (respuesta|[uú]ltima respuesta)|eso [uú]ltimo)[.!]*$", re.I)
SAY_MAX = 300
last_said = [""]   # her.py lo actualiza con cada respuesta


def read():
    if not user32.OpenClipboard(None):
        return None
    try:
        h = user32.GetClipboardData(CF_UNICODETEXT)
        if not h:
            return ""
        p = kernel32.GlobalLock(h)
        try:
            return ctypes.wstring_at(p) if p else ""
        finally:
            kernel32.GlobalUnlock(h)
    finally:
        user32.CloseClipboard()


def write(text):
    data = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(data)
    h = kernel32.GlobalAlloc(0x0042, size)   # GMEM_MOVEABLE | GMEM_ZEROINIT
    p = kernel32.GlobalLock(h)
    ctypes.memmove(p, data, size)
    kernel32.GlobalUnlock(h)
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        return bool(user32.SetClipboardData(CF_UNICODETEXT, h))
    finally:
        user32.CloseClipboard()


def handle(text):
    t = text.strip(" ¡¿")
    if READ.search(t):
        got = read()
        if got is None:
            return "No pude abrir el portapapeles, lo está usando otro programa.", None
        got = got.strip()
        if not got:
            return "No tenés texto copiado.", None
        log.info(f"Portapapeles leído ({len(got)} caracteres)")
        return ("Copiaste: " + got if len(got) <= SAY_MAX else f"Copiaste un texto largo; empieza así: {got[:SAY_MAX]}…"), None
    if COPY_SAID.match(t):
        if not last_said[0]:
            return "Todavía no dije nada para copiar.", None
        write(last_said[0])
        return "Listo, copié lo que te dije.", None
    if m := WRITE.match(t):
        write(m.group("x").strip())
        return "Listo, copiado.", None
    return None, None
