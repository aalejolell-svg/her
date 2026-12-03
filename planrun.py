"""Catálogo 6: ejecutar planes (seguir los pasos que armó el catálogo 7, de a uno).

- "¿cuál es el próximo paso de la tesis?" / "¿qué sigue con la tesis?" → el primer paso pendiente del plan
- "terminé el paso" / "listo el paso" / "paso hecho" → tacha el paso actual y te dice el siguiente
- "salteá este paso" → lo deja para el final
- "¿cómo voy con el plan de la tesis?" → cuántos pasos van y cuántos faltan
Los pasos son pendientes comunes con la etiqueta "(tesis)": también se ven en "¿qué pendientes tengo?"."""
import re
import time

import todos

NEXT = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:cu[aá]l es el (?:pr[oó]ximo|siguiente) paso|qu[eé] sigue|qu[eé] me toca|en qu[eé] paso voy)"
                  r"(?:\s+(?:de|del|con|en)\s+(?:la |el |mi )?(?:plan de |plan para )?(?P<p>.+?))?[.!?]*$", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:termin[eé] (?:el|este) paso|list[oa] (?:el|este) paso|paso (?:hecho|listo|terminado)|ya hice (?:el|este) paso)[.!]*$", re.I)
SKIP = re.compile(r"^(?:\w+,\s*)?(?:salte[aá](?:me)?|dej[aá] para despu[eé]s|pas[aá]) (?:este|el) paso[.!]*$", re.I)
HOW = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?c[oó]mo voy con el plan(?:\s+(?:de|del|para)\s+(?:la |el |mi )?(?P<p>.+?))?[.!?]*$", re.I)

state = {"plan": None}


def plans():
    """Etiquetas de planes con pasos pendientes, la más reciente primero."""
    rows = sorted(todos.pending(), key=lambda r: -r[4])
    out = []
    for r in rows:
        if (m := re.search(r"\(([^()]+)\)\s*$", r[1])) and m.group(1) not in out:
            out.append(m.group(1))
    return out


def _pick(spoken):
    ps = plans()
    if spoken:
        w = {x[:5] for x in re.findall(r"\w{3,}", todos._plain(spoken))}
        hits = [p for p in ps if w & {x[:5] for x in re.findall(r"\w{3,}", todos._plain(p))}]
        return hits[0] if hits else None
    return state["plan"] if state["plan"] in ps else (ps[0] if ps else None)


def steps(tag, done=False):
    with todos._db() as con:
        q = "SELECT id, text, done FROM todos WHERE text LIKE ? " + ("" if done else "AND done IS NULL ") + "ORDER BY created, id"
        return con.execute(q, (f"% ({tag})",)).fetchall()


def _clean(text, tag):
    return text[: -len(f" ({tag})")] if text.endswith(f" ({tag})") else text


def _say_next(tag, lead=""):
    left = steps(tag)
    if not left:
        state["plan"] = None
        return f"{lead}¡Terminaste todo el plan de {tag}!"
    state["plan"] = tag
    total = len(steps(tag, done=True))
    n = total - len(left) + 1
    return f"{lead}Paso {n} de {total} de {tag}: {_clean(left[0][1], tag)}."


def handle(text):
    t = text.strip(" ¡¿")
    if m := NEXT.match(t):
        tag = _pick(m.group("p"))
        if not tag:
            if m.group("p"):
                return "No tengo un plan de eso. Decime «dividí … en pasos» y lo armamos.", None
            if "paso" in t.lower():   # "¿cuál es el próximo paso?" nunca es pasar de tema en Spotify
                return "No tenés ningún plan en marcha. Decime «dividí … en pasos» y lo armamos.", None
            return None, None   # "¿qué sigue?" suelto: puede ser de una clase (tutor) o charla
        return _say_next(tag), None
    if state["plan"] and DONE.match(t):
        tag = state["plan"]
        left = steps(tag)
        if not left:
            return _say_next(tag), None
        with todos._db() as con:
            con.execute("UPDATE todos SET done = ? WHERE id = ?", (time.time(), left[0][0]))
        return _say_next(tag, "¡Bien! "), None
    if state["plan"] and SKIP.match(t):
        tag = state["plan"]
        left = steps(tag)
        if len(left) < 2:
            return "Es el último paso, no hay a dónde pasarlo.", None
        with todos._db() as con:
            con.execute("UPDATE todos SET created = ? WHERE id = ?", (time.time(), left[0][0]))
        return _say_next(tag, "Lo dejé para el final. "), None
    if m := HOW.match(t):
        tag = _pick(m.group("p"))
        if not tag:
            return "No tenés planes en marcha.", None
        allx, left = steps(tag, done=True), steps(tag)
        return f"De {tag} hiciste {len(allx) - len(left)} de {len(allx)} pasos; te toca: {_clean(left[0][1], tag)}.", None
    return None, None
