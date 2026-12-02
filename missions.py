"""TRAER 39 (del Jarvis viejo, in09-agent-orchestration): misiones de Claude Code en segundo plano.
"misión: investigá qué placa de video conviene por 300 dólares" / "mandá a Claude a resumir las novedades de Python 3.14"
→ te pregunta (usa cuota de Claude), y con tu "sí" lanza Claude Code de fondo. Seguís charlando con Her mientras tanto.
Cuando termina, te avisa con una frase; "¿qué encontró la misión?" te lee el resumen y lo completo queda en
her/misiones/<n>/resultado.md. "¿cómo van las misiones?" / "cancelá la misión".
Seguridad: trabaja solo dentro de su carpeta (puede leer, buscar en internet y escribir ahí; no corre comandos),
con un tope de turnos. Lo privado no se manda."""
import logging
import re
import subprocess
import threading
import time
from pathlib import Path

import confirm
import privacy

log = logging.getLogger("missions")

HOME = Path(__file__).parent / "misiones"
MODEL = "sonnet"
TOOLS = "Read Glob Grep WebSearch WebFetch Write Edit"
LAUNCH = re.compile(r"^(?:\w+,\s*)?(?:misi[oó]n\s*:\s*|mand[aá] a claude a\s+|(?:en segundo plano|de fondo)\s*,?\s*)(?P<task>.{8,})$", re.I)
STATUS = re.compile(r"\bc[oó]mo van? (?:las |la )?misi[oó]n(?:es)?\b|\bqu[eé] misiones hay\b", re.I)
RESULT = re.compile(r"\bqu[eé] (?:encontr[oó]|hizo|dijo) (?:la )?(?:[uú]ltima )?misi[oó]n\b|\bresultado de la misi[oó]n\b", re.I)
CANCEL = re.compile(r"\b(?:cancel[aá]|par[aá]|fren[aá]) (?:la )?misi[oó]n\b", re.I)
say = print   # her.py: la voz de Her para avisar cuando termina
_running = {}   # n -> {"proc", "task", "start", "dir"}


def _next_n():
    HOME.mkdir(exist_ok=True)
    nums = [int(p.name) for p in HOME.iterdir() if p.name.isdigit()]
    return max(nums, default=0) + 1


def _short(text, n=60):
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def launch(task, cmd=None):
    n = _next_n()
    folder = HOME / str(n)
    folder.mkdir()
    (folder / "tarea.txt").write_text(task, encoding="utf-8")
    prompt = (f"{task}\n\nTrabajá solo en esta carpeta. Al final, escribí un resumen claro en castellano rioplatense "
              f"(lo va a leer una voz en voz alta: sin markdown, sin tablas, frases cortas). Si generás archivos, decí cuáles.")
    cmd = cmd or ["claude", "-p", prompt, "--model", MODEL, "--permission-mode", "acceptEdits", "--allowedTools", TOOLS,
                  "--max-turns", "25", "--strict-mcp-config", "--setting-sources", ""]
    proc = subprocess.Popen(cmd, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                            creationflags=subprocess.CREATE_NO_WINDOW)
    _running[n] = {"proc": proc, "task": task, "start": time.time(), "dir": folder}
    threading.Thread(target=_wait, args=(n,), daemon=True).start()
    log.info(f"Misión {n} lanzada")
    return n


def _wait(n):
    m = _running[n]
    out, err = m["proc"].communicate()
    mins = (time.time() - m["start"]) / 60
    ok = m["proc"].returncode == 0 and out.strip()
    (m["dir"] / "resultado.md").write_text(out.strip() if ok else f"(falló)\n{err[-2000:]}", encoding="utf-8")
    _running.pop(n, None)
    if m.get("cancelled"):
        return
    log.info(f"Misión {n} terminó ({'bien' if ok else 'mal'}, {mins:.1f} min)")
    first = re.split(r"(?<=[.!?])\s", out.strip(), 1)[0] if ok else ""
    say(f"Terminó la misión de {_short(m['task'], 40).rstrip('.…')}. {first} Si querés, te leo el resto." if ok
        else f"La misión de {_short(m['task'], 40)} falló. Quedó anotado en su carpeta.")


def last_result():
    if not HOME.exists():
        return None
    done = sorted((p for p in HOME.iterdir() if (p / "resultado.md").exists()), key=lambda p: int(p.name))
    return done[-1] if done else None


def handle(text):
    t = text.strip(" ¡¿")
    if CANCEL.search(t):
        if not _running:
            return "No hay ninguna misión andando.", None
        n = max(_running)
        _running[n]["cancelled"] = True
        _running[n]["proc"].kill()   # es un proceso de Her
        return f"Cancelé la misión de {_short(_running.get(n, {}).get('task', 'antes'), 40)}.", None
    if STATUS.search(t):
        if not _running:
            last = last_result()
            return ("No hay misiones andando." + (" La última ya terminó: decime «¿qué encontró la misión?»." if last else "")), None
        return "Andando: " + "; ".join(f"{_short(m['task'], 40)} (hace {int((time.time() - m['start']) / 60)} min)"
                                       for m in _running.values()) + ".", None
    if RESULT.search(t):
        last = last_result()
        if not last:
            return "Todavía no terminó ninguna misión.", None
        res = (last / "resultado.md").read_text(encoding="utf-8")
        return _short(res.replace("\n", " "), 700), None
    if m := LAUNCH.match(t):
        task = m.group("task").strip()
        if privacy.is_private(task):
            return "Eso parece privado: no se lo mando a Claude.", None
        if len(_running) >= 2:
            return "Ya hay dos misiones andando; esperá que termine alguna.", None

        def go():
            launch(task)
            return "Listo, la mandé. Seguimos charlando y te aviso cuando termine."
        return confirm.ask(f"¿Mando a Claude de fondo a: {_short(task, 80)}? Usa cuota de Claude.", go), None
    return None, None
