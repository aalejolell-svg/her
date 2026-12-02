"""Función 46: explicar errores y programas en lenguaje simple.
"¿qué dice este error?", "explicame esto", "¿qué es este programa?", "¿qué significa lo que copié?"
Lee la ventana que tenés adelante (no Her ni la consola) con el OCR de Windows, o lo que copiaste,
y se lo pasa a Qwen en tu PC: lo que hay en tu pantalla nunca va a Claude."""
import asyncio
import ctypes
import ctypes.wintypes as wt
import logging
import re

log = logging.getLogger("explain")
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

ASK = re.compile(r"\b(qu[eé] (dice|significa|quiere decir|es) (este|esta|ese|esa|esto|eso|lo que)|"
                 r"explic[aá](me)? (este|esta|esto|eso|ese|lo que)|no entiendo (este|esta|esto|eso|qu[eé] dice)|"
                 r"qu[eé] (hago|onda) con (este|esto|ese) error|lo que copi[eé])", re.I)
CLIPBOARD = re.compile(r"\b(copi[eé]|copiado|portapapeles)\b", re.I)
SKIP_TITLES = ("Her —", "Windows PowerShell", "Símbolo del sistema", "Command Prompt", "Terminal")
MAX_CHARS = 2500
PROMPT = ("Explicale con voseo rioplatense a alguien que no es técnico, en 2 o 3 oraciones cortas habladas y sin listas, qué dice esto "
          "que está en su pantalla y qué puede hacer. Si es un error, decí la causa más probable y el paso concreto "
          "para arreglarlo. Si es un programa, qué es y para qué sirve.\n\nVentana: {title}\nTexto:\n{text}")
brain = None   # lo pone her.py


def target_window():
    """La ventana de adelante que no sea de Her ni una consola: [hwnd, título]."""
    h = user32.GetForegroundWindow()
    for _ in range(200):
        if not h:
            return None, ""
        n = user32.GetWindowTextLengthW(h)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(h, buf, n + 1)
        title = buf.value
        if user32.IsWindowVisible(h) and not user32.IsIconic(h) and title and not title.startswith(SKIP_TITLES) \
                and title not in ("Program Manager",) and "claude" not in title.lower():
            return h, title
        h = user32.GetWindow(h, 2)   # GW_HWNDNEXT: la siguiente hacia atrás
    return None, ""


class BIH(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


def grab(hwnd):
    """Pixeles BGRA de la ventana (aunque esté tapada), con PrintWindow."""
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        return None
    wdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)   # PW_RENDERFULLCONTENT
    bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    data = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, data, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, wdc)
    return data.raw, w, h


async def _ocr(raw, w, h):
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter
    writer = DataWriter()
    writer.write_bytes(raw)
    bmp = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.BGRA8, w, h,
                                                 BitmapAlphaMode.PREMULTIPLIED)
    engine = OcrEngine.try_create_from_user_profile_languages()
    result = await engine.recognize_async(bmp)
    return "\n".join(line.text for line in result.lines)


def screen_text():
    hwnd, title = target_window()
    if not hwnd:
        return "", ""
    shot = grab(hwnd)
    if not shot:
        return title, ""
    raw, w, h = shot
    side = 4000   # el OCR de Windows no acepta imágenes más grandes
    if w > side or h > side:
        return title, ""
    return title, asyncio.run(_ocr(raw, w, h))


def clipboard_text():
    import subprocess
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"],
                         capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return out.decode("utf-8", "replace").strip()


def handle(text):
    if not ASK.search(text):
        return None, None
    if CLIPBOARD.search(text):
        title, seen = "lo que copió", clipboard_text()
    else:
        title, seen = screen_text()
    seen = seen.strip()[:MAX_CHARS]
    if len(seen) < 8:
        return "No llego a leer nada en la ventana que tenés adelante. Copiá el texto y decime «explicame lo que copié».", None
    log.info(f"Explicar: ventana {len(seen)} caracteres")   # sin el contenido: es tu pantalla
    answer, _ = brain.ask_local(PROMPT.format(title=title, text=seen))
    return answer, None
