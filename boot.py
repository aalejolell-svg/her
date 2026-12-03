"""Catálogo 302-308: arranque y restauración.

De la compu (solo mira; lee el registro de eventos de Windows):
- "¿cuánto tardó en arrancar la compu?" → desde que prendió hasta tu inicio de sesión.
- "¿por qué se apagó la compu?" / "¿cómo se apagó la última vez?" → apagado normal, reinicio (y qué programa lo pidió)
  o corte de golpe (luz, cuelgue).
- "¿se colgó la compu este mes?" / "¿hubo apagones?" → apagados inesperados de los últimos 30 días.
- "¿tengo un reinicio pendiente?" → si Windows Update (u otra instalación) espera un reinicio.
- "abrí los puntos de restauración" → Protección del sistema de Windows (crearlos y usarlos pide administrador: lo hacés vos).
De Her:
- Si la última vez Her se cerró de golpe (un error o un cuelgue; cerrar la ventana o apagar la compu cuenta como bien), al arrancar te lo dice, con el error si lo
  hubo, y sigue donde estaba (recordatorios, timers y charla se guardan solos en her.db).
- "¿te cerraste bien la última vez?" / "¿cuándo arrancaste?".
(Qué programas arrancan con Windows: catálogo TRAER 14; Her al iniciar Windows: accesos.py; respaldo de datos: 130.)"""
import atexit
import json
import logging
import os
import re
import subprocess
import threading
import time
import winreg
from datetime import datetime, timedelta
from pathlib import Path

log = logging.getLogger("boot")
HB = Path(__file__).with_name("her_running.json")
LOG = Path(__file__).with_name("her.log")

BOOT_TIME = re.compile(r"\bcu[aá]nto (?:tard[oó]|tarda) (?:en )?(?:arrancar|prender|iniciar|bootear) (?:la )?(?:compu|pc|computadora|m[aá]quina|windows)\b", re.I)
WHY_OFF = re.compile(r"\b(?:por qu[eé]|c[oó]mo) se (?:apag[oó]|reinici[oó]) (?:la )?(?:compu|pc|computadora|m[aá]quina)\b|"
                     r"\bc[oó]mo se apag[oó] (?:la compu )?la [uú]ltima vez\b", re.I)
CRASHES = re.compile(r"\bse (?:colg[oó]|tild[oó]|apag[oó] de golpe|cort[oó]) (?:la )?(?:compu|pc|computadora)(?: este mes| [uú]ltimamente)?\b|"
                     r"\bhubo (?:apagones|cortes de luz|apagados (?:raros|inesperados))\b", re.I)
PENDING = re.compile(r"\b(?:tengo|hay) (?:un )?reinicio pendiente\b|\b(?:tengo|hay) que reiniciar (?:la compu|windows)\b|\bwindows (?:me )?pide reiniciar\b", re.I)
RESTORE = re.compile(r"\babr[ií](?:me)? (?:los )?puntos? de restauraci[oó]n\b|\bprotecci[oó]n del sistema\b", re.I)
HER_OK = re.compile(r"\bte cerraste bien\b|\bc[oó]mo te cerraste\b|\bcu[aá]ndo arrancaste\b|\bhace cu[aá]nto (?:est[aá]s|que est[aá]s) (?:prendida|andando)\b", re.I)

state = {"started": time.time(), "previous": None}


def _ps(cmd, timeout=20):
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                          "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + cmd],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return out.stdout.strip()


def _when(dt):
    days = (datetime.now().date() - dt.date()).days
    d = "hoy" if days == 0 else "ayer" if days == 1 else f"el {dt.day}/{dt.month}"
    return f"{d} a las {dt:%H:%M}"


def boot_seconds():
    out = _ps("$b = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-General'; Id=12} -MaxEvents 1).TimeCreated; "
              "$l = Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Winlogon'; Id=7001; StartTime=$b} -MaxEvents 5 "
              "-ErrorAction SilentlyContinue | Sort-Object TimeCreated | Select-Object -First 1; "
              "if ($l) { '{0}|{1}' -f $b.ToString('s'), [int]($l.TimeCreated - $b).TotalSeconds } else { $b.ToString('s') + '|' }")
    if "|" not in out:
        return None, None
    b, s = out.split("|", 1)
    return datetime.fromisoformat(b), (int(s) if s.strip().isdigit() else None)


