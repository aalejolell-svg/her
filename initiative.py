"""Función 27: iniciativa. Her te habla sola, pero solo cuando tiene algo útil o lindo para decir:
- que va a llover en la próxima hora (para que no te agarre o entres la ropa),
- que se está poniendo el sol con el cielo despejado (para que te asomes),
- que hace más de dos horas que estás a full y te vendría bien un corte.
Nunca de noche (22 a 8), ni en "no molestar" o después de despedirse, ni si no le contestaste la última
pregunta (función 25), ni mientras alguien habla, ni más de una vez cada 45 minutos."""
import logging
import re
import threading
import time
from datetime import datetime, timedelta

import presence
import screen
import silence
import speak
import world

log = logging.getLogger("initiative")

CHECK_S = 60               # cada cuánto se fija si hay algo para decir
GAP_S = 45 * 60            # como mucho una iniciativa cada 45 minutos
CALM_S = 20                # nada si alguien habló hace menos de esto
QUIET_HOURS = (22, 8)      # de noche no habla sola
WORK_S = 2 * 3600          # charla seguida (sin cortes de 20 min) que amerita sugerir un corte
BREAK_GAP_S = 20 * 60
WEATHER_EVERY_S = 30 * 60

_last_activity = 0.0       # último momento en que alguien habló (ale o Her)
_session_start = None      # desde cuándo ale está activo sin cortes largos
_last_said = 0.0
_done_today = set()        # ("lluvia", fecha), ("sol", fecha): una vez por día
_forecast = {"at": 0.0, "rain_soon": None, "sunset": None, "clear": False}


def touch(at=None):
    """Llamar cada vez que alguien habla: Her no interrumpe y mide cuánto llevás activo."""
    global _last_activity, _session_start
    now = at or time.time()
    if _session_start is None or now - _last_activity > BREAK_GAP_S:
        _session_start = now
    _last_activity = now


def _refresh_forecast(now):
    if now - _forecast["at"] < WEATHER_EVERY_S:
        return
    _forecast["at"] = now
    try:
        data = world._get("https://api.open-meteo.com/v1/forecast", {
            "latitude": world.HOME["latitude"], "longitude": world.HOME["longitude"], "timezone": "auto",
            "forecast_days": 1, "current": "weather_code",
            "hourly": "precipitation_probability", "daily": "sunset"})
    except Exception as e:
        log.warning(f"Pronóstico no disponible ({e})")
        return
    hours = [datetime.fromisoformat(h) for h in data["hourly"]["time"]]
    probs = data["hourly"]["precipitation_probability"]
    soon = datetime.fromtimestamp(now)
    _forecast["rain_soon"] = max((p for h, p in zip(hours, probs)
                                  if soon - timedelta(minutes=30) <= h <= soon + timedelta(hours=1)), default=0)
    _forecast["sunset"] = datetime.fromisoformat(data["daily"]["sunset"][0])
    _forecast["clear"] = data["current"]["weather_code"] <= 2
    log.info(f"Pronóstico: lluvia en 1 h {_forecast['rain_soon']}%, atardecer {_forecast['sunset']:%H:%M}, "
             f"despejado {_forecast['clear']}")


LEVELS = {"apagada": None, "baja": 2 * 3600, "normal": GAP_S, "alta": 20 * 60}   # TRAER 7: INITIATIVE_SET del viejo
SET = [(re.compile(r"\bno me hables sola\b|\bsin iniciativa\b|\bapag[aá] (la )?iniciativa\b|\bno hables sola\b", re.I), "apagada"),
       (re.compile(r"\bhablame menos\b|\biniciativa baja\b|\bbaj[aá] (la )?iniciativa\b|\bmenos iniciativa\b", re.I), "baja"),
       (re.compile(r"\bhablame m[aá]s( seguido)?\b|\biniciativa alta\b|\bsub[ií] (la )?iniciativa\b|\bm[aá]s iniciativa\b", re.I), "alta"),
       (re.compile(r"\biniciativa normal\b|\bhablame (sola )?como siempre\b|\bpod[eé]s volver a hablar sola\b", re.I), "normal")]
ASK_LEVEL = re.compile(r"\bcu[aá]nta iniciativa\b|\bqu[eé] nivel de iniciativa\b", re.I)
_level = []


def level():
    if not _level:
        _level.append(screen.get("initiative", "normal"))
    return _level[0]


def handle(text):
    if ASK_LEVEL.search(text):
        return f"Tengo la iniciativa en {level()}.", None
    for rx, name in SET:
        if rx.search(text):
            screen.put("initiative", name)
            _level[:] = [name]
            log.info(f"Iniciativa: {name}")
            return {"apagada": "Dale, no te hablo sola. Te contesto cuando me hables.",
                    "baja": "Dale, te hablo sola mucho menos.",
                    "alta": "Dale, te voy a hablar más seguido cuando tenga algo para decirte.",
                    "normal": "Listo, iniciativa normal."}[name], None
    return None, None


def allowed(now):
    hour = datetime.fromtimestamp(now).hour
    if hour >= QUIET_HOURS[0] or hour < QUIET_HOURS[1]:
        return False
    if presence.state != "awake" or silence.went_quiet(now) or speak.talking.is_set():
        return False
    gap = LEVELS.get(level(), GAP_S)
    if gap is None:
        return False
    return now - _last_activity >= CALM_S and now - _last_said >= gap


def pick(now):
    """Lo que vale la pena decir ahora (tipo, texto) o None. No habla: solo elige."""
    today = datetime.fromtimestamp(now).date()
    rain = _forecast["rain_soon"]
    if rain is not None and rain >= 70 and ("lluvia", today) not in _done_today:
        return "lluvia", "Che, te aviso: en un rato largo a llover. Si tenés ropa afuera o pensabas salir, es ahora."
    sunset = _forecast["sunset"]
    if sunset and _forecast["clear"] and ("sol", today) not in _done_today and \
            timedelta(0) <= sunset - datetime.fromtimestamp(now) <= timedelta(minutes=20):
        return "sol", "Se está poniendo el sol y el cielo está limpio. Si podés, asomate un minuto, vale la pena."
    if _session_start is not None and _last_activity - _session_start >= WORK_S and \
            now - _last_activity < BREAK_GAP_S:
        return "corte", "Hace más de dos horas que estás a full. ¿Un vaso de agua y estirar las piernas un ratito?"
    return None


def start(say, note):
    """Hilo de iniciativa. `say(texto)` es la voz de Her; `note(texto)` le cuenta al cerebro lo que dijo sola."""
    def loop():
        global _last_said, _session_start
        while True:
            time.sleep(CHECK_S)
            now = time.time()
            try:
                _refresh_forecast(now)
                if not allowed(now):
                    continue
                chosen = pick(now)
                if not chosen:
                    continue
                kind, text = chosen
                _done_today.add((kind, datetime.fromtimestamp(now).date()))
                if kind == "corte":
                    _session_start = now   # la próxima sugerencia, recién en otras dos horas
                _last_said = now
                log.info(f"Iniciativa ({kind}): {text!r}")
                print(f"\n💡 {text}")
                say(text)
                note(text)
                silence.her_said(text)
            except Exception as e:
                log.warning(f"Iniciativa falló ({e})")
    threading.Thread(target=loop, daemon=True).start()
