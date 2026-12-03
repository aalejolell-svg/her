"""Catálogo 99-102: historial de comandos, repetir, favoritos y alias.

- 99 Historial: "¿qué te pedí hoy?", "historial de comandos", "¿qué fue lo último que te pedí?".
  Se anotan solo las órdenes que Her hizo sola (no la charla), en her.db.
- 100 Repetir: "otra vez", "de nuevo", "repetí lo último", "hacelo de nuevo" → vuelve a hacer la última orden.
  "¿qué dijiste?" / "repetí lo que dijiste" → repite lo último que dijo.
- 101 Favoritos: "guardá eso en favoritos" (la última orden), "agregá a favoritos: abrí Spotify",
  "¿cuáles son mis favoritos?", "favorito 2" / "el favorito de Spotify", "sacá el 2 de favoritos".
- 102 Alias: "cuando diga Spoti, es Spotify" / "alias: la tele = el G24F" → se reemplaza antes de entender.
  "¿qué alias tengo?", "borrá el alias Spoti"."""
import logging
import re
import sqlite3
import time
from datetime import datetime

import chats

log = logging.getLogger("commands")

NO_HISTORY = {"commands", "confirm", "stop", "wake", "presence", "metrics", "selfdesc"}   # no son "órdenes" que repetir

HIST = re.compile(r"\bhistorial de (?:comandos|[oó]rdenes|pedidos)\b|\bqu[eé] te (?:ped[ií]|mand[eé]) hoy\b|\bqu[eé] (?:cosas )?te ped[ií] hoy\b", re.I)
LAST = re.compile(r"\b(?:qu[eé]|cu[aá]l) (?:fue )?(?:lo [uú]ltimo|la [uú]ltima (?:orden|cosa)) que te ped[ií]\b", re.I)
AGAIN = re.compile(r"^(?:\w+,\s*)?(?:otra vez|de nuevo|una vez m[aá]s|hac[eé]lo (?:otra vez|de nuevo)|"
                   r"repet[ií] (?:lo [uú]ltimo|eso|la [uú]ltima orden|el [uú]ltimo comando)|lo mismo de antes)[.!]*$", re.I)
SAID = re.compile(r"^(?:\w+,\s*)?(?:¿?qu[eé] dijiste\??|repet[ií] lo que dijiste|repetime lo [uú]ltimo|no te escuch[eé],? repet[ií])[.!?]*$", re.I)
FAV_LAST = re.compile(r"\b(?:guard[aá]|agreg[aá]|pon[eé]) (?:eso|esa orden|lo [uú]ltimo|esto) (?:en|a|como) (?:mis )?favoritos?\b", re.I)
FAV_ADD = re.compile(r"^(?:\w+,\s*)?(?:agreg[aá]|guard[aá]|sum[aá]) a (?:mis )?favoritos\s*[:,]?\s*(?P<cmd>.+?)[.!]*$", re.I)
FAV_LIST = re.compile(r"\b(?:cu[aá]les son |qu[eé] tengo en )?mis favoritos\b|\bqu[eé] favoritos tengo\b", re.I)
FAV_RUN = re.compile(r"^(?:\w+,\s*)?(?:hac[eé] |corr[eé] |us[aá] )?(?:el )?favorito\s+(?:(?:n[uú]mero\s+)?(?P<n>\d+|uno|dos|tres|cuatro|cinco)|de\s+(?P<q>.+?))[.!]*$", re.I)
FAV_DEL = re.compile(r"^(?:\w+,\s*)?(?:sac[aá]|borr[aá]|quit[aá])\s+(?:el\s+)?(?:(?:n[uú]mero\s+)?(?P<n>\d+|uno|dos|tres|cuatro|cinco)|(?P<q>.+?))\s+de\s+(?:mis\s+)?favoritos[.!]*$", re.I)
ALIAS_ADD = re.compile(r"^(?:\w+,\s*)?(?:cuando (?:te )?diga\s+[«\"']?(?P<a>[\w ]{2,30}?)[»\"']?\s*,?\s*(?:es|quiero decir|significa|me refiero a)\s+"
                       r"|alias\s*:?\s*(?P<a2>[\w ]{2,30}?)\s*(?:=|es)\s+)[«\"']?(?P<b>.+?)[»\"']?[.!]*$", re.I)
