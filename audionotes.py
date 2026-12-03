"""Catálogo 197: transcribir audios (notas de voz de WhatsApp, grabaciones, clases).

- "transcribí el último audio" → el audio más nuevo de Descargas, Escritorio o Documentos (ogg, opus, m4a, mp3, wav…)
- "transcribí el audio de la clase" / "pasá a texto clase3.m4a" → el que coincida con el nombre
- Usa el mismo Whisper que te escucha (detecta el idioma solo), de fondo: Her sigue atendiendo y avisa al terminar.
- Si es corto te lo lee; si es largo te dice el principio. Siempre lo guarda en Documentos\\Her transcripciones
  (nunca pisa) y queda en el portapapeles no: el portapapeles es tuyo, se copia solo si decís "copiá la transcripción"."""
import logging
import re
import threading
import time
from pathlib import Path

log = logging.getLogger("audionotes")

EXT = {".ogg", ".opus", ".m4a", ".mp3", ".wav", ".aac", ".flac", ".wma", ".webm", ".mp4"}
WHERE = [Path.home() / d for d in ("Downloads", "Desktop", "Documents", "Music")]
OUT = Path.home() / "Documents" / "Her transcripciones"
ASK = re.compile(r"^(?:\w+,\s*)?(?:transcrib[ií](?:me)?|pas[aá](?:me)? a texto|escrib[ií](?:me)? lo que dice)\s+(?:el |la |este |ese )?"
                 r"(?:(?P<last>[uú]ltimo (?:audio|archivo de audio|mensaje de voz|audio de whats ?app))|(?:audio |grabaci[oó]n |archivo )?(?:de la |del |de )?(?P<name>.+?))[.!?]*$", re.I)
COPY = re.compile(r"^(?:\w+,\s*)?copi[aá](?:me)? la transcripci[oó]n[.!]*$", re.I)

_say = None
_model = lambda: None
state = {"busy": None, "last": None}


def start(say, model_getter):
    global _say, _model
    _say, _model = say, model_getter


def _scan(d, depth):
    import os
    try:
        with os.scandir(d) as it:
            for e in it:
                if e.is_file() and os.path.splitext(e.name)[1].lower() in EXT:
                    yield e.path, e.stat().st_mtime
                elif depth and e.is_dir() and not e.name.startswith(".") and e.name != "Her transcripciones":
                    yield from _scan(e.path, depth - 1)
    except OSError:
        return


def audios():
    """Audios de las carpetas de siempre y una subcarpeta adentro (no todo el disco: tiene que ser al instante)."""
    out = [x for d in WHERE for x in _scan(d, 1)]
    return [Path(p) for p, _ in sorted(out, key=lambda x: -x[1])]


def find(name):
    words = [w for w in re.findall(r"\w+", name.lower()) if len(w) > 1 and w not in ("el", "la", "los", "las", "de", "del", "audio", "un", "una")]
    if not words:
        return None
    hits = [p for p in audios() if all(w in p.stem.lower() for w in words)]
    return hits[0] if hits else None


def decode(path):
    """Audio de cualquier formato → mono 16 kHz float32 (el decodificador de faster-whisper choca con este PyAV)."""
    import av
    import numpy as np
    chunks = []
    res = av.AudioResampler(format="s16", layout="mono", rate=16000)
    with av.open(str(path)) as c:
        for frame in c.decode(audio=0):
            chunks += [f.to_ndarray().reshape(-1) for f in res.resample(frame)]
    chunks += [f.to_ndarray().reshape(-1) for f in res.resample(None)]
    if not chunks:
        raise ValueError("sin audio")
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def transcribe_file(path, model):
    t = time.perf_counter()
    segments, info = model.transcribe(decode(path), beam_size=1, vad_filter=True)
    text = " ".join(s.text.strip() for s in segments).strip()
    log.info(f"Transcripción de {path.name} ({info.duration:.0f} s de audio, {info.language}) en {time.perf_counter() - t:.1f} s")
    return text, info


def save(path, text):
    import fileops
    OUT.mkdir(parents=True, exist_ok=True)
    dest = fileops._free(OUT / f"{path.stem}.txt")
    dest.write_text(text + "\n", encoding="utf-8")
    return dest


def _work(path, model):
    try:
        text, info = transcribe_file(path, model)
        if not text:
            msg = f"Terminé con «{path.name}», pero no tiene voz que se entienda."
        else:
            dest = save(path, text)
            state["last"] = text
            lang = "" if info.language == "es" else f" (está en {info.language})"
            msg = (f"Listo «{path.name}»{lang}. Dice: {text}" if len(text) < 450 else
                   f"Listo «{path.name}»{lang}, {info.duration / 60:.0f} minutos. Arranca así: {text[:300]}… Lo guardé entero en Documentos, Her transcripciones.")
            log.info(f"Guardada en {dest}")
    except Exception as e:
        log.warning(f"No pude transcribir {path}: {e}")
        msg = f"No pude transcribir «{path.name}»: no reconozco ese formato o el archivo está roto."
    state["busy"] = None
    if _say:
        _say(msg)
    return msg


def handle(text):
    t = text.strip(" ¡¿")
    if COPY.match(t):
        if not state["last"]:
            return "Todavía no transcribí nada.", None
        import clip
        clip.write(state["last"])
        return "Copié la transcripción: pegala donde quieras.", None
    m = ASK.match(t)
    if not m:
        return None, None
    model = _model()
    if model is None:
        return "Whisper no está cargado todavía; probá en un ratito.", None
    if m.group("last"):   # "el último audio": un audio de verdad, no un video (por nombre sí se puede un video)
        path = next((p for p in audios() if p.suffix.lower() not in (".mp4", ".webm")), None)
    else:
        path = find(m.group("name"))
    if not path:
        return ("No encontré audios en Descargas, Escritorio, Documentos ni Música." if m.group("last") else
                f"No encontré un audio que se llame «{m.group('name')}». Probá con «transcribí el último audio»."), None
    if state["busy"]:
        return f"Estoy terminando «{state['busy']}»; cuando termine, te paso este.", None
    state["busy"] = path.name
    threading.Thread(target=_work, args=(path, model), daemon=True, name="audionotes").start()
    size = path.stat().st_size / 1e6
    return f"Transcribo «{path.name}»" + (", es largo: te aviso cuando termine." if size > 3 else "; ya te digo."), None
