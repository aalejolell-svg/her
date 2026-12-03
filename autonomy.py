"""Catálogo 331-345: autonomía supervisada.

Todo lo que Her hace con permiso (o sin pedirlo, si se lo permitiste en Permisos) queda anotado, y vos manejás la correa:
- "¿qué hiciste sin preguntarme?" / "¿qué hiciste sola hoy?" → lo que hizo con permiso automático.
- "¿qué me preguntaste hoy?" / "¿qué te dije que no?" → lo que pidió permiso y qué respondiste.
- "preguntame todo" / "modo supervisado" (opcional "por una hora") → aunque algo esté en Permitir, vuelve a preguntar.
  "volvé a lo normal" / "modo normal" → otra vez según Permisos.
- Freno solo: si en 10 minutos hizo más de 8 cosas sin preguntar, deja de hacerlo sola por 30 minutos y te avisa.
- Si le decís que sí 3 veces seguidas a lo mismo (y se puede permitir), te sugiere dejarlo permitido; nunca se lo
  da sola.
(Permitir o prohibir cada cosa: catálogo 260, "podés … sin preguntarme" / "prohibido …". Parar todo: "pará".)"""
import logging
import re
import sqlite3
import time
from datetime import datetime

import chats

log = logging.getLogger("autonomy")
BRAKE_N, BRAKE_WINDOW, BRAKE_FOR = 8, 600, 1800

SUPERVISE = re.compile(r"^(?:\w+,\s*)?(?:preguntame (?:antes de )?(?:todo|cualquier cosa|hacer cualquier cosa)|"
                       r"(?:pas[aá] a |activ[aá] el |pon[eé]te en )?modo supervisado|no hagas nada (?:sola|sin preguntarme))"
                       r"(?:\s+(?:por|durante)\s+(?P<n>una|media|\d+)\s+(?P<u>horas?|minutos?))?[.!]*$", re.I)
NORMAL = re.compile(r"^(?:\w+,\s*)?(?:volv[eé] a lo normal|modo normal|(?:sac[aá]|desactiv[aá]) el modo supervisado|"
                    r"ya pod[eé]s hacer (?:las cosas|lo tuyo) (?:sola|como antes))[.!]*$", re.I)
AUTO_Q = re.compile(r"\bqu[eé] hiciste (?:sola|sin preguntar(?:me)?|por tu cuenta)\b", re.I)
ASKED_Q = re.compile(r"\bqu[eé] me preguntaste\b|\bqu[eé] (?:te dije que no|me pediste permiso|permisos me pediste)\b", re.I)
WHEN = re.compile(r"\b(hoy|ayer|esta semana)\b", re.I)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY, at REAL, module TEXT, question TEXT, how TEXT)")
    return con


def record(module, question, how):
    """how: auto (permitido sin preguntar), yes, no, denied (prohibido), expired (sin respuesta), braked."""
    try:
        with _db() as con:
            con.execute("INSERT INTO actions (at, module, question, how) VALUES (?, ?, ?, ?)", (time.time(), module, question, how))
    except sqlite3.Error as e:
        log.warning(f"No pude anotar la acción: {e}")


def _recent(how, since):
    with _db() as con:
        return con.execute("SELECT at, module, question, how FROM actions WHERE at >= ? AND how IN (%s) ORDER BY at" %
                           ",".join("?" * len(how)), (since, *how)).fetchall()


def supervised():
    import control
    until = control._get("supervised_until", 0) or 0
    return until > time.time()


def braked():
    import control
    return (control._get("brake_until", 0) or 0) > time.time()


def filter_rule(module, rule):
    """control.decision pasa por acá: modo seguro → todo prohibido; modo supervisado o freno → 'allow' se vuelve 'ask'."""
    import safemode, profiles
    if safemode.active() or profiles.guest():   # modo seguro o invitado: nada que pida permiso
        return "deny"
    if rule != "allow":
        return rule
    if supervised() or braked():
        return "ask"
    import control
    since = max(time.time() - BRAKE_WINDOW, control._get("brake_reset", 0) or 0)   # "volvé a lo normal" arranca la cuenta de cero
    if len(_recent(("auto",), since)) >= BRAKE_N:
        control._put("brake_until", time.time() + BRAKE_FOR)
        record(module, "freno automático", "braked")
        log.warning("Freno: demasiadas acciones sin preguntar; 30 minutos preguntando todo")
        return "ask"
    return rule


