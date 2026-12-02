"""TRAER 28 (del Jarvis viejo, news/): noticias según tus gustos (IA y videojuegos de entrada).
"¿qué noticias hay?" / "noticias de Fórmula 1" → tres titulares con su medio (Google Noticias por RSS, gratis).
"seguí las noticias de F1" / "dejá de traerme noticias de política" → tus temas (quedan en her.db).
"abrí la segunda" / "contame más de la primera" → abre la nota en el navegador y ese tema sube.
"no me interesa" → ese tema baja; si lo descartás tres veces seguidas, se silencia hasta que lo pidas.
Los titulares se traen de fondo cada 30 min: contestar es instantáneo. Lo privado no se busca en internet."""
import hashlib
import logging
import os
import re
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import privacy
import screen

log = logging.getLogger("news")

DEFAULT_TOPICS = ["inteligencia artificial", "videojuegos"]
REFRESH_S = 30 * 60
UNFOLLOW = re.compile(r"\b(?:no me traigas|dej[aá] de traerme|basta de|no quiero)\s+(?:m[aá]s\s+)?noticias\s+(?:de|sobre)\s+(?P<t>[\w ]{2,40})", re.I)
FOLLOW = re.compile(r"\b(?:segu[ií](?:me)?|quiero|tra[eé]me siempre|agreg[aá]|sum[aá]me)\s+(?:las\s+)?noticias\s+(?:de|sobre)\s+(?P<t>[\w ]{2,40})", re.I)
BRIEF = re.compile(r"\b(?:noticias|novedades|titulares)\b(?:\s+(?:de|sobre)\s+(?P<t>[\w ]{2,40}))?|\bqu[eé] hay de nuevo\b|"
                   r"\bqu[eé] pas[oó] (?:hoy )?en el mundo\b", re.I)
PICK = re.compile(r"^(?:\w+,\s*)?(?:abr[ií](?:me)?|contame m[aá]s de|le[eé](?:me)?)\s+(?:la\s+)?(primera|segunda|tercera|1|2|3)\b", re.I)
DISLIKE = re.compile(r"^(?:\w+,\s*)?(no me interesa|eso no me interesa|aburrido|otra cosa)[.!]*$", re.I)
ORD = {"primera": 0, "1": 0, "segunda": 1, "2": 1, "tercera": 2, "3": 2}

_cache = {}        # tema -> (cuándo, [(id, título, medio, enlace)])
_last = {"items": [], "topic": None, "at": 0.0}


def _norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


def feed_url(topic):
    return f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(topic)}+when:2d&hl=es-419&gl=AR&ceid=AR:es-419"


def parse(data):
    if b"<!DOCTYPE" in data[:2048] or b"<!ENTITY" in data:
        raise ValueError("feed con DTD: rechazado")
    out = []
    for e in ET.fromstring(data).findall(".//item"):
        title, link = (e.findtext("title") or "").strip(), (e.findtext("link") or "").strip()
        src = (e.findtext("source") or "").strip()
        if src and title.endswith(f" - {src}"):
            title = title[: -len(src) - 3]
        elif not src and " - " in title:
            title, src = title.rsplit(" - ", 1)
        if title and link.startswith("https://"):
            out.append((hashlib.sha1(_norm(title).encode()).hexdigest()[:10], title, src, link))
    return out


