"""TRAER 20 (del Jarvis viejo, files.read / write / move, con FileSandbox): archivos por voz.
"leeme el archivo lista de compras" → lee un .txt o .md (el comienzo, si es largo). Queda privado.
"anotá: comprar yerba" / "escribí una nota: llamar al dentista" → lo suma con fecha a Documentos/Notas de Her.txt.
"mové el archivo factura luz a Documentos" → lo mueve, con confirmación, solo entre tus carpetas
(Escritorio, Documentos, Descargas, Imágenes, Videos, Música). Nunca pisa ni borra nada."""
import logging
import re
import shutil
from datetime import datetime
from pathlib import Path

import confirm
import files

log = logging.getLogger("fileops")

HOME = Path.home()
NOTES = HOME / "Documents" / "Notas de Her.txt"
SAFE = {"escritorio": "Desktop", "documentos": "Documents", "descargas": "Downloads", "imágenes": "Pictures",
        "imagenes": "Pictures", "videos": "Videos", "música": "Music", "musica": "Music"}
READ = re.compile(r"^(?:\w+,\s*)?le[eé](?:me)?\s+(?:el\s+)?(?:archivo|documento|txt|texto)\s+(?:de(?:l)?\s+)?(.+?)[.!?]*$", re.I)
NOTE = re.compile(r"^(?:\w+,\s*)?(?:anot[aá](?:me)?|escrib[ií](?:me)? una nota|tom[aá] nota)\s*(?:en (?:un|el) archivo|en mis notas)?\s*[:,]\s*(.+)$", re.I)
READ_NOTES = re.compile(r"\ble[eé](me)? (mis|las) notas\b|\bqu[eé] (tengo anotado|anot[eé])\b", re.I)
MOVE = re.compile(r"^(?:\w+,\s*)?(?:mov[eé]|pas[aá]|llev[aá]|mand[aá])\s+(?:el\s+)?(?:archivo|documento|pdf|la foto|la planilla)\s+"
                  r"(?:de(?:l)?\s+)?(.+?)\s+(?:a|al|a la)\s+(?:carpeta\s+(?:de\s+)?)?(escritorio|documentos|descargas|im[aá]genes|videos|m[uú]sica)[.!]*$", re.I)
SAY_MAX = 400


def _inside_home(p):
    try:
        Path(p).resolve().relative_to(HOME.resolve())
        return True
    except ValueError:
        return False


def handle(text):
    t = text.strip(" ¡¿")
    if READ_NOTES.search(t):
        if not NOTES.exists():
            return "Todavía no anotaste nada.", None
        lines = NOTES.read_text(encoding="utf-8").strip().splitlines()[-5:]
        return "Tus últimas notas: " + "; ".join(re.sub(r"^\[[^\]]+\]\s*", "", l) for l in lines) + ".", None
    if m := NOTE.match(t):
        NOTES.parent.mkdir(exist_ok=True)
        with NOTES.open("a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%d/%m %H:%M}] {m.group(1).strip()}\n")
        log.info("Nota anotada")
        return "Anotado.", None
    if m := READ.match(t):
        found = [p for p in files.search(m.group(1)) if Path(p).suffix.lower() in (".txt", ".md", ".csv", ".log")]
        if not found:
            return f"No encontré un archivo de texto que se llame {m.group(1)}.", None
        body = Path(found[0]).read_text(encoding="utf-8", errors="replace").strip()
        if not body:
            return f"{Path(found[0]).stem} está vacío.", None
        log.info(f"Leí {found[0]} ({len(body)} caracteres)")
        return (f"{Path(found[0]).stem} dice: {body[:SAY_MAX]}" + ("… sigue más." if len(body) > SAY_MAX else "")), None
    if m := MOVE.match(t):
        name, where = m.group(1), m.group(2).lower()
        found = [p for p in files.search(name) if _inside_home(p) and Path(p).exists()]
        if not found:
            return f"No encontré ningún archivo que se llame {name}.", None
        src = Path(found[0])
        dest_dir = HOME / SAFE[where]
        if src.parent == dest_dir:
            return f"{src.stem} ya está en {where}.", None

        def do():
            dest = _free(dest_dir / src.name)
            shutil.move(str(src), str(dest))
            files._index[:] = [(n, str(dest) if p == str(src) else p, d, mt) for n, p, d, mt in files._index]   # el índice ya lo sabe
            log.info(f"Movido {src} -> {dest}")
            return f"Listo, {src.stem} ahora está en {where}."
        return confirm.ask(f"¿Muevo {src.stem} a {where}?", do), None
    return None, None


def _free(dest):
    if not dest.exists():
        return dest
    for i in range(2, 1000):
        cand = dest.with_name(f"{dest.stem} ({i}){dest.suffix}")
        if not cand.exists():
            return cand
    raise FileExistsError(dest)
