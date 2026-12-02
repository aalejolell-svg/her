"""Función 9: volumen y música. Órdenes cortas que Her resuelve sola, sin pasar por el cerebro.
Volumen con pycaw (el de Windows); música con los controles multimedia de Windows (Spotify, YouTube en
Chrome, etc.), que dicen si algo ya suena: así "poné música" nunca pausa lo que estás escuchando."""
import asyncio
import logging
import re
import time

from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Sessions

log = logging.getLogger("media")

STEP = 10      # cuánto sube o baja "subí el volumen"
PLAYING = 4    # GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING

NUM = {"cero": 0, "diez": 10, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
       "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "la mitad": 50, "el máximo": 100, "al máximo": 100}


def _volume():
    return AudioUtilities.GetSpeakers().EndpointVolume


def _get_volume():
    return round(_volume().GetMasterVolumeLevelScalar() * 100)


def _set_volume(pct):
    v = _volume()
    v.SetMute(0, None)
    v.SetMasterVolumeLevelScalar(max(0, min(100, pct)) / 100, None)


def _sounding_apps(window_s=0.4):
    """Programas que de verdad están sacando audio (Spotify a veces dice "sonando" estando en pausa)."""
    apps = set()
    end = time.perf_counter() + window_s
    while time.perf_counter() < end:
        for s in AudioUtilities.GetAllSessions():
            if s.Process and s._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue() > 0.001:
                apps.add(s.Process.name().lower().removesuffix(".exe"))
        time.sleep(0.05)
    return apps


def _app(session):
    return session.source_app_user_model_id.split("!")[-1]   # "...SpotifyMusic_x!Spotify" -> "Spotify"


async def _music(action):
    # Puede haber varias fuentes a la vez (Spotify y un video en Chrome): se mira cuáles suenan,
    # no solo la "actual" de Windows, que cambia sola al pausar una.
    manager = await Sessions.request_async()
    sessions = list(manager.get_sessions())
    if not sessions:
        return "No hay nada abierto para reproducir. Abrí Spotify o un video y te lo manejo."
    sounding = _sounding_apps()
    playing = [x for x in sessions if x.get_playback_info().playback_status == PLAYING
               and _app(x).lower() in sounding]
    target = playing[0] if playing else (manager.get_current_session() or sessions[0])
    if action == "play":
        if playing:
            return "Ya está sonando."
        # solo los que aceptan "play" (Spotify a veces dice que suena y no lo acepta), primero el actual
        current = manager.get_current_session()
        ready = sorted((x for x in sessions if x.get_playback_info().controls.is_play_enabled),
                       key=lambda x: current is None or _app(x) != _app(current))
        if not ready:
            return "No encuentro nada en pausa para seguir."
        await ready[0].try_play_async()
        await asyncio.sleep(1)
        if _app(ready[0]).lower() not in _sounding_apps():
            log.warning(f"{_app(ready[0])} no arrancó")
            return f"Le di play a {_app(ready[0])} pero no arrancó."
        return "Dale, sigue la música."
    if action == "pause":
        if not playing:
            return "Ya está en pausa."
        for x in playing:
            await x.try_pause_async()
        await asyncio.sleep(1)
        # se verifica con el audio real y, si algo sigue sonando, se avisa en vez de mentir
        sounding = _sounding_apps()
        stuck = [_app(x) for x in playing if _app(x).lower() in sounding]
        if stuck:
            log.warning(f"No se pausó: {', '.join(stuck)}")
            return f"No pude pausar {' ni '.join(stuck)}, no me hace caso."
        return "Listo, pausé."
    if action in ("next", "previous"):
        before = (await target.try_get_media_properties_async()).title
        await (target.try_skip_next_async() if action == "next" else target.try_skip_previous_async())
        await asyncio.sleep(1.5)
        if (await target.try_get_media_properties_async()).title == before:
            log.warning(f"{_app(target)} no cambió de tema")
            return f"{_app(target)} no me hizo caso, sigue el mismo tema."
        return "Paso al siguiente." if action == "next" else "Vuelvo al anterior."
    if action == "what":
        p = await target.try_get_media_properties_async()
        if not p.title:
            return "No sé qué está sonando."
        return f"Está sonando {p.title}" + (f", de {p.artist}." if p.artist else ".")


def _number(text):
    m = re.search(r"(\d{1,3})", text)
    if m:
        return int(m.group(1))
    for word, n in NUM.items():
        if word in text:
            return n
    return None


def handle(text):
    """Si es una orden de volumen o música, la hace y devuelve (respuesta, algo_para_después_de_hablar).
    Si no, (None, None) y la frase va al cerebro."""
    t = text.lower()
    about_volume = re.search(r"volumen|m[aá]s (fuerte|alto|bajo|despacio)|sonido|silenci|mute", t)
    about_music = re.search(r"m[uú]sica|tema|canci[oó]n|play|pausa|paus[aá]|sonando|suena", t)

    if about_volume:
        if re.search(r"(sac[aá]|quit[aá]).*(silencio|mute)|desmute|activ[aá] el sonido|volv[eé] el sonido", t):
            _volume().SetMute(0, None)
            return "Listo, volvió el sonido.", None
        if re.search(r"silenci[aá]|mute|sin sonido", t):
            return "Listo, silencio.", lambda: _volume().SetMute(1, None)   # después de hablar: si no, no se oye
        if re.search(r"(a cu[aá]nto|c[oó]mo) est[aá] el volumen|qu[eé] volumen", t):
            return f"El volumen está en {_get_volume()}.", None
        n = _number(t)
        if n is not None and re.search(r"volumen", t):
            _set_volume(n)
            return f"Volumen en {min(n, 100)}.", None
        if re.search(r"sub[ií]|aument[aá]|m[aá]s (fuerte|alto)|pon[eé]le m[aá]s", t):
            _set_volume(_get_volume() + STEP)
            return f"Subí a {_get_volume()}.", None
        if re.search(r"baj[aá]|m[aá]s (bajo|despacio)|menos", t):
            _set_volume(_get_volume() - STEP)
            return f"Bajé a {_get_volume()}.", None

    if about_music or re.search(r"siguiente|anterior|pr[oó]xim[oa]", t):
        if re.search(r"qu[eé] (est[aá] sonando|suena|tema es|canci[oó]n es)|c[oó]mo se llama (el tema|la canci[oó]n|esto)", t):
            action = "what"
        elif re.search(r"paus|\bpará\b|cort[aá]|fren[aá]|apag[aá]", t):
            action = "pause"
        elif re.search(r"siguiente|pr[oó]xim|pas[aá]|salte|cambi[aá]|otr[oa] (tema|canci)", t):
            action = "next"
        elif re.search(r"anterior|volv[eé]|de antes", t):
            action = "previous"
        elif re.search(r"pon[eé]|play|segu[ií]|reanud|dale|arranc", t):
            action = "play"
        else:
            return None, None
        return asyncio.run(_music(action)), None

    return None, None


if __name__ == "__main__":
    import sys
    print(handle(" ".join(sys.argv[1:]) or "¿Qué está sonando?")[0])
