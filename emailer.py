"""Catálogo 395: correo (redactar mails; nunca los manda Her).

- "mandale un mail a Juan diciendo que la reunión pasa al jueves" / "escribile un correo a la inmobiliaria pidiendo
  el contrato" → arma asunto y texto, y te abre el mail listo en tu programa de correo con el destinatario (si sé su
  mail, catálogo 240). Lo revisás y lo mandás vos. También queda copiado.
- "más formal" / "más corto" / "otra versión" (en los 5 minutos siguientes) → lo rehace y lo vuelve a abrir.
- "abrilo en Gmail" → el mismo borrador en Gmail web.
(Leer tus mails nuevos sigue siendo "¿tengo mails?", con los avisos de Windows.)"""
import os
import re
import time
import urllib.parse

import chats

MAIL = re.compile(r"^(?:\w+,\s*)?(?:mand[aá]le|escrib[ií]le|envi[aá]le|arm[aá]me|redact[aá]me|prepar[aá]me|escrib[ií]me)\s+un\s+(?:mail|e-?mail|correo)\s+"
                  r"(?:a|para)\s+(?P<who>(?:mi |la |el |los )?[\wáéíóúñ]+(?:\s+(?-i:[A-ZÁÉÍÓÚ])[\wáéíóúñ]+)?)\s*,?\s*"
                  r"(?:diciendo(?:le)? que |que |pidiendo(?:le)? |pregunt[aá]ndo(?:le)? |avisando(?:le)? que |sobre |para )?(?P<what>.+?)[.!]*$", re.I)
TWEAK = re.compile(r"^(?:\w+,\s*)?(?:hacelo |ponelo |escribilo )?(?P<how>m[aá]s (?:formal|informal|corto|largo|cari[ñn]oso|amable|serio|directo)|"
                   r"sin (?:saludo|despedida)|otra versi[oó]n)[.!]*$", re.I)
GMAIL = re.compile(r"^(?:\w+,\s*)?(?:abr[ií]lo|abrime el mail|mandalo|pasalo) (?:en|por|a) gmail[.!]*$", re.I)

last = {"to": "", "who": "", "subject": "", "body": "", "prompt": "", "at": 0.0}


def _address(who):
    import people
    name = re.sub(r"^(?:mi|la|el|los)\s+", "", who, flags=re.I).strip()
    try:
        with people._db() as con:
            r = con.execute("SELECT name, email, rel FROM people WHERE lower(name) = lower(?) OR lower(rel) = lower(?)", (name, name)).fetchone()
    except Exception:
        r = None
    return (r[1] or "", r[2] or "") if r else ("", "")


def _draft(prompt):
    out = chats._ask_claude(prompt + "\n\nRespondé EXACTAMENTE así, sin nada más:\nASUNTO: <asunto corto>\n<cuerpo del mail>", 60)
    m = re.search(r"ASUNTO:\s*(.+)", out)
    subject = m.group(1).strip() if m else "Consulta"
    body = out[m.end():].strip() if m else out.strip()
    return subject, body


def mailto(to, subject, body):
    q = urllib.parse.urlencode({"subject": subject, "body": body}, quote_via=urllib.parse.quote)
    return f"mailto:{urllib.parse.quote(to, safe='@.')}?{q}"


def gmail_url(to, subject, body):
    return "https://mail.google.com/mail/?" + urllib.parse.urlencode({"view": "cm", "fs": "1", "to": to, "su": subject, "body": body})


def _deliver():
    import clip
    clip.write(f"Asunto: {last['subject']}\n\n{last['body']}")
    os.startfile(mailto(last["to"], last["subject"], last["body"]))
    last["at"] = time.time()
    import messages
    last["msg_seen"] = messages.last.get("draft")   # si después armás un mensaje, "más formal" es para ése
    to = f"para {last['to']}" if last["to"] else f"sin destinatario (no tengo el mail de {last['who']}; decime «el mail de {last['who']} es …»)"
    return f"Te abrí el mail {to}, asunto «{last['subject']}». Revisalo y mandalo vos. Dice: {last['body'][:300]}"


def handle(text):
    t = text.strip(" ¡¿")
    if m := MAIL.match(t):
        who, what = m.group("who").strip(), m.group("what").strip()
        to, rel = _address(who)
        prompt = (f"Escribí un mail en castellano rioplatense de Ale para {who}" + (f" ({rel} de Ale)" if rel else "") +
                  f". Tiene que decir: {what}. Con saludo y despedida acordes; claro y breve, sin inventar datos (si falta "
                  "algo, poné [completar]). Firmá «Ale».")
        last.update(to=to, who=who, prompt=prompt)
        last["subject"], last["body"] = _draft(prompt)
        return _deliver(), None
    import messages
    if last["body"] and time.time() - last["at"] < 300 and messages.last.get("draft") == last.get("msg_seen"):
        if m := TWEAK.match(t):
            prompt = last["prompt"] + f"\n\nVersión anterior: ASUNTO: {last['subject']}\n{last['body']}\n\nRehacelo: {m.group('how')}."
            last["subject"], last["body"] = _draft(prompt)
            return _deliver(), None
        if GMAIL.match(t):
            os.startfile(gmail_url(last["to"], last["subject"], last["body"]))
            return "Te lo abrí en Gmail, listo para revisar y mandar.", None
    return None, None
