"""Her: escucha, entiende, piensa y responde con voz."""
import logging
import time

import speak
import transcribe
import vad
from brain import Brain

log = logging.getLogger("her")


def main():
    logging.basicConfig(filename="her.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    print("Despertando a Her...")
    t = time.perf_counter()
    stt = transcribe.load_model()
    voice = speak.load_voice()
    brain = Brain()
    log.info(f"Her lista en {time.perf_counter() - t:.1f} s")

    try:
        for event, audio in vad.listen():
            if event == "start":
                print("🎙  ...", end="", flush=True)
                continue
            t = time.perf_counter()
            text = transcribe.transcribe(stt, audio)
            if not text:
                print("\r(ruido, lo ignoro)")
                continue
            print(f"\r🧑 {text}")
            answer, who = brain.ask(text)
            print(f"💬 Her ({who}, {(time.perf_counter() - t):.1f} s): {answer}")
            speak.say(voice, answer)
    except KeyboardInterrupt:
        print("\nChau.")


if __name__ == "__main__":
    main()
