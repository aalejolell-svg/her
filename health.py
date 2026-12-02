"""TRAER 16 (del Jarvis viejo, h2/sistema: services, updates, security, diagnose). Solo lectura.
"hacé un diagnóstico" / "¿está todo bien con Windows?" → antivirus, servicios caídos, salud del disco y reinicio pendiente.
"¿cómo está el antivirus?" → Defender.
"¿hay actualizaciones?" → busca en Windows Update (tarda ~20 s: Her avisa y contesta cuando termina).
No arregla ni instala nada: te dice qué ve."""
import json
import logging
import re
import subprocess
import threading

import tasks

log = logging.getLogger("health")

DIAG = re.compile(r"\bhac[eé](me)? un diagn[oó]stico\b|\best[aá] todo bien con (windows|la (pc|compu))\b|"
                  r"\bc[oó]mo est[aá] (la salud de )?windows\b|\brevis[aá] (la salud de )?(windows|la (pc|compu))\b", re.I)
AV = re.compile(r"\bc[oó]mo est[aá] el antivirus\b|\b(tengo|est[aá]) (el )?antivirus( prendido| activo)?\b|\bdefender\b.*\?", re.I)
UPDATES = re.compile(r"\bhay actualizaciones\b|\btengo (que )?actualiz|\bactualizaciones (pendientes|de windows)\b", re.I)
NORMAL_STOPPED = re.compile(r"^(edgeupdate|edgeupdatem|googleupdater|gupdate|sppsvc|mapsbroker|remoteregistry|"
                            r"trustedinstaller|wuauserv|bits|usosvc|tiledatamodelsvc|clr_optimization|"
                            r"gpsvc|cdpsvc|onesyncsvc|wbiosrvc|sysmain|sharedaccess)", re.I)
say = print   # her.py pone la voz de Her

PS_DIAG = r"""
$o = @{}
try { $m = Get-MpComputerStatus; $o.av = $m.AntivirusEnabled; $o.rt = $m.RealTimeProtectionEnabled; $o.sig = $m.AntivirusSignatureAge; $o.scan = $m.QuickScanAge } catch {}
$o.svc = @(Get-CimInstance Win32_Service -Filter "StartMode='Auto' AND State<>'Running'" | ForEach-Object { "$($_.Name)|$($_.DisplayName)" })
$o.disk = @(Get-PhysicalDisk | ForEach-Object { "$($_.FriendlyName)|$($_.HealthStatus)" })
$o.reboot = Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired'
$o | ConvertTo-Json -Compress
"""
PS_UPDATES = r"""
$u = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search("IsInstalled=0 and IsHidden=0").Updates
@($u | ForEach-Object { $_.Title }) | ConvertTo-Json -Compress
"""


def _ps(script, timeout):
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + script],
                         capture_output=True, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return json.loads(out.decode("utf-8") or "null")


def av_text(d):
    if d.get("av") is None:
        return "No pude leer el estado del antivirus."
    if not d.get("av") or not d.get("rt"):
        return "Ojo: la protección en tiempo real de Defender está apagada."
    out = "El antivirus está activo"
    sig = d.get("sig") or 0
    out += " y al día" if sig <= 2 else f", pero sus definiciones tienen {sig} días"
    return out + "."


def diag_text(d):
    parts = [av_text(d)]
    down = [s.split("|", 1)[1] for s in d.get("svc") or [] if not NORMAL_STOPPED.match(s)]
    parts.append(f"Hay servicios que deberían estar andando y no: {', '.join(down[:3])}." if down
                 else "Los servicios importantes están andando.")
    bad = [s.split("|")[0] for s in d.get("disk") or [] if not s.endswith("|Healthy")]
    parts.append(f"Ojo con el disco {', '.join(bad)}: Windows no lo ve sano." if bad else "Los discos están sanos.")
    if d.get("reboot"):
        parts.append("Hay un reinicio pendiente por actualizaciones.")
    return " ".join(parts)


def updates_text(titles):
    if titles is None:
        return "No pude consultar Windows Update."
    if isinstance(titles, str):
        titles = [titles]
    if not titles:
        return "Windows está al día, no hay actualizaciones pendientes."
    short = [re.sub(r"\s*[-(].*$", "", t).strip() for t in titles[:3]]
    return f"Hay {len(titles)} actualizaciones pendientes, por ejemplo: {'; '.join(short)}."


def _updates_later():
    t = tasks.start("Buscando actualizaciones de Windows", kind="system")
    try:
        text = updates_text(_ps(PS_UPDATES, 120))
        tasks.end(t, True)
    except Exception as e:
        log.warning(f"Windows Update falló ({e})")
        tasks.end(t, False, e)
        text = "No pude consultar Windows Update."
    say(text)


def handle(text):
    if UPDATES.search(text):
        threading.Thread(target=_updates_later, daemon=True).start()
        return "Me fijo en Windows Update; tarda unos segundos y te digo.", None
    if DIAG.search(text):
        return diag_text(_ps(PS_DIAG, 20) or {}), None
    if AV.search(text):
        return av_text(_ps(PS_DIAG, 20) or {}), None
    return None, None
