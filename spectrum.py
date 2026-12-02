"""TRAER 23 (del Jarvis viejo, WasapiLoopback + Spectrum): espectro de lo que suena en la PC, para el HUD.
Escucha la salida de audio (loopback WASAPI, no el micrófono), 16 bandas logarítmicas de 0 a 1, ~20 por segundo,
solo mientras hay sonido. Corre en el proceso de la pantalla (ui.py): no toca la charla."""
import logging
import threading
import time

import numpy as np

log = logging.getLogger("spectrum")

BANDS = 16
FPS = 20
LO_HZ, HI_HZ = 40, 16000


def edges(rate, n):
    freqs = np.fft.rfftfreq(n, 1 / rate)
    cuts = np.geomspace(LO_HZ, HI_HZ, BANDS + 1)
    return [np.where((freqs >= a) & (freqs < b))[0] for a, b in zip(cuts[:-1], cuts[1:])]


def bands(frame, rate, idx=None, window=None):
    """frame: mono float32. Devuelve 16 valores 0..1 (dB normalizados)."""
    n = len(frame)
    window = window if window is not None else np.hanning(n)
    mag = np.abs(np.fft.rfft(frame * window)) / (n / 2)
    idx = idx or edges(rate, n)
    out = []
    for ix in idx:
        v = mag[ix].max() if len(ix) else 0.0
        db = 20 * np.log10(v + 1e-9)
        out.append(float(np.clip((db + 70) / 60, 0, 1)))   # -70 dB → 0, -10 dB → 1
    return out


def run(publish, stop=None):
    import pyaudiowpatch as pa
    p = pa.PyAudio()
    try:
        dev = p.get_default_wasapi_loopback()
        rate, ch = int(dev["defaultSampleRate"]), max(1, dev["maxInputChannels"])
        n = 2048
        idx, window = edges(rate, n), np.hanning(n)
        stream = p.open(format=pa.paFloat32, channels=ch, rate=rate, input=True, input_device_index=dev["index"],
                        frames_per_buffer=rate // FPS)
        log.info(f"Espectro: {dev['name']} {rate} Hz")
        buf = np.zeros(n, np.float32)
        quiet_since = 0.0
        while not (stop and stop.is_set()):
            try:
                raw = stream.read(rate // FPS, exception_on_overflow=False)
            except OSError:
                time.sleep(0.2)
                continue
            data = np.frombuffer(raw, np.float32).reshape(-1, ch).mean(axis=1)
            buf = np.concatenate([buf, data])[-n:]
            if np.abs(data).max() < 1e-4:   # silencio: no manda nada (el HUD apaga solo)
                if quiet_since == 0.0:
                    quiet_since = time.time()
                    publish({"k": "spectrum", "bands": [0.0] * BANDS})
                continue
            quiet_since = 0.0
            publish({"k": "spectrum", "bands": [round(b, 3) for b in bands(buf, rate, idx, window)]})
    except Exception as e:
        log.warning(f"Sin espectro ({e})")
    finally:
        p.terminate()


def start(publish):
    threading.Thread(target=run, args=(publish,), daemon=True).start()
