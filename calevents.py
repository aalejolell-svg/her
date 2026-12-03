"""Catálogo 396: agregar eventos a tu calendario.

- "agendá el turno con el dentista el jueves a las 15" / "poné en el calendario la cena de fin de año el 20/12 a las 21"
  / "agregá a mi agenda el cumple de Sofi el 12 de diciembre" (sin hora: todo el día)
  → si tu calendario es Google (catálogo 44, calendar_url.txt), te abre Google Calendar con el evento cargado para que
    toques Guardar; si no, crea un .ics y lo abre con tu app de calendario (Outlook / Calendario de Windows).
  Duración 1 hora salvo "de 15 a 17" o "por 2 horas". Un lugar con "en …" al final va como ubicación.
- Her también te recuerda 30 minutos antes (si tiene hora).
Nunca borra ni cambia eventos existentes. (Ver tu agenda sigue siendo "¿qué tengo mañana?".)"""
import os
import re
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ADD = re.compile(r"^(?:\w+,\s*)?(?:agend[aá](?:me)?|(?:pon[eé]|agreg[aá]|anot[aá]|carg[aá])(?:me)?\s+(?:en|a)\s+(?:mi|el)\s+(?:calendario|agenda))"
                 r"\s*:?\s+(?P<what>.+?)[.!]*$", re.I)
DMY = re.compile(r"\s*\b(?:el\s+)?(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
SPAN = re.compile(r"\s*\bde (\d{1,2})(?::(\d{2}))? a (\d{1,2})(?::(\d{2}))?\b(?:\s*(?:hs|horas))?")
AT = re.compile(r"\s*\ba las? (\d{1,2})(?::(\d{2})| y (media|cuarto))?(?:\s*(?:hs|horas))?(?:\s+de la (ma[ñn]ana|tarde|noche))?")
FOR = re.compile(r"\s*\bpor (\d{1,2}|una|dos|tres) horas?\b")
WHERE = re.compile(r"\s+en (?:el |la )?(?P<place>(?-i:[A-ZÁÉÍÓÚ])[\wáéíóúñ .]{1,40}|(?:el |la )?(?:consultorio|oficina|club|facu|facultad|escuela|casa de \w+)[\w ]{0,30})$", re.I)
OUT = Path(__file__).with_name("eventos")
NUM = {"una": 1, "dos": 2, "tres": 3}


def _h(h, m=None, part=None):
    h = int(h)
    if part and re.match(r"(?:tarde|noche)", part) and h < 12:
        h += 12
    elif not part and h < 8:
        h += 12
    return h, int(m or 0)


def parse(what, now=None):
    """'el turno con el dentista el jueves a las 15 en el Hospital Italiano' → (título, inicio, fin, todo_el_día, lugar)."""
    import todos
    now = now or datetime.now()
    t = what.strip()
    place = None
    if m := WHERE.search(t):
        place = m.group("place").strip()
        t = t[:m.start()]
    start = end = None
    if m := SPAN.search(t):
        h1, m1 = _h(m.group(1), m.group(2))
        h2, m2 = _h(m.group(3), m.group(4))
        if h2 < h1:
            h2 += 12
        start, end = (h1, m1), (h2, m2)
        t = t[:m.start()] + t[m.end():]
    elif m := AT.search(t):
        start = _h(m.group(1), m.group(2) or (30 if m.group(3) == "media" else 15 if m.group(3) else 0), m.group(4))
        t = t[:m.start()] + t[m.end():]
    hours = 1
    if m := FOR.search(t):
        hours = NUM.get(m.group(1), None) or int(m.group(1))
        t = t[:m.start()] + t[m.end():]
    if m := DMY.search(t):
        y = int(m.group(3)) if m.group(3) else now.year
        y = y + 2000 if y < 100 else y
        try:
            day = datetime(y, int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
        if not m.group(3) and day.date() < now.date():
            day = day.replace(year=y + 1)
        t = t[:m.start()] + t[m.end():]
    else:
        day, t = todos.due_of(t, now)
        if not day:
            return None
    title = re.sub(r"\s{2,}", " ", t).strip(" ,.:")
    title = re.sub(r"^(?:el|la|los|las|un|una)\s+", "", title, flags=re.I)
    title = title[:1].upper() + title[1:]
    if not title:
        return None
    if start is None:
        return title, day.replace(hour=0, minute=0), None, True, place
    s = day.replace(hour=start[0], minute=start[1], second=0, microsecond=0)
    e = day.replace(hour=end[0], minute=end[1], second=0, microsecond=0) if end else s + timedelta(hours=hours)
    return title, s, e, False, place


def google_url(title, s, e, allday, place):
    dates = f"{s:%Y%m%d}/{s + timedelta(days=1):%Y%m%d}" if allday else f"{s:%Y%m%dT%H%M%S}/{e:%Y%m%dT%H%M%S}"
    q = {"action": "TEMPLATE", "text": title, "dates": dates, "ctz": "America/Argentina/Buenos_Aires", "details": "Agendado con Her"}
    if place:
        q["location"] = place
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(q)


def ics(title, s, e, allday, place):
    esc = lambda x: re.sub(r"([,;\\])", r"\\\1", x)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    when = ([f"DTSTART;VALUE=DATE:{s:%Y%m%d}", f"DTEND;VALUE=DATE:{s + timedelta(days=1):%Y%m%d}"] if allday
            else [f"DTSTART:{s:%Y%m%dT%H%M%S}", f"DTEND:{e:%Y%m%dT%H%M%S}"])
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Her//ES", "BEGIN:VEVENT", f"UID:{stamp}-{abs(hash(title))}@her",
             f"DTSTAMP:{stamp}", *when, f"SUMMARY:{esc(title)}"] + ([f"LOCATION:{esc(place)}"] if place else []) + \
            ["BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def _say_when(s, allday, now):
    days = (s.date() - now.date()).days
    d = "hoy" if days == 0 else "mañana" if days == 1 else f"el {['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'][s.weekday()]} {s.day}/{s.month}"
    return d + ("" if allday else f" a las {s:%H:%M}")


def handle(text, now=None):
    t = text.strip(" ¡¿")
    if not (m := ADD.match(t)):
        return None, None
    now = now or datetime.now()
    ev = parse(m.group("what"), now)
    if not ev:
        return "¿Para cuándo? Decime, por ejemplo, «agendá el dentista el jueves a las 15».", None
    title, s, e, allday, place = ev
    if not allday and s < now:
        return f"Eso quedaría en el pasado ({_say_when(s, allday, now)}). ¿Para qué día es?", None
    import anticipate
    if anticipate.CAL_FILE.exists():
        os.startfile(google_url(*ev))
        where = "Te abrí Google Calendar con el evento cargado: tocá Guardar."
    else:
        import fileops
        OUT.mkdir(exist_ok=True)
        f = fileops._free(OUT / (re.sub(r'[<>:"/\\|?*]', "", title)[:50] + ".ics"))
        f.write_text(ics(*ev), encoding="utf-8")
        os.startfile(str(f))
        where = "Te abrí el evento en tu app de calendario para que lo guardes."
    if not allday and s - now > timedelta(minutes=30):
        import reminders
        reminders.add(s - timedelta(minutes=30), "reminder", f"en 30 minutos: {title}")
    return f"{title}, {_say_when(s, allday, now)}" + (f", en {place}" if place else "") + f". {where}" + \
        (" Y te aviso 30 minutos antes." if not allday and s - now > timedelta(minutes=30) else ""), None
