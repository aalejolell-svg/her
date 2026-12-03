"""Catálogo 233: hábitos con racha.

- "quiero armar el hábito de meditar" / "nuevo hábito: tomar dos litros de agua".
- "hoy medité" / "ya tomé el agua" / "hice lo de meditar" → marcado por hoy (una vez por día).
- "¿cómo vengo con mis hábitos?" → racha y cuántos días de los últimos 7.
- A las 21, si falta alguno de hoy, te lo recuerda una vez (no si estás en no molestar o durmiendo).
- "dejá el hábito de meditar" (pregunta antes)."""
import logging
import re
import sqlite3
import threading
import time
import unicodedata
from datetime import date, datetime, timedelta

import chats
import confirm

log = logging.getLogger("habits")

NUDGE_HOUR = 21
NEW = re.compile(r"^(?:\w+,\s*)?(?:quiero (?:armar|crear|empezar|tener|sumar) (?:el |un )?h[aá]bito (?:de )?|nuevo h[aá]bito\s*:?\s*|"
                 r"(?:agreg[aá]|sum[aá]|anot[aá]) (?:el |un )?h[aá]bito (?:de )?:?\s*)(?P<h>.+?)[.!]*$", re.I)
HOW = re.compile(r"\bc[oó]mo (?:vengo|voy) con (?:mis |los )?h[aá]bitos\b|\bmis h[aá]bitos\b|\bqu[eé] h[aá]bitos tengo\b|\bmis rachas\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:hoy|ya|reci[eé]n)\s+(?P<x>.+?)[.!]*$|^(?:\w+,\s*)?(?:hice|cumpl[ií]) (?:lo de |con )?(?P<y>.+?)[.!]*$|"
                  r"^(?:\w+,\s*)?marc[aá] (?P<z>.+?) como hech[oa][.!]*$", re.I)
DROP = re.compile(r"^(?:\w+,\s*)?(?:dej[aá]|borr[aá]|sac[aá]) el h[aá]bito (?:de )?(?P<h>.+?)[.!]*$", re.I)
STOP = {"el", "la", "los", "las", "lo", "de", "del", "un", "una", "que", "hoy", "ya", "mis", "hice", "como", "hecho", "todos", "dias", "hace", "hacer", "hago", "esta", "estoy", "tengo", "tiene", "fue", "muy", "mucho", "poco", "algo", "nada", "bien", "mal", "frio", "calor"}

say = None
quiet = lambda: False


def _plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def _stems(txt):
    return {w[:4] for w in re.findall(r"\w+", _plain(txt)) if w not in STOP and len(w) > 3}


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS habits (id INTEGER PRIMARY KEY, text TEXT, created REAL)")
    con.execute("CREATE TABLE IF NOT EXISTS habit_log (habit INTEGER, day TEXT, PRIMARY KEY (habit, day))")
    return con


def habits():
    with _db() as con:
        return con.execute("SELECT id, text FROM habits ORDER BY id").fetchall()


def find(spoken):
    words = _stems(spoken)
    best = sorted(((len(words & _stems(h[1])), h) for h in habits()), key=lambda x: -x[0])
    return best[0][1] if best and best[0][0] else None


def days(hid):
    with _db() as con:
        return {date.fromisoformat(d) for (d,) in con.execute("SELECT day FROM habit_log WHERE habit = ?", (hid,))}


def streak(done, today=None):
    today = today or date.today()
    d = today if today in done else today - timedelta(days=1)   # hoy todavía no cuenta en contra
    n = 0
    while d in done:
        n += 1
        d -= timedelta(days=1)
    return n


def mark(hid, day=None):
    with _db() as con:
        return con.execute("INSERT OR IGNORE INTO habit_log VALUES (?, ?)", (hid, (day or date.today()).isoformat())).rowcount


def line(h, today=None):
    today = today or date.today()
    done = days(h[0])
    week = sum(1 for k in range(7) if today - timedelta(days=k) in done)
    s = streak(done, today)
    return (f"{h[1]}: {'hecho hoy' if today in done else 'falta hoy'}, racha de {s} día{'s' if s != 1 else ''}, "
            f"{week} de los últimos 7")


def handle(text):
    t = text.strip(" ¡¿")
    if HOW.search(t):
        hs = habits()
        if not hs:
            return "No tenés hábitos. Decime «quiero armar el hábito de…».", None
        return "Tus hábitos: " + "; ".join(line(h) for h in hs) + ".", None
    if m := NEW.match(t):
        h = re.sub(r"\s+todos los d[ií]as$", "", m.group("h").strip(), flags=re.I)
        with _db() as con:
            con.execute("INSERT INTO habits (text, created) VALUES (?, ?)", (h, time.time()))
        return f"Listo, sumé el hábito «{h}». Cuando lo hagas, decime «hoy…» o «ya…» y llevo la racha.", None
    if m := DROP.match(t):
        h = find(m.group("h"))
        if not h:
            return "No encuentro ese hábito.", None
        def do():
            with _db() as con:
                con.execute("DELETE FROM habits WHERE id = ?", (h[0],))
                con.execute("DELETE FROM habit_log WHERE habit = ?", (h[0],))
            return f"Listo, dejé el hábito «{h[1]}»."
        return confirm.ask(f"¿Dejo el hábito «{h[1]}» y su racha?", do), None
    if m := DONE.match(t):
        h = find(m.group("x") or m.group("y") or m.group("z"))
        if not h:
            return None, None   # "ya compré la leche" no es un hábito
        new = mark(h[0])
        s = streak(days(h[0]))
        if not new:
            return f"Ya lo tenía marcado hoy. Racha de {s} día{'s' if s != 1 else ''}.", None
        cheer = " ¡Una semana entera!" if s == 7 else " ¡Un mes!" if s == 30 else ""
        return f"Anotado: {h[1]}. Racha de {s} día{'s' if s != 1 else ''}.{cheer}", None
    return None, None


def missing_today(today=None):
    today = today or date.today()
    return [h for h in habits() if today not in days(h[0])]


def start(say_fn, quiet=lambda: False):   # her.py lo llama con quiet= como los demás módulos
    """Recordatorio de las 21: una vez por día, si falta alguno."""
    _set(say_fn, quiet)


def _set(say_fn, quiet_fn):
    global say, quiet
    say, quiet = say_fn, quiet_fn

    def loop():
        told = None
        while True:
            now = datetime.now()
            if NUDGE_HOUR <= now.hour < 23 and told != now.date() and not quiet():
                try:
                    miss = missing_today()
                    told = now.date()
                    if miss:
                        names = [h[1] for h in miss]
                        say("Te recuerdo que hoy todavía no " + ("hiciste: " if len(names) > 1 else "hiciste ") +
                            (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " y " + names[-1]) + ".")
                except Exception as e:
                    log.warning(f"No pude revisar los hábitos ({e})")
            time.sleep(60)
    threading.Thread(target=loop, daemon=True, name="habits").start()
