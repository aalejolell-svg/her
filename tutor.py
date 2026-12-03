"""Catálogo 206, 207, 209, 210 y 211: Her como tutora.

- 206 Tutor: "enseñame fotosíntesis", "dame una clase de derivadas", "quiero aprender inglés" → clase de a un
  concepto por vez, con una pregunta corta al final para ver si entendiste. "terminamos la clase" la cierra.
- 207 Explicación adaptativa: "explicámelo más fácil", "como si tuviera 10 años", "más técnico" → cambia el nivel
  (queda para el resto de la clase).
- 209 Paso a paso: "explicame paso a paso cómo resolver una ecuación" → un paso por vez; "siguiente" / "listo".
- 210 Ejercicios: "haceme un ejercicio de derivadas", "tomame una pregunta de historia" → te lo da sin la respuesta.
- 211 Corrección: lo próximo que digas se corrige contra la respuesta que Her guardó (línea RESPUESTA, no se dice).
Todo es contexto para el cerebro: no se inventa nada fuera de la charla."""
import logging
import re
import time

log = logging.getLogger("tutor")

IDLE_S = 20 * 60
START = re.compile(r"\b(?:ense[ñn][aá]me(?: sobre| de| a)?|dame una clase (?:de|sobre)|quiero aprender(?: sobre| a)?|"
                   r"explicame desde cero(?: qu[eé] es)?)\s+(?P<t>.+?)[.!?]*$", re.I)
END = re.compile(r"^(?:\w+,\s*)?(?:terminamos|termin[aá]|cort[aá]|fin de|cerr[aá]) (?:la )?clase[.!]*$|^(?:\w+,\s*)?(?:basta de|chau) clase[.!]*$", re.I)
EASY = re.compile(r"\bm[aá]s (?:f[aá]cil|simple|sencillo)\b|\bcomo si tuviera (\d+) a[ñn]os\b|\bno entend[ií](?: nada)?\b|\bcomo para un nene\b", re.I)
HARD = re.compile(r"\bm[aá]s t[eé]cnico\b|\bcon m[aá]s detalle\b|\bm[aá]s profundo\b|\bnivel avanzado\b", re.I)
STEPS = re.compile(r"\bpaso a paso\b|\bde a un paso\b", re.I)
NEXT = re.compile(r"^(?:\w+,\s*)?(?:siguiente(?: paso)?|(?:y )?ahora qu[eé]|listo,? (?:y )?(?:ahora|segu[ií])|dale,? segu[ií]|pr[oó]ximo paso|seguí)[.!?]*$", re.I)
EXERCISE = re.compile(r"\b(?:hac[eé]me|dame|tomame|pon[eé]me|prob[aá]me con)\s+(?:un |una |otro |otra )?(?:ejercicio|pregunta|problema|prueba)"
                      r"(?:\s+(?:de|sobre)\s+(?P<t>.+?))?[.!?]*$", re.I)
ANSWER_TAG = re.compile(r"\s*RESPUESTA:\s*(.+?)\s*$", re.M | re.I)
SKIP = re.compile(r"^(?:no s[eé]|me rindo|pas[oó]|decime la respuesta)\b", re.I)

state = {"topic": None, "level": None, "steps": False, "answer": None, "exercise": None, "at": 0.0}


def _active():
    if state["topic"] and time.time() - state["at"] > IDLE_S:
        state.update(topic=None, level=None, steps=False)
    return state["topic"]


def handle(text):
    """Solo cerrar la clase es local; lo demás lo contesta el cerebro con hint()."""
    if END.match(text.strip(" ¡¿")) and (_active() or state["answer"]):
        topic = state["topic"]
        state.update(topic=None, level=None, steps=False, answer=None, exercise=None)
        return (f"Listo, terminamos la clase{' de ' + topic if topic else ''}. ¡Bien ahí!"), None
    return None, None


def hint(text):
    t = text.strip(" ¡¿")
    now = time.time()
    out = []
    if state["answer"] and not EXERCISE.search(t) and not START.search(t):   # 211: corrige lo que contestó
        expected, ex = state["answer"], state["exercise"]
        state.update(answer=None, exercise=None, at=now)
        if SKIP.match(t):
            out.append(f"[Ale no sabe la respuesta del ejercicio. Decile la respuesta correcta ({expected}) y explicala corto.]")
        else:
            out.append(f"[Ale está respondiendo tu ejercicio{(' («' + ex + '»)') if ex else ''}. La respuesta correcta es: {expected}. "
                       "Decile si está bien, a medias o mal, y por qué, en una o dos frases amables; si estuvo mal, no le des "
                       "toda la explicación de una: una pista y la respuesta.]")
        return "\n" + " ".join(out)
    if m := START.search(t):
        state.update(topic=m.group("t").strip(), level=state["level"], at=now)
        log.info(f"Clase: {state['topic']!r}")
    if m := EASY.search(t):
        state.update(level=f"como para alguien de {m.group(1)} años" if m.group(1) else "más simple, con ejemplos cotidianos", at=now)
    elif HARD.search(t):
        state.update(level="más técnico y preciso, con los términos correctos", at=now)
    if STEPS.search(t):
        state.update(steps=True, at=now)
    if m := EXERCISE.search(t):
        topic = (m.group("t") or _active() or "").strip()
        state.update(at=now)
        out.append(f"[Ale te pide un ejercicio{' de ' + topic if topic else ''}. Dale UNO solo, corto y concreto, adecuado a su nivel, "
                   "sin la respuesta. Al final, en una línea aparte, escribí «RESPUESTA: <la respuesta correcta, corta>». "
                   "Esa línea no se dice en voz alta.]")
    if _active():
        lvl = f" Nivel: {state['level']}." if state["level"] else ""
        steps = " Paso a paso: decí SOLO el paso siguiente (uno), y esperá que diga «siguiente»." if state["steps"] else ""
        out.insert(0, f"[Modo tutora: clase sobre {state['topic']}. Enseñá de a un concepto por vez, en dos o tres frases, "
                      f"y terminá con una pregunta corta para ver si entendió.{lvl}{steps}]")
        state["at"] = now
    elif state["steps"] or STEPS.search(t):
        if NEXT.match(t) or STEPS.search(t):
            out.append("[Paso a paso: decí SOLO el paso siguiente (uno, numerado), corto, y esperá que diga «siguiente».]")
    elif state["level"] and (EASY.search(t) or HARD.search(t)):
        out.append(f"[Explicalo de nuevo, {state['level']}.]")
    return ("\n" + " ".join(out)) if out else ""


def extract(answer):
    """Saca la línea RESPUESTA (la guarda para corregir) y devuelve lo que se dice."""
    if m := ANSWER_TAG.search(answer):
        state["answer"] = m.group(1)
        said = ANSWER_TAG.sub("", answer).strip()
        state["exercise"] = said[-160:]
        log.info("Ejercicio dado (respuesta guardada)")
        return said
    return answer
