"""Nivel 5: la parte visual de Her, en un proceso aparte (la charla no la espera nunca).
Es el HUD del Jarvis viejo tal cual (jarvis2.0/packages/hud-scene, armado en hud/dist), en dos ventanas comunes
de Edge: el núcleo con sus paneles en el monitor izquierdo y el escritorio (WorkDesk) en el principal.
Ninguna es transparente ni queda encima de todo: son ventanas como cualquier otra.
Este proceso solo hace de puente: recibe los mensajes de Her por UDP (ui_bus.py) y se los pasa al HUD.
Alt+J abre la paleta del viejo (su atajo de siempre)."""
import ctypes
import ctypes.wintypes as wt
import json
import socket
import threading

import frames
import hud_server
import sysinfo
import hudfeed
import spectrum
import ui_bus

user32 = ctypes.windll.user32


def monitors():
    """[(x, y, ancho, alto, principal, hz)] de cada monitor."""
    out = []

    class MI(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD),
                    ("szDevice", wt.WCHAR * 32)]

    class DM(ctypes.Structure):   # DEVMODEW, hasta la frecuencia
        _fields_ = [("name", wt.WCHAR * 32), ("spec", wt.WORD), ("drv", wt.WORD), ("size", wt.WORD), ("extra", wt.WORD),
                    ("fields", wt.DWORD), ("u", ctypes.c_byte * 16), ("color", ctypes.c_short), ("duplex", ctypes.c_short),
                    ("yres", ctypes.c_short), ("tt", ctypes.c_short), ("collate", ctypes.c_short), ("form", wt.WCHAR * 32),
                    ("logpx", wt.WORD), ("bpp", wt.DWORD), ("w", wt.DWORD), ("h", wt.DWORD), ("flags", wt.DWORD),
                    ("hz", wt.DWORD), ("pad", ctypes.c_byte * 64)]

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)
    def each(hmon, _dc, _rect, _):
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        user32.GetMonitorInfoW(hmon, ctypes.byref(mi))
        dm = DM()
        dm.size = ctypes.sizeof(DM)
        hz = dm.hz if user32.EnumDisplaySettingsW(mi.szDevice, -1, ctypes.byref(dm)) else 60
        r = mi.rcMonitor
        out.append((r.left, r.top, r.right - r.left, r.bottom - r.top, bool(mi.dwFlags & 1), hz or 60))
        return True
    user32.EnumDisplayMonitors(None, None, each, 0)
    return out


def reply(msg, **data):
    """Respuesta para pruebas, a quien preguntó."""
    if "port" in msg:
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(json.dumps(data).encode(), ("127.0.0.1", msg["port"]))


def metrics():
    """Función 39: cada 2 s, CPU/RAM/GPU/temperatura reales al panel SISTEMA del HUD."""
    smi = sysinfo.watch_gpu()
    try:
        while True:
            hud_server.publish({"k": "metrics", **sysinfo.sample()})
            threading.Event().wait(2)
    finally:
        if smi:
            smi.terminate()


def hotkey():
    """Alt+J (atajo global de Windows): como en el viejo, abre la paleta en la ventana del núcleo."""
    MOD_ALT, MOD_NOREPEAT, WM_HOTKEY = 0x1, 0x4000, 0x312
    if not user32.RegisterHotKey(None, 1, MOD_ALT | MOD_NOREPEAT, ord("J")):
        print("Alt+J ya lo usa otro programa")
        return
    msg = wt.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_HOTKEY:
            hud_server.focus(hud_server.TITLES["presence"])
            hud_server.publish({"k": "palette"})


def main():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("127.0.0.1", ui_bus.PORT))
    except OSError:
        return   # ya hay una pantalla de Her abierta
    hud_server.serve()
    mons = monitors()
    main_mon = next((m for m in mons if m[4]), mons[0])
    left = min(mons, key=lambda m: m[0])
    try:   # Ajustes → Monitores: el núcleo en el derecho (el escritorio va al otro)
        import screen
        if screen.get("core_monitor", "left") == "right" and len(mons) > 1:
            left = max(mons, key=lambda m: m[0])
            if left is main_mon:   # el escritorio (WorkDesk) va al que queda libre
                main_mon = min(mons, key=lambda m: m[0])
    except Exception:
        pass
    displays = [{"id": "m1" if m is main_mon else f"m{i + 2}", "bounds": {"x": m[0], "y": m[1], "width": m[2], "height": m[3]},
                 "scale_factor": 1, "refresh_hz": m[5], "primary": m is main_mon} for i, m in enumerate(mons)]
    left_id = next(d["id"] for d, m in zip(displays, mons) if m is left)
    procs = [hud_server.open_window("presence", left_id, displays, left[:4])]
    if left is not main_mon:
        procs.append(hud_server.open_window("work", "m1", displays, main_mon[:4]))
    frames.start()
    threading.Thread(target=metrics, daemon=True).start()
    hudfeed.start(hud_server.publish)   # TRAER 22-25: música, red y clima al HUD
    spectrum.start(hud_server.publish)  # TRAER 23: espectro de lo que suena
    threading.Thread(target=hotkey, daemon=True).start()
    try:
        while True:
            try:
                msg = json.loads(sock.recv(65536))
            except (ValueError, ConnectionResetError):
                continue
            k = msg.get("k")
            if k == "frames":
                frames.set_on(msg["on"])
            elif k == "hud?":
                reply(msg, windows={r: bool(hud_server.find_window(t)) for r, t in hud_server.TITLES.items()},
                      stats=hud_server.stats)
            hud_server.publish(msg)
            if k == "quit":
                break
    finally:
        frames.restore_all()   # cada ventana vuelve a su color
        for p in procs:
            hud_server.close(p)


if __name__ == "__main__":
    main()
