"""Her: escucha, entiende, piensa y responde con voz."""
import logging
import threading
import time

import speak
import transcribe
import vad
from brain import Brain

log = logging.getLogger("her")


def main():
    logging.basicConfig(filename="her.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s.%(msecs)03d | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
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
                threading.Thread(target=transcribe.wake, args=(stt,), daemon=True).start()
                continue
            t = time.perf_counter()
            text = transcribe.transcribe(stt, audio)
            stt_ms = (time.perf_counter() - t) * 1000
            if not text:
                log.info(f"Ruido descartado (whisper {stt_ms:.0f} ms)")
                print("\r(ruido, lo ignoro)")
                continue
            log.info(f"Oyó: {text!r}")
            print(f"\r🧑 {text}")
            t = time.perf_counter()
            answer, who = brain.ask(text)
            brain_ms = (time.perf_counter() - t) * 1000
            print(f"💬 Her ({who}): {answer}")
            voice_ms = speak.say(voice, answer)
            # Total = desde que te callaste hasta que Her empieza a sonar
            total = vad.END_MS + stt_ms + brain_ms + voice_ms
            log.info(f"Turno: silencio {vad.END_MS} + whisper {stt_ms:.0f} + {who} {brain_ms:.0f} "
                     f"+ voz {voice_ms:.0f} = {total:.0f} ms")
            print(f"   ⏱  {total / 1000:.1f} s (silencio {vad.END_MS} · whisper {stt_ms:.0f} · "
                  f"{who} {brain_ms:.0f} · voz {voice_ms:.0f} ms)")
    except KeyboardInterrupt:
        print("\nChau.")


if __name__ == "__main__":
    main()
