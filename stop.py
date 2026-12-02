"""TRAER 2 (del Jarvis viejo, EMERGENCY_STOP): "pará todo" / "detené todo" / "emergencia".
Corta en el acto: pausa todo lo que esté sonando (Spotify, videos), olvida la pregunta pendiente,
cancela el silencio programado y deja a Her callada hasta que le digas «volvé».
No borra recordatorios ni toca archivos."""
import asyncio
import logging
import re

import confirm
import presence

log = logging.getLogger("stop")

STOP = re.compile(r"^(?:\w+,\s*)?(par[aá]|deten[eé]|cort[aá]|fren[aá]) (todo|ya todo|todo ya)[.!]*$|"
                  r"^(?:\w+,\s*)?(emergencia|parada de emergencia|stop total)[.!]*$", re.I)


async def _pause_all():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Sessions
    manager = await Sessions.request_async()
    n = 0
    for s in manager.get_sessions():
        if s.get_playback_info().playback_status == 4:   # PLAYING
            await s.try_pause_async()
            n += 1
    return n


def handle(text):
    if not STOP.search(text.strip(" ¡¿")):
        return None, None
    try:
        paused = asyncio.run(_pause_all())
    except Exception as e:
        log.warning(f"No pude pausar ({e})")
        paused = 0
    confirm._pending = None
    confirm._end("denied")
    if presence._timer:
        presence._timer.cancel()
        presence._timer = None
    presence.state = "dnd"
    log.info(f"Parada de emergencia: {paused} reproducciones pausadas")
    return "Paré todo." + (" Pausé lo que sonaba." if paused else "") + " Quedo callada; decime «volvé».", None