ALIAS_LIST = re.compile(r"\bqu[eé] alias tengo\b|\bmis alias\b", re.I)
ALIAS_DEL = re.compile(r"^(?:\w+,\s*)?(?:borr[aá]|sac[aá]|elimin[aá])\s+el alias\s+[«\"']?(?P<a>.+?)[»\"']?[.!]*$", re.I)
NUM = {"uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}

run_local = None    # her.py: hace una orden local y devuelve (respuesta, después)
last_said = None    # her.py: lo último que dijo Her (clip.last_said)
_last = [None]      # última orden repetible (texto ya entendido)
_aliases = []       # cache [(alias, texto)]


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS cmd_history (at REAL, text TEXT, module TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS favorites (id INTEGER PRIMARY KEY, text TEXT UNIQUE)")
    con.execute("CREATE TABLE IF NOT EXISTS aliases (alias TEXT PRIMARY KEY, text TEXT)")
    return con


def record(text, module):
    """her.py, después de cada orden local que salió bien."""
    if module in NO_HISTORY:
        return
    _last[0] = text
    with _db() as con:
        con.execute("INSERT INTO cmd_history VALUES (?, ?, ?)", (time.time(), text, module))


# ── Alias ──────────────────────────────────────────────────────────────────────────────
def aliases():
    if not _aliases:
        with _db() as con:
            _aliases.extend(con.execute("SELECT alias, text FROM aliases ORDER BY length(alias) DESC").fetchall())
        if not _aliases:
            _aliases.append(("", ""))   # marca de "ya leído, no hay"
    return [a for a in _aliases if a[0]]


def apply(text):
    """Reemplaza los alias (palabras enteras, sin importar mayúsculas). No en las órdenes de alias mismas."""
    if re.search(r"\balias\b", text, re.I) or ALIAS_ADD.match(text.strip(" ¡¿")):
        return text
    for a, b in aliases():
        text = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, text, flags=re.I)
    return text


def _say_list(items):
    return "; ".join(f"{i}, {t}" for i, t in enumerate(items, 1))


def _favs():
    with _db() as con:
        return [t for (t,) in con.execute("SELECT text FROM favorites ORDER BY id")]


def _pick(favs, n, q):
    if n:
        k = NUM.get(n.lower()) or int(n)
        return favs[k - 1] if 0 < k <= len(favs) else None
    q = q.lower()
    return next((f for f in favs if q in f.lower()), None)


def _run(text):
    answer, after = run_local(text)
    return (answer or f"«{text}» no lo pude hacer sola."), after


def handle(text):
    t = text.strip(" ¡¿")
    if SAID.match(t):
        said = last_said() if last_said else None
        return (f"Dije: {said}" if said else "Todavía no dije nada."), None
    if AGAIN.match(t):
        if not _last[0]:
            return "No tengo una orden anterior para repetir.", None
        log.info(f"Repite: {_last[0]!r}")
        return _run(_last[0])
    if HIST.search(t):
        start = datetime.now().replace(hour=0, minute=0, second=0).timestamp()
        with _db() as con:
            rows = con.execute("SELECT at, text FROM cmd_history WHERE at >= ? ORDER BY at", (start,)).fetchall()
        if not rows:
            return "Hoy no me pediste ninguna orden.", None
        shown = rows[-8:]
        more = f" (y {len(rows) - 8} antes)" if len(rows) > 8 else ""
        return f"Hoy me pediste {len(rows)}{more}: " + "; ".join(
            f"a las {datetime.fromtimestamp(a):%H:%M}, {x}" for a, x in shown) + ".", None
    if LAST.search(t):
        with _db() as con:
            row = con.execute("SELECT at, text FROM cmd_history ORDER BY at DESC LIMIT 1").fetchone()
        return (f"Lo último fue «{row[1]}», a las {datetime.fromtimestamp(row[0]):%H:%M}." if row else "Todavía no me pediste nada."), None
    # Favoritos
    if FAV_LAST.search(t):
        if not _last[0]:
            return "No tengo una orden reciente para guardar.", None
        return _fav_add(_last[0]), None
    if m := FAV_ADD.match(t):
        return _fav_add(m.group("cmd")), None
    if FAV_LIST.search(t):
        favs = _favs()
        return (f"Tus favoritos: {_say_list(favs)}." if favs else "No tenés favoritos. Decime «guardá eso en favoritos» después de una orden."), None
    if m := FAV_DEL.match(t):
        favs = _favs()
        hit = _pick(favs, m.group("n"), m.group("q") or "")
        if not hit:
            return "No encuentro ese favorito.", None
        with _db() as con:
            con.execute("DELETE FROM favorites WHERE text = ?", (hit,))
        return f"Saqué «{hit}» de favoritos.", None
    if m := FAV_RUN.match(t):
        hit = _pick(_favs(), m.group("n"), m.group("q") or "")
        if not hit:
            return "No encuentro ese favorito.", None
        return _run(hit)
    # Alias
    if m := ALIAS_ADD.match(t):
        a, b = (m.group("a") or m.group("a2")).strip(), m.group("b").strip()
        if a.lower() == b.lower() or len(a) < 2:
            return None, None
        with _db() as con:
            con.execute("INSERT OR REPLACE INTO aliases VALUES (?, ?)", (a.lower(), b))
        _aliases.clear()
        return f"Listo: cuando digas «{a}», entiendo «{b}».", None
    if ALIAS_LIST.search(t):
        al = aliases()
        return (("Tus alias: " + "; ".join(f"{a} es {b}" for a, b in al) + ".") if al else "No tenés alias."), None
    if m := ALIAS_DEL.match(t):
        with _db() as con:
            n = con.execute("DELETE FROM aliases WHERE alias = ?", (m.group("a").strip().lower(),)).rowcount
        _aliases.clear()
        return ("Borré ese alias." if n else "No tengo ese alias."), None
    return None, None


def _fav_add(cmd):
    cmd = cmd.strip().rstrip(".")
    with _db() as con:
        con.execute("INSERT OR IGNORE INTO favorites (text) VALUES (?)", (cmd,))
    n = len(_favs())
    return f"Guardado en favoritos: «{cmd}». Tenés {n}; decime «favorito {_favs().index(cmd) + 1}» para usarlo."
