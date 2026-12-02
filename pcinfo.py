"""TRAER 15 (del Jarvis viejo, system.info + DriveSpaceReader): datos del equipo.
"¿cuánto espacio me queda?" / "¿cuánto disco libre tengo?" → libre en cada disco.
"¿hace cuánto está prendida la compu?" → tiempo encendida.
"¿qué Windows tengo?" / "¿qué compu tengo?" → versión de Windows, procesador, RAM y placa de video."""
import ctypes
import logging
import platform
import re
import subprocess
import time
import winreg

import psutil

log = logging.getLogger("pcinfo")

DISK = re.compile(r"\bcu[aá]nto (espacio|disco|lugar)( libre)?( me queda| tengo| hay| queda)?\b|\bespacio (libre|en (el )?disco)\b|"
                  r"\bc[oó]mo (est[aá]|ando de) (el )?disco\b", re.I)
UPTIME = re.compile(r"\bhace cu[aá]nto (est[aá]|que est[aá]) (prendida|encendida|andando)\b|\bcu[aá]nto (hace|tiempo lleva) (que est[aá] )?(prendida|encendida)\b", re.I)
SPECS = re.compile(r"\bqu[eé] (windows|versi[oó]n de windows|compu|pc|placa de video|procesador|m[aá]quina) tengo\b|"
                   r"\b(specs|caracter[ií]sticas) de (la|mi) (compu|pc)\b", re.I)


def _gb(n):
    v = n / 2**30
    return (f"{v:.0f}" if v >= 10 else f"{v:.1f}".replace(".", ",")) + " gigas"


def disks():
    out = []
    for p in psutil.disk_partitions(all=False):
        if "cdrom" in p.opts or not p.fstype:
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except OSError:
            continue
        out.append((p.mountpoint.rstrip("\\"), u.free, u.total, u.percent))
    return out


def disk_text():
    ds = disks()
    parts = [f"en {m} te quedan {_gb(free)} de {_gb(total)}" for m, free, total, _ in ds]
    low = [m for m, free, total, pct in ds if pct >= 90 or free < 15 * 2**30]
    out = "Espacio: " + "; ".join(parts) + "."
    if low:
        out += f" Ojo, {' y '.join(low)} {'está' if len(low) == 1 else 'están'} casi lleno{'s' if len(low) > 1 else ''}."
    return out


def uptime_text():
    s = int(time.time() - psutil.boot_time())
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    parts = ([f"{d} día{'s' if d > 1 else ''}"] if d else []) + ([f"{h} hora{'s' if h != 1 else ''}"] if h else [])
    parts += [f"{m} minuto{'s' if m != 1 else ''}"] if not d else []
    out = "La compu está prendida hace " + " y ".join(parts or ["menos de un minuto"]) + "."
    if d >= 3:
        out += " Un reinicio no le vendría mal."
    return out


def _windows():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
        build = int(winreg.QueryValueEx(k, "CurrentBuildNumber")[0])
        edition = winreg.QueryValueEx(k, "EditionID")[0]
        display = winreg.QueryValueEx(k, "DisplayVersion")[0]
    name = "Windows 11" if build >= 22000 else "Windows 10"
    return f"{name} {'Pro' if 'Professional' in edition else edition} {display}"


def _cpu():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
        return re.sub(r"\s+", " ", winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()


def _gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True,
                             timeout=5, creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
        return out.splitlines()[0] if out else None
    except (OSError, subprocess.SubprocessError):
        return None


def specs_text():
    ram = round(psutil.virtual_memory().total / 2**30)
    gpu = _gpu()
    return (f"Tenés {_windows()}, un {_cpu()}, {ram} gigas de RAM" + (f" y una {gpu}" if gpu else "") + ".")


def handle(text):
    if DISK.search(text) and re.search(r"disco|compu|pc|espacio|lugar libre|me queda", text, re.I) \
            and not re.search(r"\ben (la|el|mi) (?!disco|compu|pc)", text, re.I):
        return disk_text(), None
    if UPTIME.search(text):
        return uptime_text(), None
    if SPECS.search(text):
        return specs_text(), None
    return None, None