def last_shutdown():
    """(cuándo, tipo, programa, motivo) del último apagado pedido, y si después hubo uno de golpe."""
    out = _ps("$e = Get-WinEvent -FilterHashtable @{LogName='System'; Id=1074,6008,41} -MaxEvents 1 -ErrorAction SilentlyContinue; "
              "if ($e) { $p = $e.Properties | ForEach-Object { [string]$_.Value }; "
              "'{0}|{1}|{2}' -f $e.Id, $e.TimeCreated.ToString('s'), ($p -join '¦') }")
    if not out:
        return None
    eid, when, props = out.split("|", 2)
    p = props.split("¦")
    return int(eid), datetime.fromisoformat(when), p


def unexpected(days=30):
    """Momentos en que la compu se cortó sin apagarse (evento 6008: trae la hora del corte, no la del arranque siguiente)."""
    out = _ps(f"Get-WinEvent -FilterHashtable @{{LogName='System'; Id=6008; StartTime=(Get-Date).AddDays(-{days})}} -ErrorAction SilentlyContinue | "
              "ForEach-Object { '{0}|{1}|{2}' -f $_.Properties[0].Value, $_.Properties[1].Value, $_.TimeCreated.ToString('s') }")
    times = []
    for line in out.splitlines():
        hm, dmy, seen = (re.sub(r"[^\d:/|T-]", "", x) for x in line.split("|", 2))
        try:
            times.append(datetime.strptime(f"{dmy} {hm}", "%d/%m/%Y %H:%M:%S"))
        except ValueError:
            try:
                times.append(datetime.fromisoformat(seen))
            except ValueError:
                pass
    return sorted(set(times))


