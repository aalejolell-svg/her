"""Catálogo 242: preparar reuniones.

- "tengo reunión con Laura el jueves a las 10 sobre el presupuesto" → la anota y 15 minutos antes te avisa
- "prepará la reunión con Laura" / "ayudame a preparar la reunión con Juan sobre la tesis" → junta lo que Her sabe:
  quién es (catálogo 121), lo que le prometiste (243), pendientes que la nombran o del tema (todos), el proyecto si
  coincide (114) y tus apuntes del tema (219); y Claude propone 3 puntos para llevar, con eso y nada inventado.
- "¿qué reuniones tengo?" → las próximas."""
import re
import sqlite3
import time
from datetime import datetime, timedelta

import chats

PERSON = r"(?P<who>[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+|mi [\wáéíóúñ]+)"
HAVE = re.compile(r"^(?:\w+,\s*)?tengo (?:una )?reuni[oó]n con " + PERSON + r"\s+(?P<when>(?:hoy|ma[ñn]ana|pasado ma[ñn]ana|el \w+)(?: a las [\d:]+(?: y (?:media|cuarto|\d+))?)?)"
                  r"(?:\s+(?:sobre|por|de|para hablar de)\s+(?P<topic>.+?))?[.!]*$", re.I)
PREP = re.compile(r"^(?:\w+,\s*)?(?:prepar[aá](?:me)?|ayud[aá]me a preparar|arm[aá](?:me)?)\s+la reuni[oó]n(?: con " + PERSON + r")?(?:\s+(?:sobre|por|de)\s+(?P<topic>.+?))?[.!]*$", re.I)
LIST = re.compile(r"\bqu[eé] reuniones tengo\b|\bmis (?:pr[oó]ximas )?reuniones\b", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS meetings (id INTEGER PRIMARY KEY, who TEXT, topic TEXT, at REAL, created REAL)")
    return con


def _q(sql, args=()):
    con = sqlite3.connect(chats.DB)
    try:
        return con.execute(sql, args).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        con.close()


def _stems(t):
    return {w[:5] for w in re.findall(r"[\wáéíóúñ]+", (t or "").lower()) if len(w) > 3}


def gather(who, topic):
    """Lo que Her sabe para esa reunión (lista de frases), solo de her.db."""
    out = []
    name = re.sub(r"^mi\s+", "", who or "", flags=re.I)
    if who and who[0].isupper():
        import people
        if row := people._get(who):
            if d := people.describe(row):
                out.append(d)
    want = _stems(topic) | ({name.lower()[:5]} if name else set())
    for who_, what, due in _q("SELECT who, what, due FROM promises WHERE done IS NULL"):
        if name and name.lower() in who_.lower():
            out.append(f"le prometiste: {what}" + (f" (para el {datetime.fromtimestamp(due):%d/%m})" if due else ""))
    for text, in _q("SELECT text FROM todos WHERE done IS NULL"):
        if want & _stems(text) or (name and name.lower() in text.lower()):
            out.append(f"pendiente: {text}")
    if topic:
        import projects
        if p := projects.find(topic):
            ans, _ = projects.handle(f"cómo va {p[1]}")
            if ans:
                out.append(f"proyecto: {ans}")
        for subj, text in _q("SELECT COALESCE(shown, subject), text FROM notes ORDER BY at DESC LIMIT 200"):
            if _stems(topic) & (_stems(text) | _stems(subj)):
                out.append(f"apunte de {subj}: {text}")
    return out[:12]


def brief(who, topic):
    known = gather(who, topic)
    known = [k.strip().rstrip(".") for k in known]
    head = f"Reunión{' con ' + who if who else ''}{' sobre ' + topic if topic else ''}."
    facts = " No tengo nada anotado sobre eso." if not known else " Lo que sé: " + "; ".join(known) + "."
    try:
        points = chats._ask_claude(
            f"Ale tiene una {head.lower()} Datos que tiene anotados: {'; '.join(known) or 'ninguno'}. Proponé 3 puntos concretos y "
            "cortos para llevar a la reunión, en castellano rioplatense, en una sola línea separados por punto y coma. Si un punto "
            "no sale de los datos, que sea una pregunta para hacer, no un dato inventado. Solo los 3 puntos: sin introducción ni explicación.", timeout=40)
        points = re.sub(r"^[^;¿]*?(?:así que|por eso|entonces)[^:¿]*:\s*", "", points.strip())   # sin "Ale no tiene datos, así que…:"
        points = points.rstrip(".")
        points = " Para llevar: " + points + ("" if points.endswith("?") else ".") if points else ""
    except Exception:
        points = ""
    return head + facts + points


def when_of(phrase, now=None):
    """'mañana a las 10', 'el lunes a las 18', 'hoy a las 9 y media' → datetime (sin hora: 9 de la mañana)."""
    import todos
    now = now or datetime.now()
    day, _ = todos.due_of(phrase, now)
    if not day:
        return None
    h, mi = 9, 0
    if mm := re.search(r"a las? (\d{1,2})(?::(\d{2})| y (media|cuarto|\d{1,2}))?", phrase):
        h = int(mm.group(1))
        mi = int(mm.group(2)) if mm.group(2) else 30 if mm.group(3) == "media" else 15 if mm.group(3) == "cuarto" else int(mm.group(3) or 0)
        if h < 8 and not re.search(r"de la ma[ñn]ana", phrase):   # "a las 6" en una reunión es de la tarde
            h += 12
    if h > 23 or mi > 59:
        return None
    return day.replace(hour=h, minute=mi, second=0, microsecond=0)


def handle(text):
    t = text.strip(" ¡¿")
    if m := HAVE.match(t):
        import reminders
        when = when_of(m.group("when"))
        if not when:
            return None, None
        who, topic = m.group("who"), (m.group("topic") or "").strip()
        with _db() as con:
            con.execute("INSERT INTO meetings (who, topic, at, created) VALUES (?, ?, ?, ?)", (who, topic, when.timestamp(), time.time()))
        before = when - timedelta(minutes=15)
        if before > datetime.now():
            reminders.add(before, "reminder", f"reunión con {who} en 15 minutos (si querés, decime «prepará la reunión»)")
        return (f"Anotada la reunión con {who} {reminders.spoken_time(when, datetime.now())}"
                + (f" sobre {topic}" if topic else "") + ". Te aviso 15 minutos antes."), None
    if m := PREP.match(t):
        who, topic = m.group("who"), (m.group("topic") or "").strip()
        if not who:   # "prepará la reunión": la próxima anotada
            nxt = _q("SELECT who, topic FROM meetings WHERE at > ? ORDER BY at LIMIT 1", (time.time() - 3600,))
            if not nxt:
                return "¿Con quién es la reunión? Decime «prepará la reunión con …».", None
            who, topic = nxt[0][0], topic or nxt[0][1]
        elif not topic:
            got = _q("SELECT topic FROM meetings WHERE lower(who) = lower(?) AND at > ? ORDER BY at LIMIT 1", (who, time.time() - 3600))
            topic = got[0][0] if got else ""
        return brief(who, topic), None
    if LIST.search(t):
        rows = _q("SELECT who, topic, at FROM meetings WHERE at > ? ORDER BY at", (time.time(),))
        if not rows:
            return "No tenés reuniones anotadas.", None
        import reminders
        return "Tenés: " + "; ".join(f"con {w} {reminders.spoken_time(datetime.fromtimestamp(a), datetime.now())}" + (f" sobre {tp}" if tp else "")
                                     for w, tp, a in rows) + ".", None
    return None, None
