"""Función 44 (Minority Report): avisos anticipados, "en 10 minutos tenés la reunión con el profe".
- Recordatorios con hora que le pediste a Her ("recordame a las 18 la reunión"): avisa 10 minutos antes,
  además del aviso a la hora.
- Tu calendario, si le das el enlace privado en formato iCal (Google Calendar → Configuración → tu calendario →
  "Dirección secreta en formato iCal") guardado en `calendar_url.txt` (no se sube a GitHub): lo lee cada 15 min,
  avisa 10 minutos antes de cada evento y lo muestra en "Próximos eventos" del HUD.
No avisa con "no molestar" ni dormida, ni de algo que agendaste hace menos de un minuto."""
import logging
import re
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import reminders

log = logging.getLogger("anticipate")

LEAD_S = 10 * 60
WINDOW_S = 45
CAL_FILE = Path(__file__).with_name("calendar_url.txt")
CAL_REFRESH_S = 15 * 60

_calendar = []        # [(id, inicio datetime local, título)]
_announced = set()
_first_seen = {}


def parse_ics(text, now=None):
    """Eventos con hora (no los de día completo) de las próximas 48 h. Sin repeticiones (RRULE)."""
    now = now or datetime.now()
    text = re.sub(r"\r?\n[ \t]", "", text)   # líneas partidas
    out = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        m = re.search(r"^DTSTART(;[^:\n]*)?:(\d{8}T\d{6}Z?)", block, re.M)
        title = re.search(r"^SUMMARY[^:\n]*:(.*)$", block, re.M)
        uid = re.search(r"^UID:(.*)$", block, re.M)
        if not m or not title:
            continue
        raw = m.group(2)
        start = datetime.strptime(raw[:15], "%Y%m%dT%H%M%S")
        if raw.endswith("Z"):
            start = start.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
        if now - timedelta(hours=1) <= start <= now + timedelta(hours=48):
            out.append(((uid.group(1).strip() if uid else raw) + raw, start,
                        title.group(1).strip().replace("\\,", ",").replace("\\;", ";")))
    return sorted(out, key=lambda e: e[1])


def refresh_calendar():
    try:
        url = CAL_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return
    if not url.startswith("https://"):
        return
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            _calendar[:] = parse_ics(r.read().decode("utf-8", "replace"))
        log.info(f"Calendario: {len(_calendar)} eventos en las próximas 48 h")
    except Exception as e:
        log.warning(f"No pude leer el calendario ({e})")


def calendar_events():
    """Para el HUD: [{'id', 'title', 'start' (ms)}]."""
    return [{"id": f"cal{i}", "title": t, "start": int(s.timestamp() * 1000)} for i, (_, s, t) in enumerate(_calendar)]


def upcoming(now=None):
    """Lo que empieza en ~10 minutos y todavía no se avisó: [(clave, título)]."""
    now = now or time.time()
    items = [(f"r{i}", d.timestamp(), m) for i, d, k, m in reminders.pending() if k == "reminder"]
    items += [(f"c{key}", s.timestamp(), t) for key, s, t in _calendar]
    out = []
    for key, due, title in items:
        _first_seen.setdefault(key, now)
        left = due - now
        if key not in _announced and LEAD_S - WINDOW_S <= left <= LEAD_S + WINDOW_S and now - _first_seen[key] > 60:
            out.append((key, title))
    return out


def phrase(title):
    return f"En 10 minutos tenés: {title}."


def start(say, quiet=lambda: False):
    """Hilo que avisa antes. `say(texto)`; `quiet()` True = no molestar o dormida."""
    def loop():
        last_cal = 0.0
        while True:
            if time.time() - last_cal > CAL_REFRESH_S:
                refresh_calendar()
                last_cal = time.time()
            for key, title in upcoming():
                _announced.add(key)
                if quiet():
                    log.info(f"Aviso anticipado callado (no molestar): {title!r}")
                    continue
                log.info(f"Aviso anticipado: {title!r}")
                say(phrase(title))
            time.sleep(15)
    threading.Thread(target=loop, daemon=True).start()
