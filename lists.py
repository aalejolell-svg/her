"""Catálogo 236-237: listas y lista de compras (en her.db).

- "agregá leche y pan a la lista de compras", "anotá en la lista del súper: yerba, café",
  "agregá Interestelar a la lista de películas" (si no existe, la crea).
- "¿qué hay en la lista de compras?", "leeme la lista de películas", "¿qué listas tengo?".
- "ya compré la leche" / "sacá el pan de la lista de compras" / "taché la yerba".
- "vaciá la lista de compras" / "borrá la lista de películas" (pregunta antes).
- "creá una lista de regalos"."""
import logging
import re
import sqlite3
import time

import chats
import confirm

log = logging.getLogger("lists")

SHOP = {"compras", "compra", "super", "súper", "supermercado", "mercado", "almacén", "almacen", "chino", "verdulería", "verduleria"}
NAME = r"(?:la\s+)?lista\s+(?:de(?:l)?\s+(?:las\s+|los\s+)?)?(?P<list>[\wáéíóúñü ]{2,30}?)(?![\wáéíóúñü])"
ADD = re.compile(rf"^(?:\w+,\s*)?(?:agreg[aá]|sum[aá]|anot[aá]|pon[eé]|met[eé])\s+(?:en\s+{NAME}\s*:?\s*(?P<items2>.+?)|(?P<items>.+?)\s+(?:a|en)\s+{NAME.replace('list>', 'list2>')})[.!]*$", re.I)
SHOW = re.compile(rf"\b(?:qu[eé] (?:hay|tengo|falta) en|le[eé]me|decime|mostr[aá]me)\s+{NAME}[?.!]*$", re.I)
LISTS = re.compile(r"\bqu[eé] listas tengo\b|\bmis listas\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:ya\s+)?(?:compr[eé]|tach[eé]|tach[aá]|sac[aá]|borr[aá]|quit[aá])\s+(?:el |la |los |las )?(?P<items>.+?)"
                  rf"(?:\s+de\s+{NAME.replace('list>', 'list3>')})?[.!]*$", re.I)
CLEAR = re.compile(rf"^(?:\w+,\s*)?(?:vaci[aá]|borr[aá]|elimin[aá])\s+{NAME.replace('(?:la\\s+)?', 'la ')}[.!]*$", re.I)
MAKE = re.compile(rf"^(?:\w+,\s*)?(?:cre[aá]|arm[aá]|hac[eé])(?:me)?\s+una\s+{NAME.replace('(?:la\\s+)?', '')}[.!]*$", re.I)
SPLIT = re.compile(r"\s*,\s*(?:y\s+)?|\s+y\s+")


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS lists (name TEXT, item TEXT, at REAL, PRIMARY KEY (name, item))")
    con.execute("CREATE TABLE IF NOT EXISTS list_names (name TEXT PRIMARY KEY)")
    return con


def canon(name):
    n = (name or "").strip().lower()
    n = re.sub(r"^(?:las |los |la |el )", "", n)
    return "compras" if n in SHOP or not n else n


def _items(text):
    out = []
    for p in SPLIT.split(text.strip()):
        p = re.sub(r"^(?:un |una |unos |unas |el |la |los |las |de )", "", p.strip(" .!"), flags=re.I)
        if p:
            out.append(p)
    return out


def items(name):
    with _db() as con:
        return [i for (i,) in con.execute("SELECT item FROM lists WHERE name = ? ORDER BY at", (name,))]


def names():
    with _db() as con:
        return sorted({n for (n,) in con.execute("SELECT name FROM list_names UNION SELECT DISTINCT name FROM lists")})


def _join(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def _title(name):
    return "la lista de compras" if name == "compras" else f"la lista de {name}"


def add(name, new):
    with _db() as con:
        con.execute("INSERT OR IGNORE INTO list_names VALUES (?)", (name,))
        have = {i.lower() for (i,) in con.execute("SELECT item FROM lists WHERE name = ?", (name,))}
        fresh = [i for i in new if i.lower() not in have]
        con.executemany("INSERT OR IGNORE INTO lists VALUES (?, ?, ?)", [(name, i, time.time() + k / 1000) for k, i in enumerate(fresh)])
    return fresh


def remove(name, gone):
    """Saca lo que coincida (sin importar mayúsculas, o si el nombre está contenido). Devuelve lo sacado."""
    have = items(name)
    out = []
    for g in gone:
        hit = next((i for i in have if i.lower() == g.lower()), None) or next((i for i in have if g.lower() in i.lower() or i.lower() in g.lower()), None)
        if hit and hit not in out:
            out.append(hit)
    with _db() as con:
        con.executemany("DELETE FROM lists WHERE name = ? AND item = ?", [(name, i) for i in out])
    return out


def handle(text):
    t = text.strip(" ¡¿")
    if m := ADD.match(t):
        name = canon(m.group("list") or m.group("list2"))
        new = _items(m.group("items2") or m.group("items"))
        if not new:
            return None, None
        fresh = add(name, new)
        if not fresh:
            return f"Ya estaba en {_title(name)}.", None
        return f"Anotado en {_title(name)}: {_join(fresh)}. Van {len(items(name))}.", None
    if m := SHOW.search(t):
        name = canon(m.group("list"))
        xs = items(name)
        return (f"En {_title(name)} hay {len(xs)}: {_join(xs)}." if xs else f"{_title(name).capitalize()} está vacía."), None
    if LISTS.search(t):
        ns = names()
        if not ns:
            return "No tenés listas todavía. Decime «agregá pan a la lista de compras».", None
        return "Tus listas: " + "; ".join(f"{'compras' if n == 'compras' else n} ({len(items(n))})" for n in ns) + ".", None
    if m := CLEAR.match(t):
        name = canon(m.group("list"))
        if name not in names():
            return f"No tengo {_title(name)}.", None
        if name == "compras" and not items(name):
            return "La lista de compras ya está vacía.", None
        def do():
            with _db() as con:
                con.execute("DELETE FROM lists WHERE name = ?", (name,))
                if name != "compras":
                    con.execute("DELETE FROM list_names WHERE name = ?", (name,))
            return f"Listo, {'vacié' if name == 'compras' else 'borré'} {_title(name)}."
        return confirm.ask(f"¿{'Vacío' if name == 'compras' else 'Borro'} {_title(name)}? Tiene {len(items(name))} cosas.", do), None
    if m := MAKE.match(t):
        name = canon(m.group("list"))
        with _db() as con:
            con.execute("INSERT OR IGNORE INTO list_names VALUES (?)", (name,))
        return f"Creé {_title(name)}. Decime qué agrego.", None
    if m := DONE.match(t):
        name = canon(m.group("list3"))
        if not m.group("list3") and not re.match(r"^(?:\w+,\s*)?(?:ya\s+)?compr[eé]\b", t, re.I):
            return None, None   # "sacá la basura" no es de una lista; "ya compré X" sí (compras)
        gone = remove(name, _items(m.group("items")))
        if not gone:
            return (None, None) if not m.group("list3") else (f"Eso no estaba en {_title(name)}.", None)
        left = len(items(name))
        rest = f"Queda{'n' if left > 1 else ''} {left}" if left else "No queda nada"
        return f"Taché {_join(gone)}. {rest} en {_title(name)}.", None
    return None, None
