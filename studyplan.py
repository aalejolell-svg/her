"""Catálogo 218: planes de estudio.

"armame un plan de estudio para el parcial de análisis del 20 de diciembre: límites, derivadas e integrales"
→ reparte los temas en los días que quedan (dejando el último día para repasar todo) y lo guarda.
"¿qué estudio hoy?" → lo que toca hoy (y lo atrasado). "ya estudié derivadas" → lo tacha.
"¿cómo voy con el plan de análisis?" → hechos, pendientes y días que faltan. A la mañana te recuerda lo del día."""
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import chats

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MAKE = re.compile(r"^(?:\w+,\s*)?(?:arm[aá]|hac[eé]|organiz[aá])(?:me)? un plan de estudio (?:para|de) (?P<exam>.+?) "
                  r"(?:del|el|para el) (?P<d>\d{1,2}) de (?P<m>" + "|".join(MONTHS) + r")\s*[:,]?\s*(?:temas?:?\s*)?(?P<topics>.+?)[.!]*$", re.I)
TODAY = re.compile(r"\bqu[eé] (?:estudio|tengo que estudiar|me toca estudiar) hoy\b", re.I)
DONE = re.compile(r"^(?:\w+,\s*)?(?:ya )?(?:estudi[eé]|repas[eé]|termin[eé] (?:de estudiar|con))\s+(?P<t>.+?)[.!]*$", re.I)
STATUS = re.compile(r"\bc[oó]mo (?:voy|vengo) con el plan(?: de estudio)?(?: de| para)? ?(?P<p>.*?)\??$", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS study_plans (id INTEGER PRIMARY KEY, exam TEXT, day TEXT, created REAL, told TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS study_items (id INTEGER PRIMARY KEY, plan INTEGER, topic TEXT, day TEXT, done REAL)")
    return con


def _split(topics):
    parts = re.split(r"\s*(?:,|;|\by\b|\be\b)\s*", topics)
    return [p.strip(" .") for p in parts if len(p.strip(" .")) > 1]


def make(exam, when, topics, today=None):
    today = today or date.today()
    days = (when - today).days
    if days < 1:
        return None, "Ese examen es hoy o ya pasó: no llego a armar un plan."
    study_days = [today + timedelta(days=k) for k in range(max(1, days - 1))] if days > 1 else [today]
    per = {}
    for k, topic in enumerate(topics):   # se reparten parejo; si sobran días, quedan libres para práctica
        per.setdefault(study_days[min(len(study_days) - 1, k * len(study_days) // len(topics))], []).append(topic)
    with _db() as con:
        pid = con.execute("INSERT INTO study_plans (exam, day, created) VALUES (?, ?, ?)", (exam, when.isoformat(), time.time())).lastrowid
        for d, ts in per.items():
            con.executemany("INSERT INTO study_items (plan, topic, day) VALUES (?, ?, ?)", [(pid, t, d.isoformat()) for t in ts])
        if days > 1:
            con.execute("INSERT INTO study_items (plan, topic, day) VALUES (?, ?, ?)", (pid, "repaso general", (when - timedelta(days=1)).isoformat()))
    return pid, per


def _dayname(d, today):
    return "hoy" if d == today else "mañana" if d == today + timedelta(days=1) else f"el {DAYS[d.weekday()]} {d.day}"


def _stems(t):
    return {w[:5] for w in re.findall(r"[\wáéíóúñ]+", t.lower()) if len(w) > 2}


def handle(text, today=None):
    today = today or date.today()
    t = text.strip(" ¡¿")
    if m := MAKE.match(t):
        mo = MONTHS.index(m.group("m").lower()) + 1
        when = date(today.year + (mo < today.month), mo, int(m.group("d")))
        topics = _split(m.group("topics"))
        if not topics:
            return "¿Qué temas entran? Decímelo todo junto: «…: límites, derivadas e integrales».", None
        pid, per = make(m.group("exam").strip(), when, topics, today)
        if pid is None:
            return per, None
        plan = "; ".join(f"{_dayname(d, today)}: {', '.join(ts)}" for d, ts in sorted(per.items()))
        days = (when - today).days
        return (f"Plan para {m.group('exam').strip()} ({'es mañana' if days == 1 else f'{days} días'}): {plan}"
                + ("; y el día antes, repaso general" if days > 1 else "") + ". Te recuerdo cada mañana."), None
    if TODAY.search(t):
        with _db() as con:
            rows = con.execute("SELECT i.topic, i.day, p.exam FROM study_items i JOIN study_plans p ON p.id = i.plan "
                               "WHERE i.done IS NULL AND i.day <= ? AND p.day >= ? ORDER BY i.day", (today.isoformat(), today.isoformat())).fetchall()
        if not rows:
            return "Hoy no te toca nada del plan de estudio.", None
        now_ = [f"{tp} ({ex})" for tp, d, ex in rows if d == today.isoformat()]
        late = [f"{tp} ({ex})" for tp, d, ex in rows if d < today.isoformat()]
        out = ("Hoy te toca: " + ", ".join(now_) + ".") if now_ else ""
        if late:
            out += (" " if out else "") + "Atrasado: " + ", ".join(late) + "."
        return out, None
    if m := DONE.match(t):
        want = _stems(m.group("t"))
        with _db() as con:
            rows = con.execute("SELECT i.id, i.topic FROM study_items i JOIN study_plans p ON p.id = i.plan WHERE i.done IS NULL AND p.day >= ?",
                               (today.isoformat(),)).fetchall()
            hit = max(((len(want & _stems(tp)), i, tp) for i, tp in rows), default=(0, None, None))
            if not hit[0]:
                return None, None
            con.execute("UPDATE study_items SET done = ? WHERE id = ?", (time.time(), hit[1]))
            left = con.execute("SELECT COUNT(*) FROM study_items WHERE plan = (SELECT plan FROM study_items WHERE id = ?) AND done IS NULL", (hit[1],)).fetchone()[0]
        return f"Tachado del plan: {hit[2]}." + ((f" Te quedan {left} temas." if left > 1 else " Te queda uno.") if left else " ¡Terminaste el plan!"), None
    if m := STATUS.search(t):
        with _db() as con:
            plans = con.execute("SELECT id, exam, day FROM study_plans WHERE day >= ? ORDER BY day", (today.isoformat(),)).fetchall()
            if not plans:
                return "No tenés planes de estudio activos.", None
            want = _stems(m.group("p") or "")
            pid, exam, day = max(plans, key=lambda r: len(want & _stems(r[1]))) if want else plans[0]
            items = con.execute("SELECT topic, day, done FROM study_items WHERE plan = ?", (pid,)).fetchall()
        done = [tp for tp, _, d in items if d]
        late = [tp for tp, d, dn in items if not dn and d < today.isoformat()]
        left = (date.fromisoformat(day) - today).days
        out = f"{exam.capitalize()}: faltan {left} días; hiciste {len(done)} de {len(items)} temas"
        out += f"; atrasado: {', '.join(late)}" if late else "; vas al día"
        return out + ".", None
    return None, None


def morning(today=None):
    today = today or date.today()
    with _db() as con:
        rows = con.execute("SELECT i.topic, p.exam, p.id FROM study_items i JOIN study_plans p ON p.id = i.plan WHERE i.done IS NULL AND i.day = ? "
                           "AND (p.told IS NULL OR p.told != ?)", (today.isoformat(), today.isoformat())).fetchall()
        for pid in {r[2] for r in rows}:
            con.execute("UPDATE study_plans SET told = ? WHERE id = ?", (today.isoformat(), pid))
    if not rows:
        return None
    return "Para estudiar hoy: " + ", ".join(f"{tp} ({ex})" for tp, ex, _ in rows) + "."


def start(say, quiet=lambda: False):
    def loop():
        while True:
            if datetime.now().hour >= 9 and not quiet() and (msg := morning()):
                say(msg)
            time.sleep(600)
    threading.Thread(target=loop, daemon=True, name="studyplan").start()
