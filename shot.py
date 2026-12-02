"""TRAER 21 (del Jarvis viejo, system.screen.capture): captura de pantalla por voz.
"sacá una captura" → todos los monitores. "captura de esta ventana" → la ventana que tenés adelante.
"captura del monitor izquierdo" / "del principal" → uno solo.
Se guarda en Imágenes/Capturas de Her (PNG) y queda copiada la ruta en el aviso del HUD."""
import ctypes
import ctypes.wintypes as wt
import logging
import re
import struct
import zlib
from datetime import datetime
from pathlib import Path

import explain
import ui_bus
import winmove

log = logging.getLogger("shot")
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

ASK = re.compile(r"\b(sac[aá](me)?|hac[eé](me)?|tom[aá](me)?) (una )?(captura|screenshot|foto de la pantalla)\b|"
                 r"^(?:\w+,\s*)?captura( de pantalla)?\b", re.I)
OUT = Path.home() / "Pictures" / "Capturas de Her"


def grab_rect(x, y, w, h):
    sdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, h, sdc, x, y, 0x00CC0020 | 0x40000000)   # SRCCOPY | CAPTUREBLT
    bih = explain.BIH(ctypes.sizeof(explain.BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    data = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, data, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(None, sdc)
    return data.raw, w, h


def png(raw, w, h):
    """BGRA → PNG RGB, sin librerías."""
    rows = bytearray()
    stride = w * 4
    for y in range(h):
        line = raw[y * stride:(y + 1) * stride]
        rgb = bytearray(w * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
        rows += b"\x00" + rgb

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 3)) + chunk(b"IEND", b""))


def take(text):
    t = text.lower()
    if re.search(r"ventana", t):
        hwnd, title = explain.target_window()
        if not hwnd:
            return None, "No hay ninguna ventana adelante."
        shot, what = explain.grab(hwnd), f"la ventana {title}"
    elif re.search(r"izquierd|principal|derech", t):
        mons = winmove.monitors()
        i = winmove.target_index(t, 0, mons)
        l, tp, r, b = mons[i][0]
        shot, what = grab_rect(l, tp, r - l, b - tp), "ese monitor"
    else:
        x, y = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)   # pantalla virtual: todos los monitores
        shot, what = grab_rect(x, y, user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)), "las pantallas"
    if not shot:
        return None, "No pude sacar la captura."
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"Captura {datetime.now():%Y-%m-%d %H-%M-%S}.png"
    n = 2
    while path.exists():
        path = path.with_name(f"Captura {datetime.now():%Y-%m-%d %H-%M-%S} ({n}).png")
        n += 1
    path.write_bytes(png(*shot))
    return path, what


def handle(text):
    if not ASK.search(text.strip(" ¡¿")):
        return None, None
    path, what = take(text)
    if not path:
        return what, None
    log.info(f"Captura: {path}")
    ui_bus.send("notice", text=f"Captura guardada: {path}")
    return f"Listo, saqué una captura de {what}. Está en Imágenes, Capturas de Her.", None