def suggestion(module):
    """Después de un 'sí': si ya van 3 seguidos para lo mismo y se puede permitir, la sugerencia; si no, ''."""
    import control
    if module not in control.RULES or not control.RULES[module][2] or control._get("policy_" + module, "ask") != "ask":
        return ""
    with _db() as con:
        last = [h for (h,) in con.execute("SELECT how FROM actions WHERE module = ? ORDER BY at DESC LIMIT 3", (module,))]
    if last == ["yes"] * 3:
        label = control.RULES[module][0][:1].lower() + control.RULES[module][0][1:]
        return f" (Ya van tres veces que me decís que sí a «{label}». Si querés que lo haga sin preguntarte, decime «podés {label} sin preguntarme».)"
    return ""


def _since(text):
    w = (WHEN.search(text).group(1).lower() if WHEN.search(text) else "hoy")
    now = datetime.now()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if w == "ayer":
        return start.timestamp() - 86400, start.timestamp(), "ayer"
    if w == "esta semana":
        return start.timestamp() - start.weekday() * 86400, now.timestamp() + 1, "esta semana"
    return start.timestamp(), now.timestamp() + 1, "hoy"


def _label(module):
    import control
    return control.RULES.get(module, (module,))[0] if module in control.RULES else (control.TOOLS.get(module, (None, module))[1])


def handle(text):
    import control
    t = text.strip(" ¡¿?")
    if m := SUPERVISE.match(t):
        mins = None
        if m.group("n"):
            n = {"una": 1, "media": 0.5}.get(m.group("n").lower()) or int(m.group("n"))
            mins = n * 60 if m.group("u").lower().startswith("hora") else n
        control._put("supervised_until", time.time() + (mins * 60 if mins else 10 * 365 * 86400))
        return ("Listo: te pregunto antes de cualquier cosa" + (f" durante {int(mins)} minutos" if mins else ", hasta que me digas «volvé a lo normal»") +
                ". Lo prohibido sigue prohibido."), None
    if NORMAL.match(t):
        was = supervised() or braked()
        control._put("supervised_until", 0)
        control._put("brake_until", 0)
        control._put("brake_reset", time.time())
        return ("Listo, vuelvo a lo normal: hago sin preguntar solo lo que tenés en Permitir." if was else "Ya estaba en lo normal."), None
    if AUTO_Q.search(t):
        a, b, word = _since(t)
        rows = [r for r in _recent(("auto",), a) if r[0] < b]
        if not rows:
            extra = " Estoy en modo supervisado." if supervised() else ""
            return f"{word.capitalize()} no hice nada sin preguntarte.{extra}", None
        items = [f"{datetime.fromtimestamp(r[0]):%H:%M} {r[2].rstrip('?¿').lstrip('¿')}" for r in rows[-6:]]
        brakes = [r for r in _recent(("braked",), a) if r[0] < b]
        tail = (f" A las {datetime.fromtimestamp(brakes[-1][0]):%H:%M} frené: eran demasiadas seguidas, así que te pregunto todo por media hora"
                f"{' (ya pasó)' if not braked() else ''}." if brakes else "")
        return f"{word.capitalize()} hice {len(rows)} cosa{'s' if len(rows) != 1 else ''} sin preguntarte (las tenías permitidas): " + "; ".join(items) + "." + tail, None
    if ASKED_Q.search(t):
        a, b, word = _since(t)
        rows = [r for r in _recent(("yes", "no", "expired", "denied"), a) if r[0] < b]
        if re.search(r"dije que no", t, re.I):
            rows = [r for r in rows if r[3] == "no"]
            if not rows:
                return f"{word.capitalize()} no me dijiste que no a nada.", None
            return f"{word.capitalize()} me dijiste que no a: " + "; ".join(f"«{r[2].strip('¿?')}»" for r in rows[-6:]) + ".", None
        if not rows:
            return f"{word.capitalize()} no te pedí permiso para nada.", None
        say = {"yes": "dijiste que sí", "no": "dijiste que no", "expired": "no contestaste", "denied": "estaba prohibido"}
        items = [f"«{r[2].strip('¿?')}», {say[r[3]]}" for r in rows[-6:]]
        return f"{word.capitalize()} te pregunté {len(rows)} {'vez' if len(rows) == 1 else 'veces'}: " + "; ".join(items) + ".", None
    return None, None
