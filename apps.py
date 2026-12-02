"""Función 10: abrir y cerrar programas por voz ("abrí Spotify", "cerrá la calculadora").
Abrir: los programas del menú Inicio (Get-StartApps: de escritorio y de la Tienda).
Cerrar: como tocar la X (WM_CLOSE), así el programa pregunta si querés guardar; nunca se fuerza."""
import ctypes
import difflib
import json
import logging
import re
import subprocess
import threading
import time
import unicodedata
from ctypes import wintypes

import psutil

import confirm

log = logging.getLogger("apps")

# Nunca se cierran: ahí corren Her y Claude, o es el escritorio mismo
PROTECTED = {"explorer", "python", "pythonw", "windowsterminal", "cmd", "powershell", "conhost", "claude"}
OPEN = re.compile(r"^(?:\w+,\s*)?(?:abr[ií]|abre|abrime|abrir|ejecut[aá]|inici[aá]|lanz[aá])\s+(.+?)[.!?¡¿]*$", re.I)
CLOSE = re.compile(r"^(?:\w+,\s*)?(?:cerr[aá]|cierra|cerrame|cerrar)\s+(.+?)[.!?¡¿]*$", re.I)
ARTICLES = re.compile(r"^(?:el|la|los|las|un|una|mi|el programa|la app|la aplicaci[oó]n)\s+", re.I)

_apps = []   # [(nombre normalizado, nombre, AppID)]
_loaded = threading.Event()

user32 = ctypes.WinDLL("user32", use_last_error=True)
WM_CLOSE = 0x0010


def _norm(text):
    text = unicodedata.normalize("NFD", text.lower().replace("\xa0", " "))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").strip()


def preload():
    """Carga la lista de programas en segundo plano (~1 s) para no demorar ningún turno."""
    def load():
        t = time.perf_counter()
        cmd = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout.decode("utf-8")
        _apps[:] = [(_norm(a["Name"]), a["Name"], a["AppID"]) for a in json.loads(out)]
        _loaded.set()
        log.info(f"{len(_apps)} programas cargados ({(time.perf_counter() - t) * 1000:.0f} ms)")
    threading.Thread(target=load, daemon=True).start()


def _target(spoken):
    return ARTICLES.sub("", _norm(spoken)).strip()


def find_app(spoken):
    """El programa instalado que mejor coincide con lo que dijiste, o None."""
    _loaded.wait(5)
    want = _target(spoken)
    best, best_score = None, 0.0
    for norm, name, app_id in _apps:
        if norm == want:
            score = 1.0
        elif re.search(rf"\b{re.escape(want)}\b", norm):
            score = 0.9 - len(norm) / 1000   # "chrome" -> "Google Chrome"; ante empate, el nombre más corto
        else:
            score = difflib.SequenceMatcher(None, want, norm).ratio() * 0.85
        if score > best_score:
            best, best_score = (name, app_id), score
    return best if best_score >= 0.65 else None   # 0.65: "Spotifai" (Whisper) sigue siendo Spotify


def _windows():
    """Ventanas visibles con título: [(hwnd, título, proceso)]."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd):
            buf = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, buf, 512)
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                proc = psutil.Process(pid.value).name().lower().removesuffix(".exe")
            except psutil.Error:
                proc = ""
            found.append((hwnd, buf.value, proc))
        return True

    user32.EnumWindows(each, 0)
    return found


def windows_of(spoken):
    """Ventanas del programa nombrado: por nombre de proceso o por título."""
    want = _target(spoken)
    app = find_app(spoken)
    names = {want} | ({_norm(app[0])} if app else set())
    hits = []
    for hwnd, title, proc in _windows():
        if proc in PROTECTED:
            continue
        t = _norm(title)
        if any(n and (n == proc or n.replace(" ", "") == proc or t == n or t.endswith(" - " + n)
                      or re.search(rf"\b{re.escape(n)}\b", proc)) for n in names):
            hits.append((hwnd, title, proc))
    return hits


def open_app(spoken):
    app = find_app(spoken)
    if not app:
        log.info(f"No encontré {spoken!r} para abrir")
        return f"No encontré {_target(spoken)} en tus programas."
    name, app_id = app
    subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"])
    log.info(f"Abrí {name} ({app_id})")
    return f"Abriendo {name}."


def close_app(spoken):
    hits = windows_of(spoken)
    if not hits:
        app = find_app(spoken)
        if app and any(p in _norm(app[0]).replace(" ", "") for p in PROTECTED | {"terminal"}):
            return "Eso no lo cierro: ahí corro yo."
        return f"No hay ninguna ventana de {_target(spoken)} abierta."
    # Cerrar puede perder trabajo: primero se pregunta (función 13)
    app = find_app(spoken)
    name = app[0] if app else _target(spoken)
    extra = f" Tiene {len(hits)} ventanas abiertas." if len(hits) > 1 else ""
    return confirm.ask(f"¿Cierro {name}?{extra}", lambda: _close(hits, spoken))


def _close(hits, spoken):
    for hwnd, _, _ in hits:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    for _ in range(15):   # hasta 1.5 s, pero contesta apenas se cierra
        time.sleep(0.1)
        left = [h for h in hits if user32.IsWindow(h[0]) and user32.IsWindowVisible(h[0])]
        if not left:
            break
    log.info(f"Cerré {len(hits) - len(left)} de {len(hits)} ventanas de {spoken!r}: {[h[1] for h in hits]}")
    if left:
        return f"Le pedí que se cierre, pero sigue abierto. Capaz te pregunta si querés guardar."
    return "Listo, cerrado."


def handle(text):
    """Si es "abrí X" o "cerrá X", lo hace y devuelve (respuesta, None). Si no, (None, None)."""
    text = text.strip()
    if m := OPEN.match(text):
        return open_app(m.group(1)), None
    if m := CLOSE.match(text):
        return close_app(m.group(1)), None
    return None, None


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    preload()
    print(handle(" ".join(sys.argv[1:]) or "Abrí la calculadora")[0])
