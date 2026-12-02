"""Función 37: ventanas de programas con marco estilo Jarvis. Usa lo que trae Windows 11 (DWM): borde
celeste y barra de título oscura en cada ventana común. No dibuja nada encima ni agrega ventanas
transparentes: es el mismo marco de Windows, pintado de otro color. Las ventanas que se abren después
también lo toman (se revisa cada 2 s), y al apagarlo o cerrar Her cada una vuelve a su color de siempre.
Programas que dibujan su propia barra (Chrome, Spotify...) solo toman el borde."""
import ctypes
import ctypes.wintypes as wt
import logging
import threading
import time

log = logging.getLogger("frames")

DWMWA_BORDER_COLOR, DWMWA_CAPTION_COLOR, DWMWA_TEXT_COLOR = 34, 35, 36
DEFAULT = 0xFFFFFFFF   # DWMWA_COLOR_DEFAULT: el de Windows


def rgb(r, g, b):
    return r | (g << 8) | (b << 16)   # COLORREF


BORDER, CAPTION, TEXT = rgb(0x4F, 0xC3, 0xE0), rgb(0x0C, 0x14, 0x1C), rgb(0xB9, 0xE0, 0xF0)
GWL_STYLE, GWL_EXSTYLE = -16, -20
WS_CAPTION, WS_EX_TOOLWINDOW = 0x00C00000, 0x00000080

user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
_done = set()   # ventanas ya pintadas
_lock = threading.Lock()
_on = threading.Event()


def _set(hwnd, attr, value):
    v = ctypes.c_uint(value)
    return dwm.DwmSetWindowAttribute(wt.HWND(hwnd), attr, ctypes.byref(v), 4) == 0


def get(hwnd, attr):
    v = ctypes.c_uint(0)
    ok = dwm.DwmGetWindowAttribute(wt.HWND(hwnd), attr, ctypes.byref(v), 4) == 0
    return v.value if ok else None


def _windows():
    """Ventanas comunes a la vista, con barra de título (no menús, tooltips ni herramientas)."""
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def each(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowLongW(hwnd, GWL_STYLE) & WS_CAPTION == WS_CAPTION \
                and not user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    return found


def paint(hwnd, on=True):
    ok = _set(hwnd, DWMWA_BORDER_COLOR, BORDER if on else DEFAULT)
    _set(hwnd, DWMWA_CAPTION_COLOR, CAPTION if on else DEFAULT)
    _set(hwnd, DWMWA_TEXT_COLOR, TEXT if on else DEFAULT)
    return ok


def apply_all():
    with _lock:
        for hwnd in _windows():
            if hwnd not in _done and paint(hwnd):
                _done.add(hwnd)


def restore_all():
    with _lock:
        for hwnd in list(_done):
            if user32.IsWindow(hwnd):
                paint(hwnd, on=False)
        _done.clear()


def set_on(on):
    if on and not _on.is_set():
        _on.set()
        apply_all()
        log.info("Marco Jarvis: prendido")
    elif not on and _on.is_set():
        _on.clear()
        restore_all()
        log.info("Marco Jarvis: apagado")


def start():
    """Hilo que pinta las ventanas nuevas mientras esté prendido."""
    def loop():
        while True:
            time.sleep(2)
            if _on.is_set():
                try:
                    apply_all()
                except Exception as e:
                    log.warning(f"Marco Jarvis falló ({e})")
    threading.Thread(target=loop, daemon=True).start()
