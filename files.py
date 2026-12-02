"""Función 42: buscar y abrir archivos por voz.
"buscá el archivo del TP de metodología", "¿dónde está el PDF de la factura?", "abrí el documento presupuesto",
"abrí la carpeta Descargas", y después de una búsqueda: "abrí el primero" / "el segundo".
Índice propio de tus carpetas (Escritorio, Documentos, Descargas, Imágenes, Videos, Música, OneDrive), armado en
segundo plano al arrancar y renovado cada 10 minutos: buscar no demora el turno. Solo abre, nunca borra ni mueve."""
import difflib
import logging
import os
import re
import threading
import time
import unicodedata
from pathlib import Path

log = logging.getLogger("files")

HOME = Path.home()
ROOTS = [HOME / d for d in ("Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music", "OneDrive")]
SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", "appdata", "$recycle.bin", ".cache", "site-packages"}
MAX_FILES = 300_000
REFRESH_S = 600

KIND = r"(?:archivo|documento|pdf|foto|imagen|video|planilla|excel|word|presentaci[oó]n|carpeta|canci[oó]n|tp)"
FIND = re.compile(rf"^(?:\w+,\s*)?(?:busc[aá](?:me)?|encontr[aá](?:me)?|d[oó]nde (?:est[aá]|qued[oó]|guard[eé]))\s+"
                  rf"(?:(?:el|la|los|las|un|una|mi|mis)\s+)?{KIND}s?\s*(?:de(?:l)?\s+|que se llama\s+|llamad[oa]\s+)?(.+?)[.!?]*$", re.I)
OPEN = re.compile(rf"^(?:\w+,\s*)?(?:abr[ií](?:me)?|abre|mostr[aá](?:me)?)\s+(?:(?:el|la|mi)\s+)?({KIND})\s*"
                  rf"(?:de(?:l)?\s+|que se llama\s+|llamad[oa]\s+)?(.+?)[.!?]*$", re.I)
PICK = re.compile(r"^(?:\w+,\s*)?(?:abr[ií](?:me)?|abre|dale,?)?\s*(?:el|la)?\s*(primer[oa]?|segund[oa]|tercer[oa]?|[123])\b", re.I)
ORDINAL = {"primer": 0, "primero": 0, "primera": 0, "1": 0, "segundo": 1, "segunda": 1, "2": 1,
           "tercer": 2, "tercero": 2, "tercera": 2, "3": 2}
EXT = {"pdf": {".pdf"}, "foto": {".jpg", ".jpeg", ".png", ".heic", ".webp"}, "imagen": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"},
       "video": {".mp4", ".mkv", ".mov", ".avi", ".webm"}, "planilla": {".xlsx", ".xls", ".csv", ".ods"},
       "excel": {".xlsx", ".xls", ".csv"}, "word": {".docx", ".doc", ".odt"}, "documento": {".docx", ".doc", ".pdf", ".odt", ".txt", ".md"},
       "presentación": {".pptx", ".ppt", ".odp"}, "presentacion": {".pptx", ".ppt", ".odp"}, "canción": {".mp3", ".flac", ".m4a", ".wav"},
       "cancion": {".mp3", ".flac", ".m4a", ".wav"}}
FOLDERS = {"escritorio": "Desktop", "documentos": "Documents", "descargas": "Downloads", "imágenes": "Pictures",
           "imagenes": "Pictures", "fotos": "Pictures", "videos": "Videos", "música": "Music", "musica": "Music"}

_index = []        # (nombre normalizado, ruta, es carpeta, modificado)
_ready = threading.Event()
_last = []         # resultados de la última búsqueda, para "abrí el segundo"


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[_\-.()\[\]]+", " ", s).strip()


