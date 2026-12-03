"""Función 41: ordenar ventanas entre los dos monitores por voz.
"mandá Chrome al otro monitor", "pasá Spotify a la izquierda", "llevá Discord al principal",
"maximizá Chrome", "minimizá Spotify". Mueve solo el programa que nombrás.
Usa las mismas ventanas que apps.py (no toca Her ni sus pantallas, ni la consola)."""
import ctypes
import ctypes.wintypes as wt
import logging
import math
import re

import apps

log = logging.getLogger("winmove")
user32 = ctypes.windll.user32

VERB = r"(?:mand[aá]|pas[aá]|mov[eé]|llev[aá]|pon[eé]|tir[aá])(?:me)?"
MOVE = re.compile(rf"^(?:\w+,\s*)?{VERB}\s+(.+?)\s+(?:al|a la|en el|en la|para el|para la)\s+"
                  r"(otro monitor|otra pantalla|izquierda|monitor (?:de la )?izquierd[oa]|pantalla (?:de la )?izquierda|"
                  r"derecha|principal|monitor principal|pantalla principal|monitor (?:de la )?derech[oa])[.!?]*$", re.I)
FOCUS = re.compile(r"^(?:\w+,\s*)?(?:mostr[aá]me|mostr[aá]|tra[eé](?:me)?|pas[aá](?:me)?|cambi[aá]|and[aá]|ir)\s+"
                   r"(?:a\s+)?(.+?)(?:\s+al frente|\s+adelante)?[.!?]*$", re.I)
SIZE = re.compile(r"^(?:\w+,\s*)?(maximiz[aá]|agrand[aá]|minimiz[aá]|achic[aá])(?:me)?\s+(.+?)[.!?]*$", re.I)


class MI(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


def monitors():
    """[(área de trabajo (l, t, r, b), es principal)], de izquierda a derecha."""
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)
    def each(hmon, *_):
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        user32.GetMonitorInfoW(hmon, ctypes.byref(mi))
        w = mi.rcWork
        out.append(((w.left, w.top, w.right, w.bottom), bool(mi.dwFlags & 1)))
        return True
    user32.EnumDisplayMonitors(None, None, each, 0)
    return sorted(out, key=lambda m: m[0][0])


def _rect(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _monitor_of(hwnd, mons):
    l, t, r, b = _rect(hwnd)
    cx, cy = (l + r) // 2, (t + b) // 2
    for i, ((ml, mt, mr, mb), _) in enumerate(mons):
        if ml <= cx < mr and mt <= cy < mb:
            return i
    return 0


def target_index(where, current, mons):
    w = where.lower()
    if "otr" in w:
        return (current + 1) % len(mons)
    if "izquierd" in w:
        return 0
    if "derech" in w:
        return len(mons) - 1
    return next((i for i, (_, primary) in enumerate(mons) if primary), 0)


def move(hwnd, dest, mons):
    """Lleva la ventana al monitor `dest` en la misma posición relativa (y maximizada si lo estaba)."""
    was_max = user32.IsZoomed(hwnd)
    if was_max or user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)   # SW_RESTORE
    src = mons[_monitor_of(hwnd, mons)][0]
    dst = mons[dest][0]
    l, t, r, b = _rect(hwnd)
    w, h = min(r - l, dst[2] - dst[0]), min(b - t, dst[3] - dst[1])
    fx = (l - src[0]) / max(1, (src[2] - src[0]) - (r - l)) if (src[2] - src[0]) > (r - l) else 0
    fy = (t - src[1]) / max(1, (src[3] - src[1]) - (b - t)) if (src[3] - src[1]) > (b - t) else 0
    x = dst[0] + round(max(0, min(1, fx)) * ((dst[2] - dst[0]) - w))
    y = dst[1] + round(max(0, min(1, fy)) * ((dst[3] - dst[1]) - h))
    glide(hwnd, (l, t, r - l, b - t), (x, y, w, h))
    if was_max:
        user32.ShowWindow(hwnd, 3)   # SW_MAXIMIZE


