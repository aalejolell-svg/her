"""Catálogo 121: relaciones (quién es quién en tu vida).

- "Juan es mi hermano", "Sofi es mi mejor amiga", "Martín es el novio de Sofi", "Laura es mi jefa"
- "el cumple de Juan es el 5 de marzo" → el día anterior y ese día a la mañana te lo recuerda
- "¿quién es Sofi?" → "Tu mejor amiga; es la novia de Martín; cumple el …"
- "¿quiénes son mis amigos?", "¿cuándo cumple Juan?", "¿qué cumpleaños hay este mes?"
Si alguien cambia ("Laura ya no es mi jefa", "ahora Laura es mi amiga"), queda lo nuevo."""
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import chats

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
PERSON = r"(?P<who>[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+(?: [A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)?)"
REL = re.compile(r"^(?:\w+,\s*)?(?:ahora\s+)?" + PERSON + r" es (?P<rel>(?:mi|el|la) [\wáéíóúñ ]{2,30}?)[.!]*$")
NOT = re.compile(r"^(?:\w+,\s*)?" + PERSON + r" ya no es (?:mi|el|la) [\wáéíóúñ ]{2,30}?[.!]*$")
BDAY = re.compile(r"\b(?:el )?(?:cumple(?:a[ñn]os)?) de " + PERSON + r" es (?:el )?(?P<d>\d{1,2}) de (?P<m>" + "|".join(MONTHS) + r")\b", re.I)
WHO = re.compile(r"^(?:¿\s*)?qui[eé]n es " + PERSON + r"\s*\??$", re.I)
GROUP = re.compile(r"\bqui[eé]nes son mis (?P<g>[\wáéíóúñ]+)\b", re.I)
WHEN = re.compile(r"\bcu[aá]ndo (?:cumple|es el cumple(?:a[ñn]os)? de) " + PERSON, re.I)
MONTH = re.compile(r"\bqu[eé] cumplea[ñn]os hay (?:este mes|en (?P<m>" + "|".join(MONTHS) + r"))\b|\bqui[eé]n cumple (?:este mes|pronto)\b", re.I)
KIN = re.compile(r"\b(?:herman|prim|amig|novi|parej|espos|mujer|marido|jef|compa|viej|mam[aá]|pap[aá]|madre|padre|t[ií][oa]|abuel|"
                 r"hij|sobrin|vecin|profe|cu[ñn]ad|suegr|ex\b|soci|perr|gat|m[eé]dic|psic[oó]log|terapeuta|nuera|yerno|ahijad|padrino|madrina|"
                 r"roommate|conocid|cliente|entrenador)", re.I)
FIELDS = {"teléfono": "phone", "telefono": "phone", "celular": "phone", "número": "phone", "numero": "phone", "cel": "phone",
          "mail": "email", "email": "email", "correo": "email", "dirección": "address", "direccion": "address"}
SAY_FIELD = {"phone": "el teléfono", "email": "el mail", "address": "la dirección"}
FIELD = r"(?P<f>tel[eé]fono|celular|cel|n[uú]mero|mail|email|correo|direcci[oó]n)"
SET = re.compile(r"^(?:\w+,\s*)?(?:anot[aá] (?:que )?)?(?:el |la )?" + FIELD + r" de " + PERSON + r" es\s+(?P<v>.+?)[.!]*$")
GET = re.compile(r"\b(?:cu[aá]l es |pasame |decime |dame )?(?:el |la )?" + FIELD + r" de " + PERSON + r"\s*\??$")
COPY = re.compile(r"^(?:\w+,\s*)?copi[aá](?:me)? (?:el |la )?" + FIELD + r" de " + PERSON + r"[.!]*$")
CONTACTS = re.compile(r"\bqu[eé] contactos tengo\b|\bmis contactos\b", re.I)
NOT_PEOPLE = {"Esto", "Eso", "Hoy", "Mañana", "Ayer", "Ella", "Él", "Ese", "Esa", "Todo", "Nada", "Her", "Jarvis"}


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS people (name TEXT PRIMARY KEY, rel TEXT, of TEXT, bday TEXT, told TEXT)")
    cols = [c[1] for c in con.execute("PRAGMA table_info(people)")]
    for c in ("phone", "email", "address"):   # catálogo 240: datos de contacto
        if c not in cols:
            con.execute(f"ALTER TABLE people ADD COLUMN {c} TEXT")
    return con


