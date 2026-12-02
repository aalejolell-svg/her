"""Función 39: cómo está la compu (CPU, RAM, GPU, VRAM y temperaturas), con datos reales.
- Por voz: "¿cómo está la compu?", "¿qué temperatura tiene la placa?", "¿cuánta RAM estoy usando?".
- En pantalla: ui.py lo mide cada 2 s y lo manda al panel SISTEMA del HUD.
CPU y RAM salen de psutil; GPU, VRAM y temperatura de la placa, de nvidia-smi. La temperatura del
procesador Windows no la da sin un programa aparte (LibreHardwareMonitor): si no está, no se inventa."""
import logging
import re
import subprocess

import psutil

log = logging.getLogger("sysinfo")

ASK = re.compile(r"c[oó]mo (est[aá]|anda|va) (la (compu|pc|m[aá]quina)|el (sistema|equipo))|"
                 r"temperatura (de|tiene|del?) (la |el )?(compu|pc|placa|gpu|procesador|cpu)|cu[aá]nt[ao] (ram|memoria|cpu|procesador|gpu|placa)|"
                 r"(uso|consumo) de (la )?(cpu|ram|memoria|gpu|placa)|est[aá] (caliente|recalentada) la", re.I)
SMI = ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total",
       "--format=csv,noheader,nounits"]

psutil.cpu_percent(None)   # la primera lectura siempre da 0: arranca la cuenta
_gpu = {}
_watching = False


def _parse(line):
    gpu, temp, used, total = (float(x) for x in line.split(","))
    return {"gpu_pct": gpu, "vram_used_mb": round(used), "vram_total_mb": round(total), "temps_c": {"GPU": temp}}


def _gpu_once():
    try:
        out = subprocess.run(SMI, capture_output=True, text=True, timeout=2,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip().splitlines()[0]
        return _parse(out)
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as e:
        log.debug(f"nvidia-smi no respondió ({e})")
        return {}


def watch_gpu(every_ms=2000):
    """Un solo nvidia-smi que queda abierto y reporta cada `every_ms`. Abrirlo cada vez inicializa el driver
    y eso frenaba a Whisper (pasaba de ~0,2 s a 2-4 s)."""
    global _watching
    import threading
    try:
        proc = subprocess.Popen(SMI + [f"-lms={every_ms}"], stdout=subprocess.PIPE, text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        return None
    _watching = True

    def read():
        global _gpu, _watching
        for line in proc.stdout:
            try:
                _gpu = _parse(line)
            except ValueError:
                pass
        _watching = False
    threading.Thread(target=read, daemon=True).start()
    return proc


def sample(wait=None):
    """Una medición. Solo trae lo que de verdad pudo leer. `wait`: segundos para medir la CPU (por voz)."""
    vm = psutil.virtual_memory()
    m = {"cpu_pct": psutil.cpu_percent(wait), "ram_used_mb": round((vm.total - vm.available) / 2**20),
         "ram_total_mb": round(vm.total / 2**20)}
    gpu = _gpu if _watching else _gpu_once()
    if gpu:
        m.update(gpu)
    return m


def describe(m):
    parts = [f"El procesador va al {m['cpu_pct']:.0f} por ciento",
             f"la RAM en {m['ram_used_mb'] / 1024:.1f} de {m['ram_total_mb'] / 1024:.0f} gigas"]
    if "gpu_pct" in m:
        parts.append(f"la placa al {m['gpu_pct']:.0f} por ciento, a {m['temps_c']['GPU']:.0f} grados, "
                     f"con {m['vram_used_mb'] / 1024:.1f} de {m['vram_total_mb'] / 1024:.0f} gigas de video")
    text = ", ".join(parts[:-1]) + " y " + parts[-1] + "."
    hot = m.get("temps_c", {}).get("GPU", 0) >= 83
    busy = m["cpu_pct"] >= 90 or m["ram_used_mb"] / m["ram_total_mb"] >= 0.92
    if hot:
        text += " La placa está bastante caliente."
    elif busy:
        text += " Está bastante exigida."
    else:
        text += " Todo tranquilo."
    return _comma(text)


def _comma(text):
    """20.1 -> 20,1 (así lo lee bien la voz)."""
    return re.sub(r"(?<=\d)\.(?=\d)", ",", text)


def handle(text):
    if not ASK.search(text):
        return None, None
    answer = describe(sample(0.2))
    if re.search(r"temperatura|caliente", text, re.I) and re.search(r"procesador|cpu", text, re.I):
        answer += " La temperatura del procesador no la puedo leer: Windows no la da sin un programa aparte."
    return answer, None
