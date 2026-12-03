"""Catálogo 245: ayuda para decidir.

"no sé si ir al cumple o quedarme", "¿me compro la notebook o espero?", "ayudame a decidir entre X e Y".
El cerebro recibe una guía: opciones claras, a favor y en contra de cada una en pocas palabras, UNA pregunta
que destrabe (qué te importa más), y si ya hay datos suficientes, su recomendación con el porqué.
Lo que decidiste queda guardado: "decidí ir al cumple" → "¿qué había decidido sobre el cumple?"."""
import re
import sqlite3
import time

import chats

ASK = re.compile(r"\b(?:no s[eé] si|ayud[aá]me a (?:decidir|elegir)|qu[eé] (?:me conviene|hago)[,:]?|estoy entre|"
                 r"no me decido|dud[ao] entre|qu[eé] eleg[ií]s)\b|^(?:¿\s*)?(?:me (?:compro|voy|quedo)|voy|acepto|dejo)\b.+\bo\b.+\?$", re.I)
DECIDED = re.compile(r"^(?:\w+,\s*)?(?:decid[ií]|ya eleg[ií]|me decid[ií] por|al final (?:voy a|me quedo con|elijo))\s+(?P<what>.+?)[.!]*$", re.I)
RECALL = re.compile(r"\bqu[eé] (?:hab[ií]a decidido|decid[ií])(?: sobre| con| de)?\s*(?P<about>.*?)\??$", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY, what TEXT, at REAL)")
    return con


def handle(text):
    t = text.strip(" ¡¿")
    if m := DECIDED.match(t):
        what = m.group("what").strip()
        with _db() as con:
            con.execute("INSERT INTO decisions (what, at) VALUES (?, ?)", (what, time.time()))
        return f"Anotada tu decisión: {what}. Si después dudás, te la recuerdo.", None
    if m := RECALL.search(t):
        about = m.group("about").strip()
        with _db() as con:
            rows = con.execute("SELECT what, at FROM decisions ORDER BY at DESC").fetchall()
        words = [w[:5].lower() for w in re.findall(r"\w{4,}", about)]
        hit = [r for r in rows if all(w in r[0].lower() for w in words)] if words else rows[:3]
        if not hit:
            return ("No tengo anotada ninguna decisión sobre eso." if about else "No tengo decisiones anotadas."), None
        return "Habías decidido " + "; y antes, ".join(f"{w} (el {time.strftime('%d/%m', time.localtime(a))})" for w, a in hit[:3]) + ".", None
    return None, None


def hint(text):
    if not ASK.search(text) or DECIDED.match(text.strip(" ¡¿")):
        return ""
    return ("\n[Ale está dudando entre opciones. Ayudalo a decidir, hablado y corto: nombrá las opciones, lo más "
            "importante a favor y en contra de cada una en pocas palabras, y si te falta un dato clave hacé UNA pregunta "
            "(qué le importa más); si ya alcanza, decí qué elegirías vos y por qué. Nada de listas.]")
