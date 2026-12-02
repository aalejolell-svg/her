"""TRAER 17 (del Jarvis viejo, system.display.list / set): monitores por voz.
"¿qué monitores tengo?" → cuáles hay, resolución y Hz.
"poné el monitor principal a 144 Hz" / "poné el izquierdo a 1920 por 1080" → cambia, con confirmación.
Windows primero prueba el modo (CDS_TEST): si el monitor no lo soporta, no toca nada."""
import ctypes
import ctypes.wintypes as wt
import logging
import re

import confirm

log = logging.getLogger("displays")
user32 = ctypes.windll.user32

LIST = re.compile(r"\bqu[eé] (monitores|pantallas) tengo\b|\bcu[aá]ntos monitores\b|\bc[oó]mo (est[aá]n|tengo) (los|mis) monitores\b", re.I)
SET = re.compile(r"^(?:\w+,\s*)?(?:pon[eé]|cambi[aá]|configur[aá])\s+(?:el |la )?(?:monitor |pantalla )?"
                 r"(?P<which>principal|izquierd[oa]|derech[oa]|(?:del? )?(?:la )?izquierda|(?:de la )?derecha)\s+"
                 r"(?:a|en)\s+(?:(?P<hz>\d{2,3})\s*(?:hz|hertz|hercios)|(?P<w>\d{3,4})\s*(?:x|por)\s*(?P<h>\d{3,4}))[.!]*$", re.I)


class DEVMODE(ctypes.Structure):
    _fields_ = [("dmDeviceName", wt.WCHAR * 32), ("dmSpecVersion", wt.WORD), ("dmDriverVersion", wt.WORD),
                ("dmSize", wt.WORD), ("dmDriverExtra", wt.WORD), ("dmFields", wt.DWORD),
                ("dmPositionX", wt.LONG), ("dmPositionY", wt.LONG), ("dmDisplayOrientation", wt.DWORD),
                ("dmDisplayFixedOutput", wt.DWORD), ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short),
                ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short),
                ("dmFormName", wt.WCHAR * 32), ("dmLogPixels", wt.WORD), ("dmBitsPerPel", wt.DWORD),
                ("dmPelsWidth", wt.DWORD), ("dmPelsHeight", wt.DWORD), ("dmDisplayFlags", wt.DWORD),
                ("dmDisplayFrequency", wt.DWORD), ("rest", ctypes.c_byte * 32)]


class DISPLAY_DEVICE(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("DeviceName", wt.WCHAR * 32), ("DeviceString", wt.WCHAR * 128),
                ("StateFlags", wt.DWORD), ("DeviceID", wt.WCHAR * 128), ("DeviceKey", wt.WCHAR * 128)]


def monitors():
    """[{name, x, y, w, h, hz, primary, modes:set((w,h,hz))}] de izquierda a derecha."""
    out, i = [], 0
    while True:
        dd = DISPLAY_DEVICE(cb=ctypes.sizeof(DISPLAY_DEVICE))
        if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            break
        i += 1
        if not dd.StateFlags & 1:   # ATTACHED_TO_DESKTOP
            continue
        dm = DEVMODE(dmSize=ctypes.sizeof(DEVMODE))
        user32.EnumDisplaySettingsW(dd.DeviceName, -1, ctypes.byref(dm))   # ENUM_CURRENT_SETTINGS
        modes, j = set(), 0
        m = DEVMODE(dmSize=ctypes.sizeof(DEVMODE))
        while user32.EnumDisplaySettingsW(dd.DeviceName, j, ctypes.byref(m)):
            modes.add((m.dmPelsWidth, m.dmPelsHeight, m.dmDisplayFrequency))
            j += 1
        out.append({"name": dd.DeviceName, "x": dm.dmPositionX, "y": dm.dmPositionY, "w": dm.dmPelsWidth,
                    "h": dm.dmPelsHeight, "hz": dm.dmDisplayFrequency, "primary": bool(dd.StateFlags & 4), "modes": modes})
    return sorted(out, key=lambda d: d["x"])


def label(d, all_):
    if d["primary"]:
        return "el principal"
    return "el de la izquierda" if d["x"] < next(x["x"] for x in all_ if x["primary"]) else "el de la derecha"


def pick(which, all_):
    w = which.lower()
    if "principal" in w:
        return next(d for d in all_ if d["primary"])
    prim = next(d for d in all_ if d["primary"])
    side = [d for d in all_ if (d["x"] < prim["x"]) == ("izquierd" in w) and not d["primary"]]
    return side[0] if side else None


def apply(d, w, h, hz, test=False):
    dm = DEVMODE(dmSize=ctypes.sizeof(DEVMODE))
    user32.EnumDisplaySettingsW(d["name"], -1, ctypes.byref(dm))
    dm.dmPelsWidth, dm.dmPelsHeight, dm.dmDisplayFrequency = w, h, hz
    dm.dmFields = 0x80000 | 0x100000 | 0x400000   # ancho, alto, frecuencia
    flags = 0x4 if test else 0x1                   # CDS_TEST / CDS_UPDATEREGISTRY
    return user32.ChangeDisplaySettingsExW(d["name"], ctypes.byref(dm), None, flags, None) == 0


def handle(text):
    t = text.strip(" ¡¿")
    if LIST.search(t):
        ds = monitors()
        parts = [f"{label(d, ds)}, {d['w']} por {d['h']} a {d['hz']} Hz" for d in ds]
        return f"Tenés {len(ds)} monitor{'es' if len(ds) > 1 else ''}: " + "; ".join(parts) + ".", None
    if m := SET.match(t):
        ds = monitors()
        d = pick(m.group("which"), ds)
        if not d:
            return "No tenés un monitor de ese lado.", None
        w, h = (int(m.group("w")), int(m.group("h"))) if m.group("w") else (d["w"], d["h"])
        hz = int(m.group("hz")) if m.group("hz") else d["hz"]
        if (w, h, hz) not in d["modes"]:
            hzs = sorted({f for (mw, mh, f) in d["modes"] if (mw, mh) == (w, h)})
            extra = f" A {w} por {h} soporta {', '.join(map(str, hzs))} Hz." if hzs else ""
            return f"Ese monitor no soporta {w} por {h} a {hz} Hz.{extra}", None
        if not apply(d, w, h, hz, test=True):
            return "Windows dice que ese modo no se puede usar ahora.", None

        def do():
            ok = apply(d, w, h, hz)
            log.info(f"Monitor {d['name']}: {w}x{h}@{hz} -> {ok}")
            return "Listo, cambiado." if ok else "Windows no aceptó el cambio."
        return confirm.ask(f"¿Pongo {label(d, ds)} a {w} por {h}, {hz} Hz?", do), None
    return None, None
