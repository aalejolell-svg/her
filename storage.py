"""Catálogo 397: almacenamiento (qué ocupa lugar; solo mira, nunca borra).

- "¿qué ocupa lugar?" / "¿qué está llenando el disco?" / "¿qué carpetas pesan más?" → tus carpetas (Descargas,
  Documentos, Escritorio, Imágenes, Videos, Música…), la papelera y los temporales, de mayor a menor.
- "¿cuánto ocupa Descargas?" / "¿cuánto pesa la carpeta Videos?" → el total y lo que más pesa adentro.
- "¿cuáles son los archivos más grandes?" (opcional "en descargas") → los 5 más pesados.
- "¿tengo archivos repetidos?" (opcional "en descargas") → copias idénticas (mismo contenido) y cuánto lugar ocupan de más.
- "abrí el liberador de espacio" → la pantalla de Almacenamiento de Windows, para que decidas vos.
(El espacio libre de cada disco sigue siendo "¿cuánto espacio me queda?".) Revisa de fondo y te avisa."""
import ctypes
import hashlib
import logging
import os
import re
import threading
import time
from pathlib import Path

log = logging.getLogger("storage")
HOME = Path.home()
FOLDERS = {"descargas": "Downloads", "documentos": "Documents", "escritorio": "Desktop", "imágenes": "Pictures",
           "imagenes": "Pictures", "fotos": "Pictures", "videos": "Videos", "música": "Music", "musica": "Music", "onedrive": "OneDrive"}
NAMES = {"Downloads": "Descargas", "Documents": "Documentos", "Desktop": "Escritorio", "Pictures": "Imágenes",
         "Videos": "Videos", "Music": "Música", "OneDrive": "OneDrive"}
SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", "$recycle.bin"}
F = r"(?:en |de )?(?:la carpeta |mis |mi |la |las |los )?(?P<f>descargas|documentos|escritorio|im[aá]genes|fotos|videos|m[uú]sica|onedrive)"

USAGE = re.compile(r"\bqu[eé] (?:me )?(?:ocupa|est[aá] ocupando|est[aá] llenando|llena) (?:tanto )?(?:lugar|espacio|el disco|la compu)\b|"
                   r"\bqu[eé] carpetas (?:pesan|ocupan) m[aá]s\b|\bd[oó]nde (?:se me )?(?:va|fue) el espacio\b", re.I)
SIZE = re.compile(r"\bcu[aá]nto (?:ocupa|pesa|ocupan|pesan)\s+" + F + r"\b", re.I)
BIG = re.compile(r"\b(?:cu[aá]les son )?(?:los )?archivos m[aá]s (?:grandes|pesados)(?:\s+" + F + r")?\b", re.I)
DUP = re.compile(r"\b(?:tengo |hay )?(?:archivos|fotos|cosas) (?:repetid[oa]s|duplicad[oa]s)(?:\s+" + F + r")?\b", re.I)
CLEAN = re.compile(r"\babr[ií](?:me)? (?:el )?(?:liberador de espacio|sensor de almacenamiento|almacenamiento de windows)\b", re.I)

_say = print
state = {"busy": False}


def start(say):
    global _say
    _say = say


def _gb(n):
    if n >= 1024 ** 3:
        return f"{n / 1024 ** 3:.1f} GB".replace(".", ",")
    if n >= 1024 ** 2:
        return f"{n / 1024 ** 2:.0f} MB"
    return f"{max(1, n // 1024)} KB"


def walk(root, deadline=None):
    """(ruta, tamaño) de cada archivo; sin seguir accesos directos ni carpetas de código."""
    stack = [str(root)]
    while stack:
        if deadline and time.time() > deadline:
            return
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            if e.name.lower() not in SKIP:
                                stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            yield e.path, e.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass


def size_of(root, deadline=None):
    return sum(s for _, s in walk(root, deadline))


def recycle_bin():
    class Q(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_ulong), ("i64Size", ctypes.c_longlong), ("i64NumItems", ctypes.c_longlong)]
    q = Q()
    q.cbSize = ctypes.sizeof(Q)
    try:
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(q)) == 0:
            return q.i64Size, q.i64NumItems
    except Exception:
        pass
    return 0, 0


def _folder(word):
    w = word.lower()
    return HOME / FOLDERS.get(w, FOLDERS.get(w.replace("á", "a").replace("ú", "u"), "Documents"))


