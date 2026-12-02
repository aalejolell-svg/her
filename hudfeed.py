"""TRAER 22-25: datos que el HUD del Jarvis viejo mostraba y Her no le mandaba.
Corre en el proceso de la pantalla (ui.py), nunca en el de la charla: no suma latencia.
- 22 · Lo que está sonando (media.now_playing): controles multimedia de Windows, cada 2 s, solo si cambia.
- 24 · Red (system.network): bajada y subida en bits por segundo, cada 2 s.
- 25 · Clima (ambient.weather): el de world.py, cada 30 min."""
import asyncio
import logging
import threading
import time

import psutil

log = logging.getLogger("hudfeed")


async def _now_playing():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Sessions
    manager = await Sessions.request_async()
    sessions = list(manager.get_sessions())
    if not sessions:
        return None
    playing = [s for s in sessions if s.get_playback_info().playback_status == 4]
    s = playing[0] if playing else (manager.get_current_session() or sessions[0])
    props = await s.try_get_media_properties_async()
    tl = s.get_timeline_properties()
    app = s.source_app_user_model_id.split("!")[-1].removesuffix(".exe")
    app = {"Spotify": "Spotify", "chrome": "Chrome", "msedge": "Edge"}.get(app.split(".")[-1], app.split(".")[-1])
    dur = tl.end_time.total_seconds() if tl and tl.end_time else None
    return {"app": app or "Windows", "title": props.title or None, "artist": props.artist or None,
            "playing": s.get_playback_info().playback_status == 4,
            "position_s": tl.position.total_seconds() if tl and dur else None, "duration_s": dur or None}


def now_playing():
    try:
        return asyncio.run(_now_playing())
    except Exception as e:
        log.debug(f"Sin datos de reproducción ({e})")
        return None


def media_loop(publish, every=2.0):
    last = None
    while True:
        np = now_playing()
        key = np and (np["title"], np["artist"], np["playing"])
        if np and (key != last or np["playing"]):   # mientras suena, la posición avanza
            publish({"k": "media", **np})
        last = key
        time.sleep(every)


def net_loop(publish, every=2.0):
    prev, t0 = psutil.net_io_counters(), time.time()
    while True:
        time.sleep(every)
        cur, t1 = psutil.net_io_counters(), time.time()
        dt = max(t1 - t0, 0.001)
        publish({"k": "net", "down_bps": round((cur.bytes_recv - prev.bytes_recv) * 8 / dt),
                 "up_bps": round((cur.bytes_sent - prev.bytes_sent) * 8 / dt)})
        prev, t0 = cur, t1


def condition(code):
    """Código WMO de open-meteo → las seis condiciones del HUD viejo."""
    if code in (95, 96, 99):
        return "storm"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (45, 48):
        return "fog"
    if code >= 51:
        return "rain"
    return "clouds" if code >= 2 else "clear"


def weather_now():
    import world
    place = world.HOME
    data = world._get("https://api.open-meteo.com/v1/forecast", {
        "latitude": place["latitude"], "longitude": place["longitude"], "timezone": "auto", "forecast_days": 1,
        "current": "temperature_2m,weather_code", "daily": "temperature_2m_max,temperature_2m_min"})
    cur, day = data["current"], data["daily"]
    return {"place": place["name"], "temp_c": round(cur["temperature_2m"], 1), "condition": condition(cur["weather_code"]),
            "high_c": day["temperature_2m_max"][0], "low_c": day["temperature_2m_min"][0],
            "updated_at": int(time.time() * 1000), "source": "open-meteo"}


def weather_loop(publish, every=1800):
    while True:
        try:
            publish({"k": "weather", **weather_now()})
        except Exception as e:
            log.info(f"Clima no disponible ({e})")
            time.sleep(300)
            continue
        time.sleep(every)


def start(publish):
    for fn in (media_loop, net_loop, weather_loop):
        threading.Thread(target=fn, args=(publish,), daemon=True).start()