def _get(name):
    with _db() as con:
        return con.execute("SELECT name, rel, of, bday FROM people WHERE lower(name) = lower(?)", (name,)).fetchone()


def _upsert(name, **kw):
    with _db() as con:
        con.execute("INSERT INTO people (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (name,))
        for k, v in kw.items():
            con.execute(f"UPDATE people SET {k} = ? WHERE lower(name) = lower(?)", (v, name))


def _bday_text(b):
    m, d = map(int, b.split("-"))
    return f"{d} de {MONTHS[m - 1]}"


def _next_bday(b, today):
    m, d = map(int, b.split("-"))
    y = today.year + ((m, d) < (today.month, today.day))
    try:
        return date(y, m, d)
    except ValueError:   # 29 de febrero en año no bisiesto
        return date(y, 3, 1)


def describe(row):
    name, rel, of, bday = row
    bits = []
    if rel:
        bits.append(f"es tu {rel}" if not of else f"es {rel} de {of}")
    with _db() as con:
        linked = con.execute("SELECT name, rel FROM people WHERE lower(of) = lower(?)", (name,)).fetchall()
    bits += [f"{n} es su {r.split(' ', 1)[1]}" for n, r in linked]   # "la novia" → "Martín es su novio"
    if bday:
        bits.append(f"cumple el {_bday_text(bday)}")
    with _db() as con:
        extra = con.execute("SELECT phone, email FROM people WHERE name = ?", (name,)).fetchone()
    if extra and (extra[0] or extra[1]):
        bits.append("tengo su " + " y su ".join(w for w, v in (("teléfono", extra[0]), ("mail", extra[1])) if v))
    return f"{name}: " + "; ".join(bits) + "." if bits else None


def _value(field, v):
    v = v.strip()
    if field == "phone":
        clean = re.sub(r"\s+", " ", re.sub(r"[^\d+ ]", " ", v)).strip()   # como lo dictaste: "11 2345 6789"
        return clean if len(re.sub(r"\D", "", clean)) >= 6 else None
    if field == "email":
        v = v.lower().replace(" arroba ", "@").replace(" punto ", ".").replace(" ", "")
        return v if re.fullmatch(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", v) else None
    return v


def _spell_phone(p):
    if " " in p:
        return p
    d = re.sub(r"\D", "", p)   # sin espacios: de a 4 desde el final ("11 2345 6789")
    return " ".join(x for x in (d[:-8], d[-8:-4], d[-4:]) if x) if len(d) >= 8 else d


def handle(text):
    t = text.strip(" ¡¿")
    if m := SET.match(t):
        field = FIELDS[m.group("f").lower()]
        v = _value(field, m.group("v"))
        if not v:
            return f"Eso no parece {'un teléfono' if field == 'phone' else 'un mail' if field == 'email' else 'una dirección'}. Decímelo de nuevo.", None
        _upsert(m.group("who"), **{field: v})
        return f"{'Anotada' if field == 'address' else 'Anotado'} {SAY_FIELD[field]} de {m.group('who')}" + (f": {_spell_phone(v)}." if field == "phone" else f": {v}."), None
    if (m := COPY.match(t)) or (m := GET.search(t)):
        field = FIELDS[m.group("f").lower()]
        row = _get(m.group("who"))
        with _db() as con:
            v = con.execute(f"SELECT {field} FROM people WHERE lower(name) = lower(?)", (m.group("who"),)).fetchone() if row else None
        if not v or not v[0]:
            return f"No tengo {SAY_FIELD[field]} de {m.group('who')}. Decime «{SAY_FIELD[field]} de {m.group('who')} es …».", None
        if COPY.match(t):
            import clip
            clip.write(re.sub(r"[^\d+]", "", v[0]) if field == "phone" else v[0])
            return f"Copié {SAY_FIELD[field]} de {row[0]}: pegalo donde quieras.", None
        return f"{SAY_FIELD[field].capitalize()} de {row[0]} es {_spell_phone(v[0]) if field == 'phone' else v[0]}.", None
    if CONTACTS.search(t):
        with _db() as con:
            rows = con.execute("SELECT name, phone, email FROM people WHERE phone IS NOT NULL OR email IS NOT NULL ORDER BY name").fetchall()
        if not rows:
            return "No tengo datos de contacto. Decime «el teléfono de Juan es …».", None
        return f"Tengo datos de {len(rows)}: " + ", ".join(n + (" (tel" + (" y mail)" if e else ")") if p else " (mail)") for n, p, e in rows) + ".", None
    if m := BDAY.search(t):
        mo = MONTHS.index(m.group("m").lower()) + 1
        try:
            date(2024, mo, int(m.group("d")))
        except ValueError:
            return None, None   # fecha imposible: que la frene validate / el cerebro
        _upsert(m.group("who"), bday=f"{mo:02d}-{int(m.group('d')):02d}")
        return f"Anotado: {m.group('who')} cumple el {int(m.group('d'))} de {m.group('m').lower()}. Te aviso el día antes y ese día.", None
    if (m := REL.match(t)) and m.group("who") not in NOT_PEOPLE and KIN.search(m.group("rel")):
        rel = m.group("rel")
        if rel.lower().startswith("mi "):
            _upsert(m.group("who"), rel=rel[3:].strip(), of=None)
            return f"Anotado: {m.group('who')} es tu {rel[3:].strip()}.", None
        if mm := re.match(r"(?:el|la) (?P<r>[\wáéíóúñ ]+?) de " + PERSON + "$", rel):
            _upsert(m.group("who"), rel=f"{rel.split()[0]} {mm.group('r')}", of=mm.group("who"))
            return f"Anotado: {m.group('who')} es {rel}.", None
        return None, None
    if (m := NOT.match(t)) and _get(m.group("who")):
        _upsert(m.group("who"), rel=None, of=None)
        return f"Listo, ya no tengo a {m.group('who')} con esa relación.", None
    if m := WHO.match(t):
        row = _get(m.group("who"))
        return (describe(row), None) if row and describe(row) else (None, None)
    if m := WHEN.search(t):
        row = _get(m.group("who"))
        if not row or not row[3]:
            return f"No tengo anotado el cumple de {m.group('who')}. Decime «el cumple de {m.group('who')} es el …».", None
        nxt = _next_bday(row[3], date.today())
        left = (nxt - date.today()).days
        return f"{row[0]} cumple el {_bday_text(row[3])}" + (" ¡hoy!" if left == 0 else f": faltan {left} días."), None
    if m := GROUP.search(t):
        g = m.group("g").lower()
        stem = g[:5].rstrip("s")
        with _db() as con:
            rows = con.execute("SELECT name, rel FROM people WHERE of IS NULL AND rel IS NOT NULL").fetchall()
        hit = [n for n, r in rows if r.lower()[:len(stem)] == stem or stem in r.lower()]
        if not hit:
            return None, None
        return f"Tengo anotados: {', '.join(hit)}.", None
    if m := MONTH.search(t):
        mo = MONTHS.index(m.group("m").lower()) + 1 if m.group("m") else date.today().month
        with _db() as con:
            rows = con.execute("SELECT name, bday FROM people WHERE bday LIKE ?", (f"{mo:02d}-%",)).fetchall()
        if not rows:
            return f"No tengo cumpleaños anotados en {MONTHS[mo - 1]}.", None
        return f"En {MONTHS[mo - 1]} cumplen: " + ", ".join(f"{n} el {int(b[3:])}" for n, b in sorted(rows, key=lambda r: r[1])) + ".", None
    return None, None


def due(today=None):
    """Avisos de cumpleaños de hoy y mañana que todavía no se dijeron hoy."""
    today = today or date.today()
    out = []
    with _db() as con:
        rows = con.execute("SELECT name, bday, told FROM people WHERE bday IS NOT NULL").fetchall()
        for name, b, told in rows:
            left = (_next_bday(b, today) - today).days
            if left in (0, 1) and told != today.isoformat():
                out.append(f"Hoy cumple {name}: ¡no te olvides de saludar!" if left == 0 else f"Mañana cumple {name}.")
                con.execute("UPDATE people SET told = ? WHERE name = ?", (today.isoformat(), name))
    return out


def start(say, quiet=lambda: False):
    def loop():
        while True:
            if datetime.now().hour >= 9 and not quiet():
                for msg in due():
                    say(msg)
            time.sleep(600)
    threading.Thread(target=loop, daemon=True, name="people").start()
