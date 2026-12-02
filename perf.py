"""TRAER 18 (del Jarvis viejo, PerformanceHistory + ResourceAlerts): historial de rendimiento y alertas.
Cada 30 s anota CPU y RAM (y la placa cada 2 min, con una sola consulta corta a nvidia-smi: no molesta a Whisper).
Guarda las últimas 24 h en memoria.
- "¿cómo anduvo la compu hoy?" / "¿cómo anduvo la compu la última hora?" → promedios y picos.
- Alertas habladas (una por tipo cada hora, nunca en no molestar): RAM arriba del 92 % por 2 minutos,
  procesador arriba del 95 % por 3 minutos, placa a 85 °C o más, o el disco C con menos de 10 gigas."""
import collections
import logging
import re
import threading
import time

import psutil

import sysinfo

log = logging.getLogger("perf")

EVERY_S = 30
GPU_EVERY_S = 120
ALERT_GAP_S = 3600
ASK = re.compile(r"\bc[oó]mo (anduvo|estuvo|vino) la (compu|pc|m[aá]quina)\b|\bhistorial de rendimiento\b|"
                 r"\brendimiento de (hoy|la [uú]ltima hora)\b", re.I)

history = collections.deque(maxlen=24 * 3600 // EVERY_S)   # (t, cpu, ram %, gpu °C o None)
_alerted = {}


def sample():
    vm = psutil.virtual_memory()
    return time.time(), psutil.cpu_percent(None), vm.percent


def check(now, quiet):
    """Lista de alertas para decir ahora (y anota cuándo se dijo cada una)."""
    out = []

    def recent(seconds):
        return [h for h in history if now - h[0] <= seconds]

    def once(kind, text):
        if now - _alerted.get(kind, 0) >= ALERT_GAP_S:
            _alerted[kind] = now
            out.append(text)

    ram = recent(120)
    if len(ram) >= 4 and all(h[2] >= 92 for h in ram):
        once("ram", f"Ojo, la memoria está al {ram[-1][2]:.0f} por ciento hace un par de minutos. Si algo anda lento, puedo decirte qué está consumiendo.")
    cpu = recent(180)
    if len(cpu) >= 6 and all(h[1] >= 95 for h in cpu):
        once("cpu", "El procesador está al máximo hace tres minutos.")
    temps = [h[3] for h in recent(300) if h[3] is not None]
    if temps and temps[-1] >= 85:
        once("gpu", f"La placa de video está a {temps[-1]:.0f} grados, bastante caliente.")
    try:
        free = psutil.disk_usage("C:\\").free
        if free < 10 * 2**30:
            once("disk", f"Te quedan solo {free / 2**30:.0f} gigas en el disco C.")
    except OSError:
        pass
    return [] if quiet() else out


def summary(seconds):
    now = time.time()
    rows = [h for h in history if now - h[0] <= seconds]
    if len(rows) < 2:
        return "Todavía no tengo suficientes datos: anoto cada 30 segundos desde que arranqué."
    cpu = [r[1] for r in rows]
    ram = [r[2] for r in rows]
    temps = [r[3] for r in rows if r[3] is not None]
    span = "la última hora" if seconds <= 3600 else "hoy"
    out = (f"En {span}, el procesador promedió {sum(cpu) / len(cpu):.0f} por ciento con picos de {max(cpu):.0f}, "
           f"y la memoria {sum(ram) / len(ram):.0f} por ciento, con un máximo de {max(ram):.0f}")
    if temps:
        out += f". La placa llegó a {max(temps):.0f} grados"
    return out + "."


def handle(text):
    if not ASK.search(text):
        return None, None
    return summary(3600 if re.search(r"[uú]ltima hora", text, re.I) else 24 * 3600), None


def start(say, quiet=lambda: False):
    def loop():
        psutil.cpu_percent(None)
        last_gpu, temp = 0.0, None
        while True:
            time.sleep(EVERY_S)
            try:
                t, cpu, ram = sample()
                if t - last_gpu >= GPU_EVERY_S:
                    last_gpu = t
                    g = sysinfo._gpu_once()
                    temp = (g or {}).get("temps_c", {}).get("GPU")
                history.append((t, cpu, ram, temp))
                for text in check(t, quiet):
                    log.info(f"Alerta: {text}")
                    say(text)
            except Exception as e:
                log.warning(f"Medición falló ({e})")
    threading.Thread(target=loop, daemon=True).start()
