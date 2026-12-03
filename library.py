"""Catálogo 93: biblioteca de comandos, por voz.

"¿qué comandos hay de agenda?", "¿qué te puedo pedir de la compu?", "¿cómo te pido un recordatorio?",
"¿cómo hago para crear una carpeta?", "¿cuántas cosas sabés hacer?". Sale de control.TOOLS (la misma lista del panel
de Herramientas del HUD), así que siempre está al día y no inventa comandos que no existen."""
import re

import control

CATS = {"agenda": "Agenda", "organizaci": "Agenda", "pc": "PC", "compu": "PC", "computadora": "PC", "memoria": "Memoria",
        "recuerdos": "Memoria", "archivo": "Archivos", "carpeta": "Archivos", "sonido": "Sonido", "audio": "Sonido", "música": "Sonido",
        "musica": "Sonido", "estudi": "Estudio", "facu": "Estudio", "pantalla": "Pantalla", "monitor": "Pantalla",
        "escritorio": "Escritorio", "ventana": "Escritorio", "info": "Info", "cuenta": "Info", "juego": "Juegos",
        "control": "Control", "permiso": "Control", "vos": "Her", "her": "Her", "configur": "Her"}
BYCAT = re.compile(r"\bqu[eé] (?:comandos|cosas|[oó]rdenes) (?:hay|ten[eé]s|sab[eé]s|pod[eé]s)(?: hacer)? (?:de|para|sobre|con) (?:la |el |los |las |mis )?(?P<c>[\wáéíóú]+)|"
                   r"\bqu[eé] te puedo pedir (?:de|sobre|con) (?:la |el |los |las |mis )?(?P<c2>[\wáéíóú]+)", re.I)
HOWTO = re.compile(r"\bc[oó]mo (?:te pido|hago para|le pido|se pide|te digo para)(?: que)?\s+(?P<q>.+?)\??$", re.I)
COUNT = re.compile(r"\bcu[aá]ntas cosas (?:sab[eé]s|pod[eé]s) hacer\b|\bcu[aá]ntos comandos (?:ten[eé]s|hay|sab[eé]s)\b|\bbiblioteca de comandos\b|\blista de comandos\b", re.I)
DO = {   # para "¿cómo te pido…?": un ejemplo de orden (en TOOLS muchos ejemplos son consultas, que no se pueden "probar" mal)
    "reminders": "recordame mañana a las 10 que llame al banco", "conditions": "avisame si mañana llueve",
    "todos": "anotá un pendiente: pagar la luz", "lists": "agregá yerba a la lista de compras", "promises": "le prometí a Juan mandarle el TP el viernes",
    "habits": "quiero armar el hábito de meditar", "goals": "mi objetivo es leer 12 libros este año", "week": "armame el plan de la semana",
    "decide": "no sé si ir al cumple o quedarme", "memory": "acordate que mi perro se llama Toto", "backup": "hacé un respaldo",
    "routines": "creá una rutina", "media": "poné el volumen al 40", "audioout": "pasá el sonido a los parlantes", "study": "tomame las tarjetas",
    "journal": "¿qué hicimos ayer?", "sarcasm": "poné el sarcasmo al mínimo", "wake": "no hace falta que te llame por tu nombre",
}
STOP = {"un", "una", "unos", "unas", "el", "la", "los", "las", "de", "del", "que", "me", "mi", "mis", "para", "por", "con", "en", "a", "al"}


def _stems(text):
    return {w[:4] for w in re.findall(r"[\wáéíóúñ]+", text.lower()) if w not in STOP and len(w) > 2}


def handle(text):
    t = text.strip(" ¡¿")
    if COUNT.search(t):
        cats = {}
        for cat, *_ in control.TOOLS.values():
            cats[cat] = cats.get(cat, 0) + 1
        top = ", ".join(f"{c.lower()} {n}" for c, n in sorted(cats.items(), key=lambda x: -x[1]))
        return (f"Tengo {len(control.TOOLS)} funciones: {top}. Preguntame «¿qué comandos hay de agenda?» o "
                "«¿cómo te pido…?», o miralos en el panel de Herramientas del HUD."), None
    if m := BYCAT.search(t):
        word = (m.group("c") or m.group("c2")).lower()
        cat = next((v for k, v in CATS.items() if word.startswith(k) or k.startswith(word)), None)
        if not cat:
            return None, None
        items = [(label, ex) for c, label, ex, _ in control.TOOLS.values() if c == cat]
        more = f"; y {len(items) - 4} más (están en el panel de Herramientas)" if len(items) > 4 else ""
        return f"De {cat.lower()} tengo {len(items)}: " + "; ".join(f"{l.lower()}, por ejemplo «{e}»" for l, e in items[:4]) + more + ".", None
    if m := HOWTO.search(t):
        want = _stems(m.group("q"))
        scored = sorted(((len(want & _stems(label + " " + ex + " " + DO.get(mod, ""))), label, DO.get(mod, ex))
                         for mod, (_, label, ex, _) in control.TOOLS.items()), reverse=True)
        if not scored or scored[0][0] == 0:
            return None, None   # no es un comando mío: que conteste el cerebro
        _, label, ex = scored[0]
        return f"Para {label.lower()}, decime por ejemplo: «{ex}».", None
    return None, None
