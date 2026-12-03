"""Catálogo 9 y 10: verificar lo que dijo y corregirse.

- "¿estás segura?" / "verificalo" / "chequealo" / "¿seguro que es así?" / "revisá lo que dijiste"
  → otro modelo (Sonnet) revisa la última respuesta de Her contra la pregunta.
  - Si estaba bien: lo confirma en una frase (y por qué).
  - Si estaba mal: "Me equivoqué: …" con la corrección, y le avisa al cerebro (próximo turno) para que no lo repita.
  - Si no se puede saber (opinión, algo de tu vida, dato que cambia): lo dice, sin inventar seguridad."""
import logging
import re

import chats

log = logging.getLogger("verify")

ASK = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:est[aá]s segur[ao]|segur[ao] que (?:es as[ií]|es correcto|est[aá] bien)|"
                 r"verific[aá]lo|chequ?e[aá]lo|revis[aá] lo que (?:dijiste|me dijiste)|fijate si est[aá] bien|"
                 r"(?:eso )?es (?:verdad|correcto|cierto) lo que (?:dijiste|me dijiste)|me parece que te equivocaste)[.!?]*$", re.I)


def last_turn():
    import control
    b = control.brain
    h = getattr(b, "history", None) or []
    for i in range(len(h) - 1, 0, -1):
        if h[i]["role"] == "assistant" and h[i - 1]["role"] == "user":
            q = re.sub(r"\n.*", "", h[i - 1]["content"], flags=re.S)   # sin los datos de contexto que van debajo
            return q, h[i]["content"]
    return None


def check(question, answer):
    out = chats._ask_claude_model(
        f"Pregunta de Ale: «{question}»\nRespuesta que le dio una asistente: «{answer}»\n\n"
        "Verificá con cuidado si la respuesta es correcta. Empezá con UNA palabra: CORRECTO, INCORRECTO o INCIERTO "
        "(INCIERTO si es opinión, algo personal de Ale, o un dato que cambia y no podés saber hoy). Después, en 1 o 2 frases "
        "cortas en castellano rioplatense, hablándole a Ale como si fueras la misma asistente que respondió (primera persona: "
        "«lo que te dije…»), sin nombrarlo: si es correcto, por qué; si es incorrecto, cuál es lo correcto; "
        "si es incierto, qué no se puede asegurar.", model="sonnet", timeout=90)
    m = re.match(r"\W*(CORRECTO|INCORRECTO|INCIERTO)\W*\s*(.*)", out.strip(), re.S | re.I)
    if not m:
        return "INCIERTO", out.strip()
    return m.group(1).upper(), re.sub(r"^(?:ale|che)\s*,\s*", "", m.group(2).strip(), flags=re.I)


def handle(text):
    if not ASK.match(text.strip(" ¡¿")):
        return None, None
    turn = last_turn()
    if not turn:
        return None, None   # no le dijo nada todavía: que conteste el cerebro
    q, a = turn
    try:
        verdict, why = check(q, a)
    except Exception as e:
        log.warning(f"No pude verificar: {e}")
        return "No pude chequearlo ahora; si es importante, buscalo en una fuente oficial.", None
    log.info(f"Verificación: {verdict} — {q!r}")
    if verdict == "INCORRECTO":
        import memory
        memory._notes.append(f"te equivocaste en tu respuesta anterior; lo correcto es: {why} No lo repitas y si sale el tema, usá esto")
        return why if re.match(r"me equivoqu", why, re.I) else f"Me equivoqué: {why}", None
    if verdict == "CORRECTO":
        return (why if re.match(r"lo que te dije", why, re.I) else f"Lo chequeé: {why}") if why else "Lo chequeé y está bien.", None
    return why or "No lo puedo asegurar del todo.", None
