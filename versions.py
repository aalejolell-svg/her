"""Catálogo 381-383: proyectos con carpeta y versiones.

- 381 "la carpeta de la tesis es Documentos\\Tesis" / "la tesis está en el escritorio, carpeta Tesis" → vincula el proyecto
      (catálogo 114) a esa carpeta. "¿dónde está la tesis?" → te la dice; "abrí la carpeta de la tesis".
- 382 "guardá una versión de la tesis" (opcional: "… que diga: antes de la corrección") → copia comprimida (.zip) con
      fecha en Documentos\\Her versiones\\<proyecto>. "¿qué versiones tengo de la tesis?".
- 383 "¿qué cambió en la tesis desde la última versión?" → archivos nuevos, modificados y que ya no están.
      "recuperá la versión de ayer de la tesis" / "recuperá la versión 2 de la tesis" → la descomprime en una carpeta
      APARTE ("Tesis (versión 02-12 18.30)") al lado: nunca pisa ni borra lo que tenés.
Solo carpetas de tu usuario; se saltean archivos temporales y carpetas pesadas de código (node_modules, .venv, .git)."""
import json
import logging
import os
import re
import sqlite3
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import chats

log = logging.getLogger("versions")
OUT = Path.home() / "Documents" / "Her versiones"
HOME = Path.home()
ROOTS = {"documentos": HOME / "Documents", "escritorio": HOME / "Desktop", "descargas": HOME / "Downloads",
         "imágenes": HOME / "Pictures", "imagenes": HOME / "Pictures", "música": HOME / "Music", "videos": HOME / "Videos"}
SKIP_DIRS = {"node_modules", ".venv", "venv", ".git", "__pycache__", ".cache"}
SKIP_FILES = re.compile(r"^(?:~\$|\.~|desktop\.ini$|thumbs\.db$)|\.(?:tmp|crdownload|part)$", re.I)
MAX_BYTES = 2_000_000_000

P = r"(?:la |el |mi |los |las )?(?P<p>[\wáéíóúñ ]{2,40}?)"
LINK = re.compile(r"^(?:\w+,\s*)?(?:la carpeta (?:de|del) " + P + r" es|" + P.replace("<p>", "<p2>") + r" est[aá] en)\s+(?:la carpeta\s+)?(?P<path>.+?)[.!]*$", re.I)
WHERE = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?d[oó]nde (?:est[aá]|tengo) (?:la carpeta (?:de|del) )?" + P + r"\?*$", re.I)
OPEN = re.compile(r"^(?:\w+,\s*)?abr[ií](?:me)? la carpeta (?:de|del) " + P + r"[.!]*$", re.I)
SAVE = re.compile(r"^(?:\w+,\s*)?(?:guard[aá]|hac[eé]|sac[aá])(?:me)? una (?:versi[oó]n|copia|foto) (?:de|del) " + P +
                  r"(?:\s+que diga:?\s*(?P<note>.+?))?[.!]*$", re.I)
