"""Catálogo 258: seguridad (solo lectura: nunca cambia nada de Defender ni del firewall).

- "¿la compu está segura?" / "¿cómo está la seguridad?" / "¿anda el antivirus?" → Defender (activado, protección en
  tiempo real, firmas al día, último análisis), firewall (los 3 perfiles) y amenazas detectadas en los últimos 30 días.
- Si algo está mal, dice qué y dónde arreglarlo (Seguridad de Windows), pero no lo toca.
"""
import json
import re
import subprocess
import threading
import time

ASK = re.compile(r"\b(?:la (?:compu|pc|computadora) est[aá] segura|c[oó]mo (?:est[aá]|anda) la seguridad|(?:anda|funciona|est[aá] (?:activado|prendido)) el antivirus|"
                 r"c[oó]mo (?:est[aá]|anda) el (?:antivirus|firewall|defender)|(?:revis[aá]|cheque[aá]) la seguridad|tengo (?:alg[uú]n )?virus)\b", re.I)

PS = r"""
$m = Get-MpComputerStatus
$f = Get-NetFirewallProfile | ForEach-Object { @{ n = "$($_.Name)"; on = [bool]$_.Enabled } }
$since = (Get-Date).AddDays(-30)
$t = @(Get-MpThreatDetection | Where-Object { $_.InitialDetectionTime -gt $since }).Count
$u = { param($d) if ($d) { [int]((Get-Date) - $d).TotalHours } else { -1 } }
@{ av = [bool]$m.AntivirusEnabled; rt = [bool]$m.RealTimeProtectionEnabled; sig = (& $u $m.AntivirusSignatureLastUpdated);
   quick = (& $u $m.QuickScanEndTime); full = (& $u $m.FullScanEndTime); fw = $f; threats = $t } | ConvertTo-Json -Compress -Depth 3
"""


def status():
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS], capture_output=True, text=True,
                         timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return json.loads(out.stdout)


def _ago(h):
    return "nunca" if h < 0 else "hace menos de una hora" if h < 1 else f"hace {h} hora{'s' if h != 1 else ''}" if h < 48 else f"hace {h // 24} días"


def describe(s):
    bad, good = [], []
    if not s["av"]:
        bad.append("el antivirus de Windows está apagado")
    elif not s["rt"]:
        bad.append("la protección en tiempo real está apagada")
    else:
        good.append("Defender activo con protección en tiempo real")
    if s["sig"] > 72 or s["sig"] < 0:
        bad.append(f"las definiciones de virus son viejas ({_ago(s['sig'])})")
    else:
        good.append(f"definiciones al día ({_ago(s['sig'])})")
    last = min([h for h in (s["quick"], s["full"]) if h >= 0], default=-1)
    if last < 0 or last > 24 * 14:
        bad.append(f"el último análisis fue {_ago(last)}")
    else:
        good.append(f"último análisis {_ago(last)}")
    fw = s["fw"] if isinstance(s["fw"], list) else [s["fw"]]
    off = [p["n"] for p in fw if not p["on"]]
    names = {"Domain": "dominio", "Private": "privada", "Public": "pública"}
    if off:
        bad.append("el firewall está apagado en la red " + " y ".join(names.get(n, n) for n in off))
    else:
        good.append("firewall prendido")
    if s["threats"]:
        bad.append(f"Defender detectó {s['threats']} amenaza{'s' if s['threats'] != 1 else ''} en el último mes (fijate si las puso en cuarentena)")
    else:
        good.append("ninguna amenaza en el último mes")
    if not bad:
        return "Todo en orden: " + ", ".join(good) + "."
    return ("Ojo: " + "; ".join(bad) + ". Se arregla en Seguridad de Windows; yo no lo toco." +
            (" Lo demás bien: " + ", ".join(good) + "." if good else ""))


cache = {"s": None, "at": 0.0}


def _refresh():
    try:
        cache.update(s=status(), at=time.time())
    except Exception:
        pass


def start():
    """Lee el estado al arrancar y cada 15 minutos, así la respuesta sale al instante (la consulta tarda ~2 s)."""
    def loop():
        while True:
            _refresh()
            time.sleep(900)
    threading.Thread(target=loop, daemon=True, name="security").start()


def handle(text):
    if not ASK.search(text):
        return None, None
    try:
        if not cache["s"] or time.time() - cache["at"] > 1800:
            _refresh()
        return describe(cache["s"]), None
    except Exception:
        return "No pude leer el estado de Seguridad de Windows. Abrilo desde Inicio para mirarlo.", None
