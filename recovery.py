"""Catálogo 19: gestión de errores (detectar fallas y buscar alternativas).

Cuando una función de Her falla (excepción), ya se seguía con la siguiente; ahora además:
- queda registrada (módulo, qué pediste, el error) en her.db;
- si al final nadie pudo hacerlo, el cerebro recibe la verdad («intenté con X y falló por Y») y tiene que decirlo y
  ofrecer una alternativa, en vez de hacer como que salió;
- "¿qué falló?" / "¿por qué no anduvo?" te lo explica, y "probá de nuevo" lo reintenta una vez."""
import logging
import re
import sqlite3
import time

import chats

log = logging.getLogger("recovery")

WHAT = re.compile(r"\bqu[eé] (?:fall[oó]|pas[oó]|sali[oó] mal)(?: reci[eé]n)?\b|\bpor qu[eé] no (?:anduvo|funcion[oó]|sali[oó]|lo hiciste)\b", re.I)
RETRY = re.compile(r"^(?:\w+,\s*)?(?:prob[aá]|intent[aá]|hacelo) (?:de nuevo|otra vez|nuevamente)[.!]*$|^reintent[aá][.!]*$", re.I)
FRESH_S = 120
NAMES = {"apps": "abrir o cerrar programas", "media": "el volumen y la música", "reminders": "alarmas y recordatorios",
         "fileops": "los archivos", "files": "buscar archivos", "displays": "los monitores", "winmove": "mover ventanas",
         "youtube": "YouTube", "news": "las noticias", "world": "el clima", "audioout": "la salida de audio"}

last = {"text": None, "module": None, "error": None, "at": 0.0, "retried": False}
run_local = None   # lo pone her.py: para reintentar


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS failures (id INTEGER PRIMARY KEY, at REAL, module TEXT, text TEXT, error TEXT)")
    return con


def failed(module, text, error):
    msg = f"{type(error).__name__}: {error}"[:200]
    again = last["text"] == text and time.time() - last["at"] < FRESH_S   # falló de nuevo al reintentar: no se reintenta más
    last.update(text=text, module=module, error=msg, at=time.time(), retried=last["retried"] if again else False)
    try:
        with _db() as con:
            con.execute("INSERT INTO failures (at, module, text, error) VALUES (?, ?, ?, ?)", (time.time(), module, text[:200], msg))
    except sqlite3.Error:
        pass


def _plain(error):
    e = error.lower()
    if "timeout" in e or "timed out" in e:
        return "tardó demasiado en responder"
    if "connection" in e or "urlopen" in e or "getaddrinfo" in e or "network" in e:
        return "no hubo conexión"
    if "permission" in e or "access is denied" in e or "acceso denegado" in e:
        return "Windows no me dio permiso"
    if "filenotfound" in e or "no such file" in e:
        return "no encontré el archivo"
    if "portaudio" in e or "device" in e:
        return "falló el dispositivo de audio"
    return "hubo un error interno"


def hint(text):
    """Para el cerebro: si esta misma frase hizo fallar algo, que lo diga y proponga otra cosa."""
    if last["text"] != text or time.time() - last["at"] > 5:
        return ""
    what = NAMES.get(last["module"], last["module"])
    return (f"\n[Intentaste hacer esto con la parte de {what} y falló ({_plain(last['error'])}). No digas que lo hiciste: "
            "decíselo a Ale en una frase y ofrecé una alternativa concreta (otra forma de pedirlo, hacerlo a mano, o probar de nuevo).]")


def handle(text):
    t = text.strip(" ¡¿")
    fresh = last["text"] and time.time() - last["at"] < FRESH_S
    if WHAT.search(t):
        if not fresh:
            return "No falló nada en los últimos minutos.", None
        what = NAMES.get(last["module"], last["module"])
        return f"Cuando me pediste «{last['text']}», falló la parte de {what}: {_plain(last['error'])}. Decime «probá de nuevo» y lo reintento.", None
    if RETRY.match(t) and fresh and not last["retried"] and run_local:
        last["retried"] = True
        again = last["text"]
        answer, after = run_local(again)
        if answer:
            return answer, after
        return f"Lo reintenté y volvió a fallar ({_plain(last['error'])}). Probá pedírmelo de otra forma.", None
    if RETRY.match(t) and fresh and last["retried"]:
        return "Ya lo reintenté y no anduvo: mejor probemos otra forma, o hacelo a mano y te ayudo.", None
    return None, None
