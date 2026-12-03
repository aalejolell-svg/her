"""Catálogo 114: proyectos.

- "empecé un proyecto: la tesis" / "nuevo proyecto: app de recetas"
- "en la tesis anotá: hablar con el director sobre el capítulo 2" (nota del proyecto)
- "agregá a la tesis la tarea: corregir la bibliografía" (pendiente, ligado al proyecto)
- "¿cómo va la tesis?" → cuánto hace que arrancó, notas, pendientes abiertos y hechos, lo último que anotaste
- "¿qué proyectos tengo?", "terminé el proyecto de la tesis" (queda como terminado, no se borra)."""
import re
import sqlite3
import time

import chats

NAME = r"(?:el proyecto (?:de |del )?|la |el |mi )?(?P<p>[\wáéíóúñ][\wáéíóúñ .\-]{1,40}?)"
NEW = re.compile(r"^(?:\w+,\s*)?(?:empec[eé]|arranqu[eé]|tengo|cre[aá]|abr[ií]) (?:un )?(?:nuevo )?proyecto\s*(?:nuevo\s*)?(?:llamado\s+|:\s*|de\s+)(?P<p>.+?)[.!]*$|"
                 r"^(?:\w+,\s*)?nuevo proyecto\s*:\s*(?P<p2>.+?)[.!]*$", re.I)
NOTE = re.compile(r"^(?:\w+,\s*)?en " + NAME + r",?\s+anot[aá](?:me)?\s*:?\s*(?P<n>.+?)[.!]*$", re.I)
TASK = re.compile(r"^(?:\w+,\s*)?agreg[aá] (?:a|al) " + NAME + r" (?:la )?tarea\s*:?\s*(?P<n>.+?)[.!]*$", re.I)
STATUS = re.compile(r"\bc[oó]mo (?:va|viene|vengo con|voy con) " + NAME + r"\s*\??$", re.I)
LIST = re.compile(r"\bqu[eé] proyectos tengo\b|\bmis proyectos\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:termin[eé]|cerr[aá]|finaliz[aá]) " + NAME + r"[.!]*$", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, name TEXT, created REAL, finished REAL)")
    con.execute("CREATE TABLE IF NOT EXISTS project_notes (id INTEGER PRIMARY KEY, project INTEGER, text TEXT, at REAL)")
    return con


def _stems(t):
    return {w[:4] for w in re.findall(r"[\wáéíóúñ]+", t.lower()) if len(w) > 2 and w not in ("proyecto", "del", "las", "los")}


def find(spoken, include_done=False):
    with _db() as con:
        rows = con.execute("SELECT id, name, created, finished FROM projects" + ("" if include_done else " WHERE finished IS NULL")).fetchall()
    want = _stems(spoken)
    best = max(((len(want & _stems(r[1])), r) for r in rows), default=(0, None))
    return best[1] if best[0] else None


def _ago(ts):
    d = int((time.time() - ts) // 86400)
    return "hoy" if d == 0 else "ayer" if d == 1 else f"hace {d} días" if d < 60 else f"hace {d // 30} meses"


def handle(text):
    t = text.strip(" ¡¿")
    if m := NEW.match(t):
        name = (m.group("p") or m.group("p2")).strip()
        name = re.sub(r"^(?:la|el|mi)\s+", "", name, flags=re.I)
        if find(name):
            return f"Ya tenés un proyecto parecido: «{find(name)[1]}».", None
        with _db() as con:
            con.execute("INSERT INTO projects (name, created) VALUES (?, ?)", (name, time.time()))
        return f"Listo, arranqué el proyecto «{name}». Decime «en {name} anotá: …» o «agregá a {name} la tarea: …».", None
    if LIST.search(t):
        with _db() as con:
            rows = con.execute("SELECT name, created FROM projects WHERE finished IS NULL ORDER BY created").fetchall()
        if not rows:
            return "No tenés proyectos abiertos. Arrancá uno con «nuevo proyecto: …».", None
        return f"Tenés {len(rows)}: " + "; ".join(f"{n} (desde {_ago(c)})" for n, c in rows) + ".", None
    for rx, kind in ((NOTE, "note"), (TASK, "task")):
        if (m := rx.match(t)) and (p := find(m.group("p"))):
            if kind == "task":
                import todos
                with todos._db() as con:
                    con.execute("INSERT INTO todos (text, created) VALUES (?, ?)", (f"{m.group('n')} ({p[1]})", time.time()))
                return f"Anotada la tarea en {p[1]}: {m.group('n')}.", None
            with _db() as con:
                con.execute("INSERT INTO project_notes (project, text, at) VALUES (?, ?, ?)", (p[0], m.group("n"), time.time()))
            return f"Anotado en {p[1]}.", None
    if (m := STATUS.search(t)) and (p := find(m.group("p"))):
        pid, name, created, _ = p
        with _db() as con:
            notes = con.execute("SELECT text, at FROM project_notes WHERE project = ? ORDER BY at DESC", (pid,)).fetchall()
            tasks = con.execute("SELECT text, done FROM todos WHERE text LIKE ?", (f"% ({name})",)).fetchall() if _has_todos(con) else []
        open_ = [x.removesuffix(f" ({name})") for x, d in tasks if d is None]
        done = sum(1 for _, d in tasks if d is not None)
        out = f"{name.capitalize()}: arrancó {_ago(created)}"
        out += f"; {len(notes)} nota{'s' if len(notes) != 1 else ''}" if notes else "; sin notas"
        if tasks:
            out += f"; tareas: {done} hecha{'s' if done != 1 else ''} y {len(open_)} abierta{'s' if len(open_) != 1 else ''}" + (f" ({', '.join(open_[:3])})" if open_ else "")
        if notes:
            out += f". Lo último que anotaste ({_ago(notes[0][1])}): {notes[0][0]}"
        return out + ".", None
    if (m := DONE.match(t)) and (p := find(m.group("p"))):
        with _db() as con:
            con.execute("UPDATE projects SET finished = ? WHERE id = ?", (time.time(), p[0]))
        took = _ago(p[2])
        took = "en el mismo día" if took == "hoy" else "en un día" if took == "ayer" else "después de " + took.removeprefix("hace ")
        return f"¡Bien ahí! Proyecto «{p[1]}» terminado {took}. Queda guardado.", None
    return None, None


def _has_todos(con):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE name = 'todos'").fetchone())