LIST = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?qu[eé] versiones (?:tengo|hay|guardaste) (?:de|del) " + P + r"\?*$", re.I)
DIFF = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?qu[eé] (?:cambi[oó]|modifiqu[eé]|toqu[eé]) en " + P + r" desde la [uú]ltima versi[oó]n\?*$", re.I)
RESTORE = re.compile(r"^(?:\w+,\s*)?(?:recuper[aá]|restaur[aá]|tra[eé](?:me)?)\s+la versi[oó]n\s+(?P<which>\d+|de (?:hoy|ayer|antes de ayer)|[uú]ltima|anterior)\s+(?:de|del)\s+" + P + r"[.!]*$", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS project_dirs (project TEXT PRIMARY KEY, path TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS versions (id INTEGER PRIMARY KEY, project TEXT, zip TEXT, at REAL, note TEXT, manifest TEXT)")
    return con


def _project(spoken):
    """Nombre canónico: el proyecto de catálogo 114 si existe, si no lo que dijiste."""
    import projects
    p = projects.find(spoken, include_done=True)
    return p[1] if p else spoken.strip()


def resolve(path_text):
    """'Documentos\\Tesis', 'el escritorio, carpeta Tesis', 'C:\\Users\\…' → Path dentro de tu usuario, o None."""
    t = path_text.strip().strip('"«»')
    t = re.sub(r"^(?:en )?(?:el |la |mis )?", "", t, flags=re.I)
    t = re.sub(r"\s*,?\s*(?:en la )?carpeta\s+", "\\\\", t, flags=re.I)
    parts = [x for x in re.split(r"[\\/]+", t) if x]
    if not parts:
        return None
    first = parts[0].lower()
    base = ROOTS.get(first)
    p = base.joinpath(*parts[1:]) if base else Path(t)
    if not p.is_absolute():
        p = HOME / "Documents" / t
    try:
        p = p.resolve()
        p.relative_to(HOME.resolve())
    except (ValueError, OSError):
        return None
    if not p.is_dir():   # sin mayúsculas exactas: busco la carpeta que coincida
        parent = p.parent
        if parent.is_dir():
            hit = next((c for c in parent.iterdir() if c.is_dir() and c.name.lower() == p.name.lower()), None)
            p = hit or p
    return p if p.is_dir() else None


def folder_of(project):
    with _db() as con:
        r = con.execute("SELECT path FROM project_dirs WHERE lower(project) = lower(?)", (project,)).fetchone()
    return Path(r[0]) if r else None


def _files(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if not SKIP_FILES.search(f):
                yield Path(dirpath) / f


def manifest(root):
    out = {}
    for p in _files(root):
        try:
            st = p.stat()
            out[str(p.relative_to(root))] = [st.st_size, int(st.st_mtime)]
        except OSError:
            pass
    return out


def snapshot(project, root, note=None):
    import fileops
    man = manifest(root)
    if sum(v[0] for v in man.values()) > MAX_BYTES:
        raise ValueError("la carpeta pesa más de 2 GB")
    d = OUT / re.sub(r'[<>:"/\\|?*]', "", project)
    d.mkdir(parents=True, exist_ok=True)
    dest = fileops._free(d / f"{project} {datetime.now():%Y-%m-%d %H.%M}.zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in man:
            z.write(root / rel, rel)
    with _db() as con:
        con.execute("INSERT INTO versions (project, zip, at, note, manifest) VALUES (?, ?, ?, ?, ?)",
                    (project, str(dest), time.time(), note, json.dumps(man)))
    return dest, len(man)


def versions(project):
    with _db() as con:
        return con.execute("SELECT id, zip, at, note, manifest FROM versions WHERE lower(project) = lower(?) ORDER BY at", (project,)).fetchall()


def _when(ts):
    d = datetime.fromtimestamp(ts)
    days = (datetime.now().date() - d.date()).days
    return f"{'hoy' if days == 0 else 'ayer' if days == 1 else f'el {d.day}/{d.month}'} a las {d:%H:%M}"


def diff(old, new):
    added = sorted(set(new) - set(old))
    gone = sorted(set(old) - set(new))
    changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
    return added, changed, gone


def _names(xs, n=4):
    xs = [Path(x).name for x in xs]
    return ", ".join(xs[:n]) + (f" y {len(xs) - n} más" if len(xs) > n else "")


def handle(text):
    t = text.strip(" ¡¿")
    if m := LINK.match(t):
        project = _project(m.group("p") or m.group("p2"))
        root = resolve(m.group("path"))
        if not root:
            return f"No encuentro la carpeta «{m.group('path')}» dentro de tu usuario. Decímela como «Documentos, carpeta Tesis».", None
        with _db() as con:
            con.execute("INSERT OR REPLACE INTO project_dirs VALUES (?, ?)", (project, str(root)))
        return f"Listo: {project} está en {root}. Decime «guardá una versión de {project}» cuando quieras una copia.", None
    for rx in (SAVE, LIST, DIFF, RESTORE, WHERE, OPEN):
        if m := rx.match(t):
            break
    else:
        return None, None
    project = _project(m.group("p"))
    root = folder_of(project)
    if rx is WHERE:
        return (f"{project} está en {root}." if root else None), None
    if not root:
        return f"No sé dónde está la carpeta de {project}. Decime «la carpeta de {project} es Documentos, carpeta …».", None
    if rx is OPEN:
        os.startfile(str(root))
        return f"Te abro la carpeta de {project}.", None
    if rx is SAVE:
        if not root.is_dir():
            return f"La carpeta {root} ya no existe.", None
        try:
            dest, n = snapshot(project, root, m.group("note"))
        except ValueError as e:
            return f"No la guardo: {e}.", None
        k = len(versions(project))
        return f"Guardé la versión {k} de {project}: {n} archivos" + (f", «{m.group('note')}»" if m.group("note") else "") + ".", None
    vs = versions(project)
    if not vs:
        return f"No tengo versiones de {project}. Decime «guardá una versión de {project}».", None
    if rx is LIST:
        return f"De {project} tengo {len(vs)}: " + "; ".join(f"la {i}, {_when(v[2])}" + (f" ({v[3]})" if v[3] else "") for i, v in enumerate(vs, 1)) + ".", None
    if rx is DIFF:
        added, changed, gone = diff(json.loads(vs[-1][4]), manifest(root))
        if not (added or changed or gone):
            return f"Nada cambió en {project} desde la versión de {_when(vs[-1][2])}.", None
        bits = []
        if changed:
            bits.append(f"{len(changed)} modificado{'s' if len(changed) != 1 else ''} ({_names(changed)})")
        if added:
            bits.append(f"{len(added)} nuevo{'s' if len(added) != 1 else ''} ({_names(added)})")
        if gone:
            bits.append(f"{len(gone)} que ya no está{'n' if len(gone) != 1 else ''} ({_names(gone)})")
        return f"Desde la versión de {_when(vs[-1][2])}: " + "; ".join(bits) + ".", None
    # RESTORE: siempre en una carpeta aparte
    which = m.group("which").lower()
    if which.isdigit():
        v = vs[int(which) - 1] if 0 < int(which) <= len(vs) else None
    elif which in ("última", "ultima"):
        v = vs[-1]
    elif which == "anterior":
        v = vs[-2] if len(vs) > 1 else vs[-1]
    else:
        back = {"de hoy": 0, "de ayer": 1, "de antes de ayer": 2}[which]
        day = (datetime.now() - timedelta(days=back)).date()
        same = [x for x in vs if datetime.fromtimestamp(x[2]).date() == day]
        v = same[-1] if same else None
    if not v:
        return f"No tengo esa versión de {project}. Decime «¿qué versiones tengo de {project}?».", None
    import fileops
    dest = fileops._free(root.parent / f"{root.name} (versión {datetime.fromtimestamp(v[2]):%d-%m %H.%M})")
    with zipfile.ZipFile(v[1]) as z:
        for info in z.infolist():   # sin rutas raras ("..\\") fuera de la carpeta nueva
            target = (dest / info.filename).resolve()
            if dest.resolve() not in target.parents and target != dest.resolve():
                continue
            z.extract(info, dest)
    return f"Recuperé la versión de {_when(v[2])} en una carpeta aparte: «{dest.name}», al lado de la original. No toqué la actual.", None
