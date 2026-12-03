"""TRAER 19 (del Jarvis viejo, system.input.type / keys / click): teclado y mouse por voz.
"escribí: nos vemos mañana" → lo tipea en la ventana que tenés adelante.
"apretá enter" / "apretá control c" / "apretá alt tab" → atajos.
"hacé clic" / "doble clic" / "clic derecho" → donde esté el mouse.
Nunca escribe en las ventanas de Her."""
import ctypes
import ctypes.wintypes as wt
import logging
import re
import time

log = logging.getLogger("keys")
user32 = ctypes.windll.user32

TYPE = re.compile(r"^(?:\w+,\s*)?(?:escrib[ií](?:me)?|tipe[aá](?:me)?)\s*(?:esto)?\s*[:,]\s*(?P<x>.+)$", re.I)
PRESS = re.compile(r"^(?:\w+,\s*)?(?:apret[aá]|presion[aá]|toc[aá])\s+(?:la tecla\s+)?(?P<k>[\w\s+]+?)[.!]*$", re.I)
CLICK = re.compile(r"^(?:\w+,\s*)?(?:hac[eé]\s+)?(?P<c>doble clic|clic derecho|clic|click derecho|doble click|click)[.!]*$", re.I)
VK = {"enter": 0x0D, "intro": 0x0D, "escape": 0x1B, "esc": 0x1B, "tab": 0x09, "espacio": 0x20, "borrar": 0x08,
      "retroceso": 0x08, "suprimir": 0x2E, "delete": 0x2E, "arriba": 0x26, "abajo": 0x28, "izquierda": 0x25,
      "derecha": 0x27, "inicio": 0x24, "fin": 0x23, "control": 0x11, "ctrl": 0x11, "alt": 0x12, "shift": 0x10,
      "mayúscula": 0x10, "windows": 0x5B, "win": 0x5B, "f4": 0x73, "f5": 0x74, "f11": 0x7A, "avpág": 0x22, "repág": 0x21,
      "página abajo": 0x22, "página arriba": 0x21}
MODS = {0x11, 0x12, 0x10, 0x5B}


class KI(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MI(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("ki", KI), ("mi", MI), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _U)]


def _send(items):
    arr = (INPUT * len(items))(*items)
    return user32.SendInput(len(items), arr, ctypes.sizeof(INPUT))


def _key(vk=0, scan=0, flags=0):
    i = INPUT(type=1)
    i.u.ki = KI(vk, scan, flags, 0, 0)
    return i


def type_text(text):
    items = []
    for ch in text:
        code = ord(ch)
        units = [code] if code < 0x10000 else [0xD800 + ((code - 0x10000) >> 10), 0xDC00 + ((code - 0x10000) & 0x3FF)]
        for u in units:
            items += [_key(scan=u, flags=0x4), _key(scan=u, flags=0x4 | 0x2)]   # KEYEVENTF_UNICODE (+ KEYUP)
    return _send(items) == len(items)


def press(combo):
    words = re.split(r"\s*\+\s*|\s+(?:y|más)\s+|\s+", combo.lower().strip())
    vks = []
    i = 0
    while i < len(words):
        two = " ".join(words[i:i + 2])
        if two in VK:
            vks.append(VK[two]); i += 2; continue
        w = words[i]
        if w in VK:
            vks.append(VK[w])
        elif len(w) == 1 and w.isalnum():
            vks.append(ord(w.upper()))
        else:
            return False
        i += 1
    if not vks:
        return False
    down = [_key(vk) for vk in vks]
    up = [_key(vk, flags=0x2) for vk in reversed(vks)]
    return _send(down + up) == len(vks) * 2


def click(kind):
    flags = [(0x8, 0x10)] if "derech" in kind else [(0x2, 0x4)] * (2 if "doble" in kind else 1)
    items = []
    for d, u in flags:
        for f in (d, u):
            i = INPUT(type=0)
            i.u.mi = MI(0, 0, 0, f, 0, 0)
            items.append(i)
    return _send(items) == len(items)


def _target_is_her():
    h = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, buf, 256)
    return buf.value.startswith("Her —")


def handle(text):
    t = text.strip(" ¡¿")
    m_type, m_press, m_click = TYPE.match(t), PRESS.match(t), CLICK.match(t)
    if not (m_type or m_press or m_click):
        return None, None
    if _target_is_her():
        return "Adelante tenés mi pantalla: elegí primero la ventana donde querés que lo haga.", None
    if m_type:
        ok = type_text(m_type.group("x").strip())
        log.info(f"Tipeé {len(m_type.group('x'))} caracteres")
        return ("Listo, escrito." if ok else "Windows no me dejó escribir ahí."), None
    if m_press:
        if not press(m_press.group("k")):
            return None, None   # "apretá el botón de la tele": no es una tecla
        return "Hecho.", None
    click(m_click.group("c").lower())
    return "Clic.", None
