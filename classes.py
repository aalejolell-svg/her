"""Catálogo 208: clases (tu horario de cursada).

- "los martes y jueves de 18 a 20 tengo Análisis en el aula 5" / "tengo Física los lunes a las 9" → queda en el horario
- "¿qué clases tengo hoy?" / "¿qué tengo mañana en la facu?" / "¿cuándo tengo Física?" / "mi horario"
- 20 minutos antes te avisa: "En 20 minutos tenés Análisis, aula 5."
- "mañana no hay clase de Física" / "el jueves se suspende Análisis" → ese día no avisa (y lo dice si preguntás)
- "ya no curso Física" / "borrá Física del horario" (pregunta antes)"""
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import chats

DAYS = {"lunes": 0, "martes": 1, "miércoles": 2, "miercoles": 2, "jueves": 3, "viernes": 4, "sábado": 5, "sabado": 5, "sábados": 5, "sabados": 5}
DAYNAME = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
D = r"(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bados?)"
WHEN = (r"(?:los |el )?(?P<days>" + D + r"(?:(?:,\s*| y )" + D + r")*)\s+"
        r"(?:de (?P<h1>\d{1,2})(?:[:.](?P<m1>\d{2}))? a (?P<h2>\d{1,2})(?:[:.](?P<m2>\d{2}))?|a las (?P<h0>\d{1,2})(?:[:.](?P<m0>\d{2}))?)")
SUBJ = r"(?P<subj>[A-ZÁÉÍÓÚÑa-záéíóúñ][\wáéíóúñ ]{1,40}?)"
WHERE = r"(?:\s+en (?:el |la )?(?P<room>(?:aula|sal[oó]n|laboratorio|lab|edificio|sede|zoom|meet|virtual)[\w ]{0,20}))?"
ADD1 = re.compile(r"^(?:\w+,\s*)?" + WHEN + r"\s+(?:tengo|curso|voy a) " + SUBJ + WHERE + r"[.!]*$", re.I)
ADD2 = re.compile(r"^(?:\w+,\s*)?(?:tengo|curso) " + SUBJ + r"\s+" + WHEN + WHERE + r"[.!]*$", re.I)
TODAY = re.compile(r"\bqu[eé] (?:clases|materias) tengo (?P<d>hoy|ma[ñn]ana|el \w+)\b|\bqu[eé] tengo (?P<d2>hoy|ma[ñn]ana) en la (?:facu|facultad|universidad|escuela|cursada)\b|"
                   r"\bmi horario(?: de (?:cursada|clases))?\b|\bqu[eé] clases tengo\b", re.I)
