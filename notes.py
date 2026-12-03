"""Catálogo 219: gestión de apuntes (notas por materia).

- "apunte de análisis: la derivada de una constante es cero" → queda en la materia análisis
- "¿qué apunté de análisis?" → los últimos apuntes de esa materia
- "buscá en mis apuntes derivada" → los apuntes que la mencionan, de cualquier materia
- "¿de qué materias tengo apuntes?"
- "exportá los apuntes de análisis" → un .md en Documentos\\Apuntes (nunca pisa: (2), (3)…) y "abrilo" lo abre
- "pasá mis apuntes de análisis a tarjetas" → arma tarjetas de estudio con Claude para repasar."""
import os
import re
import sqlite3
import time
from pathlib import Path

import chats

ADD = re.compile(r"^(?:\w+,\s*)?(?:apunte|apunt[aá]|anot[aá] en (?:los apuntes|mis apuntes)) (?:de|para) (?P<s>[\wáéíóúñ ]{2,30}?)\s*:\s*(?P<t>.+?)\s*$", re.I)
SHOW = re.compile(r"\bqu[eé] (?:apunt[eé]|tengo apuntado|hay en (?:los|mis) apuntes) (?:de|sobre) (?P<s>[\wáéíóúñ ]{2,30}?)\??$", re.I)
FIND = re.compile(r"^(?:\w+,\s*)?busc[aá](?:me)? en (?:mis|los) apuntes\s+(?P<q>.+?)[.!?]*$", re.I)
SUBJECTS = re.compile(r"\bde qu[eé] materias tengo apuntes\b|\bqu[eé] apuntes tengo\b", re.I)
EXPORT = re.compile(r"^(?:\w+,\s*)?export[aá](?:me)? (?:los|mis) apuntes de (?P<s>[\wáéíóúñ ]{2,30}?)[.!]*$", re.I)
OPEN = re.compile(r"^(?:\w+,\s*)?abr[ií](?:lo|los| el archivo de apuntes)[.!]*$", re.I)
CARDS = re.compile(r"^(?:\w+,\s*)?(?:pas[aá]|convert[ií]|hac[eé]) (?:mis|los) apuntes de (?P<s>[\wáéíóúñ ]{2,30}?) (?:a|en) tarjetas[.!]*$", re.I)
OUT = Path.home() / "Documents" / "Apuntes"

last = [None]


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, subject TEXT, text TEXT, at REAL, shown TEXT)")
    return con


def _subj(s):
    import study
    return study._plain(s)


def _of(subject):
    with _db() as con:
        return con.execute("SELECT text, at FROM notes WHERE subject = ? ORDER BY at", (_subj(subject),)).fetchall()


def handle(text):
    t = text.strip(" ¡¿")
    if m := ADD.match(t):
        with _db() as con:
            con.execute("INSERT INTO notes (subject, text, at, shown) VALUES (?, ?, ?, ?)",
                        (_subj(m.group("s")), m.group("t"), time.time(), m.group("s").strip().lower()))
            n = con.execute("SELECT COUNT(*) FROM notes WHERE subject = ?", (_subj(m.group("s")),)).fetchone()[0]
        return f"Apuntado en {m.group('s').strip()} (van {n}).", None
    if SUBJECTS.search(t):
        with _db() as con:
            rows = con.execute("SELECT COALESCE(MAX(shown), subject), COUNT(*) FROM notes GROUP BY subject ORDER BY MAX(at) DESC").fetchall()
        if not rows:
            return "Todavía no tenés apuntes. Decime «apunte de análisis: …».", None
        return "Tenés apuntes de: " + ", ".join(f"{s} ({n})" for s, n in rows) + ".", None
    if m := SHOW.search(t):
        rows = _of(m.group("s"))
        if not rows:
            return f"No tengo apuntes de {m.group('s').strip()}.", None
        last5 = rows[-5:]
        return f"De {m.group('s').strip()} tenés {len(rows)}" + (", los últimos" if len(rows) > 5 else "") + ": " + "; ".join(x for x, _ in last5) + ".", None
    if m := FIND.match(t):
        words = [w for w in re.findall(r"[\wáéíóúñ]+", m.group("q").lower()) if len(w) > 2]
        with _db() as con:
            rows = con.execute("SELECT COALESCE(shown, subject), text FROM notes ORDER BY at DESC").fetchall()
        hit = [(s, x) for s, x in rows if all(w[:5] in x.lower() for w in words)]
        if not hit:
            return f"No encontré «{m.group('q')}» en tus apuntes.", None
        return f"Encontré {len(hit)}: " + "; ".join(f"en {s}: {x}" for s, x in hit[:4]) + ".", None
    if m := EXPORT.match(t):
        rows = _of(m.group("s"))
        if not rows:
            return f"No tengo apuntes de {m.group('s').strip()} para exportar.", None
        from fileops import _free
        OUT.mkdir(parents=True, exist_ok=True)
        p = _free(OUT / f"Apuntes de {m.group('s').strip()}.md")
        body = f"# Apuntes de {m.group('s').strip()}\n\n" + "\n".join(f"- {x}  _({time.strftime('%d/%m/%Y', time.localtime(a))})_" for x, a in rows) + "\n"
        p.write_text(body, encoding="utf-8")
        last[0] = p
        return f"Listo: «{p.name}» en Documentos, carpeta Apuntes ({len(rows)} apuntes). Decime «abrilo» si querés verlo.", None
    if OPEN.match(t) and last[0] and last[0].exists():
        os.startfile(last[0])
        return f"Abro «{last[0].name}».", None
    if m := CARDS.match(t):
        rows = _of(m.group("s"))
        if not rows:
            return f"No tengo apuntes de {m.group('s').strip()}.", None
        import study
        raw = chats._ask_claude("Con estos apuntes, armá tarjetas de estudio en español: una por línea, exactamente así: "
                                "P: pregunta corta | R: respuesta corta. Solo con lo que dicen los apuntes, máximo 10. Nada más.\n\n"
                                + "\n".join(x for x, _ in rows[-40:]), timeout=60)
        made = 0
        for q, a in re.findall(r"P:\s*(.+?)\s*\|\s*R:\s*(.+?)\s*(?=\n|$)", raw):
            study.add(m.group("s"), q, a.rstrip("."))
            made += 1
        return (f"Armé {made} tarjetas de {m.group('s').strip()} con tus apuntes. Decime «repasemos {m.group('s').strip()}»." if made
                else "No me salieron las tarjetas; probá de nuevo."), None
    return None, None
