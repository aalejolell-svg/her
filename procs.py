"""TRAER 13 (del Jarvis viejo, system.process.list / close): procesos por voz.
"¿qué está consumiendo?" / "¿qué usa más memoria?" / "¿qué usa más procesador?" → los 3 que más gastan.
"forzá el cierre de Chrome" / "matá el proceso Discord" → para programas colgados; pregunta antes.
Nunca toca procesos de Windows ni los de Her."""
import logging
import re
import time

import psutil

import apps
import confirm

log = logging.getLogger("procs")

TOP = re.compile(r"\bqu[eé] (est[aá] consumiendo|est[aá] gastando)\b|"
                 r"\bqu[eé] (programa |proceso )?(usa|consume|gasta|come) (m[aá]s|tant[oa]) (memoria|ram|procesador|cpu)\b|"
                 r"\bqu[eé] (programa|proceso) (est[aá] )?(usa|consume|gasta|come|usando|consumiendo)\b|"
                 r"\bpor qu[eé] (anda|est[aá]) lenta? la (pc|compu)\b", re.I)
KILL = re.compile(r"^(?:\w+,\s*)?(?:forz[aá] (?:el )?cierre de|mat[aá](?: el proceso)?|termin[aá] (?:el )?proceso(?: de)?)\s+(.+?)[.!]*$", re.I)
SYSTEM = {"system", "registry", "smss", "csrss", "wininit", "winlogon", "services", "lsass", "svchost", "dwm", "fontdrvhost",
          "memory compression", "memcompression", "secure system", "system idle process", "audiodg", "spoolsv", "searchindexer", "msmpeng"}
NICE = {"msedgewebview2": "Edge WebView", "msedge": "Edge", "chrome": "Chrome", "discord": "Discord", "spotify": "Spotify",
        "ollama": "Ollama", "ollama_llama_server": "Ollama", "code": "VS Code"}


def _name(p):
    n = p.info["name"].lower().removesuffix(".exe")
    return n


def top(n=3):
    procs = list(psutil.process_iter(["name", "memory_info"]))
    for p in procs:
        try:
            p.cpu_percent(None)
        except psutil.Error:
            pass
    time.sleep(0.5)
    ram, cpu = {}, {}
    cores = psutil.cpu_count() or 1
    for p in procs:
        try:
            name = _name(p)
            if name in SYSTEM or not name:
                continue
            ram[name] = ram.get(name, 0) + p.info["memory_info"].rss
            cpu[name] = cpu.get(name, 0) + p.cpu_percent(None) / cores
        except (psutil.Error, TypeError, AttributeError):
            continue
    by_ram = sorted(ram.items(), key=lambda x: -x[1])[:n]
    by_cpu = sorted(((k, v) for k, v in cpu.items() if v >= 1), key=lambda x: -x[1])[:n]
    return by_ram, by_cpu


def nice(name):
    return NICE.get(name, name.capitalize())


def describe(by_ram, by_cpu, want=None):
    ram_txt = ", ".join(f"{nice(k)} con {v / 2**30:.1f} gigas".replace(".", ",") for k, v in by_ram)
    cpu_txt = ", ".join(f"{nice(k)} al {v:.0f} por ciento" for k, v in by_cpu)
    if want == "cpu":
        return f"Lo que más procesador usa: {cpu_txt}." if cpu_txt else "Ahora nada está usando mucho el procesador."
    if want == "ram":
        return f"Lo que más memoria usa: {ram_txt}."
    out = f"En memoria: {ram_txt}."
    out += f" En procesador: {cpu_txt}." if cpu_txt else " El procesador está tranquilo."
    return out


def kill(name):
    want = apps._target(name).replace(" ", "")
    hits = []
    for p in psutil.process_iter(["name"]):
        n = _name(p)
        if n and (n == want or n.startswith(want)) and n not in SYSTEM and n not in apps.PROTECTED:
            hits.append(p)
    return hits


def handle(text):
    t = text.strip(" ¡¿")
    if m := KILL.match(t):
        name = m.group(1)
        if apps._target(name).replace(" ", "") in apps.PROTECTED | SYSTEM:
            return "Eso no lo cierro: es de Windows o ahí corro yo.", None
        hits = kill(name)
        if not hits:
            return f"No encuentro ningún proceso de {name}.", None

        def do():
            gone, alive = psutil.wait_procs([*(_terminate(p) for p in hits)], timeout=3)
            log.info(f"Forcé el cierre de {name}: {len(gone)} de {len(hits)}")
            return "Listo, lo cerré a la fuerza." if not alive else "Le costó: quedaron procesos vivos."
        return confirm.ask(f"¿Fuerzo el cierre de {name}? Se pierde lo que no hayas guardado.", do), None
    if TOP.search(t):
        want = "cpu" if re.search(r"procesador|cpu", t, re.I) else "ram" if re.search(r"memoria|ram", t, re.I) else None
        return describe(*top(), want), None
    return None, None


def _terminate(p):
    try:
        p.kill()
    except psutil.Error:
        pass
    return p
