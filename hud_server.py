"""Pantalla del monitor izquierdo: el HUD del Jarvis viejo (hud/dist, armado desde jarvis2.0/packages/hud-scene)
servido en 127.0.0.1 y abierto en una ventana común de Edge en modo aplicación.
De la configuración de ventanas del viejo no se copió nada: no es transparente, no queda siempre encima
y no deja pasar el mouse. Es una ventana más: si abrís algo en ese monitor, lo tapa.
Los mensajes de Her llegan por /events (Server-Sent Events) y hud/main.ts los traduce al contrato del viejo."""
import ctypes
import ctypes.wintypes as wt
import json
import logging
import mimetypes
import os
import queue
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

log = logging.getLogger("hud")

PORT = 47812
ROOT = Path(__file__).with_name("hud") / "dist"
PROFILE = Path(__file__).with_name(".hud-profile")   # perfil propio de Edge: no toca el tuyo
TITLE = "Her — núcleo"
EDGE = [Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe"]
SKIP = {"her_level", "mic_level"}   # se mandan igual, pero no se guardan para quien se conecta tarde

_clients = []
_lock = threading.Lock()
_recent = []   # los últimos mensajes con estado (para que la página, si recarga, sepa dónde está)
stats = {}     # lo que informa la página: fps y ms por cuadro del núcleo


def publish(msg):
    data = json.dumps(msg, ensure_ascii=False)
    with _lock:
        if msg.get("k") not in SKIP:
            _recent.append(data)
            del _recent[:-20]
        for q in list(_clients):
            q.put(data)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.path == "/stats":
            try:
                stats.update(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            except ValueError:
                pass
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/events":
            return self.events()
        file = (ROOT / (path.lstrip("/") or "index.html")).resolve()
        if ROOT.resolve() not in file.parents or not file.is_file():
            self.send_error(404)
            return
        body = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(file.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        q = queue.Queue()
        with _lock:
            for data in _recent:
                q.put(data)
            _clients.append(q)
        try:
            while True:
                try:
                    data = q.get(timeout=15)
                    self.wfile.write(f"data: {data}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": .\n\n")   # mantiene viva la conexión
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with _lock:
                _clients.remove(q)


def serve():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def open_window(x, y, w, h):
    """Edge en modo aplicación, a pantalla completa en el monitor dado. Devuelve el proceso (o None)."""
    exe = next((p for p in EDGE if p.is_file()), None)
    if not exe:
        log.warning("No encontré Edge: el núcleo no se va a ver")
        return None
    PROFILE.mkdir(exist_ok=True)
    args = [str(exe), f"--app=http://127.0.0.1:{PORT}/", f"--user-data-dir={PROFILE}",
            f"--window-position={x},{y}", f"--window-size={w},{h}", "--start-fullscreen",
            "--no-first-run", "--no-default-browser-check", "--disable-features=Translate",
            "--autoplay-policy=no-user-gesture-required"]
    return subprocess.Popen(args, creationflags=subprocess.CREATE_NO_WINDOW)


user32 = ctypes.windll.user32


def find_window():
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def each(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.startswith(TITLE):
                found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    return found[0] if found else None


def is_shown():
    hwnd = find_window()
    return bool(hwnd) and not user32.IsIconic(hwnd)


def show(on):
    hwnd = find_window()
    if hwnd:
        user32.ShowWindow(hwnd, 9 if on else 6)   # SW_RESTORE / SW_MINIMIZE (nunca "siempre encima")


def close(proc):
    hwnd = find_window()
    if hwnd:
        user32.PostMessageW(hwnd, 0x10, 0, 0)   # WM_CLOSE a nuestra propia ventana
    if proc and proc.poll() is None:
        try:
            proc.wait(3)
        except subprocess.TimeoutExpired:
            proc.terminate()