WHEN_Q = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?cu[aá]ndo (?:tengo|curso|es la clase de|es) " + SUBJ + r"[?.!]*$", re.I)
OFF = re.compile(r"^(?:\w+,\s*)?(?P<d>hoy|ma[ñn]ana|el " + D + r") (?:no hay clase de|no tengo|se suspende|suspendieron|no voy a) " + SUBJ + r"[.!]*$", re.I)
DROP = re.compile(r"^(?:\w+,\s*)?(?:ya no curso|dej[eé] de cursar|borr[aá] (?:la materia )?)\s*" + SUBJ + r"(?: del horario)?[.!]*$", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS classes (id INTEGER PRIMARY KEY, subj TEXT, day INTEGER, h INTEGER, m INTEGER, end_h INTEGER, end_m INTEGER, room TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS class_off (subj TEXT, day TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS class_told (id INTEGER, day TEXT)")
    return con


def _days(text):
    out = set()
    for w in re.findall(D, text, re.I):
        k = w.lower() if w.lower() in DAYS else w.lower().rstrip("s")
        if k in DAYS:
            out.add(DAYS[k])
    return sorted(out)


def _canon(s):
    return s.strip().rstrip(".").strip()


def _hm(h, m):
    return f"{int(h)}" + (f":{int(m):02d}" if m and int(m) else "")


def _date_of(word, today):
    w = word.lower()
    if w == "hoy":
        return today
    if w.startswith("ma"):
        return today + timedelta(days=1)
    d = DAYS.get(w.removeprefix("el ").strip(), None)
    if d is None:
        return None
    return today + timedelta(days=(d - today.weekday()) % 7 or 7)


def find(subj):
    with _db() as con:
        rows = con.execute("SELECT id, subj, day, h, m, end_h, end_m, room FROM classes").fetchall()
    w = subj.lower()[:5]
    return [r for r in rows if r[1].lower()[:5] == w or w in r[1].lower()]


def on(day):
    with _db() as con:
        rows = con.execute("SELECT id, subj, day, h, m, end_h, end_m, room FROM classes WHERE day = ? ORDER BY h, m", (day.weekday(),)).fetchall()
        off = {s.lower() for (s,) in con.execute("SELECT subj FROM class_off WHERE day = ?", (day.isoformat(),))}
    return [(r, r[1].lower() in off) for r in rows]


def _span(h, m, h2, m2):
    return f"de {_hm(h, m)} a {_hm(h2, m2)}" if h2 is not None else f"a la{'' if int(h) in (1, 13) else 's'} {_hm(h, m)}"


def _say_class(r):
    return f"{r[1]} {_span(r[3], r[4], r[5], r[6])}" + (f" en {r[7]}" if r[7] else "")


def handle(text, today=None):
    today = today or date.today()
    t = text.strip(" ¡¿")
    if (m := ADD1.match(t)) or (m := ADD2.match(t)):
        days = _days(m.group("days"))
        subj = _canon(m.group("subj"))
        if not days or len(subj) < 2:
            return None, None
        h, mi = (m.group("h1"), m.group("m1")) if m.group("h1") else (m.group("h0"), m.group("m0"))
        h2, m2 = m.group("h2"), m.group("m2")
        h, h2 = int(h), (int(h2) if h2 else None)
        if h < 8:
            h += 12
        if h2 is not None and h2 < h and h2 < 12:   # "de 2 a 4" → 14 a 16; "de 10 a 1" → 10 a 13
            h2 += 12
        room = (m.group("room") or "").strip() or None
        with _db() as con:
            for d in days:
                con.execute("INSERT INTO classes (subj, day, h, m, end_h, end_m, room) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (subj, d, h, int(mi or 0), h2, int(m2 or 0) if h2 is not None else None, room))
        names = [DAYNAME[d] for d in days]
        return (f"Anotado: {subj} los {', '.join(names[:-1]) + ' y ' + names[-1] if len(names) > 1 else names[0]} {_span(h, mi, h2, m2)}" + (f", en {room}" if room else "") + ". Te aviso 20 minutos antes."), None
    if m := OFF.match(t):
        day = _date_of(m.group("d"), today)
        rows = [r for r, _ in on(day) if r[1].lower()[:5] == _canon(m.group("subj")).lower()[:5]] if day else []
        if not rows:
            return f"No tenés {_canon(m.group('subj'))} ese día.", None
        with _db() as con:
            con.execute("INSERT INTO class_off VALUES (?, ?)", (rows[0][1], day.isoformat()))
        return f"Anotado: el {DAYNAME[day.weekday()]} {day.day}/{day.month} no hay {rows[0][1]}. Ese día no te aviso.", None
    if m := DROP.match(t):
        rows = find(_canon(m.group("subj")))
        if not rows:
            return None, None
        import confirm
        def go():
            with _db() as con:
                con.executemany("DELETE FROM classes WHERE id = ?", [(r[0],) for r in rows])
            return f"Listo, saqué {rows[0][1]} del horario."
        return confirm.ask(f"¿Saco {rows[0][1]} del horario?", go), None
    if m := WHEN_Q.match(t):
        rows = find(_canon(m.group("subj")))
        if not rows:
            return None, None
        return f"{rows[0][1]}: " + "; ".join(f"los {DAYNAME[r[2]]} {_span(r[3], r[4], r[5], r[6])}" + (f" en {r[7]}" if r[7] else "") for r in rows) + ".", None
    if m := TODAY.search(t):
        word = m.group("d") or m.group("d2")
        if not word:   # "mi horario": la semana
            with _db() as con:
                rows = con.execute("SELECT id, subj, day, h, m, end_h, end_m, room FROM classes ORDER BY day, h, m").fetchall()
            if not rows:
                return "No tengo tu horario. Decime, por ejemplo, «los martes y jueves de 18 a 20 tengo Análisis».", None
            by = {}
            for r in rows:
                by.setdefault(r[2], []).append(_say_class(r))
            return "Tu semana: " + "; ".join(f"{DAYNAME[d]}, {', '.join(v)}" for d, v in by.items()) + ".", None
        day = _date_of(word, today)
        if day is None:
            return None, None
        items = on(day)
        when = "hoy" if day == today else "mañana" if day == today + timedelta(days=1) else f"el {DAYNAME[day.weekday()]}"
        if not items:
            return f"{when.capitalize()} no tenés clases.", None
        return f"{when.capitalize()} tenés: " + "; ".join(_say_class(r) + (" (se suspendió)" if off else "") for r, off in items) + ".", None
    return None, None


def due(now=None):
    """Clases que empiezan en ~20 minutos y no se avisaron."""
    now = now or datetime.now()
    out = []
    for r, off in on(now.date()):
        start = now.replace(hour=r[3], minute=r[4], second=0, microsecond=0)
        if off or not (timedelta(minutes=0) < start - now <= timedelta(minutes=20)):
            continue
        with _db() as con:
            if con.execute("SELECT 1 FROM class_told WHERE id = ? AND day = ?", (r[0], now.date().isoformat())).fetchone():
                continue
            con.execute("INSERT INTO class_told VALUES (?, ?)", (r[0], now.date().isoformat()))
        mins = round((start - now).total_seconds() / 60)
        out.append(f"En {mins} minutos tenés {r[1]}" + (f", {r[7]}" if r[7] else "") + ".")
    return out


def start(say, quiet=lambda: False):
    def loop():
        while True:
            if not quiet():
                for msg in due():
                    say(msg)
            time.sleep(60)
    threading.Thread(target=loop, daemon=True, name="classes").start()