def build():
    t = time.perf_counter()
    out = []
    for root in ROOTS:
        stack = [root]
        while stack and len(out) < MAX_FILES:
            d = stack.pop()
            try:
                with os.scandir(d) as it:
                    for e in it:
                        if e.name.startswith(".") or e.name.lower() in SKIP:
                            continue
                        try:
                            is_dir = e.is_dir(follow_symlinks=False)
                            out.append((norm(os.path.splitext(e.name)[0] if not is_dir else e.name), e.path, is_dir,
                                        e.stat(follow_symlinks=False).st_mtime))
                        except OSError:
                            continue
                        if is_dir:
                            stack.append(e.path)
            except OSError:
                continue
    _index[:] = out
    _ready.set()
    log.info(f"Índice de archivos: {len(out)} ({(time.perf_counter() - t) * 1000:.0f} ms)")


def start():
    def loop():
        while True:
            try:
                build()
            except Exception as e:
                log.warning(f"Índice de archivos falló ({e})")
            time.sleep(REFRESH_S)
    threading.Thread(target=loop, daemon=True).start()


def search(query, kind=None, limit=3):
    """Los mejores archivos para lo pedido: todas las palabras en el nombre pesa más; después, parecido y fecha."""
    _ready.wait(5)
    q = norm(query)
    words = [w for w in q.split() if len(w) > 1 and w not in {"de", "del", "la", "el", "los", "las", "y", "que"}]
    if not words:
        return []
    exts = EXT.get((kind or "").lower())
    want_dir = (kind or "").lower() == "carpeta"
    scored = []
    for name, path, is_dir, mtime in _index:
        if want_dir != is_dir:   # "carpeta" busca carpetas; todo lo demás, archivos
            continue
        if exts and os.path.splitext(path)[1].lower() not in exts:
            continue
        hits = sum(1 for w in words if w in name)
        if not hits:
            continue
        score = hits / len(words) + difflib.SequenceMatcher(None, q, name).ratio() * 0.3 + mtime / 1e12
        scored.append((score, path))
    scored.sort(reverse=True)
    return [p for s, p in scored[:limit] if s >= 0.5]


def _say_path(path):
    p = Path(path)
    try:
        where = p.parent.relative_to(HOME)
    except ValueError:
        where = p.parent
    folder = {"Desktop": "Escritorio", "Documents": "Documentos", "Downloads": "Descargas", "Pictures": "Imágenes"}
    parts = [folder.get(x, x) for x in where.parts]
    return f"{p.stem}, en {' / '.join(parts[-2:]) or 'tu carpeta'}"


def _open(path):
    os.startfile(path)   # con el programa que Windows tenga para ese tipo de archivo
    log.info(f"Abierto: {path}")


def handle(text):
    global _last
    t = text.strip(" ¡¿")
    if (m := PICK.match(t)) and _last and len(t.split()) <= 4:
        i = ORDINAL.get(m.group(1).lower(), 0)
        if i < len(_last):
            _open(_last[i])
            return f"Abriendo {Path(_last[i]).stem}.", None
    if m := OPEN.match(t):
        kind, name = m.group(1), m.group(2)
        if kind.lower() == "carpeta" and (f := FOLDERS.get(norm(name).split()[-1])):
            _open(str(HOME / f))
            return f"Abriendo {name}.", None
        found = search(name, kind)
        if not found:
            return f"No encontré ningún {kind.lower()} que se llame {name}.", None
        _last = found
        _open(found[0])
        return f"Abriendo {_say_path(found[0])}.", None
    if m := FIND.match(t):
        kind = re.search(KIND, t, re.I).group(0)
        found = search(m.group(1), kind)
        _last = found
        if not found:
            return f"No encontré nada parecido a {re.sub(r'^(el|la|los|las) ', '', m.group(1))}.", None
        if len(found) == 1:
            return f"Encontré uno: {_say_path(found[0])}. ¿Lo abro? Decime «abrí el primero».", None
        listed = "; ".join(f"{i + 1}, {_say_path(p)}" for i, p in enumerate(found))
        return f"Encontré estos: {listed}. Decime cuál abro.", None
    return None, None
