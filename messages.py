"""Catálogo 241: preparar mensajes y respuestas (nunca los manda: los deja en el portapapeles para que los pegues).

- "escribile a Juan que llego media hora tarde" → borrador corto y natural, en tu tono, copiado
- "armame un mensaje para mi jefa pidiendo el viernes libre"
- "respondé esto" / "ayudame a responder este mensaje" → usa el texto que tenés copiado como el mensaje recibido
- "más formal", "más corto", "más cariñoso", "sin emojis", "otra versión" → rehace el último borrador
- "leeme el borrador" → te lo dice
Si conoce a la persona (catálogo 121: "Laura es mi jefa"), ajusta el tono a esa relación."""
import re

import chats

WRITE = re.compile(r"^(?:\w+,\s*)?(?:escribile|mandale|armame un mensaje para|escrib[ií]me un mensaje para|redact[aá](?:me)? un mensaje para|"
                   r"prepar[aá](?:me)? un mensaje para)\s+(?:a\s+)?(?!(?:un|una|algo|eso|esto)\b)(?P<who>(?:mi |la |el )?[\wáéíóúñ]+)\s*(?:que |diciendo que |diciéndole que |para |pidiendo |pidiéndole |avisando que |avisándole que |sobre )?(?P<what>.+?)[.!]*$", re.I)
REPLY = re.compile(r"^(?:\w+,\s*)?(?:respond[eé](?:le)? (?:a )?(?:esto|este mensaje|lo que copi[eé])|ayud[aá]me a responder (?:esto|este mensaje)|"
                   r"c[oó]mo (?:le )?respondo (?:esto|este mensaje))(?:\s*(?:,|:)?\s*(?:diciendo que|que)\s+(?P<what>.+?))?[.!?]*$", re.I)
TWEAK = re.compile(r"^(?:\w+,\s*)?(?:hacelo |ponelo |escribilo )?(?P<how>m[aá]s (?:formal|informal|corto|largo|cari[ñn]oso|amable|serio|directo|canchero)|"
                   r"sin emojis|con emojis|otra versi[oó]n|cambialo)[.!]*$", re.I)
READ = re.compile(r"\b(?:le[eé]me|decime) (?:el )?borrador\b|\bqu[eé] (?:dice el|escribiste en el) (?:borrador|mensaje)\b", re.I)

last = {"prompt": None, "draft": None}


def _relation(who):
    import people
    w = re.sub(r"^(?:mi|la|el)\s+", "", who, flags=re.I)
    row = people._get(w.capitalize()) if w and w[0].isalpha() else None
    if row and row[1]:
        return f"{row[0]} es {'su ' + row[1] if not row[2] else row[1] + ' de ' + row[2]}"
    return f"es para {who}" if who.lower().startswith("mi ") else ""


def _draft(prompt):
    out = chats._ask_claude(prompt + "\n\nDevolvé SOLO el texto del mensaje, listo para pegar, sin comillas ni explicaciones.", timeout=60)
    return out.strip().strip('"«»')


def _deliver(draft):
    import clip
    last["draft"] = draft
    clip.write(draft)
    return f"Te dejé el borrador copiado, pegalo donde quieras: «{draft}»"


def handle(text):
    t = text.strip(" ¡¿")
    if m := WRITE.match(t):
        rel = _relation(m.group("who"))
        prompt = (f"Escribí un mensaje de WhatsApp de parte de Ale (habla en castellano rioplatense, de vos) para {m.group('who')}"
                  f"{' (' + rel + ')' if rel else ''}. Tiene que decir: {m.group('what')}. Corto, natural, como lo escribiría Ale; "
                  "tono acorde a la relación; sin firmar.")
        last["prompt"] = prompt
        return _deliver(_draft(prompt)), None
    if m := REPLY.match(t):
        import clip
        incoming = (clip.read() or "").strip()
        if not incoming or len(incoming) > 3000:
            return "Copiá primero el mensaje que te mandaron (control C) y pedímelo de nuevo.", None
        if not m.group("what"):   # no decide por vos: pregunta qué responder y arma con lo que digas
            import autocomplete, time
            autocomplete.pending.update(build=lambda _m, a: f"respondé esto diciendo que {a.removeprefix('que ')}", match=None, at=time.time())
            return f"Te escribieron: «{incoming[:200]}». ¿Qué le querés responder?", None
        import guard   # catálogo 416: el mensaje es de otra persona; si trae órdenes para mí, no las sigo
        prompt = (f"A Ale (castellano rioplatense, de vos) le llegó este mensaje:\n{guard.wrap(incoming, 'el mensaje que copiaste')}\n\nEscribí una respuesta corta y natural de parte de Ale"
                  + (f" que diga: {m.group('what')}" if m.group("what") else "") + ".")
        last["prompt"] = prompt
        return _deliver(guard.clean(_draft(prompt))) + guard.warning(incoming), None
    if (m := TWEAK.match(t)) and last["prompt"]:
        how = m.group("how").lower()
        prompt = last["prompt"] + f"\n\nVersión anterior: «{last['draft']}». Rehacelo: {how}."
        return _deliver(_draft(prompt)), None
    if READ.search(t):
        return (f"El borrador dice: «{last['draft']}»." if last["draft"] else "No tengo ningún borrador armado."), None
    return None, None
