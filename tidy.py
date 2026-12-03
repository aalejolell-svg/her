"""Función 43 (WALL-E): ordenar el Escritorio o Descargas, mostrando qué hizo.
"ordená el escritorio" / "ordená descargas" → Her cuenta el plan ("12 PDF, 5 imágenes...") y pregunta;
con "sí" mueve cada archivo suelto a una carpeta por tipo (PDF, Imágenes, Instaladores...), dentro de la misma
carpeta. Nunca borra ni pisa nada (si el nombre existe, le agrega un número), no toca accesos directos, carpetas
ni archivos usados en los últimos 10 minutos. Deja todo anotado: "deshacé el orden" lo vuelve a su lugar."""
import json
import logging
import re
import shutil
import time
from pathlib import Path

import confirm
import tasks
import ui_bus

log = logging.getLogger("tidy")

PLACES = {"escritorio": Path.home() / "Desktop", "descargas": Path.home() / "Downloads"}
UNDO = Path(__file__).with_name("tidy_undo.json")
RECENT_S = 600
KEEP = {".lnk", ".url", ".ini", ".tmp", ".crdownload", ".part"}
GROUPS = {"PDF": {".pdf"}, "Documentos": {".doc", ".docx", ".odt", ".txt", ".md", ".rtf"},
          "Planillas": {".xls", ".xlsx", ".csv", ".ods"}, "Presentaciones": {".ppt", ".pptx", ".odp"},
          "Imágenes": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic", ".svg"},
          "Videos": {".mp4", ".mkv", ".mov", ".avi", ".webm"}, "Música": {".mp3", ".wav", ".flac", ".m4a", ".ogg"},
          "Comprimidos": {".zip", ".rar", ".7z", ".tar", ".gz"}, "Instaladores": {".exe", ".msi"},
          "Código": {".py", ".js", ".ts", ".html", ".css", ".json", ".c", ".cpp", ".java"},
          "Modelos 3D": {".stl", ".3mf", ".obj", ".gcode", ".step"}}
SAY = {"PDF": "PDF", "Documentos": "documentos", "Planillas": "planillas", "Presentaciones": "presentaciones",
       "Imágenes": "imágenes", "Videos": "videos", "Música": "canciones", "Comprimidos": "comprimidos",
       "Instaladores": "instaladores", "Código": "archivos de código", "Modelos 3D": "modelos 3D", "Otros": "otros"}
ONE = {"Documentos": "documento", "Planillas": "planilla", "Presentaciones": "presentación", "Imágenes": "imagen",
       "Videos": "video", "Música": "canción", "Comprimidos": "comprimido", "Instaladores": "instalador",
       "Código": "archivo de código", "Modelos 3D": "modelo 3D", "Otros": "otro"}
ORDER = re.compile(r"^(?:\w+,\s*)?(?:orden[aá](?:me)?|limpi[aá](?:me)?|acomod[aá](?:me)?)\s+(?:el |la |mi |la carpeta (?:de )?)?"
                   r"(escritorio|descargas)[.!?]*$", re.I)
UNDO_RE = re.compile(r"\b(deshac[eé]|desarm[aá]|volv[eé] atr[aá]s)\b.*\b(orden|ordenaste|acomodaste)", re.I)


def group_of(path):
    ext = path.suffix.lower()
    return next((g for g, exts in GROUPS.items() if ext in exts), "Otros")


def plan(folder):
    """[(archivo, carpeta destino)] para los archivos sueltos que se pueden ordenar."""
    now = time.time()
    out = []
    for p in sorted(folder.iterdir()):
        try:
            if not p.is_file() or p.suffix.lower() in KEEP or p.name.startswith(("~$", ".")) \
                    or now - p.stat().st_mtime < RECENT_S:
                continue
        except OSError:
            continue
        out.append((p, folder / group_of(p)))
    return out


def _free_name(dest):
    if not dest.exists():
        return dest
    for i in range(2, 1000):
        cand = dest.with_name(f"{dest.stem} ({i}){dest.suffix}")
        if not cand.exists():
            return cand
    raise FileExistsError(dest)


def apply(moves):
    """Mueve (nunca borra ni pisa) y anota cada movimiento para poder deshacerlo."""
    done = []
    for src, dest_dir in moves:
        try:
            dest_dir.mkdir(exist_ok=True)
            dest = _free_name(dest_dir / src.name)
            shutil.move(str(src), str(dest))
            done.append([str(src), str(dest)])
        except OSError as e:
            log.warning(f"No pude mover {src.name} ({e})")
    UNDO.write_text(json.dumps({"at": time.time(), "moves": done}, ensure_ascii=False), encoding="utf-8")
    return done


def undo():
    try:
        moves = json.loads(UNDO.read_text(encoding="utf-8"))["moves"]
    except (OSError, ValueError, KeyError):
        return 0
    back = 0
    for src, dest in reversed(moves):
        s, d = Path(src), Path(dest)
        if d.exists() and not s.exists():
            shutil.move(str(d), str(s))
            back += 1
            try:
                d.parent.rmdir()   # solo si quedó vacía (rmdir no borra carpetas con cosas)
                if d.parent.parent != s.parent:   # "2026\11 - noviembre": también el año, si quedó vacío
                    d.parent.parent.rmdir()
            except OSError:
                pass
    UNDO.unlink(missing_ok=True)
    return back


def summary(moves):
    counts = {}
    for _, d in moves:
        counts[d.name] = counts.get(d.name, 0) + 1
    parts = [f"{n} {(ONE if n == 1 else SAY).get(g, g)}" for g, n in sorted(counts.items(), key=lambda x: -x[1])]
    return ", ".join(parts[:-1]) + (" y " if len(parts) > 1 else "") + parts[-1]


def handle(text):
    t = text.strip(" ¡¿")
    if UNDO_RE.search(t):
        n = undo()
        return (f"Listo, devolví {n} archivos a su lugar." if n else "No tengo ningún orden para deshacer."), None
    m = ORDER.match(t)
    if not m:
        return None, None
    name = m.group(1).lower()
    folder = PLACES[name]
    moves = plan(folder)
    if not moves:
        return f"{name.capitalize()} ya está ordenado: no hay archivos sueltos para acomodar.", None
    what = summary(moves)

    def do():
        with tasks.track(f"Ordenando {name}", kind="files"):
            done = apply(moves)
        detail = summary([(Path(s), Path(d).parent) for s, d in done]) if done else "nada"
        ui_bus.send("notice", text=f"Ordené {name}: {detail}. «Deshacé el orden» lo vuelve atrás.")
        log.info(f"Ordenado {folder}: {len(done)} archivos")
        return f"Listo, ordené {name}: {detail}, cada cosa en su carpeta. Si no te gusta, decime «deshacé el orden»."
    return confirm.ask(f"En {name} tenés {what} sueltos. ¿Los ordeno en carpetas por tipo? No borro nada.", do), None
