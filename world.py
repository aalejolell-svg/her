"""Función 8: hora, fecha y clima reales. Se agregan al mensaje para que el cerebro no invente.
El clima viene de Open-Meteo (gratis, sin clave); solo se consulta si preguntás por el clima."""
import json
import logging
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime
from functools import lru_cache

log = logging.getLogger("world")

CITY = "Buenos Aires"   # para "¿qué clima hace?" sin decir dónde
HOME = {"name": "Buenos Aires", "latitude": -34.62, "longitude": -58.44}   # Caballito: sin buscar la ciudad (~1 s menos)
COUNTRY = "AR"   # para que "Córdoba" sea la de Argentina

DAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]
WEATHER_WORDS = re.compile(r"\b(clima|tiempo hace|temperatura|calor|fr[ií]o|llover|llueve|lluvia|paraguas|pron[oó]stico)\b", re.I)
CITY_AFTER_EN = re.compile(r"\ben ((?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]*)(?: (?:de |del )?[A-ZÁÉÍÓÚÑ][\wáéíóúñ]*)*)")
# Códigos WMO de Open-Meteo, agrupados
SKY = {0: "despejado", 1: "mayormente despejado", 2: "parcialmente nublado", 3: "nublado", 45: "con niebla",
       48: "con niebla", 51: "con llovizna", 53: "con llovizna", 55: "con llovizna", 61: "con lluvia débil",
       63: "con lluvia", 65: "con lluvia fuerte", 80: "con chaparrones", 81: "con chaparrones",
       82: "con chaparrones fuertes", 95: "con tormenta", 96: "con tormenta y granizo", 99: "con tormenta y granizo"}


def now_text():
    n = datetime.now()
    return f"{DAYS[n.weekday()]} {n.day} de {MONTHS[n.month - 1]} de {n.year}, {n:%H:%M}"


def _get(url, params):
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=5) as r:
        return json.load(r)


@lru_cache(maxsize=32)   # la ubicación de una ciudad no cambia: una consulta menos desde la 2ª vez
def place_of(city):
    if city == CITY:
        return HOME
    found = _get("https://geocoding-api.open-meteo.com/v1/search",
                 {"name": city, "count": 1, "language": "es", "countryCode": COUNTRY}).get("results")
    if not found:   # quizás es de otro país
        found = _get("https://geocoding-api.open-meteo.com/v1/search",
                     {"name": city, "count": 1, "language": "es"}).get("results")
    return found[0] if found else None


def weather(city):
    t = time.perf_counter()
    place = place_of(city)
    if not place:
        return f"no encontré la ciudad {city}"
    data = _get("https://api.open-meteo.com/v1/forecast", {
        "latitude": place["latitude"], "longitude": place["longitude"], "timezone": "auto", "forecast_days": 1,
        "current": "temperature_2m,apparent_temperature,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
    cur, day = data["current"], data["daily"]
    text = (f"en {place['name']} ahora hay {cur['temperature_2m']:.0f} grados (sensación {cur['apparent_temperature']:.0f}), "
            f"{SKY.get(cur['weather_code'], 'variable')}; hoy mínima {day['temperature_2m_min'][0]:.0f} y máxima "
            f"{day['temperature_2m_max'][0]:.0f} grados, {day['precipitation_probability_max'][0]} por ciento de probabilidad de lluvia")
    log.info(f"Clima ({(time.perf_counter() - t) * 1000:.0f} ms): {text}")
    return text


def context(text):
    """Datos reales para agregar al mensaje: siempre la hora; el clima solo si se pregunta."""
    facts = [f"ahora es {now_text()}"]
    if WEATHER_WORDS.search(text):
        m = CITY_AFTER_EN.search(text)
        city = m.group(1) if m else CITY
        try:
            facts.append(f"clima real: {weather(city)}")
        except Exception as e:
            log.warning(f"Clima no disponible ({e})")
            facts.append("no pude consultar el clima (sin conexión o el servicio no respondió)")
    import tone   # función 24: tono según la hora
    return "[Datos reales, usalos solo si vienen al caso: " + "; ".join(facts) + f".]\n[Tono: {tone.hint()}]"


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    print(context(" ".join(sys.argv[1:]) or "¿Qué clima hace en Buenos Aires?"))