def fetch(topic):
    req = urllib.request.Request(feed_url(topic), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as r:
        items = parse(r.read())
    _cache[_norm(topic)] = (time.time(), items)
    return items


def state():
    return screen.get("news", {"topics": DEFAULT_TOPICS, "weights": {}, "strikes": {}, "muted": [], "seen": []})


def save(st):
    st["seen"] = st["seen"][-300:]
    screen.put("news", st)


def topics():
    st = state()
    return [t for t in st["topics"] if _norm(t) not in st["muted"]]


def items_for(topic):
    hit = _cache.get(_norm(topic))
    if hit and time.time() - hit[0] < REFRESH_S:
        return hit[1]
    return fetch(topic)


def brief(topic=None, n=3):
    st = state()
    if topic:
        pool = [(topic, it) for it in items_for(topic)]
    else:
        ts = sorted(topics(), key=lambda t: -st["weights"].get(_norm(t), 0))
        per = [[(t, it) for it in items_for(t) if it[0] not in st["seen"]] for t in ts]
        pool = [x for group in zip(*per) for x in group] if per else []   # se intercalan los temas
        pool += [x for group in per for x in group if x not in pool]
    chosen = pool[:n]
    st["seen"] += [it[0] for _, it in chosen]
    save(st)
    _last.update(items=chosen, topic=topic or (chosen[0][0] if chosen else None), at=time.time())
    return chosen


def spoken(chosen, topic=None):
    if not chosen:
        return f"No encontré noticias nuevas{' de ' + topic if topic else ''}."
    lines = [f"{['Primera', 'Segunda', 'Tercera'][i]}: {it[1]}, de {it[2]}" for i, (_, it) in enumerate(chosen)]
    return " ".join(l + "." for l in lines) + " Si querés, te abro alguna."


def _weight(topic, delta):
    st = state()
    k = _norm(topic)
    st["weights"][k] = st["weights"].get(k, 0) + delta
    if delta < 0:
        st["strikes"][k] = st["strikes"].get(k, 0) + 1
        if st["strikes"][k] >= 3 and k not in st["muted"]:
            st["muted"].append(k)
    else:
        st["strikes"][k] = 0
    save(st)
    return k in st["muted"]


def handle(text):
    t = text.strip(" ¡¿")
    if m := UNFOLLOW.search(t):
        topic = m.group("t").strip(" ?.!")
        st = state()
        st["topics"] = [x for x in st["topics"] if _norm(x) != _norm(topic)]
        save(st)
        return f"Listo, no te traigo más noticias de {topic}.", None
    if m := FOLLOW.search(t):
        topic = m.group("t").strip(" ?.!")
        if privacy.is_private(topic):
            return "Eso parece privado: no lo busco en internet.", None
        st = state()
        if _norm(topic) not in map(_norm, st["topics"]):
            st["topics"].append(topic)
        st["muted"] = [x for x in st["muted"] if x != _norm(topic)]
        save(st)
        threading.Thread(target=fetch, args=(topic,), daemon=True).start()
        return f"Dale, sigo las noticias de {topic}.", None
    fresh = time.time() - _last["at"] < 10 * 60 and _last["items"]
    if fresh and (m := PICK.match(t)):
        i = ORD[m.group(1).lower()]
        if i < len(_last["items"]):
            topic, it = _last["items"][i]
            os.startfile(it[3])
            _weight(topic, +1)
            return f"Te abro la nota de {it[2]}.", None
    if fresh and DISLIKE.match(t):
        muted = _weight(_last["topic"], -1)
        return (f"Entendido. Silencio las noticias de {_last['topic']} hasta que me las pidas." if muted
                else "Entendido, te traigo menos de eso."), None
    if m := BRIEF.search(t):
        topic = (m.groupdict().get("t") or "").strip(" ?.!") or None
        if topic in ("hoy", "ayer", "ahora", "la mañana"):
            topic = None
        if topic and privacy.is_private(topic):
            return "Eso parece privado: no lo busco en internet.", None
        try:
            return spoken(brief(topic), topic), None
        except Exception as e:
            log.warning(f"Noticias no disponibles ({e})")
            return "No pude traer las noticias ahora, probá en un rato.", None
    return None, None


def start():
    """Trae los titulares de fondo cada 30 min, así contestar no espera a internet."""
    def loop():
        while True:
            for t in topics():
                try:
                    fetch(t)
                except Exception as e:
                    log.info(f"Noticias de {t}: {e}")
            time.sleep(REFRESH_S)
    threading.Thread(target=loop, daemon=True).start()
