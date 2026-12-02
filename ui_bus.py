"""Canal de Her hacia la pantalla (nivel 5): mensajes UDP sueltos a ui.py, en la misma PC.
Mandar no espera nada ni falla nunca: si la pantalla no está abierta, el mensaje se pierde y Her sigue
igual (la charla no depende de la parte visual). Cuesta ~0.05 ms por mensaje."""
import json
import socket
import subprocess
import sys
from pathlib import Path

PORT = 47811
_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def send(kind, **data):
    try:
        _sock.sendto(json.dumps({"k": kind, **data}).encode(), ("127.0.0.1", PORT))
    except OSError:
        pass


def launch():
    """Abre ui.py en otro proceso (sin consola) si no está abierto ya."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.bind(("127.0.0.1", PORT))   # si se puede, nadie lo está usando: la pantalla no está abierta
    except OSError:
        return False
    finally:
        probe.close()
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    subprocess.Popen([str(pythonw if pythonw.exists() else sys.executable), str(Path(__file__).with_name("ui.py"))],
                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
    return True


COMMAND_PORT = 47816   # al revés: lo que ale escribe en el HUD (paleta o buscador) hacia Her


def listen_commands(fn, say=None):
    """Hilo que recibe los pedidos escritos y llama fn(texto). Si el puerto está ocupado, no hace nada."""
    import threading
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind(("127.0.0.1", COMMAND_PORT))
    except OSError:
        return False

    def loop():
        while True:
            try:
                msg = json.loads(sock.recv(65536))
                text = msg.get("text", "").strip()
            except (ValueError, OSError, AttributeError):
                continue
            if text and msg.get("say"):   # TRAER 41: una página (el ajedrez) le pide a Her que diga algo
                if say:
                    say(text[:300])
            elif text:
                fn(text[:500])
    threading.Thread(target=loop, daemon=True).start()
    return True


def send_say(text):
    try:
        _sock.sendto(json.dumps({"text": text, "say": True}).encode(), ("127.0.0.1", COMMAND_PORT))
    except OSError:
        pass


def send_command(text):
    try:
        _sock.sendto(json.dumps({"text": text}).encode(), ("127.0.0.1", COMMAND_PORT))
    except OSError:
        pass
