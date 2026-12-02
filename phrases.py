"""Función 18: libro de frases propias, muletillas y chistes (her.db). Le dan identidad:
el cerebro recibe sus frases para usarlas de vez en cuando, "contame un chiste" sale del libro
(el menos contado), y "guardá esa frase" / "guardá este chiste: ..." lo agrega."""
import logging
import random
import re

import chats

log = logging.getLogger("phrases")

SEED = {
    "frase": ["¡Qué lindo!", "Dale, vamos de a poco.", "Ojo, eh.", "Te banco.", "Mirá vos.",
              "Eso me encanta de vos.", "Tranqui, que lo vemos juntos."],
    "chiste": [
        "Le pregunté a mi wifi si me quería. Me dijo que sí, pero solo en el living.",
        "¿Qué le dice un techo a otro? Techo de menos.",
        "Un pez le pregunta a otro: ¿qué hace tu papá? Y el otro le dice: nada.",
        "Mozo, hay una mosca en mi sopa. Tranquilo, señor, no come mucho.",
        "Mi plan para hoy era ser productiva. Ya cumplí: lo planeé.",
        "Me compré un reloj que no anda. Me dijeron que era ideal para gente que no tiene tiempo.",
        "¿Por qué la compu fue al médico? Porque tenía un virus, y encima sin obra social.",
        "Fui a una clase de paciencia. Todavía estoy esperando que empiece.",
    ],
}
JOKE = re.compile(r"\b(cont[aá]me|dec[ií]me|tir[aá]me|sab[eé]s)\b.*\bchiste", re.I)
SAVE_LAST = re.compile(r"^(?:\w+,\s*)?(?:guard[aá]|anot[aá])(?:te)? (esa|ese) (frase|chiste)", re.I)
SAVE_NEW = re.compile(r"^(?:\w+,\s*)?(?:guard[aá]|anot[aá]|aprend[eé])(?:te)? (?:esta|este) (frase|chiste)[:,]?\s+(.+)$", re.I)


def _db():
    con = chats._db()
    fresh = not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'phrases'").fetchone()
    con.execute("CREATE TABLE IF NOT EXISTS phrases (id INTEGER PRIMARY KEY, kind TEXT, text TEXT, used INTEGER DEFAULT 0)")
    if fresh:   # la primera vez: su libro inicial
        con.executemany("INSERT INTO phrases (kind, text) VALUES (?, ?)",
                        [(k, t) for k, texts in SEED.items() for t in texts])
        con.commit()
    return con


def add(kind, text):
    with _db() as con:
        con.execute("INSERT INTO phrases (kind, text) VALUES (?, ?)", (kind, text.strip()))
    log.info(f"Nueva {kind}: {text!r}")


def prompt_block():
    with _db() as con:
        mine = [t for (t,) in con.execute("SELECT text FROM phrases WHERE kind = 'frase'")]
    return ("Tus frases y muletillas propias (usá como mucho una cada cuatro o cinco respuestas, y no siempre la "
            "misma): " + " / ".join(mine))


def joke():
    with _db() as con:
        rows = con.execute("SELECT id, text FROM phrases WHERE kind = 'chiste' "
                           "AND used = (SELECT min(used) FROM phrases WHERE kind = 'chiste')").fetchall()
        pick = random.choice(rows)
        con.execute("UPDATE phrases SET used = used + 1 WHERE id = ?", (pick[0],))
    return pick[1]


def _last_answer():
    with chats._db() as con:
        row = con.execute("SELECT text FROM turns WHERE who = 'her' ORDER BY id DESC LIMIT 1").fetchone()
    return row[0] if row else None


def handle(text):
    t = text.strip("¡¿ ")
    if m := SAVE_NEW.match(t):
        add(m.group(1).lower(), m.group(2).rstrip("."))
        return f"Listo, {'la guardé' if m.group(1).lower() == 'frase' else 'lo guardé'} en mi libro.", None
    if m := SAVE_LAST.match(t):
        last = _last_answer()
        if not last:
            return "No tengo nada mío para guardar todavía.", None
        add(m.group(2).lower(), last)
        return "Listo, me lo quedo. Va a mi libro.", None
    if JOKE.search(t):
        return joke(), None
    return None, None