def usage_text():
    deadline = time.time() + 120
    rows = []
    for key in dict.fromkeys(FOLDERS.values()):
        p = HOME / key
        if p.is_dir():
            rows.append((NAMES[key], size_of(p, deadline)))
    rb, n = recycle_bin()
    rows.append(("la papelera", rb))
    tmp = Path(os.environ.get("TEMP", HOME / "AppData" / "Local" / "Temp"))
    rows.append(("los archivos temporales", size_of(tmp, deadline)))
    rows = sorted((r for r in rows if r[1] > 50 * 1024 ** 2), key=lambda r: -r[1])
    if not rows:
        return "Tus carpetas casi no ocupan lugar."
    out = "Lo que más ocupa: " + "; ".join(f"{name}, {_gb(s)}" for name, s in rows[:6]) + "."
    if rb > 1024 ** 3 or any(name == "los archivos temporales" and s > 2 * 1024 ** 3 for name, s in rows):
        out += " La papelera y los temporales se pueden vaciar sin perder nada tuyo: decime «abrí el liberador de espacio» y lo hacés vos."
    return out


def folder_text(p):
    if not p.is_dir():
        return f"No tenés la carpeta {p.name}."
    total = 0
    inside = {}
    for f, s in walk(p, time.time() + 120):
        total += s
        rel = Path(f).relative_to(p).parts[0]
        inside[rel] = inside.get(rel, 0) + s
    top = sorted(inside.items(), key=lambda kv: -kv[1])[:3]
    name = NAMES.get(p.name, p.name)
    return f"{name} ocupa {_gb(total)}." + (" Lo que más pesa: " + "; ".join(f"{k}, {_gb(v)}" for k, v in top) + "." if top and total else "")


def big_text(roots):
    files = sorted((x for r in roots if r.is_dir() for x in walk(r, time.time() + 120)), key=lambda x: -x[1])[:5]
    if not files:
        return "No encontré archivos ahí."
    return "Los más pesados: " + "; ".join(f"{Path(f).name} ({_gb(s)}, en {NAMES.get(Path(f).relative_to(HOME).parts[0], Path(f).parent.name)})" for f, s in files) + "."


def _hash(path, limit=None):
    h = hashlib.blake2b(digest_size=16)
    with open(path, "rb") as fh:
        if limit:
            h.update(fh.read(limit))
        else:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    return h.digest()


def duplicates(roots, min_size=100 * 1024):
    by_size = {}
    for r in roots:
        if r.is_dir():
            for f, s in walk(r, time.time() + 180):
                if s >= min_size:
                    by_size.setdefault(s, []).append(f)
    groups = []
    for s, fs in by_size.items():
        if len(fs) < 2:
            continue
        by_head = {}
        for f in fs:
            try:
                by_head.setdefault(_hash(f, 65536), []).append(f)
            except OSError:
                pass
        for hs in by_head.values():
            if len(hs) < 2:
                continue
            full = {}
            for f in hs:
                try:
                    full.setdefault(_hash(f), []).append(f)
                except OSError:
                    pass
            groups += [(s, g) for g in full.values() if len(g) > 1]
    return sorted(groups, key=lambda g: -g[0] * (len(g[1]) - 1))


def dup_text(roots):
    groups = duplicates(roots)
    if not groups:
        return "No encontré archivos repetidos (de más de 100 KB)."
    extra = sum(s * (len(g) - 1) for s, g in groups)
    ex = "; ".join(f"{Path(g[0]).name} ({len(g)} copias)" for _, g in groups[:3])
    return (f"Encontré {len(groups)} archivo{'s' if len(groups) != 1 else ''} con copias idénticas, que ocupan {_gb(extra)} de más. "
            f"Por ejemplo: {ex}. No borré nada; si querés, decime «ordená descargas» o borralas vos.")


def _bg(fn, *args):
    def run():
        try:
            msg = fn(*args)
        except Exception as e:
            log.warning(f"Almacenamiento: {e}")
            msg = "No pude revisar el espacio esta vez."
        state["busy"] = False
        _say(msg)
    if state["busy"]:
        return "Ya estoy revisando el espacio; en un ratito te digo."
    state["busy"] = True
    threading.Thread(target=run, daemon=True, name="storage").start()
    return "Dale, me fijo qué ocupa lugar. Te aviso."


def handle(text):
    t = text.strip(" ¡¿?")
    if CLEAN.search(t):
        os.startfile("ms-settings:storagesense")
        return "Te abrí Almacenamiento de Windows: ahí podés vaciar temporales y la papelera vos mismo.", None
    if m := DUP.search(t):
        roots = [_folder(m.group("f"))] if m.group("f") else [HOME / k for k in ("Downloads", "Documents", "Desktop", "Pictures", "Videos", "Music")]
        return _bg(dup_text, roots), None
    if m := BIG.search(t):
        roots = [_folder(m.group("f"))] if m.group("f") else [HOME / k for k in dict.fromkeys(FOLDERS.values())]
        return _bg(big_text, roots), None
    if m := SIZE.search(t):
        return _bg(folder_text, _folder(m.group("f"))), None
    if USAGE.search(t):
        return _bg(usage_text), None
    return None, None
