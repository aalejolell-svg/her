"""TRAER 41 (del Jarvis viejo, h3/ajedrez): ajedrez holográfico contra Stockfish.
"juguemos al ajedrez" (o "una partida de ajedrez nivel 6") → abre la mesa holográfica del viejo en una ventana
normal de Edge (no encima de todo), con Stockfish local (WASM). Mientras está abierta, lo que digas de ajedrez
("caballo a f3", "peón e4", "enroque corto", "deshacé", "me rindo", "tablas", "revancha") se juega ahí, y los
comentarios del rival los dice Her con su voz. "cerrá el ajedrez" la cierra."""
import ctypes
import re
import subprocess
import time
import urllib.parse

import hud_server
import ui_bus

user32 = ctypes.windll.user32
TITLE = "Her — Ajedrez"
OPEN = re.compile(r"\b(?:juguemos|jugar|jugamos|quiero jugar|una partida)\b.*\bajedrez\b|\bpartida de ajedrez\b|\babr[ií] el ajedrez\b", re.I)
CLOSE = re.compile(r"\b(?:cerr[aá]|termin[aá]|sal[ií] del?|basta de)\s+(?:el |la )?(?:ajedrez|partida)\b", re.I)
LEVEL = re.compile(r"\bnivel (\d{1,2})\b", re.I)
MOVE = re.compile(r"\b(pe[oó]n|caballo|alfil|torre|dama|reina|rey|enroque|enroco|[a-h]\s?[1-8]|deshac[eé]|deshacer|atr[aá]s|"
                  r"me rindo|abandono|rendirme|tablas|empate|revancha|otra partida|nueva partida|come|captura|corona)\b", re.I)
_proc = [None]


def window():
    return hud_server.find_window(TITLE)


def is_open():
    return bool(window())


def open_board(level=4):
    exe = next((p for p in hud_server.EDGE if p.is_file()), None)
    if not exe:
        return False
    profile = hud_server.PROFILE / "ajedrez"
    profile.mkdir(parents=True, exist_ok=True)
    q = urllib.parse.urlencode({"her": 1, "address": "ale", "level": level})
    _proc[0] = subprocess.Popen([str(exe), f"--app=http://127.0.0.1:{hud_server.PORT}/ajedrez/index.html?{q}",
                                 f"--user-data-dir={profile}", "--window-size=1400,860", "--no-first-run",
                                 "--no-default-browser-check", "--disable-features=Translate"],
                                creationflags=subprocess.CREATE_NO_WINDOW)
    return True


def handle(text):
    t = text.strip(" ¡¿")
    if CLOSE.search(t) and (hwnd := window()):
        user32.PostMessageW(hwnd, 0x0010, 0, 0)   # WM_CLOSE: es una ventana de Her
        return "Listo, guardé el tablero. Buena partida.", None
    if OPEN.search(t):
        if is_open():
            if hwnd := window():
                user32.SetForegroundWindow(hwnd)
            return "La mesa ya está abierta. Te toca.", None
        level = int(m.group(1)) if (m := LEVEL.search(t)) else 4
        if not open_board(min(max(level, 1), 10)):
            return "No encontré Edge para abrir el tablero.", None
        return f"Armo la mesa. Jugás con blancas, nivel {level}. Decime tus jugadas: «peón e4», «caballo f3».", None
    if MOVE.search(t) and is_open():
        ui_bus.send("chess", text=t, at=time.time())
        return " ", None   # la jugada se ve en el tablero y el rival la comenta: Her no repite nada
    return None, None
