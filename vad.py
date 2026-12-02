"""Función 2: detectar cuándo hablo (VAD por energía, con piso de ruido calibrado)."""
import collections
import logging
import queue
import sys

import numpy as np
import sounddevice as sd

from mic import find_hyperx

log = logging.getLogger("vad")

RATE = 16000           # Whisper trabaja a 16 kHz
FRAME_MS = 30          # tamaño de cada cuadro de audio
CALIBRATE_S = 1.5      # segundos de silencio para medir el ruido de fondo
MARGIN_DB = 12         # cuánto más fuerte que el ruido tiene que ser la voz
MIN_THRESHOLD_DB = -55 # umbral mínimo, por si el cuarto está en silencio total
MAX_THRESHOLD_DB = -45 # umbral máximo: la voz normal al SoloCast llega a ~-35 dB
START_FRAMES = 3       # cuadros fuertes seguidos para decir "empezó" (~90 ms)
END_MS = 700           # silencio necesario para decir "terminó". Nunca menos de 500: cortaría las pausas para pensar
PREROLL_FRAMES = 10    # audio previo que se guarda para no cortar el arranque (~300 ms)


def frame_db(frame):
    rms = float(np.sqrt(np.mean(frame ** 2)))
    return 20 * np.log10(max(rms, 1e-6))


class Vad:
    """Recibe dB por cuadro y avisa cuándo empieza y termina de hablar."""

    def __init__(self, threshold_db):
        self.threshold = threshold_db
        self.speaking = False
        self.loud = 0
        self.quiet = 0
        self.frames = 0

    def push(self, db):
        """Devuelve 'start', 'end' o None."""
        if db >= self.threshold:
            self.loud += 1
            self.quiet = 0
        else:
            self.loud = 0
            self.quiet += 1

        if self.speaking:
            self.frames += 1
            if self.quiet * FRAME_MS >= END_MS:
                self.speaking = False
                return "end"
        elif self.loud >= START_FRAMES:
            self.speaking = True
            self.frames = self.loud
            return "start"
        return None

    def duration_s(self):
        return (self.frames - END_MS // FRAME_MS) * FRAME_MS / 1000


def listen():
    """Abre el HyperX, calibra y va devolviendo ('start', None) y ('end', audio) por cada frase."""
    idx, dev = find_hyperx()
    if idx is None:
        log.error("HyperX no encontrado")
        print("No encontré el HyperX. Corré `python mic.py` para ver los micrófonos.")
        sys.exit(1)

    frames = queue.Queue()

    def on_audio(data, n, time, status):
        frames.put(data[:, 0].copy())

    block = RATE * FRAME_MS // 1000
    with sd.InputStream(device=idx, channels=1, samplerate=RATE, blocksize=block,
                        dtype="float32", callback=on_audio):
        print(f"Calibrando ruido de fondo, quedate callado {CALIBRATE_S} s...")
        n_cal = int(CALIBRATE_S * 1000 / FRAME_MS)
        # percentil 20 y no mediana: un ruido suelto durante la calibración no sube el umbral
        noise = np.percentile([frame_db(frames.get()) for _ in range(n_cal)], 20)
        threshold = min(max(noise + MARGIN_DB, MIN_THRESHOLD_DB), MAX_THRESHOLD_DB)
        log.info(f"Calibrado: ruido {noise:.1f} dB, umbral {threshold:.1f} dB")
        print(f"Ruido {noise:.1f} dB, umbral {threshold:.1f} dB. Hablá. Ctrl+C para salir.\n")

        vad = Vad(threshold)
        recent = collections.deque(maxlen=PREROLL_FRAMES)
        speech = []
        while True:
            frame = frames.get()
            event = vad.push(frame_db(frame))
            if event == "start":
                log.info("Empezó a hablar")
                speech = list(recent) + [frame]
                yield "start", None
            elif vad.speaking:
                speech.append(frame)
            elif event != "end":
                recent.append(frame)
            if event == "end":
                speech.append(frame)
                log.info(f"Terminó de hablar ({vad.duration_s():.1f} s)")
                yield "end", np.concatenate(speech)


def main():
    try:
        for event, audio in listen():
            if event == "start":
                print("🎙  hablando...", end="", flush=True)
            else:
                print(f" listo ({len(audio) / RATE:.1f} s de audio)")
    except KeyboardInterrupt:
        print("\nChau.")


if __name__ == "__main__":
    main()
