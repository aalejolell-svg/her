"""Catálogo 201: ordenar multimedia.

- "ordená mis fotos" / "ordená las fotos de Descargas por fecha" / "ordená los videos" → fotos y videos sueltos a
  carpetas "2026\\12 - diciembre" dentro de la misma carpeta. La fecha sale del nombre (WhatsApp Image 2026-11-25,
  IMG_20260512, PXL_20260301, Screenshot 2026-01-02, VID-20260705-WA0003…) o, si no tiene, de cuándo se modificó.
- "ordená mi música" → canciones sueltas "Artista - Tema.mp3" a una carpeta por artista.
- Igual que "ordená descargas": te cuenta el plan, pregunta, nunca borra ni pisa, no toca lo usado en los últimos 10
  minutos, y "deshacé el orden" lo vuelve todo atrás."""
import re
import time
from datetime import datetime
from pathlib import Path

import confirm
import tidy

HOME = Path.home()
PLACES = {"fotos": HOME / "Pictures", "imágenes": HOME / "Pictures", "imagenes": HOME / "Pictures", "videos": HOME / "Videos",
          "música": HOME / "Music", "musica": HOME / "Music", "descargas": HOME / "Downloads", "escritorio": HOME / "Desktop"}
PHOTO = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".raw", ".dng"}
VIDEO = {".mp4", ".mov", ".mkv", ".avi", ".3gp", ".webm", ".m4v"}
MUSIC = {".mp3", ".flac", ".m4a", ".ogg", ".wav", ".opus", ".aac", ".wma"}
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
ASK = re.compile(r"^(?:\w+,\s*)?(?:orden[aá](?:me)?|acomod[aá](?:me)?|organiz[aá](?:me)?)\s+(?:mis |las |los |la |mi )?"
                 r"(?P<what>fotos|im[aá]genes|videos|m[uú]sica|canciones)(?:\s+(?:y (?:los |las )?(?:videos|fotos)))?"
                 r"(?:\s+(?:de|del|en)\s+(?:la carpeta (?:de )?|el |la |mis )?(?P<where>descargas|escritorio|fotos|im[aá]genes|videos|m[uú]sica))?"
                 r"(?:\s+por (?:fecha|a[ñn]o|mes|artista))?[.!]*$", re.I)
DATE = [re.compile(r"(?<!\d)(20\d{2}|19\d{2})[-_.]?(0[1-9]|1[0-2])[-_.]?(0[1-9]|[12]\d|3[01])(?!\d)")]


def date_of(p):
    for rx in DATE:
        if m := rx.search(p.stem):
            try:
                return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                pass
    return datetime.fromtimestamp(p.stat().st_mtime)


def _loose(folder):
    now = time.time()
    for p in sorted(folder.iterdir()):
        try:
            if p.is_file() and not p.name.startswith(("~$", ".")) and p.name.lower() != "desktop.ini" and now - p.stat().st_mtime >= tidy.RECENT_S:
                yield p
        except OSError:
            continue


def plan(folder, kind):
    out = []
    for p in _loose(folder):
        ext = p.suffix.lower()
        if kind == "music":
            if ext in MUSIC and (m := re.match(r"^\s*(?P<a>[^-–]{2,60}?)\s+[-–]\s+.+$", p.stem)):
                out.append((p, folder / re.sub(r'[<>:"/\\|?*]', "", m.group("a")).strip()))
        elif ext in PHOTO | VIDEO:
            d = date_of(p)
            out.append((p, folder / str(d.year) / f"{d.month:02d} - {MONTHS[d.month - 1]}"))
    return out


def _summary(moves, kind):
    if kind == "music":
        artists = sorted({d.name for _, d in moves})
        return f"{len(moves)} canciones de {len(artists)} artista{'s' if len(artists) != 1 else ''} ({', '.join(artists[:4])}{'…' if len(artists) > 4 else ''})"
    years = sorted({d.parent.name for _, d in moves})
    months = {(d.parent.name, d.name) for _, d in moves}
    return f"{len(moves)} fotos y videos de {len(months)} meses ({years[0]}{' a ' + years[-1] if len(years) > 1 else ''})"


def _apply(moves):
    for _, d in moves:
        d.mkdir(parents=True, exist_ok=True)
    return tidy.apply(moves)


def handle(text):
    m = ASK.match(text.strip(" ¡¿"))
    if not m:
        return None, None
    what = m.group("what").lower()
    kind = "music" if what.startswith(("m", "c")) else "photos"
    where = (m.group("where") or what).lower()
    folder = PLACES.get(where, PLACES.get(what))
    if not folder or not folder.exists():
        return f"No encuentro la carpeta de {where}.", None
    moves = plan(folder, kind)
    if not moves:
        return (f"No hay canciones sueltas con nombre «Artista - Tema» en {folder.name}." if kind == "music" else
                f"No hay fotos ni videos sueltos en {folder.name}: ya está ordenado."), None
    said = _summary(moves, kind)

    def do():
        done = _apply(moves)
        return (f"Listo: moví {len(done)} archivos a carpetas por {'artista' if kind == 'music' else 'año y mes'} en {folder.name}. "
                "Si no te gusta, «deshacé el orden».")
    return confirm.ask(f"En {folder.name} tenés {said} sueltos. ¿Los ordeno en carpetas por {'artista' if kind == 'music' else 'año y mes'}? No borro nada.", do), None
