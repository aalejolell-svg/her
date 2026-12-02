"""Función 1: detectar el micrófono HyperX y mostrar el nivel de audio en consola."""
import logging
import sys

import numpy as np
import sounddevice as sd

logging.basicConfig(filename="her.log", level=logging.INFO, encoding="utf-8",
                    format="%(asctime)s.%(msecs)03d | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
import redact; redact.install()   # TRAER 34: el log sin datos sensibles
log = logging.getLogger("mic")


def find_hyperx():
    for i, d in enumerate(sd.query_devices()):
        name = d["name"].lower()
        if d["max_input_channels"] > 0 and ("hyperx" in name or "solocast" in name):
            return i, d
    return None, None


def main():
    idx, dev = find_hyperx()
    if idx is None:
        log.error("HyperX no encontrado")
        print("No encontré el HyperX. Micrófonos disponibles:")
        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0:
                print(f"  [{i}] {d['name']}")
        sys.exit(1)

    rate = int(dev["default_samplerate"])
    log.info(f"HyperX detectado: {dev['name']} (id={idx}, {rate} Hz)")
    print(f"Mic: {dev['name']} (id={idx}, {rate} Hz). Hablá. Ctrl+C para salir.\n")

    def on_audio(data, frames, time, status):
        rms = float(np.sqrt(np.mean(data ** 2)))
        db = 20 * np.log10(max(rms, 1e-6))          # -120 dB (silencio) .. 0 dB (máximo)
        bars = int(max(0, min(40, (db + 60) / 60 * 40)))  # escala de -60 a 0 dB
        print(f"\r{db:6.1f} dB |{'#' * bars:<40}|", end="", flush=True)

    with sd.InputStream(device=idx, channels=1, samplerate=rate, callback=on_audio):
        try:
            while True:
                sd.sleep(1000)
        except KeyboardInterrupt:
            print("\nChau.")


if __name__ == "__main__":
    main()
