"""Catálogo 8: resolver problemas, de a un paso.

- "tengo un problema con el wifi" / "no me anda la impresora" / "ayudame a resolver esto: …" / "se me rompió …"
  → arranca un modo de diagnóstico: el cerebro hace UNA pregunta o propone UNA prueba por turno (de la causa más
    probable y fácil de probar a la menos), escucha el resultado y sigue; nada de listas de 10 soluciones.
- Sigue activo mientras charlan del tema (hasta 12 turnos o 15 minutos sin hablar de eso).
- "se arregló" / "ya anda" / "funcionó" → cierra, y queda anotado qué problema era (para "otra vez no me anda el wifi").
- "dejalo" / "no importa" → cierra sin anotar."""
import re
import time

START = re.compile(r"\b(?:tengo un problema(?: con)?|no me (?:anda|funciona|prende|carga|conecta|abre)|dej[oó] de (?:andar|funcionar)|"
                   r"se me (?:rompi[oó]|colg[oó]|tild[oó]|cort[oó])|ayud[aá]me a (?:resolver|arreglar|solucionar)|"
                   r"(?:anda|funciona) mal|me tira (?:un )?error|otra vez no (?:me )?anda)\b\s*(?P<what>.*)", re.I)
SOLVED = re.compile(r"^(?:\w+,\s*)?(?:se arregl[oó]|ya (?:anda|funciona|est[aá]|se arregl[oó])|funcion[oó]|anduvo|eso era|listo,? (?:anda|funciona))\b.*$", re.I)
SOLVED_ANY = re.compile(r"\b(?:se arregl[oó]|ya (?:anda|funciona|conecta)|funcion[oó]|anduvo|ahora (?:s[ií] )?anda)\b", re.I)
DROP = re.compile(r"^(?:\w+,\s*)?(?:dejalo|dej[aá] (?:eso|el problema)|no importa|despu[eé]s lo veo|olvidate del problema)[.!]*$", re.I)

state = {"problem": None, "turns": 0, "at": 0.0}


def _active():
    return state["problem"] and state["turns"] < 12 and time.time() - state["at"] < 900


def hint(text):
    t = text.strip(" ¡¿")
    if not _active() and (m := START.search(t)):
        state.update(problem=t, turns=0, at=time.time())
    if not _active():
        return ""
    state["turns"] += 1
    state["at"] = time.time()
    first = state["turns"] == 1
    return ("\n[Modo resolver problemas (" + state["problem"][:120] + "). Hablado y corto: " +
            ("primero entendé el problema con UNA pregunta concreta (qué pasa exactamente, desde cuándo, qué cambió) si falta; "
             if first else "usá lo que te contestó para descartar causas; ") +
            "proponé UNA sola prueba por turno, empezando por la causa más probable y fácil de probar, y pedile que te diga qué "
            "pasó. Si ya está claro, dale la solución en pasos cortos de a uno. Nunca una lista de muchas opciones.]")


def handle(text):
    t = text.strip(" ¡¿")
    if not _active():
        return None, None
    if SOLVED.match(t) or (len(t.split()) <= 7 and SOLVED_ANY.search(t) and not re.search(r"\bno\b", t, re.I)):
        problem = state["problem"]
        state.update(problem=None, turns=0)
        try:
            import memory
            memory.add(f"ale tuvo este problema y se arregló charlando conmigo: «{problem[:150]}»")
        except Exception:
            pass
        return "¡Bien! Me alegro de que se haya arreglado. Si vuelve a pasar, decime y arrancamos por lo que funcionó.", None
    if DROP.match(t):
        state.update(problem=None, turns=0)
        return "Dale, lo dejamos. Si querés retomarlo, contame de nuevo.", None
    return None, None
