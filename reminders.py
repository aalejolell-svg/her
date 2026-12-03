"""Función 11: alarmas, timers y recordatorios. Se guardan en SQLite local (her.db): si apagás la PC
no se pierden, y lo que venció mientras Her no estaba lo avisa al arrancar."""
import logging
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import confirm

log = logging.getLogger("reminders")

DB = Path(__file__).parent / "her.db"
# Whisper escribe "recordame", "recordáme" o "recórdame" (neutro); igual "avisame/avísame", "despertame/despiértame"
TRIGGER = re.compile(r"\b(timer|temporizador|alarmas?|recordatorios?|desp(?:i[eé]|e)rt[aá]me|"
                     r"rec(?:[oó]|u[eé])rd[aá]r?me|av[ií]s[aá]r?me|ac(?:[oó]|u[eé])rd[aá]r?me|programad[oa]s?)\b", re.I)
WORDS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
         "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20, "treinta": 30,
         "cuarenta": 40, "cuarenta y cinco": 45}
NUM = r"(\d+|cuarenta y cinco|" + "|".join(sorted(WORDS, key=len, reverse=True)) + ")"
DURATION = re.compile(rf"\b(?:en|de|por)\s+(?:{NUM}\s+horas?(?:\s+y\s+(media|{NUM}\s+minutos?))?|{NUM}\s+minutos?"
                      rf"(?:\s+y\s+{NUM}\s+segundos?)?|{NUM}\s+segundos?|(media|una)\s+hora(?:\s+y\s+media)?)", re.I)
CLOCK = re.compile(r"\ba\s+las?\s+(\d{1,2})(?::(\d{2})|\s+y\s+(media|cuarto|\d{1,2}))?"
                   r"(?:\s*(?:hs|horas))?(?:\s+(de la mañana|de la tarde|de la noche|am|pm))?", re.I)


def _n(word):
    word = word.lower()
    return int(word) if word.isdigit() else WORDS[word]


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY, due REAL, kind TEXT, "
                "text TEXT, done INTEGER DEFAULT 0)")
    return con


def spoken_time(when, now):
    """'a las 7 y 30 de la tarde', 'mañana a las 9 de la mañana'."""
    h, m = when.hour, when.minute
    part = ("de la noche" if h >= 20 or h < 1 else "de la madrugada" if h < 5 else "de la mañana" if h < 12
            else "del mediodía" if h == 12 else "de la tarde")
    h12 = h % 12 or 12
    clock = f"{'a la' if h12 == 1 else 'a las'} {h12}" + (f" y {m}" if m else "") + f" {part}"
    day = (when.date() - now.date()).days
    return clock if day == 0 else f"mañana {clock}" if day == 1 else f"el {when.day}/{when.month} {clock}"


def parse(text, now=None):
    """(cuándo, tipo, mensaje) o None. tipo: timer | alarm | reminder."""
    now = now or datetime.now()
    t = text.strip().rstrip(".!?")
    when = kind = None
    if m := DURATION.search(t):
        g = m.groups()
        if g[0]:   # N horas [y media | y M minutos]
            secs = _n(g[0]) * 3600 + (1800 if g[1] == "media" else _n(g[2]) * 60 if g[2] else 0)
        elif g[3]:   # M minutos [y S segundos]
            secs = _n(g[3]) * 60 + (_n(g[4]) if g[4] else 0)
        elif g[5]:   # S segundos
            secs = _n(g[5])
        else:   # media hora | una hora [y media]
            secs = (1800 if g[6].lower() == "media" else 3600) + (1800 if m.group(0).endswith("y media") else 0)
        when, kind, span = now + timedelta(seconds=secs), "timer", m.span()
    elif m := CLOCK.search(t):
        h = int(m.group(1))
        extra = m.group(2) or m.group(3)
        mins = 30 if extra == "media" else 15 if extra == "cuarto" else int(extra) if extra else 0
        marker = (m.group(4) or "").lower()
        if marker in ("de la tarde", "de la noche", "pm") and h < 12:
            h += 12
        if h > 23 or mins > 59:
            return None
        day = now.date() + timedelta(days=1) if re.search(r"\bmañana\b(?! a la mañana)", t[:m.start()] + t[m.end():], re.I) \
            and "mañana" not in marker else now.date()
        when = datetime.combine(day, datetime.min.time()).replace(hour=h, minute=mins)
        if not marker and re.search(r"despert", t, re.I) and h < 12:
            if when <= now:   # "despertame a las 8": a la mañana
                when += timedelta(days=1)
        elif not marker and 1 <= h <= 6:   # "a la 1", "a las 5": de la tarde, nadie lo pide para la madrugada
            when += timedelta(hours=12)
            if when <= now:
                when += timedelta(days=1)
        elif not marker and h <= 12:   # "a las 7" sin aclarar: la próxima vez que sean las 7 (mañana o tarde)
            options = [when, when + timedelta(hours=12)] if h < 12 else [when]
            options += [o + timedelta(days=1) for o in options]
            when = min((o for o in options if o > now), default=when)
        elif when <= now:
            when += timedelta(days=1)
        kind, span = "alarm", m.span()
    else:
        return None
    # El mensaje: lo que sigue a "que"/"de"/"para", sin el pedazo de la hora
    rest = (t[:span[0]] + " " + t[span[1]:]).strip()
    msg = re.search(r"\b(?:que|de que|para)\s+(.+)$", rest, re.I)
    message = msg.group(1).strip() if msg and not re.fullmatch(r"(?:un|el)\s+timer", msg.group(1), re.I) else ""
    message = re.sub(r"\bmañana\b", "", message, flags=re.I).strip(" ,")
    if message:
        kind = "reminder"
    return when, kind, message


