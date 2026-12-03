"""Catálogo 231 y 244: plan de la semana y balance.

- 231 "armame el plan de la semana" / "¿qué tengo esta semana?" → día por día: pendientes con fecha,
  recordatorios, calendario, compromisos; lo sin fecha (por prioridad) se reparte en los días más libres;
  y te marca objetivos atrasados y hábitos flojos.
- 244 "¿cómo vengo esta semana?" / "balance de la semana" → qué hiciste los últimos 7 días: pendientes
  tachados, hábitos cumplidos, compromisos cumplidos o vencidos, objetivos y órdenes a Her.
Todo con datos reales de her.db; nada inventado."""
import re
import sqlite3
from datetime import date, datetime, timedelta

import chats

DAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
PLAN = re.compile(r"\b(?:arm[aá]me|hac[eé]me|dame|decime) (?:el |un )?plan (?:de |para )?(?:la |esta )?semana\b|\bplan semanal\b|"
                  r"\bqu[eé] tengo (?:esta|la) semana\b|\bc[oó]mo (?:viene|pinta) la semana\b", re.I)
BAL = re.compile(r"\bc[oó]mo (?:vengo|me fue|voy) (?:esta|la) semana\b|\bbalance (?:de la |semanal|de esta )?(?:semana)?\b|\bc[oó]mo estuvo mi semana\b", re.I)


def _q(sql, args=()):
    con = sqlite3.connect(chats.DB)
    try:
        return con.execute(sql, args).fetchall()
    except sqlite3.OperationalError:   # esa tabla todavía no existe: no hay datos de eso
        return []
    finally:
        con.close()


def _join(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def _dayname(d, today):
    return "hoy" if d == today else "mañana" if d == today + timedelta(days=1) else f"el {DAYS[d.weekday()]}"


def plan(now=None):
    import anticipate, goals, habits, reminders, todos
    now = now or datetime.now()
    today = now.date()
    week = [today + timedelta(days=k) for k in range(7)]
    slots = {d: [] for d in week}
    for _, text, prio, due, _ in todos.pending():
        if due and datetime.fromtimestamp(due).date() in slots:
            slots[datetime.fromtimestamp(due).date()].append(text + (" (urgente)" if prio else ""))
    for _, when, kind, msg in reminders.pending():
        if when.date() in slots:
            slots[when.date()].append(f"{msg} a las {when:%H:%M}" if kind == "reminder" else f"{'alarma' if kind == 'alarm' else 'timer'} {when:%H:%M}")
    for ev in anticipate.calendar_events():
        s = datetime.fromtimestamp(ev["start"] / 1000)
        if s.date() in slots:
            slots[s.date()].append(f"{ev['title']} a las {s:%H:%M}")
    for _, who, what, due in _q("SELECT id, who, what, due FROM promises WHERE done IS NULL AND due IS NOT NULL"):
        d = datetime.fromtimestamp(due).date()
        if d in slots:
            slots[d].append(f"{what} (con {who})")
    late = [t for _, t, _, due, _ in todos.ordered(now) if due and datetime.fromtimestamp(due).date() < today]
    loose = [t + (", urgente" if prio else "") for _, t, prio, due, _ in todos.ordered(now) if not due][:4]
    for t in loose:   # lo sin fecha, a los días más libres (de lunes a viernes primero)
        free = min(week, key=lambda d: (len(slots[d]), d.weekday() >= 5, d))
        slots[free].append(f"{t} (sugerido)")
    parts = [f"{_dayname(d, today).capitalize()}: {_join(slots[d])}" for d in week if slots[d]]
    if late:
        parts.insert(0, f"Atrasado: {_join(late[:3])}")
    behind = [g[1] for g in goals.goals() if "vas atrás" in goals.status(g)]
    if behind:
        parts.append(f"Objetivos atrasados: {_join(behind)}")
    weak = [h[1] for h in habits.habits() if habits.streak(habits.days(h[0]), today) == 0]
    if weak:
        parts.append(f"Hábitos para retomar: {_join(weak)}")
    if not parts:
        return "Tu semana está libre: no tengo pendientes, recordatorios ni compromisos. ¿Querés que anotemos algo?"
    return "Tu semana. " + ". ".join(parts) + "."


def balance(now=None):
    import habits
    now = now or datetime.now()
    since = (now - timedelta(days=7)).timestamp()
    out = []
    done = _q("SELECT text FROM todos WHERE done >= ?", (since,))
    open_ = _q("SELECT COUNT(*) FROM todos WHERE done IS NULL")
    out.append(f"tachaste {len(done)} pendiente{'s' if len(done) != 1 else ''}" + (f" (te quedan {open_[0][0]})" if open_ and open_[0][0] else ""))
    hs = habits.habits()
    if hs:
        today = now.date()
        per = []
        for hid, text in hs:
            ds = habits.days(hid)
            per.append(f"{text} {sum(1 for k in range(7) if today - timedelta(days=k) in ds)} de 7")
        out.append("hábitos: " + _join(per))
    kept = _q("SELECT COUNT(*) FROM promises WHERE done >= ?", (since,))
    overdue = _q("SELECT COUNT(*) FROM promises WHERE done IS NULL AND due < ?", (now.timestamp(),))
    if (kept and kept[0][0]) or (overdue and overdue[0][0]):
        out.append(f"cumpliste {kept[0][0]} compromiso{'s' if kept[0][0] != 1 else ''}" +
                   (f" y tenés {overdue[0][0]} vencido{'s' if overdue[0][0] != 1 else ''}" if overdue and overdue[0][0] else ""))
    finished = _q("SELECT text FROM goals WHERE finished >= ?", (since,))
    if finished:
        out.append(f"cumpliste el objetivo {_join([f[0] for f in finished])}")
    cmds = _q("SELECT COUNT(*) FROM cmd_history WHERE at >= ?", (since,))
    if cmds and cmds[0][0]:
        out.append(f"me pediste {cmds[0][0]} órdenes")
    if len(out) == 1 and not done:
        return "Esta semana no tengo nada anotado tuyo: ni pendientes tachados, ni hábitos, ni compromisos."
    return "En los últimos 7 días: " + "; ".join(out) + "."


def handle(text):
    t = text.strip(" ¡¿")
    if BAL.search(t):
        return balance(), None
    if PLAN.search(t):
        return plan(), None
    return None, None
