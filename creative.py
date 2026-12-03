"""Catálogo 374: creatividad (escribir y pensar ideas con vos).

- "escribime un poema sobre el mar" / "un cuento corto de un robot que aprende a cocinar" / "una letra de canción sobre
  extrañar" / "un haiku de otoño" / "un chiste sobre programadores" / "un brindis para el cumple de Sofi"
- "lluvia de ideas para el nombre de mi banda" / "ideas para regalarle a mi vieja" → 6 ideas distintas
- "otra versión", "más corto", "más gracioso", "que rime", "más ideas" → rehace lo último
- "guardalo" → Documentos\\Her creaciones\\<tipo> - <tema>.txt (nunca pisa: si existe, agrega (2), (3)…)
- "leémelo de nuevo" → lo repite
Escribe Claude, con lo que Her sabe de vos (memoria no privada) para que suene a tu vida, no genérico."""
import re
from datetime import datetime
from pathlib import Path

import chats

OUT = Path.home() / "Documents" / "Her creaciones"
KINDS = {"poema": "poema", "poesía": "poema", "poesia": "poema", "cuento": "cuento", "historia": "cuento", "relato": "cuento",
         "letra": "letra de canción", "canción": "letra de canción", "cancion": "letra de canción", "haiku": "haiku",
         "chiste": "chiste", "brindis": "brindis", "dedicatoria": "dedicatoria", "rap": "rap", "soneto": "soneto",
         "limerick": "limerick", "frase": "frase", "slogan": "slogan", "eslogan": "slogan", "acróstico": "acróstico", "acrostico": "acróstico"}
WRITE = re.compile(r"^(?:\w+,\s*)?(?:escrib[ií](?:me)?|invent[aá](?:me)?|hac[eé](?:me)?|compon[eé](?:me)?|cre[aá](?:me)?|tir[aá](?:me)?|contame|dame|pasame)\s+"
                   r"(?:un|una|otro|otra)\s+(?P<k>" + "|".join(sorted(KINDS, key=len, reverse=True)) + r")(?:\s+de\s+canci[oó]n)?"
                   r"(?:\s+(?P<size>corto|corta|largo|larga|breve|cortito|cortita))?(?:\s+(?:sobre|de|para|con|acerca de)\s+(?P<topic>.+?))?[.!]*$", re.I)
IDEAS = re.compile(r"^(?:\w+,\s*)?(?:(?:hagamos |haceme )?(?:una )?lluvia de ideas|(?:dame |tirame |pasame )?ideas)\s+(?:para|de|sobre)\s+(?!(?:hoy|hacer|salir|el finde|este finde|la tarde|la noche|un rato|qu[eé] hacer)\b)(?P<topic>.+?)[.!?]*$", re.I)
TWEAK = re.compile(r"^(?:\w+,\s*)?(?:hacelo |ponelo )?(?P<how>otra versi[oó]n|otro|otra|m[aá]s (?:corto|largo|gracioso|triste|alegre|po[eé]tico|simple|rom[aá]ntico|ideas)|"
                   r"que rime|sin rima|en ingl[eé]s|m[aá]s para chicos|m[aá]s serio)[.!]*$", re.I)
SAVE = re.compile(r"^(?:\w+,\s*)?(?:guard[aá]lo|guard[aá]la|guard[aá]las|guard[aá]melo|guard[aá]mela|guard[aá] (?:eso|el poema|el cuento|la letra|las ideas))[.!]*$", re.I)
AGAIN = re.compile(r"^(?:\w+,\s*)?(?:le[eé]melo|le[eé]mela|dec[ií]melo) (?:de nuevo|otra vez)[.!]*$", re.I)

last = {"kind": None, "topic": None, "prompt": None, "text": None, "at": 0.0}


def _about_me():
    import memory
    known = [t for _, t in memory.facts(private=False)][-15:]
    return ("Datos de Ale por si vienen al caso (usalos solo si suman, sin forzar): " + "; ".join(known) + ".") if known else ""


def _ask(prompt):
    out = chats._ask_claude(prompt + "\n\nDevolvé SOLO el texto pedido, sin título, sin comillas, sin comentarios antes ni después.", timeout=60)
    return out.strip().strip('"«»')


def _write(kind, topic, size):
    length = {"haiku": "3 versos (5-7-5 sílabas)", "chiste": "2 a 4 líneas", "frase": "una sola línea", "slogan": "una sola línea",
              "brindis": "4 a 6 líneas", "limerick": "5 versos", "soneto": "14 versos"}.get(kind)
    if not length:
        length = "corto, que se lea en voz alta en menos de un minuto" if size in (None, "corto", "corta", "breve", "cortito", "cortita") else "de unas 300 palabras"
    prompt = (f"Escribí un {kind}{' sobre ' + topic if topic else ''}, en castellano rioplatense natural (de vos si habla a alguien). "
              f"Largo: {length}. Original, con imágenes concretas y nada de clichés. {_about_me()}")
    last.update(kind=kind, topic=topic, prompt=prompt, at=datetime.now().timestamp())
    last["text"] = _ask(prompt)
    return last["text"]


def save():
    OUT.mkdir(parents=True, exist_ok=True)
    import fileops
    topic = last["topic"] or f"{datetime.now():%Y-%m-%d}"
    name = re.sub(r'[<>:"/\\|?*]', "", f"{last['kind']} - {topic}")[:80]
    dest = fileops._free(OUT / f"{name.strip()}.txt")
    dest.write_text(last["text"] + "\n", encoding="utf-8")
    return dest


def handle(text):
    t = text.strip(" ¡¿")
    if m := WRITE.match(t):
        kind = KINDS[m.group("k").lower()]
        return _write(kind, (m.group("topic") or "").strip(), (m.group("size") or "").lower() or None), None
    if m := IDEAS.match(t):
        topic = m.group("topic").strip()
        prompt = (f"Lluvia de ideas para: {topic}. Dame 6 ideas bien distintas entre sí (no variaciones de la misma), concretas, "
                  f"en castellano rioplatense, en una sola línea separadas por punto y coma, sin numerar. {_about_me()}")
        last.update(kind="ideas", topic=topic, prompt=prompt, at=datetime.now().timestamp())
        last["text"] = _ask(prompt)
        return last["text"], None
    fresh = last["text"] and datetime.now().timestamp() - last["at"] < 1800
    if fresh and (m := TWEAK.match(t)):
        how = m.group("how").lower()
        how = "otra versión distinta" if how in ("otro", "otra", "otra versión", "otra version") else how
        if last["kind"] == "ideas" and how in ("más ideas", "mas ideas", "otra versión distinta"):
            how = "6 ideas nuevas, que no repitan ninguna de las anteriores"
        last["text"] = _ask(last["prompt"] + f"\n\nVersión anterior:\n{last['text']}\n\nRehacelo: {how}.")
        last["at"] = datetime.now().timestamp()
        return last["text"], None
    if fresh and SAVE.match(t):
        dest = save()
        return f"Guardado en Documentos, Her creaciones: «{dest.name}».", None
    if fresh and AGAIN.match(t):
        return last["text"], None
    return None, None
