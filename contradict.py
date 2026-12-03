"""Catálogo 123: contradicciones en la memoria.

Si un dato nuevo contradice uno viejo ("Ale vive en Córdoba" → "Ale vive en Rosario", "le gusta el café" →
"no le gusta el café", "tiene 25 años" → "tiene 26 años"), el viejo queda marcado como reemplazado: deja de ir al
cerebro, no se borra, y "¿qué cambió de lo que sabés de mí?" lo cuenta."""
import re

FIRST = [(r"\bvivo\b", "vive"), (r"\btrabajo\b", "trabaja"), (r"\bestudio\b", "estudia"), (r"\btengo\b", "tiene"),
         (r"\bsoy\b", "es"), (r"\bme gustan?\b", "le gusta"), (r"\bodio\b", "odia"), (r"\bmi\b", "su"), (r"\bmis\b", "sus"),
         (r"\bestoy\b", "está"), (r"\ble gustan\b", "le gusta")]
SLOTS = [re.compile(p, re.I) for p in (
    r"^(?P<k>vive en)\s+(?P<v>.+)$",
    r"^(?P<k>es de)\s+(?P<v>[A-ZÁÉÍÓÚ].+)$",
    r"^(?P<k>trabaja (?:en|de|como))\s+(?P<v>.+)$",
    r"^(?P<k>estudia)\s+(?P<v>.+)$",
    r"^(?P<k>tiene)\s+(?P<v>\d+)\s+años$",
    r"^(?P<k>.+?\bse llama)\s+(?P<v>.+)$",
    r"^(?P<k>su .+?\b(?:favorit[oa]s?|preferid[oa]s?)\s+(?:es|son))\s+(?P<v>.+)$",
    r"^(?P<k>está (?:de novi[oa]|casad[oa]|soltero|soltera|separad[oa]))(?P<v>.*)$",
)]
LIKE = re.compile(r"^(?P<neg>no\s+)?(?P<verb>le gusta|odia|le encanta)\s+(?P<what>.+)$", re.I)
CHANGED = re.compile(r"\bqu[eé] (?:cambi[oó]|actualizaste|corregiste) de lo que sab[eé]s\b|\bqu[eé] datos (?:cambiaron|se actualizaron)\b", re.I)


def norm(text):
    t = re.sub(r"^\s*(?:ale(?: dijo:)?|él|ella)\s+", "", text.strip().rstrip("."), flags=re.I)
    for a, b in FIRST:
        t = re.sub(a, b, t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def slot(text):
    """(clave, valor) del dato, o None si no es de los que se pueden contradecir."""
    t = norm(text)
    if m := LIKE.match(t):
        liked = not m.group("neg") and m.group("verb").lower() != "odia"
        return f"gusto:{m.group('what').lower()}", "sí" if liked else "no"
    for rx in SLOTS:
        if m := rx.match(t):
            return m.group("k").lower(), (m.group("v") or "").strip().lower() or "sí"
    return None


def replaced_by(new, known):
    """Ids de `known` [(id, texto)] que `new` contradice."""
    s = slot(new)
    if not s:
        return []
    return [i for i, t in known if (o := slot(t)) and o[0] == s[0] and o[1] != s[1]]


def handle(text):
    if not CHANGED.search(text):
        return None, None
    import memory
    with memory._db() as con:
        rows = con.execute("SELECT o.text, n.text FROM facts o JOIN facts n ON n.id = o.replaced_by ORDER BY o.id DESC LIMIT 5").fetchall()
    if not rows:
        return "Nada: no me contaste nada que contradiga lo que ya sabía.", None
    return "Actualicé esto: " + "; ".join(f"antes «{memory.spoken(o)}», ahora «{memory.spoken(n)}»" for o, n in rows) + ".", None
