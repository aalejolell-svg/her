"""Función 16: retomar la última charla ("ayer me contaste de la entrevista, ¿cómo fue?").
Cada turno queda en her.db (tabla turns). Al arrancar, si la última charla fue hace más de una hora,
un Claude aparte (mientras cargan los modelos, así no demora) escribe una frase para retomarla."""
import logging
import sqlite3
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

log = logging.getLogger("chats")

DB = Path(__file__).parent / "her.db"
GAP_S = 3600        # si la última charla fue hace menos, es la misma: no se retoma
LAST_LINES = 30     # líneas de la última charla que se usan
SESSION = datetime.now().strftime("%Y-%m-%d %H:%M:%S")   # esta ejecución de Her


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS turns (id INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP, "
                "session TEXT, who TEXT, text TEXT, private INTEGER DEFAULT 0)")
    if "private" not in [c[1] for c in con.execute("PRAGMA table_info(turns)")]:   # base de antes de privacidad
        con.execute("ALTER TABLE turns ADD COLUMN private INTEGER DEFAULT 0")
    return con


paused = False   # TRAER 8: "no guardes nada"


def log_turn(who, text, private=False):
    if paused:
        return
    with _db() as con:
        con.execute("INSERT INTO turns (session, who, text, private) VALUES (?, ?, ?, ?)",
                    (SESSION, who, text, int(private)))


def mark_last_private():
    """'Eso es privado': el último intercambio (ale y Her) pasa a privado."""
    with _db() as con:
        con.execute("UPDATE turns SET private = 1 WHERE id IN (SELECT id FROM turns ORDER BY id DESC LIMIT 2)")


def last_chat():
    """(cuándo terminó, líneas) de la última charla anterior a esta, o None."""
    with _db() as con:
        row = con.execute("SELECT session, max(ts) FROM turns WHERE session != ? AND who = 'ale' "
                          "GROUP BY session ORDER BY max(ts) DESC LIMIT 1", (SESSION,)).fetchone()
        if not row:
            return None
        lines = con.execute("SELECT who, text FROM turns WHERE session = ? AND private = 0 ORDER BY id DESC LIMIT ?",
                            (row[0], LAST_LINES)).fetchall()[::-1]
    ended = datetime.fromisoformat(row[1] + "+00:00").astimezone().replace(tzinfo=None)   # SQLite guarda en UTC
    return ended, [f"{'ale' if w == 'ale' else 'vos'}: {t}" for w, t in lines]


def _when(ended):
    days = (datetime.now().date() - ended.date()).days
    return "hoy" if days == 0 else "ayer" if days == 1 else f"hace {days} días"


def context_block(chat):
    """Para el system prompt: de qué hablaron la última vez."""
    ended, lines = chat
    return f"La última charla con ale fue {_when(ended)}: " + " / ".join(lines)


def _ask_claude(prompt, timeout):
    return _ask_claude_model(prompt, "haiku", timeout)


def _ask_claude_model(prompt, model, timeout):
    out = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
                          "--setting-sources", ""], input=prompt, capture_output=True, text=True,
                         encoding="utf-8", timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    return out.stdout.strip()


def start_retake():
    """Arranca en segundo plano la frase para retomar; devuelve una función que la espera (o None)."""
    chat = last_chat()
    if not chat or (datetime.now() - chat[0]).total_seconds() < GAP_S:
        return lambda: None
    result = {}

    def work():
        t = time.perf_counter()
        import moods   # acá: moods usa chats
        felt = "; ".join(f"{w}: {t}" for w, t in moods.recent())
        prompt = (f"Sos una compañera de voz cálida que habla en español rioplatense. Esta fue tu última charla "
                  f"con ale ({_when(chat[0])}):\n" + "\n".join(chat[1]) +
                  (f"\nCómo estaba ale: {felt}." if felt else "") +
                  "\n\nEscribí UNA frase corta y cálida para retomarla ahora, con tacto: preguntá por algo "
                  "pendiente o que le importaba (ej. «¿cómo te fue en la entrevista?»), o por cómo está si "
                  "estaba cansado, triste o nervioso (ej. «¿descansaste?»). Solo la frase, sin "
                  "saludo, sin comillas. Si no hay nada que valga la pena retomar, respondé exactamente NADA.")
        try:
            line = _ask_claude(prompt, 25)
            result["line"] = None if not line or "NADA" in line.upper() else line
            log.info(f"Retomar ({(time.perf_counter() - t) * 1000:.0f} ms): {result['line']!r}")
        except Exception as e:
            log.warning(f"No pude preparar cómo retomar ({e})")

    th = threading.Thread(target=work, daemon=True)
    th.start()

    def wait(timeout=8):
        th.join(timeout)
        return result.get("line")
    return wait
