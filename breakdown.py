"""Catálogo 7: dividir objetivos en pasos (y 5, planificar: el orden y el primer paso de hoy).

- "dividí mi objetivo de leer 12 libros en pasos" / "ayudame a dividir la tesis en pasos" /
  "¿por dónde arranco con la mudanza?" / "armame un plan para aprender guitarra"
  → 4 a 7 pasos concretos y en orden (Claude, con lo que Her sabe: el objetivo con su fecha y avance, o el proyecto
    con sus notas), y te pregunta si los anota como pendientes.
- "sí" → quedan en tus pendientes, ligados al proyecto u objetivo ("(tesis)"), el primero como el más importante."""
import re
import time

import chats

ASK = re.compile(r"^(?:\w+,\s*)?(?:divid[ií](?:me)?|ayud[aá]me a dividir|separ[aá](?:me)?|desglos[aá](?:me)?)\s+(?:mi |el |la |los |las )?(?:objetivo (?:de )?)?"
                 r"(?P<x>.+?)\s+en (?:pasos|partes|etapas|tareas)[.!?]*$|"
                 r"^(?:\w+,\s*)?(?:¿\s*)?por d[oó]nde (?:arranco|empiezo|comienzo) (?:con |a )?(?:mi |el |la |los |las )?(?P<y>.+?)[.!?]*$|"
                 r"^(?:\w+,\s*)?(?:arm[aá]me|hac[eé]me|dame) un plan (?:para|de) (?P<z>.+?)[.!?]*$", re.I)


def _context(what):
    import goals, projects
    if g := goals.find(what):
        try:
            st = goals.status(g)
        except Exception:
            st = ""
        return g[1], f"Es un objetivo anotado: «{g[1]}». {st}"
    if p := projects.find(what):
        with projects._db() as con:
            notes = [n for (n,) in con.execute("SELECT text FROM project_notes WHERE project = ? ORDER BY at DESC LIMIT 8", (p[0],))]
        return p[1], f"Es un proyecto anotado: «{p[1]}»." + (" Notas: " + "; ".join(notes) + "." if notes else "")
    return what, ""


def steps(what, known=""):
    out = chats._ask_claude(
        f"Ale quiere lograr: {what}. {known}\nDividilo en 4 a 7 pasos concretos, chicos y en orden (el primero, algo que se pueda "
        "hacer hoy en menos de una hora). Castellano rioplatense, cada paso empieza con un verbo en infinitivo y tiene menos "
        "de 12 palabras. Devolvé SOLO los pasos, uno por línea, sin numerar ni comentarios.", timeout=60)
    lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip().rstrip(".") for l in out.splitlines()]
    return [l for l in lines if 3 <= len(l) <= 120][:7]


def _save(tag, xs):
    import todos
    for i, x in enumerate(xs):
        todos.add(("importante: " if i == 0 else "") + f"{x} ({tag})")
    return f"Listo, anoté {len(xs)} pendientes de «{tag}». El primero quedó como importante: {xs[0][0].lower() + xs[0][1:]}."


def handle(text):
    t = text.strip(" ¡¿")
    m = ASK.match(t)
    if not m:
        return None, None
    what = (m.group("x") or m.group("y") or m.group("z")).strip()
    if len(what) < 3:
        return None, None
    tag, known = _context(what)
    xs = steps(tag, known)
    if len(xs) < 2:
        return "No me salió dividirlo bien; contame un poco más qué querés lograr.", None
    said = "; ".join(f"{i}, {x[0].lower() + x[1:]}" for i, x in enumerate(xs, 1))
    import confirm
    return f"Lo dividiría así: {said}. " + confirm.ask("¿Los anoto como pendientes?", lambda: _save(tag, xs)), None
