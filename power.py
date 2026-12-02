"""TRAER 12 (del Jarvis viejo, system.power): apagar, reiniciar, suspender y bloquear la PC por voz.
Siempre pregunta antes ("¿Apago la compu?") y espera tu "sí". Apagar y reiniciar dan 30 segundos;
"cancelá el apagado" lo frena."""
import ctypes
import logging
import re
import subprocess

import confirm

log = logging.getLogger("power")

PC = r"(?:la )?(?:pc|compu|computadora|m[aá]quina|notebook|equipo)"
ACTIONS = [
    ("shutdown", re.compile(rf"^(?:\w+,\s*)?(apag[aá](?:me)?|apagar) {PC}[.!]*$", re.I), "¿Apago la compu? Te doy 30 segundos.",
     "Apago en 30 segundos. Si te arrepentís, decime «cancelá el apagado»."),
    ("restart", re.compile(rf"^(?:\w+,\s*)?(reinici[aá](?:me)?|reiniciar) {PC}[.!]*$", re.I), "¿Reinicio la compu? Te doy 30 segundos.",
     "Reinicio en 30 segundos. Si te arrepentís, decime «cancelá el apagado»."),
    ("sleep", re.compile(rf"^(?:\w+,\s*)?(suspend[eé](?:me)?|suspender|pon[eé] a dormir|mand[aá] a dormir) {PC}[.!]*$", re.I),
     "¿Suspendo la compu?", "Suspendo. Hasta ahora."),
    ("lock", re.compile(rf"^(?:\w+,\s*)?(bloque[aá](?:me)?|bloquear) {PC}[.!]*$|^(?:\w+,\s*)?bloque[aá] la (pantalla|sesi[oó]n)[.!]*$", re.I),
     "¿Bloqueo la compu?", "Listo, bloqueada."),
]
CANCEL = re.compile(r"\b(cancel[aá]|fren[aá]|par[aá]) (el )?(apagado|reinicio)\b|\bno (la )?apagues\b", re.I)


def run(kind):
    log.info(f"Energía: {kind}")
    flags = subprocess.CREATE_NO_WINDOW
    if kind == "shutdown":
        subprocess.run(["shutdown", "/s", "/t", "30"], creationflags=flags)
    elif kind == "restart":
        subprocess.run(["shutdown", "/r", "/t", "30"], creationflags=flags)
    elif kind == "sleep":
        ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
    elif kind == "lock":
        ctypes.windll.user32.LockWorkStation()


def handle(text):
    t = text.strip(" ¡¿")
    if CANCEL.search(t):
        r = subprocess.run(["shutdown", "/a"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return ("Listo, cancelé el apagado." if r.returncode == 0 else "No había ningún apagado en curso."), None
    for kind, rx, question, done in ACTIONS:
        if rx.match(t):
            def act(kind=kind, done=done):
                if kind in ("sleep", "lock"):
                    return done, (lambda: run(kind))   # después de decirlo
                run(kind)
                return done
            return confirm.ask(question, act), None
    return None, None
