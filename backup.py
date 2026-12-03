"""Catálogo 130: respaldo de lo que Her sabe de vos (her.db: recuerdos, charlas, listas, ajustes…).

- Automático: una copia por día al arrancar, en Documentos\\Her respaldos (no borra copias viejas).
- "hacé un respaldo" / "respaldá tus datos" → una copia ahora.
- "¿cuándo fue el último respaldo?" / "¿qué respaldos tenés?".
- "restaurá el respaldo de ayer" / "volvé al último respaldo" → pregunta antes y, antes de pisar nada,
  guarda la base actual como otro respaldo. Se aplica al reiniciar Her.
Usa la copia en caliente de SQLite: sirve aunque Her esté escribiendo."""
import logging
import re
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

import chats
import confirm

log = logging.getLogger("backup")

DIR = Path.home() / "Documents" / "Her respaldos"
PENDING = Path(__file__).with_name("her.db.restaurar")   # se aplica al arrancar (her.db no se pisa con Her andando)

MAKE = re.compile(r"\b(?:hac[eé](?:me)?|cre[aá]|guard[aá]) (?:un |una )?(?:respaldo|backup|copia de seguridad)\b|\brespald[aá] (?:tus |mis |los )?datos\b", re.I)
WHEN = re.compile(r"\bcu[aá]ndo (?:fue|hiciste) (?:el )?[uú]ltimo (?:respaldo|backup)\b|\bqu[eé] (?:respaldos|backups) (?:ten[eé]s|hay)\b", re.I)
RESTORE = re.compile(r"\b(?:restaur[aá]|volv[eé] a?l?|recuper[aá])\s+(?:el\s+)?(?:respaldo|backup)(?:\s+(?:de\s+)?(?P<when>ayer|anteayer|hoy|del?\s+\d{1,2}(?:/\d{1,2})?))?\b|"
                     r"\bvolv[eé] al [uú]ltimo (?:respaldo|backup)\b", re.I)


def _name(at):
    return f"her-{at:%Y%m%d-%H%M%S}.db"


def make(reason="manual"):
    """Copia en caliente de her.db. Devuelve la ruta."""
    DIR.mkdir(parents=True, exist_ok=True)
    dest = DIR / _name(datetime.now())
    n = 1
    while dest.exists():   # dos en el mismo segundo: nunca se pisa uno
        dest = DIR / f"{dest.stem.split('_')[0]}_{n}.db"
        n += 1
    src = sqlite3.connect(chats.DB)
    out = sqlite3.connect(dest)
    with out:
        src.backup(out)
    src.close()
    out.close()
    log.info(f"Respaldo ({reason}): {dest.name} ({dest.stat().st_size // 1024} KB)")
    return dest


def all_backups():
    return sorted(DIR.glob("her-*.db"), key=lambda p: p.stat().st_mtime) if DIR.exists() else []


def _when(p):
    return datetime.strptime(p.stem[4:].split("_")[0], "%Y%m%d-%H%M%S")


def daily():
    """Al arrancar: si hoy no hay copia, se hace una (en segundo plano)."""
    def run():
        try:
            if PENDING.exists():
                return
            if not any(_when(p).date() == datetime.now().date() for p in all_backups()):
                make("diario")
        except Exception as e:
            log.warning(f"No pude hacer el respaldo diario ({e})")
    threading.Thread(target=run, daemon=True).start()


def apply_pending():
    """her.py, antes de abrir nada: si se pidió restaurar, reemplaza her.db."""
    if PENDING.exists():
        shutil.move(PENDING, chats.DB)
        log.info("Respaldo restaurado")
        return True
    return False


def _ago(at):
    d = (datetime.now().date() - at.date()).days
    day = "hoy" if d == 0 else "ayer" if d == 1 else f"el {at:%d/%m}"
    return f"{day} a las {at:%H:%M}"


def _pick(when):
    bs = all_backups()
    if not bs:
        return None
    if not when:
        return bs[-1]
    w = when.lower().replace("del ", "").replace("de ", "").strip()
    today = datetime.now().date()
    if w in ("hoy", "ayer", "anteayer"):
        day = today - timedelta(days={"hoy": 0, "ayer": 1, "anteayer": 2}[w])
    else:
        d, _, m = w.partition("/")
        try:
            day = today.replace(day=int(d), month=int(m) if m else today.month)
        except ValueError:
            return None
    same = [p for p in bs if _when(p).date() == day]
    return same[-1] if same else None


def handle(text):
    t = text.strip(" ¡¿")
    if m := RESTORE.search(t):
        p = _pick(m.group("when"))
        if not p:
            return "No tengo un respaldo de ese día.", None
        def do():
            make("antes de restaurar")   # nada se pierde: lo de ahora queda como otro respaldo
            shutil.copy2(p, PENDING)
            return f"Listo. Cuando me reinicies vuelvo al respaldo de {_ago(_when(p))}. Lo de ahora quedó guardado como otro respaldo."
        return confirm.ask(f"¿Vuelvo al respaldo de {_ago(_when(p))}? Lo que guardé después se reemplaza (antes hago una copia).", do), None
    if MAKE.search(t):
        p = make()
        return f"Listo, respaldé todo lo que sé: {p.stat().st_size // 1024} kilobytes en Documentos, carpeta Her respaldos.", None
    if WHEN.search(t):
        bs = all_backups()
        if not bs:
            return "Todavía no hice ningún respaldo.", None
        return f"Tengo {len(bs)} respaldo{'s' if len(bs) > 1 else ''}; el último, {_ago(_when(bs[-1]))}.", None
    return None, None