def glide(hwnd, a, b, ms=360, steps=22):
    """MOTOR 2 · función 10: la ventana viaja con una curva suave (acelera y frena) en vez de saltar, y el núcleo la
    sigue con la mirada. ~360 ms, sin cambiar el orden ni el foco."""
    import time
    try:
        import core
        core.look_screen(b[0] + b[2] / 2, b[1] + b[3] / 2, ms=1800)
    except Exception:
        pass
    t0 = time.perf_counter()
    for i in range(1, steps + 1):
        k = i / steps
        e = 4 * k ** 3 if k < 0.5 else 1 - (-2 * k + 2) ** 3 / 2   # ease-in-out cúbica
        dip = 1 - 0.06 * math.sin(math.pi * k)                        # se achica apenas en el medio del viaje
        w, h = (a[2] + (b[2] - a[2]) * e) * dip, (a[3] + (b[3] - a[3]) * e) * dip
        cx = a[0] + a[2] / 2 + ((b[0] + b[2] / 2) - (a[0] + a[2] / 2)) * e
        cy = a[1] + a[3] / 2 + ((b[1] + b[3] / 2) - (a[1] + a[3] / 2)) * e
        user32.SetWindowPos(hwnd, None, round(cx - w / 2), round(cy - h / 2), round(w), round(h), 0x0004 | 0x0010)
        wait = t0 + ms / 1000 * k - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
    user32.SetWindowPos(hwnd, None, *b, 0x0004 | 0x0010)


def focus(hwnd):
    """Trae la ventana al frente. Windows no deja robar el foco a cualquiera: un Alt suelto lo habilita."""
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)   # SW_RESTORE
    user32.keybd_event(0x12, 0, 0, 0)       # Alt abajo
    user32.keybd_event(0x12, 0, 2, 0)       # Alt arriba
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    return user32.GetForegroundWindow() == hwnd


def _mine(hits):
    return [h for h in hits if not h[1].startswith("Her —")]


def handle(text):
    t = text.strip(" ¡¿")
    if m := MOVE.match(t):
        name, where = m.group(1), m.group(2)
        hits = _mine(apps.windows_of(name))
        if not hits:
            return f"No veo ninguna ventana de {name} abierta.", None
        mons = monitors()
        if len(mons) < 2:
            return "Tenés un solo monitor conectado.", None
        hwnd, title, _ = hits[0]
        dest = target_index(where, _monitor_of(hwnd, mons), mons)
        if dest == _monitor_of(hwnd, mons):
            return f"{name.capitalize()} ya está ahí.", None
        move(hwnd, dest, mons)
        side = "izquierdo" if dest == 0 else "principal" if mons[dest][1] else "derecho"
        log.info(f"Movida «{title}» al monitor {dest}")
        return f"Listo, {name} al monitor {side}.", None
    if (m := FOCUS.match(t)) and not MOVE.match(t):   # TRAER 3: "mostrame Discord" (APP_FOCUS del viejo)
        name = re.sub(r"^(el|la|los|las)\s+", "", m.group(1), flags=re.I)
        hits = _mine(apps.windows_of(name))
        if hits:
            ok = focus(hits[0][0])
            log.info(f"Al frente «{hits[0][1]}»: {ok}")
            return (f"Ahí tenés {name}." if ok else f"Windows no me dejó traer {name} al frente."), None
        return None, None   # no hay ventana: puede ser otra cosa ("mostrame cómo...")
    if m := SIZE.match(t):
        verb, name = m.group(1).lower(), m.group(2)
        hits = _mine(apps.windows_of(name))
        if not hits:
            return None, None   # puede ser otra cosa ("maximizá el volumen"...)
        big = verb.startswith(("maximiz", "agrand"))
        user32.ShowWindow(hits[0][0], 3 if big else 6)   # SW_MAXIMIZE / SW_MINIMIZE
        return f"Listo, {'maximicé' if big else 'minimicé'} {name}.", None
    return None, None
