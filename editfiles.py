"""Catálogo 134: editar archivos de texto por voz (.txt y .md de tus carpetas: Escritorio, Documentos, Descargas…).

- "agregá al archivo ideas: probar la receta de pan" → suma una línea al final (no toca lo demás)
- "en el archivo compras cambiá yerba por café" → pregunta antes, guarda una copia en Documentos\\Her respaldos\\archivos
  y reemplaza
- "deshacé el último cambio del archivo" → vuelve a la copia (y guarda lo de ahora, por si acaso)
Nunca borra archivos ni toca otros tipos (Word, PDF, código)."""
import logging
import re
import shutil
import time
from pathlib import Path

import confirm
from fileops import SAFE, HOME

log = logging.getLogger("editfiles")

KINDS = (".txt", ".md")
BACKUPS = HOME / "Documents" / "Her respaldos" / "archivos"
FILE = r"(?:el )?(?:archivo|documento|txt|nota)\s+(?:de\s+|llamado\s+)?[«\"']?(?P<f>[\w .\-áéíóúñ]+?)[»\"']?"
APPEND = re.compile(r"^(?:\w+,\s*)?(?:agreg[aá]|sum[aá]|anot[aá]|escrib[ií])(?:le)?\s+(?:al|en el)\s+" + FILE.removeprefix("(?:el )?") + r"\s*:\s*(?P<t>.+?)\s*$", re.I)
REPLACE = re.compile(r"^(?:\w+,\s*)?en " + FILE + r",?\s+(?:cambi[aá]|reemplaz[aá])\s+[«\"']?(?P<a>.+?)[»\"']?\s+por\s+[«\"']?(?P<b>.+?)[»\"']?[.!]*$", re.I)
UNDO = re.compile(r"\bdeshac[eé] (?:el )?(?:[uú]ltimo )?cambio (?:del|en el) archivo\b|\bdeshac[eé] lo del archivo\b", re.I)

last = []   # [(archivo, copia)] de esta sesión


def find(name):
    """El .txt/.md de tus carpetas cuyo nombre se parece más; None si no hay."""
    want = name.lower().strip().removesuffix(".txt").removesuffix(".md")
    best = None
    for folder in dict.fromkeys(SAFE.values()):
        base = HOME / folder
        if not base.exists():
            continue
        for p in base.glob("*"):
            if p.suffix.lower() in KINDS and p.is_file():
                stem = p.stem.lower()
                score = 3 if stem == want else 2 if stem.startswith(want) else 1 if want in stem else 0
                if score and (not best or score > best[0] or (score == best[0] and p.stat().st_mtime > best[1].stat().st_mtime)):
                    best = (score, p)
    return best[1] if best else None


def _backup(p):
    BACKUPS.mkdir(parents=True, exist_ok=True)
    from fileops import _free
    copy = _free(BACKUPS / f"{p.stem} {time.strftime('%Y-%m-%d %H%M%S')}{p.suffix}")   # nunca pisa otra copia
    shutil.copy2(p, copy)
    return copy


def _where(p):
    return next((k for k, v in SAFE.items() if HOME / v == p.parent), p.parent.name)


def handle(text):
    t = text.strip(" ¡¿")
    if UNDO.search(t):
        if not last:
            return "No cambié ningún archivo en esta sesión.", None
        p, copy = last[-1]

        def undo():
            _backup(p)
            shutil.copy2(copy, p)
            last.pop()
            return f"Listo, «{p.name}» volvió a como estaba."
        return confirm.ask(f"¿Vuelvo «{p.name}» a como estaba antes del cambio?", undo), None
    if m := APPEND.match(t):
        p = find(m.group("f"))
        if not p:
            return None, None   # no es un archivo mío conocido: que siga (notas, listas…)
        copy = _backup(p)
        body = p.read_text(encoding="utf-8", errors="replace")
        with p.open("a", encoding="utf-8") as f:
            f.write(("" if not body or body.endswith("\n") else "\n") + m.group("t").strip() + "\n")
        last.append((p, copy))
        log.info(f"Línea agregada a {p}")
        return f"Agregado al final de «{p.name}» en {_where(p)}.", None
    if m := REPLACE.match(t):
        p = find(m.group("f"))
        if not p:
            return f"No encontré un archivo de texto «{m.group('f')}» en tus carpetas.", None
        a, b = m.group("a"), m.group("b")
        body = p.read_text(encoding="utf-8", errors="replace")
        n = len(re.findall(re.escape(a), body, re.I))
        if not n:
            return f"En «{p.name}» no aparece «{a}».", None

        def do():
            copy = _backup(p)
            p.write_text(re.sub(re.escape(a), lambda _: b, body, flags=re.I), encoding="utf-8")
            last.append((p, copy))
            log.info(f"Reemplazo en {p}: {n} vez/veces")
            return f"Listo: cambié {n} {'veces' if n > 1 else 'vez'} «{a}» por «{b}». Guardé una copia, por si querés deshacer."
        return confirm.ask(f"En «{p.name}» aparece {n} {'veces' if n > 1 else 'vez'} «{a}». ¿Lo cambio por «{b}»?", do), None
    return None, None
