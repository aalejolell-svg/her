"""TRAER 4 (del Jarvis viejo, YOUTUBE_PLAY): "poné lofi en YouTube", "YouTube, poné el último de Quackity".
Busca en YouTube y abre el primer video en tu navegador, ya reproduciéndose. Si no puede leer los resultados,
te deja la búsqueda abierta. Si el pedido tiene algo privado, no lo busca en internet."""
import json
import logging
import os
import re
import urllib.parse
import urllib.request

import privacy

log = logging.getLogger("youtube")

YT = r"(?:youtube|yutub|yutu|yt)"
VERB = r"(?:pon[eé](?:me)?|pon|reproduc[ií]|busc[aá](?:me)?|tir[aá](?:me)?|abr[ií](?:me)?)"
ASK = [re.compile(rf"^(?:\w+,\s*)?{VERB}\s+(?P<q>.+?)\s+(?:en|de)\s+{YT}[.!?]*$", re.I),
       re.compile(rf"^(?:\w+,\s*)?(?:en\s+)?{YT}\s*[,:]?\s*{VERB}\s+(?P<q>.+?)[.!?]*$", re.I),
       re.compile(rf"^(?:\w+,\s*)?{VERB}\s+en\s+{YT}\s+(?P<q>.+?)[.!?]*$", re.I)]


def query_in(text):
    t = text.strip(" ¡¿")
    for rx in ASK:
        if m := rx.match(t):
            return m.group("q").strip(" ,.")
    return None


def first_video(query):
    """(id, título, canal) del primer video de la búsqueda, o None."""
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "es-AR,es"})
    html = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", "replace")
    m = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})".*?"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', html)
    if not m:
        return None
    title = json.loads(f'"{m.group(2)}"')
    tail = html[m.end():m.end() + 4000]
    c = re.search(r'"ownerText":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', tail)
    return m.group(1), title, json.loads(f'"{c.group(1)}"') if c else ""


def handle(text):
    q = query_in(text)
    if not q:
        return None, None
    if privacy.is_private(q):
        return "Eso parece algo privado: no lo busco en internet.", None
    try:
        hit = first_video(q)
    except Exception as e:
        log.warning(f"YouTube no respondió ({e})")
        hit = None
    if not hit:
        os.startfile("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q))
        return f"Te dejé los resultados de {q} en YouTube.", None
    vid, title, channel = hit
    title = re.sub(r"\s+", " ", re.sub(r"[^\w\s,.:!?¿¡'/-]", "", title)).strip()   # sin emojis para la voz
    os.startfile(f"https://www.youtube.com/watch?v={vid}&autoplay=1")
    log.info(f"YouTube: {vid} {title!r}")
    return f"Poniendo {title}" + (f", de {channel}." if channel else "."), None
