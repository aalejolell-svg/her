"""TRAER 40 (del Jarvis viejo): ventiladores y refrigeración, solo lectura (nunca cambia velocidades).
"¿cómo están los ventiladores?" / "¿está bien refrigerada la compu?" / "¿por qué suena tanto la compu?"
→ ventilador, temperatura y consumo de la placa (nvidia-smi), y si está abierto LibreHardwareMonitor, también
el procesador y los ventiladores del gabinete (lo lee de su WMI)."""
import json
import re
import subprocess

FANS = re.compile(r"\bventilador(es)?\b|\bcoolers?\b|\brefrigera(da|ci[oó]n)\b|\bpor qu[eé] (suena|hace ruido|zumba)\b|"
                  r"\bsuena (mucho|tanto|fuerte) la (compu|pc)\b", re.I)
SMI = ["nvidia-smi", "--query-gpu=fan.speed,temperature.gpu,power.draw,power.limit,utilization.gpu", "--format=csv,noheader,nounits"]
LHM = ("Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor -ErrorAction Stop | "
       "Where-Object { $_.SensorType -in 'Fan','Temperature' } | Select-Object SensorType,Name,Value | ConvertTo-Json -Compress")


def gpu():
    out = subprocess.run(SMI, capture_output=True, text=True, timeout=3, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    fan, temp, power, limit, util = [x.strip() for x in out.strip().splitlines()[0].split(",")]
    num = lambda x: float(x) if x.replace(".", "", 1).isdigit() else None
    return {"fan": num(fan), "temp": num(temp), "power": num(power), "limit": num(limit), "util": num(util)}


def lhm():
    """Sensores de LibreHardwareMonitor si está abierto; si no, None."""
    import psutil
    if not any((p.info["name"] or "").lower().startswith("librehardwaremonitor") for p in psutil.process_iter(["name"])):
        return None   # no abrir PowerShell al pedo (~400 ms)
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", LHM], capture_output=True, text=True, timeout=4,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
        data = json.loads(out) if out else None
    except Exception:
        return None
    return [data] if isinstance(data, dict) else data


def report(g, sensors=None):
    parts = []
    if g["fan"] == 0:
        parts.append(f"El ventilador de la placa está quieto: está fresca ({g['temp']:.0f} grados) y para no hacer ruido")
    elif g["fan"] is not None:
        parts.append(f"El ventilador de la placa va al {g['fan']:.0f} %, con la placa a {g['temp']:.0f} grados")
    if g["power"] is not None:
        parts.append(f"consume {g['power']:.0f} watts" + (f" de {g['limit']:.0f}" if g["limit"] else ""))
    out = ", ".join(parts) + "."
    if sensors:
        fans = [s for s in sensors if s["SensorType"] == "Fan" and s["Value"]]
        cpu = [s for s in sensors if s["SensorType"] == "Temperature" and re.search(r"package|tctl|core \(tctl", s["Name"], re.I)]
        if cpu:
            out += f" El procesador está a {cpu[0]['Value']:.0f} grados."
        if fans:
            out += " Ventiladores: " + ", ".join(f"{s['Name']} a {s['Value']:.0f} rpm" for s in fans[:4]) + "."
    else:
        out += " Los del gabinete y el procesador los veo si abrís LibreHardwareMonitor."
    hot = g["temp"] is not None and g["temp"] >= 83
    loud = g["fan"] is not None and g["fan"] >= 70
    if hot:
        out += " Ojo: está caliente; fijate que entre aire al gabinete."
    elif loud and g["util"] is not None and g["util"] >= 60:
        out += f" Suena porque la placa está trabajando al {g['util']:.0f} %."
    elif not hot:
        out += " Todo bien de temperatura."
    return out


def handle(text):
    if not FANS.search(text):
        return None, None
    try:
        g = gpu()
    except Exception:
        return "No pude leer los ventiladores ahora.", None
    return report(g, lhm()), None
