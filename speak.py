"""Función 4: responder con voz local (Kokoro, voz femenina en español latino)."""
import logging
import queue
import re
import sys
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np
import sounddevice as sd

import audiodev
import tone
import ui_bus
from kokoro_onnx import Kokoro

log = logging.getLogger("tts")

MODELS = Path(__file__).parent / "models"
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
VOICE = "ef_dora"   # única voz femenina en español de Kokoro
LANG = "es-419"     # español latino: seseo ("hacé" = "asé"), más cerca del rioplatense
SPEED = 1.0
GAIN = 1.0          # volumen propio de Her (Ajustes), aparte del de Windows


PAUSE = re.compile(r"\s*\((?:pausa|silencio)\)\s*", re.I)
PAUSE_S = 0.8
LAUGH = re.compile(r"\b[jJ]a(?:ja)+\b|\b[jJ]e(?:je)+\b")
HUM = re.compile(r"\b[mM]{2,}\b\.*")


def speakable(text):
    """Lo que Kokoro pronuncia mal: "jajaja" sale de un tirón (mejor "ja, ja") y "mmm" lo deletrea."""
    text = LAUGH.sub(lambda m: f"{m.group(0)[:2]}, {m.group(0)[:2].lower()}", text)
    return HUM.sub("Ajá", text).strip()


def load_voice():
    MODELS.mkdir(exist_ok=True)
    for name in FILES:
        if not (MODELS / name).exists():
            print(f"Bajando {name} (una sola vez)...")
            log.info(f"Bajando {name}")
            urllib.request.urlretrieve(URL + name, MODELS / name)
    t = time.perf_counter()
    kokoro = Kokoro(str(MODELS / FILES[0]), str(MODELS / FILES[1]))
    kokoro.create("Hola.", voice=VOICE, speed=SPEED, lang=LANG)  # calentar: la primera es lenta
    log.info(f"Voz {VOICE} ({LANG}) cargada ({time.perf_counter() - t:.1f} s)")
    return kokoro


def chunks(text, min_len=15):
    """Corta en frases, y las frases largas en comas (sin dejar pedacitos de menos de min_len),
    así el primer pedazo se genera rápido y Her empieza a hablar antes."""
    out = []
    for piece in re.split(r"(?<=[.!?…,;:])\s+", text.strip()):
        if out and len(out[-1]) < min_len and out[-1][-1] not in ".!?…":
            out[-1] += " " + piece
        elif piece:
            out.append(piece)
    return out


_speaking = threading.Lock()   # una sola voz a la vez (ej. un aviso mientras Her contesta)
talking = threading.Event()    # Her está sonando (el mic lo usa para el barge-in)
stop = threading.Event()       # función 22: ale la interrumpió, se calla
played = []                    # TRAER 37: (momento, dB) de lo que suena, para restar su eco en el mic


def playing_db(window_s=0.25):
    """dB más alto de lo que Her hizo sonar en el último cuarto de segundo (lo que puede estar volviendo por el mic)."""
    now = time.perf_counter()
    recent = [db for t, db in played[-20:] if now - t <= window_s]
    return max(recent) if recent else -120.0
interrupted = False            # si la última respuesta se cortó
first_text_ms = 0              # con texto en streaming: cuánto tardó en llegar el primer pedazo


force_device = None   # «Probar» de Ajustes: una frase por un dispositivo puntual


def say_on(kokoro, text, device):
    global force_device
    with _speaking:   # espera si Her está hablando
        force_device = device
    try:
        return say(kokoro, text)
    finally:
        force_device = None


def say(kokoro, text):
    """Habla frase por frase: mientras dice una, ya genera la siguiente.
    Devuelve los ms hasta que empezó a sonar la 1ª frase."""
    global interrupted
    with _speaking:
        stop.clear()
        talking.set()
        ui_bus.send("state", state="speaking")
        try:
            return _say(kokoro, text)
        finally:
            talking.clear()
            interrupted = stop.is_set()
            ui_bus.send("state", state="idle")
            if interrupted:
                log.info("Interrumpida: se calla")


def _say(kokoro, text):
    """`text` puede ser un texto o un iterador de pedazos que van llegando (función 23: streaming)."""
    global first_text_ms
    t = time.perf_counter()
    sentences = chunks(text) if isinstance(text, str) else text
    first_text_ms = 0
    ready = queue.Queue()

    def generate():
        global first_text_ms
        try:
            for s in sentences:
                try:
                    import core
                    core.sentence(s)   # MOTOR 1: destello en el chiste, cara según lo que dice
                except Exception:
                    pass
                if not first_text_ms:
                    first_text_ms = (time.perf_counter() - t) * 1000
                if stop.is_set():
                    break
                for i, part in enumerate(PAUSE.split(s)):   # función 26: "(pausa)" es un silencio de verdad
                    if i:
                        ready.put((np.zeros(int(PAUSE_S * 24000), np.float32), 24000))
                    if part := speakable(part):
                        import languages   # catálogo 222: lo que está en el idioma que practicás, con voz nativa
                        lang, voice = languages.pick(part) or (LANG, VOICE)
                        samples, rate = kokoro.create(part, voice=voice, speed=SPEED * tone.speed(), lang=lang)
                        ready.put((np.clip(samples * tone.volume() * GAIN, -1, 1), rate, part))   # función 24: de noche, más bajo y lento
        finally:
            ready.put(None)

    threading.Thread(target=generate, daemon=True).start()
    first_ms = None
    while (item := ready.get()) is not None:
        samples, rate, *said = item
        if first_ms is None:
            first_ms = (time.perf_counter() - t) * 1000
            log.info(f"Dice ({first_ms:.0f} ms hasta la 1ª frase): {text if isinstance(text, str) else '(streaming)'!r}")
        if stop.is_set():
            break
        if said:
            ui_bus.send("say", text=said[0])   # función 33: subtítulo, justo cuando empieza a sonar
        try:   # por donde elegiste (audiodev); si se desenchufó recién, por el predeterminado
            sd.play(samples, rate, device=audiodev.index("out") if force_device is None else force_device)
        except sd.PortAudioError:
            audiodev.failed("out")
            sd.play(samples, rate, device=audiodev.index("out"))
        began = time.perf_counter()
        end = began + len(samples) / rate
        while time.perf_counter() < end and not stop.is_set():   # como sd.wait(), pero se puede cortar
            i = int((time.perf_counter() - began) * rate)          # nivel de lo que suena ahora, para el núcleo
            rms = float(np.sqrt(np.mean(samples[i:i + rate // 25] ** 2))) if i < len(samples) else 0.0
            ui_bus.send("her_level", v=min(1.0, rms * 6))
            played.append((time.perf_counter(), 20 * np.log10(max(rms, 1e-6))))
            del played[:-40]
            time.sleep(0.02)
        ui_bus.send("her_level", v=0.0)
        if stop.is_set():
            sd.stop()
            break
    ui_bus.send("say_end")
    return first_ms or 0


def main():
    logging.basicConfig(filename="her.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s.%(msecs)03d | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    import redact; redact.install()   # TRAER 34: el log sin datos sensibles
    text = " ".join(sys.argv[1:]) or "Hola, soy Her. Ya te escucho, y ahora también te puedo hablar."
    kokoro = load_voice()
    print(f"🔊 {text}")
    say(kokoro, text)


if __name__ == "__main__":
    main()
