"""Función 3: transcribir lo que digo en español (faster-whisper en la RTX 3070)."""
import logging
import os
import re
import sys
import time
from pathlib import Path

# DLLs de CUDA (cuBLAS, cuDNN) instaladas con pip dentro del venv
for lib in ("cublas", "cudnn"):
    dll_dir = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / lib / "bin"
    if dll_dir.is_dir():
        os.environ["PATH"] = str(dll_dir) + os.pathsep + os.environ["PATH"]

import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

import vad

log = logging.getLogger("stt")
for noisy in ("httpx2", "faster_whisper"):  # no llenar el log con detalles internos
    logging.getLogger(noisy).setLevel(logging.WARNING)

MODEL = "large-v3-turbo"   # buena calidad en español y rápido en GPU


def _free_gpu():
    """Si Qwen quedó cargado en la GPU de la vez anterior (keep_alive -1), Whisper no entra en los 8 GB y el
    calentamiento se queda trabado para siempre. Se descarga acá; brain.py lo vuelve a cargar después."""
    import json
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=2) as r:
            loaded = [m["name"] for m in json.load(r).get("models", [])]
        for name in loaded:
            req = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps({"model": name, "keep_alive": 0}).encode(),
                                         {"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10).read()
            log.info(f"Descargué {name} de la GPU para que entre Whisper")
    except Exception as e:   # sin Ollama no hay nada que liberar
        log.debug(f"No pude liberar la GPU: {e}")


def load_model():
    t = time.perf_counter()
    _free_gpu()
    try:
        model = WhisperModel(MODEL, device="cuda", compute_type="int8_float16")
        warm_up(model)  # si CUDA falla, falla acá
        where = "GPU"
    except Exception as e:  # sin CUDA usable: CPU, más lento pero anda
        log.warning(f"GPU no disponible ({e}), uso CPU")
        model = WhisperModel(MODEL, device="cpu", compute_type="int8")
        warm_up(model)
        where = "CPU"
    log.info(f"Modelo {MODEL} cargado en {where} ({time.perf_counter() - t:.1f} s)")
    return model


def warm_up(model):
    """La primera pasada es lenta: la hacemos al cargar (Whisper y el filtro Silero)."""
    silence = np.zeros(16000, dtype=np.float32)
    list(model.transcribe(silence, language="es")[0])
    transcribe(model, silence)


def wake(model):
    """Con la GPU quieta unos segundos Whisper tarda ~400 ms en vez de ~220: se llama apenas
    empezás a hablar, así la GPU ya está despierta cuando terminás."""
    list(model.transcribe(np.zeros(8000, dtype=np.float32), language="es", beam_size=1)[0])


LANG = "es"   # catálogo 222: en práctica de idiomas pasa a None (Whisper detecta castellano o el otro idioma)


def transcribe(model, audio):
    # vad_filter (Silero) descarta ruidos que, sin filtro, Whisper inventa como "¡Suscríbete al canal!"
    segments, _ = model.transcribe(audio, language=LANG, beam_size=1, vad_filter=True)   # LANG None: detecta (práctica de idiomas)
    text = " ".join(s.text.strip() for s in segments).strip()
    if is_noise(text):
        log.info(f"No es para Her, lo ignoro: {text!r}")
        return ""
    return text


# Función 21: charla sin palabra clave. Her contesta todo lo que le decís, menos lo que no es para ella:
# frases que Whisper inventa con ruido (vienen de subtítulos de YouTube) y muletillas sueltas.
HALLUCINATIONS = re.compile(r"suscr[ií]bete|subt[ií]tulos (realizados|por)|amara\.org|gracias por ver|"
                            r"no olvides suscribirte|dale like", re.I)
FILLERS = re.compile(r"^(m+|mm+h*|e+h*|a+h*|uh+m*|e+m+|este+|o sea|bueno)[.,!?…]*$", re.I)


def is_noise(text):
    return bool(HALLUCINATIONS.search(text) or FILLERS.match(text.strip("¡¿ ")))


def main():
    print(f"Cargando {MODEL} (la primera vez lo descarga, ~1.6 GB)...")
    model = load_model()
    try:
        for event, audio in vad.listen():
            if event == "start":
                print("🎙  ...", end="", flush=True)
                continue
            t = time.perf_counter()
            text = transcribe(model, audio)
            ms = (time.perf_counter() - t) * 1000
            if not text:
                log.info(f"Ruido descartado ({ms:.0f} ms)")
                print("\r(ruido, lo ignoro)")
                continue
            log.info(f"Transcripto en {ms:.0f} ms: {text!r}")
            print(f"\r📝 {text}  ({ms:.0f} ms)")
    except KeyboardInterrupt:
        print("\nChau.")


if __name__ == "__main__":
    main()
