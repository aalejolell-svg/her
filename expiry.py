"""Catálogo 127: caducidad de recuerdos.

Algunos datos valen por un tiempo: "mañana tengo parcial", "este finde me voy a Mar del Plata", "estoy resfriado".
Se calcula hasta cuándo vale cada uno a partir de cuándo se dijo; los vencidos dejan de ir al cerebro (que si no,
seguiría preguntando por el parcial de hace un mes) y no aparecen en "¿qué sabés de mí?". No se borran:
"¿qué recuerdos vencieron?" los lista y "olvidate de…" sigue funcionando sobre todos."""
import re
from datetime import datetime, timedelta, timezone

RULES = [(r"\bpasado ma[ñn]ana\b", 3), (r"\bma[ñn]ana\b", 2), (r"\bhoy\b|\besta (?:noche|tarde|ma[ñn]ana)\b|\bahora mismo\b", 1),
         (r"\b(?:este|el) (?:finde|fin de semana)\b", 4), (r"\bla semana que viene\b|\bla pr[oó]xima semana\b", 15),
         (r"\besta semana\b|\beste (?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\b|\bel (?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)(?: que viene)?\b", 8),
         (r"\beste mes\b", 35), (r"\bel mes que viene\b|\bel pr[oó]ximo mes\b", 62),
         (r"\bestoy (?:enferm[oa]|resfriad[oa]|con (?:fiebre|gripe|covid|tos)|lesionad[oa])\b|\bme duele\b", 14),
         (r"\bestoy (?:de vacaciones|de viaje)\b", 30)]
IN_N = re.compile(r"\ben (\d+) (d[ií]as|semanas|meses)\b", re.I)
STALE = re.compile(r"\bqu[eé] (?:recuerdos|datos|cosas) (?:vencieron|caducaron|ya no valen)\b", re.I)


def valid_days(text):
    """Cuántos días vale (desde que se dijo), o None si no vence."""
    if m := IN_N.search(text):
        n = int(m.group(1))
        return n * {"d": 1, "s": 7, "m": 31}[m.group(2)[0].lower()] + 1
    for pat, days in RULES:
        if re.search(pat, text, re.I):
            return days
    return None


def _created(created):
    try:   # CURRENT_TIMESTAMP de sqlite: UTC
        return datetime.strptime(created, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def expired(text, created, now=None):
    days, when = valid_days(text), _created(created)
    if days is None or when is None:
        return False
    end = datetime.combine(when.date(), datetime.min.time()) + timedelta(days=days)
    return (now or datetime.now()) >= end


def handle(text):
    if not STALE.search(text):
        return None, None
    import memory
    with memory._db() as con:
        rows = con.execute("SELECT text, created FROM facts WHERE private = 0 ORDER BY id").fetchall()
    old = [(t, _created(c)) for t, c in rows if expired(t, c)]
    if not old:
        return "Ninguno: todo lo que sé de vos sigue vigente.", None
    return "Ya no uso estos, porque eran por un tiempo: " + "; ".join(f"{t} (lo dijiste el {w:%d/%m})" for t, w in old[-6:]) + ".", None
