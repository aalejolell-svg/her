"""TRAER 33 (del Jarvis viejo, PE-01 y PE-03).
- "¿Estás despierto?": de 1 a 5 de la mañana, si seguís usando la PC, Her lo comenta una vez por noche
  (con humor si el sarcasmo está alto; nunca en no molestar ni susurrando).
- Protocolo casa limpia: "protocolo casa limpia" / "cerrá todo y apagá la compu" → te dice qué va a cerrar y
  pregunta; con tu "sí" cierra cada programa de forma normal (nunca fuerza: si alguno pide guardar, queda abierto),
  y después pregunta si apaga."""
import ctypes
import logging
import random
import re
import threading
import time
from datetime import datetime

import apps
import confirm
import power
import presence
import sarcasm
import tone

log = logging.getLogger("nightly")
user32 = ctypes.windll.user32

CLEAN = re.compile(r"\bprotocolo (?:de )?casa limpia\b|\bdej[aá] (?:todo|la pc|la compu) list[oa] para apagar\b|"
                   r"\bcerr[aá] todo y apag[aá](?: la (?:pc|compu))?\b", re.I)
SKIP_TITLES = ("Her —", "Program Manager", "Configuración", "Settings", "Microsoft Text Input Application")
_said_night = [None]


def late_line(now, humor):
    hhmm = f"{now.hour}:{now.minute:02d}"
    if humor:
        return random.choice([f"Son las {hhmm}. ¿Estás despierto o es sonambulismo productivo?",
                              f"Las {hhmm}. Yo no duermo, pero vos sí deberías.",
                              f"{hhmm} y seguimos. Tu yo de mañana no te lo va a agradecer."])
    return f"Son las {hhmm}. Si mañana madrugás, quizás convenga ir cerrando."


def late_check(now, idle_s, say):
    night = now.date().isoformat()
    if not (1 <= now.hour < 5) or _said_night[0] == night or idle_s > 120:
        return False
    if presence.state != "awake" or tone.whisper:
        return False
    _said_night[0] = night
    say(late_line(now, sarcasm.level() >= 40))
    return True


def open_apps():
    """Ventanas de programas tuyos: [(hwnd, título, proceso)], sin Her, la consola ni Windows."""
    out = []
    for hwnd, title, proc in apps._windows():
        if proc in apps.PROTECTED or title.startswith(SKIP_TITLES) or user32.GetWindow(hwnd, 4):   # GW_OWNER: diálogos
            continue
        if proc in ("textinputhost", "applicationframehost", "shellexperiencehost", "searchhost", "startmenuexperiencehost"):
            continue
        out.append((hwnd, title, proc))
    return out


def _names(wins):
    seen = []
    for _, title, proc in wins:
        n = proc.capitalize() if proc else title
        if n not in seen:
            seen.append(n)
    return seen


def close_all(wins, wait_s=4):
    for hwnd, _, _ in wins:
        user32.PostMessageW(hwnd, 0x0010, 0, 0)   # WM_CLOSE: como apretar la X
    end = time.time() + wait_s
    while time.time() < end:
        left = [w for w in wins if user32.IsWindow(w[0]) and user32.IsWindowVisible(w[0])]
        if not left:
            break
        time.sleep(0.2)
    left = [w for w in wins if user32.IsWindow(w[0]) and user32.IsWindowVisible(w[0])]
    return [w for w in wins if w not in left], left


def handle(text):
    if not CLEAN.search(text):
        return None, None
    wins = open_apps()
    names = _names(wins)
    if not wins:
        return confirm.ask("No hay nada abierto. ¿Apago la compu?", lambda: power_off()), None

    def do():
        closed, left = close_all(wins)
        log.info(f"Casa limpia: cerré {len(closed)}, quedaron {len(left)}")
        if left:
            return (f"Cerré {', '.join(_names(closed)) or 'nada'}. Quedó abierto {', '.join(_names(left))}: "
                    f"seguro pregunta si guardás. Cuando esté, decime «apagá la compu».")
        return confirm.ask("Listo, cerré todo. ¿Apago la compu?", power_off)
    return confirm.ask(f"Voy a cerrar {', '.join(names[:6])}{' y más' if len(names) > 6 else ''}, sin forzar nada. ¿Dale?", do), None


def power_off():
    power.run("shutdown")
    return "Apago en 30 segundos. Si te arrepentís, decime «cancelá el apagado»."


def start(say, idle_seconds):
    def loop():
        while True:
            try:
                late_check(datetime.now(), idle_seconds(), say)
            except Exception as e:
                log.warning(f"Chequeo nocturno falló ({e})")
            time.sleep(60)
    threading.Thread(target=loop, daemon=True).start()