def reboot_pending():
    keys = [(r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired", "Windows Update"),
            (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending", "una actualización de Windows")]
    for k, who in keys:
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, k))
            return who
        except OSError:
            pass
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager") as k:
            v, _ = winreg.QueryValueEx(k, "PendingFileRenameOperations")
            if v:
                return "una instalación o desinstalación"
    except OSError:
        pass
    return None


# ── Her: ¿se cerró bien la última vez? ─────────────────────────────────────────
def _alive(pid):
    import psutil
    try:
        return psutil.Process(pid).name().lower().startswith("python")
    except Exception:
        return False


def _last_error(since):
    """La última línea de error de her.log después de `since` (epoch)."""
    if not LOG.exists():
        return None
    try:
        with open(LOG, "rb") as f:
            f.seek(max(0, LOG.stat().st_size - 400_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
        if m and datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").timestamp() < since:
            break
        if re.search(r"\b(?:ERROR|CRITICAL|Traceback)\b|Error:", line):
            return re.sub(r"^\S+ \S+ \| \S+ \| ", "", line).strip()[:160]
    return None


def check_previous():
    """Llamar al arrancar, antes de start(). Devuelve un aviso para decir, o None."""
    if not HB.exists():
        state["previous"] = "ok"
        return None
    try:
        hb = json.loads(HB.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hb = {}
    if hb.get("pid") and hb["pid"] != os.getpid() and _alive(hb["pid"]):
        return None   # hay otra Her andando (accesos.py ya evita la doble copia)
    seen = datetime.fromtimestamp(hb.get("seen", time.time()))
    state["previous"] = seen
    off = None
    try:
        b, _ = boot_seconds()
        off = b and b > seen   # la compu se reinició después: no fue culpa mía
    except Exception:
        pass
    err = _last_error(hb.get("start", 0))
    if off:
        return None if not err else f"La última vez me cerré con un error ({err}); ya volví."
    return (f"La última vez me cerré de golpe ({_when(seen)})" + (f", por un error: {err}" if err else "") +
            ". Ya estoy de vuelta; los recordatorios y la charla siguen como estaban.")


def _beat():
    data = {"pid": os.getpid(), "start": state["started"], "seen": time.time()}
    tmp = HB.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, HB)


def clean_exit():
    try:
        HB.unlink(missing_ok=True)
    except OSError:
        pass


_handler = None


def _console_close():
    """Cerrar la ventana de la consola, cerrar sesión o apagar la compu también es cerrarse bien."""
    import ctypes
    global _handler
    HANDLER = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_ulong)

    def on_event(kind):
        if kind in (0, 1, 2, 5, 6):   # Ctrl+C, Ctrl+Break, cerrar ventana, cerrar sesión, apagar
            clean_exit()
        return 0   # que siga el manejo normal
    _handler = HANDLER(on_event)
    try:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_handler, True)
    except Exception:
        pass


def start():
    _beat()
    atexit.register(clean_exit)
    _console_close()

    def loop():
        while True:
            time.sleep(30)
            try:
                _beat()
            except OSError:
                pass
    threading.Thread(target=loop, daemon=True, name="heartbeat").start()


def _open(args):
    subprocess.Popen(args)


def _dur(s):
    return f"{s} segundos" if s < 90 else f"{s // 60} minutos y {s % 60} segundos"


def handle(text):
    t = text.strip(" ¡¿?")
    if BOOT_TIME.search(t):
        b, s = boot_seconds()
        if not b:
            return "No pude leer cuándo arrancó la compu.", None
        return (f"Prendiste la compu {_when(b)}" + (f" y tardó {_dur(s)} en llegar a tu sesión" if s is not None else "") +
                (". Está bien." if s is not None and s < 60 else ". Es bastante: decime «¿qué arranca con Windows?» y vemos qué sacar." if s else ".")), None
    if WHY_OFF.search(t):
        r = last_shutdown()
        if not r:
            return "No encontré registro del último apagado.", None
        eid, when, p = r
        if eid in (41, 6008):
            return f"La última vez ({_when(when)}) se apagó de golpe, sin cerrar Windows: un corte de luz, un cuelgue o el botón apretado.", None
        kind = "se reinició" if p[4:5] and re.search(r"reinic|restart", p[4], re.I) else "se apagó"
        prog = Path(re.sub(r"\s*\(.*\)$", "", p[0])).stem if p else ""
        who = {"StartMenuExperienceHost": "desde el menú Inicio", "winlogon": "desde la pantalla de Windows (apagado normal)",
               "TrustedInstaller": "por una actualización", "MoUsoCoreWorker": "por Windows Update", "shutdown": "con el comando de apagado"}
        how = next((v for k, v in who.items() if k.lower() in prog.lower()), f"lo pidió {prog}" if prog else "")
        return f"La última vez ({_when(when)}) {kind} normal, {how}.", None
    if CRASHES.search(t):
        ts = unexpected()
        if not ts:
            return "No: en los últimos 30 días la compu siempre se apagó bien.", None
        return (f"Sí, {len(ts)} {'vez' if len(ts) == 1 else 'veces'} en los últimos 30 días se apagó de golpe: " +
                ", ".join(_when(x) for x in ts[-4:]) + ". Si no fue un corte de luz, puede ser temperatura o la fuente."), None
    if PENDING.search(t):
        who = reboot_pending()
        return (f"Sí, {who} está esperando un reinicio. Hacelo cuando te quede cómodo." if who else "No, no hay ningún reinicio pendiente."), None
    if RESTORE.search(t):
        _open(["SystemPropertiesProtection.exe"])
        return "Te abrí Protección del sistema: ahí creás un punto de restauración o volvés a uno (te va a pedir permiso de administrador).", None
    if HER_OK.search(t):
        up = time.time() - state["started"]
        since = f"Arranqué {_when(datetime.fromtimestamp(state['started']))}"
        prev = state["previous"]
        if prev in (None, "ok"):
            return since + ", y la vez anterior me cerré bien.", None
        return since + f". La vez anterior me cerré de golpe ({_when(prev)}).", None
    return None, None