def add(when, kind, message):
    with _db() as con:
        con.execute("INSERT INTO reminders (due, kind, text) VALUES (?, ?, ?)", (when.timestamp(), kind, message))
    log.info(f"Nuevo {kind} para {when:%Y-%m-%d %H:%M:%S}: {message!r}")


def pending():
    with _db() as con:
        rows = con.execute("SELECT id, due, kind, text FROM reminders WHERE done = 0 ORDER BY due").fetchall()
    return [(i, datetime.fromtimestamp(d), k, tx) for i, d, k, tx in rows]


def _span(when, now):
    """'10 segundos', '1 hora y 30 minutos'."""
    secs = round((when - now).total_seconds())
    if secs < 60:
        return f"{secs} segundos"
    h, mins = divmod(round(secs / 60), 60)
    return " y ".join(p for p in (f"{h} hora{'s' * (h > 1)}" if h else "",
                                  f"{mins} minuto{'s' * (mins > 1)}" if mins else "") if p)


def _describe(when, kind, message, now):
    if kind == "timer":
        return f"timer de {_span(when, now)}"
    return f"{'alarma' if kind == 'alarm' else message} {spoken_time(when, now)}"


def _cancel(chosen, now):
    with _db() as con:
        con.executemany("UPDATE reminders SET done = 1 WHERE id = ?", [(x[0],) for x in chosen])
    log.info(f"Cancelados: {[x[0] for x in chosen]}")
    if len(chosen) > 1:
        return f"Listo, cancelé {len(chosen)} cosas."
    _, when, kind, message = chosen[0]
    what = {"timer": "el ", "alarm": "la "}.get(kind, "el recordatorio de ") + _describe(when, kind, message, now)
    return f"Listo, cancelé {what}."


def handle(text):
    """Órdenes de alarmas/timers/recordatorios: (respuesta, None) o (None, None)."""
    if not TRIGGER.search(text):
        return None, None
    now = datetime.now()
    t = text.lower()
    if re.search(r"\b(cancel|borr|sac|quit|elimin)", t):
        items = pending()
        if not items:
            return "No tenés nada programado.", None
        if re.search(r"\btod[oa]s\b", t) and len(items) > 1:   # borrar todo: primero se pregunta (función 13)
            return confirm.ask(f"¿Borro las {len(items)} cosas que tenés programadas?",
                               lambda: _cancel(items, now)), None
        kind = "timer" if re.search(r"timer|temporizador", t) else "alarm" if "alarma" in t else None
        # el del tipo pedido; si no hay, "la alarma" también puede ser un recordatorio
        chosen = [next((x for x in items if kind is None or x[2] == kind), None)
                  or next((x for x in items if kind == "alarm" and x[2] == "reminder"), items[0])]
        return _cancel(chosen, now), None
    if re.search(r"qu[eé] (alarmas|recordatorios|timers?|tengo)|cu[aá]nto (le )?falta|ten[eé]s algo", t):
        items = pending()
        if not items:
            return "No tenés nada programado.", None
        listed = "; ".join(_describe(w, k, m, now) for _, w, k, m in items[:5])
        return f"Tenés {len(items)}: {listed}.", None
    parsed = parse(text, now)
    if not parsed:
        return None, None   # no entendí la hora: que lo charle el cerebro
    when, kind, message = parsed
    add(when, kind, message)
    if kind == "timer":
        return f"Listo, {_describe(when, kind, message, now)}.", None
    if kind == "alarm":
        return f"Listo, alarma {spoken_time(when, now)}.", None
    if DURATION.search(text):   # "recordame en 10 minutos que...": se contesta en los mismos términos
        return f"Dale, te aviso en {_span(when, now)}.", None
    return f"Dale, te aviso {spoken_time(when, now)}.", None


def _announce(kind, message, when, late):
    if kind == "timer":
        text = "Ale, terminó el timer."
    elif kind == "alarm":
        text = f"Ale, son {spoken_time(when, when).removeprefix('a ')}, tu alarma."
    else:
        text = f"Ale, te recuerdo: {message}."
    return ("Mientras no estaba se pasó esto. " + text) if late else text


def start(say):
    """Hilo que avisa cuando vence algo. `say(texto)` es la voz de Her."""
    def loop():
        first = True
        while True:
            now = time.time()
            with _db() as con:
                due = con.execute("SELECT id, due, kind, text FROM reminders WHERE done = 0 AND due <= ? "
                                  "ORDER BY due", (now,)).fetchall()
                con.executemany("UPDATE reminders SET done = 1 WHERE id = ?", [(r[0],) for r in due])
            for _, d, kind, message in due:
                late = first and now - d > 60
                text = _announce(kind, message, datetime.fromtimestamp(d), late)
                log.info(f"Aviso ({kind}, {now - d:.1f} s tarde): {text!r}")
                print(f"\n⏰ {text}")
                say(text)
            first = False
            time.sleep(0.5)
    threading.Thread(target=loop, daemon=True).start()
    log.info(f"Avisos activos ({len(pending())} pendientes)")


if __name__ == "__main__":
    import sys
    now = datetime.now()
    p = parse(" ".join(sys.argv[1:]) or "Recordame mañana a las 9 que llame a mamá", now)
    print(p and (p[0].strftime("%Y-%m-%d %H:%M:%S"), p[1], p[2], spoken_time(p[0], now)))
