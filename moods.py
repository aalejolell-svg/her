"""Función 29: memoria emocional. Her se acuerda de cómo estabas (cansado, contento, nervioso por algo)
y en los días siguientes lo menciona con tacto, una vez, si viene al caso: «¿Descansaste? Ayer estabas
muerto». El cerebro marca el ánimo con una línea «ÁNIMO: ...» que se guarda en her.db y no se dice.
Si la charla era privada, el ánimo queda privado y nunca va a Claude."""
import logging
import re
from datetime import datetime, timedelta

import chats

log = logging.getLogger("moods")

TAG = re.compile(r"\s*[ÁA]NIMO:\s*(.+?)\s*$", re.M)   # en mayúsculas: "mucho ánimo: ..." sí se dice
DAYS = 4            # el ánimo de los últimos 4 días se tiene en cuenta
INSTRUCTION = ("Si ale muestra cómo está (cansado, contento, nervioso, triste, entusiasmado) agregá al final, en "
               "una línea aparte, «ÁNIMO: <cómo está y por qué, corto>». Esa línea no se dice en voz alta.")


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS moods (id INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP, "
                "text TEXT, private INTEGER DEFAULT 0)")
    return con


def add(text, private=False):
    import chats
    if chats.paused:   # TRAER 8: "no guardes nada"
        return
    text = text.strip().rstrip(".")
    if text:
        with _db() as con:
            con.execute("INSERT INTO moods (text, private) VALUES (?, ?)", (text, int(private)))
        log.info(f"Ánimo{' (privado)' if private else ''}: {text!r}")


def extract(answer, private=False):
    """Guarda las líneas ÁNIMO y devuelve la respuesta sin ellas."""
    import privacy
    for mood in TAG.findall(answer):
        add(mood, private or privacy.is_private(mood))
    return TAG.sub("", answer).strip()


def _when(ts, now):
    days = (now.date() - ts.date()).days
    return "hoy" if days == 0 else "ayer" if days == 1 else f"hace {days} días"


def recent(private=False, now=None):
    """[(cuándo, ánimo)] de los últimos días, del más viejo al más nuevo."""
    now = now or datetime.now()
    since = (datetime.utcnow() - timedelta(days=DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    with _db() as con:
        rows = con.execute("SELECT ts, text FROM moods WHERE ts > ? AND private = ? ORDER BY id",
                           (since, int(private))).fetchall()
    local = [(datetime.fromisoformat(ts + "+00:00").astimezone().replace(tzinfo=None), t) for ts, t in rows]
    return [(_when(ts, now), t) for ts, t in local]


def prompt_block(private=False):
    """Para el cerebro: la instrucción y cómo estuvo ale estos días (sin lo privado, salvo para Qwen)."""
    moods = recent(private)
    block = "" if private else INSTRUCTION
    if moods:
        block += (" Cómo estuvo ale estos días: " + "; ".join(f"{w}: {t}" for w, t in moods[-6:]) +
                  ". Si viene al caso, mencionalo con tacto y una sola vez (por ejemplo «¿descansaste?» si estaba "
                  "cansado); no lo repitas si ya lo hablaron, y si ya está bien, alegrate sin exagerar.")
    return block.strip()
