"""Función 2: detectar cuándo hablo (VAD por energía, con piso de ruido calibrado)."""
import collections
import logging
import queue
import sys

import numpy as np
import sounddevice as sd

import ui_bus
from mic import find_hyperx

log = logging.getLogger("vad")

RATE = 16000           # Whisper trabaja a 16 kHz
FRAME_MS = 30          # tamaño de cada cuadro de audio
CALIBRATE_S = 1.5      # segundos de silencio para medir el ruido de fondo
MARGIN_DB = 12         # cuánto más fuerte que el ruido tiene que ser la voz
MIN_THRESHOLD_DB = -55 # umbral mínimo, por si el cuarto está en silencio total
MAX_THRESHOLD_DB = -45 # umbral máximo: la voz normal al SoloCast llega a ~-35 dB
START_FRAMES = 3       # cuadros fuertes seguidos para decir "empezó" (~90 ms)
END_MS = 500         # silencio necesario para decir "terminó". Nunca menos de 500: cortaría las pausas para pensar
PREROLL_FRAMES = 10    # audio previo que se guarda para no cortar el arranque (~300 ms)
# Función 22 (barge-in): mientras Her habla, su voz se cuela en el mic (~-48 dB, picos de -43 con el volumen al 28%).
# Para cortarla hace falta voz claramente más fuerte (ale habla a ~-35 dB) durante ~240 ms.
BARGE_DB = -40
BARGE_FRAMES = 8       # cuadros fuertes de los últimos 10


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


class Barge:
    """Mientras Her habla: ¿ale le está hablando encima? Recibe dB por cuadro."""

    def __init__(self, threshold_db):
        self.threshold = max(BARGE_DB, threshold_db + 8)
        self.base = threshold_db + 6     # TRAER 37: piso cuando Her está en una pausa
        self.coupling = -20.0            # cuánto de su voz vuelve por el mic (dB mic − dB parlante); se aprende
        self.recent = collections.deque(maxlen=10)

    def need(self, play_db):
        """Umbral para este cuadro: lo que se espera de eco de Her + 10 dB (y nunca menos que el piso)."""
        if play_db is None or play_db < -60:   # todavía no suena (Kokoro generando) o pausa: el umbral de siempre
            return self.threshold
        return max(self.threshold, play_db + self.coupling + 10)   # el eco solo lo sube, nunca lo baja

    def push(self, db, play_db=None):
        """TRAER 37 (supresión de eco): con play_db (lo que Her hace sonar) el umbral sigue a su voz: cuando ella
        habla fuerte hace falta más, en sus pausas alcanza con menos. El acople se aprende de los cuadros que
        claramente son solo eco (no sube con tu voz)."""
        if play_db is not None and play_db > -60:
            diff = db - play_db
            if diff < self.coupling + 6:
                self.coupling += 0.03 * (diff - self.coupling)
        self.recent.append(db >= self.need(play_db))
        return sum(self.recent) >= BARGE_FRAMES

    def reset(self):
        self.recent.clear()


def listen():
    """Abre el micrófono elegido (audiodev: el HyperX si nunca elegiste), calibra y va devolviendo
    ('start', None) y ('end', audio) por cada frase. Si cambiás de mic o se desconecta, lo reabre solo."""
    import audiodev
    import speak
    frames = queue.Queue()
    barge = None     # se arma después de calibrar
    held = collections.deque(maxlen=PREROLL_FRAMES + BARGE_FRAMES + 2)   # lo dicho encima de Her

    alive = [0]   # cuántos bloques mandó el mic (mientras Her habla no llegan a la cola, pero el mic sigue vivo)

    def on_audio(data, n, time, status):
        alive[0] += 1
        frame = data[:, 0].copy()
        if barge is not None:   # nivel de tu voz para el núcleo (0 = umbral, 1 = ~20 dB más fuerte)
            ui_bus.send("mic_level", v=min(1.0, max(0.0, (frame_db(frame) - barge.threshold + 8) / 20)))
        if barge is None or not speak.talking.is_set() or speak.stop.is_set():
            if held:
                if speak.stop.is_set():   # la cortó: lo que dijo ale va primero, sin perder el arranque
                    for f in held:
                        frames.put(f)
                held.clear()   # si no, era solo la voz de Her: se descarta
                barge.reset()
            frames.put(frame)
            return
        # Her habla: lo que entra es casi todo su propia voz y no se escucha, salvo que ale la interrumpa
        held.append(frame)
        if barge.push(frame_db(frame), speak.playing_db()):
            log.info("Barge-in: ale habla encima, Her se calla")
            speak.stop.set()
            barge.reset()

    block = RATE * FRAME_MS // 1000
    while True:
        if audiodev.restart.is_set():   # otro mic, o algo se enchufó/desenchufó: lista de Windows al día
            audiodev.restart.clear()
            audiodev.refresh()
        barge = None
        try:
            stream = sd.InputStream(device=audiodev.index("in"), channels=1, samplerate=RATE, blocksize=block,
                                    dtype="float32", callback=on_audio)
            stream.start()
        except sd.PortAudioError as e:
            log.warning(f"No pude abrir {audiodev.short(audiodev.active('in'))} ({e})")
            if not audiodev.failed("in"):
                print("No pude abrir ningún micrófono. Corré `python mic.py` para ver los micrófonos.")
                sys.exit(1)
            continue
        with stream:
            while not frames.empty():
                frames.get_nowait()
            log.info(f"Micrófono: {audiodev.short(audiodev.active('in'))}")
            print(f"Calibrando ruido de fondo, quedate callado {CALIBRATE_S} s...")
            n_cal = int(CALIBRATE_S * 1000 / FRAME_MS)
            try:   # percentil 20 y no mediana: un ruido suelto durante la calibración no sube el umbral
                noise = np.percentile([frame_db(frames.get(timeout=2)) for _ in range(n_cal)], 20)
            except queue.Empty:
                audiodev.failed("in")
                continue
            threshold = min(max(noise + MARGIN_DB, MIN_THRESHOLD_DB), MAX_THRESHOLD_DB)
            log.info(f"Calibrado: ruido {noise:.1f} dB, umbral {threshold:.1f} dB")
            print(f"Ruido {noise:.1f} dB, umbral {threshold:.1f} dB. Hablá. Ctrl+C para salir.\n")

            vad = Vad(threshold)
            barge = Barge(threshold)
            recent = collections.deque(maxlen=PREROLL_FRAMES)
            speech = []
            seen = alive[0]
            while not audiodev.restart.is_set():
                try:
                    frame = frames.get(timeout=1.5)
                except queue.Empty:
                    if alive[0] == seen and audiodev.failed("in"):   # el mic dejó de mandar audio: se desconectó
                        audiodev.restart.set()
                    seen = alive[0]
                    continue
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
