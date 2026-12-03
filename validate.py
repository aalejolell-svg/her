"""Catálogo 417: validar entradas antes de actuar.

Lo que no tiene sentido se frena con una explicación en vez de hacerse mal:
horas que no existen ("a las 25", "7:75"), fechas imposibles ("31 de febrero"), recordatorios para el pasado
("recordame ayer…"), timers de 0 o de más de un día, volumen/brillo fuera de 0-100 y pendientes vacíos."""
import calendar
import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                       "septiembre", "octubre", "noviembre", "diciembre"], 1)}
MONTHS["setiembre"] = 9
ACT = r"(?:recordame|record[aá]|avisame|avis[aá]|alarma|despertame|despert[aá]|agend[aá]|anot[aá])"
HOUR = re.compile(ACT + r".*?\ba las? (?P<h>\d{1,2})(?::(?P<m>\d{1,2})|\s+y\s+(?P<m2>\d{1,2}))?\b", re.I)
DATE = re.compile(ACT + r".*?\bel (?P<d>\d{1,2}) de (?P<mo>" + "|".join(MONTHS) + r")\b", re.I)
PAST = re.compile(r"\b(?:recordame|record[aá]|avisame|avis[aá]|despertame)\b.*\b(?:ayer|anteayer|la semana pasada|el mes pasado)\b", re.I)
TIMER = re.compile(r"\b(?:timer|temporizador|cuenta regresiva)\s+(?:de\s+)?(?P<n>\d+(?:[.,]\d+)?)\s*(?P<u>seg|min|hora|d[ií]a)", re.I)
LEVEL = re.compile(r"\b(?P<what>volumen|brillo)\b.*?\b(?:al?|en)\s+(?P<n>-?\s?\d+)\s*(?:%|por ciento)?", re.I)
EMPTY = re.compile(r"^(?:\w+,\s*)?(?:anot[aá](?:me)?|agreg[aá]|sum[aá])\s+(?:un |una |el |la )?(?:pendiente|tarea|recordatorio|nota)\s*:?\s*[.!]*$", re.I)


def problem(text):
    t = text.strip(" ¡¿")
    if EMPTY.match(t):
        return "¿Qué querés que anote? Decímelo todo junto, por ejemplo «anotá un pendiente: llamar al banco»."
    if PAST.search(t):
        return "Eso ya pasó: no puedo recordarte algo en el pasado. ¿Querés que te lo recuerde hoy o mañana?"
    if m := HOUR.search(t):
        h, mi = int(m.group("h")), int(m.group("m") or m.group("m2") or 0)
        if h > 24 or mi > 59:
            return f"Las {h}:{mi:02d} no existen. ¿A qué hora querés? (de 0 a 23, y minutos de 0 a 59)"
    if m := DATE.search(t):
        d, mo = int(m.group("d")), MONTHS[m.group("mo").lower()]
        last = calendar.monthrange(date.today().year + (mo < date.today().month), mo)[1]
        if d < 1 or d > last:
            return f"{m.group('mo').capitalize()} tiene {last} días, no hay {d}. ¿Qué día querías?"
    if m := TIMER.search(t):
        n = float(m.group("n").replace(",", "."))
        secs = n * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group("u")[0].lower()]
        if secs <= 0:
            return "Un timer de cero no tiene sentido. ¿De cuánto lo querés?"
        if secs > 86400:
            return "Un timer de más de un día es mucho: mejor pedime un recordatorio con día y hora."
    if (m := LEVEL.search(t)) and re.search(r"\b(?:pon[eé]|sub[ií]|baj[aá]|dej[aá]|cambi[aá]|llev[aá])", t, re.I):
        n = int(m.group("n").replace(" ", ""))
        if n < 0 or n > 100:
            return f"El {m.group('what').lower()} va de 0 a 100. ¿En cuánto lo dejo?"
    return None


def handle(text):
    p = problem(text)
    return (p, None) if p else (None, None)
