"""Catálogo 140: control del escritorio.

- Escritorios virtuales: "creá un escritorio nuevo", "pasá al escritorio siguiente / anterior", "cerrá este escritorio"
  (las ventanas pasan al de al lado: no se cierra nada), "mostrame los escritorios" (vista de tareas).
- "mostrá el escritorio" / "minimizá todo" (Win+D; repetirlo vuelve todo).
- "¿qué hay en el escritorio?" → cuántos archivos, carpetas y accesos directos, y los más nuevos (solo nombres)."""
import re
import time
from pathlib import Path

import keys

DESK = Path.home() / "Desktop"
C = lambda p: re.compile(r"^(?:\w+,\s*)?(?:" + p + r")[.!]*$", re.I)
ACTIONS = [
    (C(r"(?:cre[aá]|abr[ií]|agreg[aá]|hac[eé]) un (?:escritorio nuevo|nuevo escritorio)(?: virtual)?|escritorio (?:virtual )?nuevo"), "win ctrl d", "Listo, escritorio nuevo."),
    (C(r"(?:pas[aá]|and[aá]|cambi[aá]|movete) al (?:escritorio )?(?:siguiente|de la derecha)(?: escritorio)?|escritorio siguiente"), "win ctrl derecha", "Siguiente escritorio."),
    (C(r"(?:pas[aá]|and[aá]|cambi[aá]|volv[eé]|movete) al (?:escritorio )?(?:anterior|de la izquierda)(?: escritorio)?|escritorio anterior"), "win ctrl izquierda", "Escritorio anterior."),
    (C(r"cerr[aá] (?:este|el) escritorio(?: virtual)?"), "win ctrl f4", "Cerrado; las ventanas pasaron al escritorio de al lado."),
    (C(r"mostr[aá]me (?:los|todos los) escritorios|vista de tareas"), "win tab", None),
    (C(r"mostr[aá](?:me)? el escritorio|minimiz[aá] todo|and[aá] al escritorio"), "win d", "Listo."),
]
WHAT = re.compile(r"\bqu[eé] (?:hay|tengo) en el escritorio\b", re.I)


def handle(text):
    t = text.strip(" ¡¿")
    if WHAT.search(t):
        if not DESK.exists():
            return "No encuentro tu escritorio.", None
        items = [p for p in DESK.iterdir() if not p.name.startswith(".") and p.name.lower() != "desktop.ini"]
        if not items:
            return "Tu escritorio está vacío.", None
        dirs = sum(1 for p in items if p.is_dir())
        links = sum(1 for p in items if p.suffix.lower() in (".lnk", ".url"))
        files = len(items) - dirs - links
        newest = sorted((p for p in items if p.suffix.lower() not in (".lnk", ".url")), key=lambda p: p.stat().st_mtime, reverse=True)[:3]
        parts = [f"{n} {w}{'s' if n != 1 else ''}" for n, w in ((files, "archivo"), (dirs, "carpeta"), (links, "acceso directo")) if n]
        parts[-1:] = [parts[-1].replace("acceso directos", "accesos directos")]
        out = "En el escritorio tenés " + (", ".join(parts[:-1]) + " y " + parts[-1] if len(parts) > 1 else parts[0])
        if newest:
            out += ". Lo más nuevo: " + ", ".join(p.stem for p in newest)
        return out + ".", None
    for rx, combo, reply in ACTIONS:
        if rx.match(t):
            if not keys.press(combo):
                raise RuntimeError(f"no pude mandar {combo}")
            time.sleep(0.05)
            return reply or "Listo.", None
    return None, None
