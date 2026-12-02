"""Función 30: detectar tu ánimo por la voz (ritmo, tono, volumen, cortes) y adaptarse.
De cada frase se mide, en la PC y en milisegundos: sílabas por segundo, volumen, tono (F0) y su
variación, y las pausas en el medio. Se compara con tu forma habitual de hablar (que Her va
aprendiendo frase a frase y guarda en her.db), y si algo se aparta claramente, el cerebro recibe una
pista: «hablás más bajo y lento que de costumbre: puede que estés cansado o bajoneado; tranqui y suave».
El audio no se guarda ni sale de la PC: solo los números de tu voz habitual."""
import json
import logging
import re

import numpy as np

import chats

log = logging.getLogger("prosody")

RATE = 16000
FRAME = 480            # 30 ms
WARMUP = 8             # frases para aprender tu voz habitual antes de opinar
ALPHA = 0.08           # cuánto pesa cada frase nueva en tu voz habitual
MIN_SPEECH_S = 1.0     # frases más cortas ("sí", "dale") no alcanzan para leer el ánimo
VOWELS = re.compile(r"[aeiouáéíóúü]+", re.I)


def _db():
    con = chats._db()
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    return con


def _load():
    with _db() as con:
        row = con.execute("SELECT value FROM settings WHERE key = 'voice_baseline'").fetchone()
    return json.loads(row[0]) if row else {"n": 0}


def _save(base):
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('voice_baseline', ?)", (json.dumps(base),))


def _pitch(frame):
    """F0 por autocorrelación (75–400 Hz), o None si el cuadro no es voz con tono."""
    f = frame - frame.mean()
    spec = np.fft.rfft(f, 2 * len(f))
    ac = np.fft.irfft(spec * np.conj(spec))[:len(f)]
    if ac[0] <= 0:
        return None
    lo, hi = RATE // 400, RATE // 75
    lag = lo + int(np.argmax(ac[lo:hi]))
    return RATE / lag if ac[lag] / ac[0] > 0.45 else None


def features(audio, text):
    """Números de esta frase, o None si es muy corta."""
    n = len(audio) // FRAME
    frames = audio[:n * FRAME].reshape(n, FRAME)
    db = 20 * np.log10(np.maximum(np.sqrt((frames ** 2).mean(1)), 1e-6))
    voiced = db > max(np.percentile(db, 90) - 25, -60)
    idx = np.flatnonzero(voiced)
    if len(idx) * FRAME / RATE < MIN_SPEECH_S:
        return None
    span = frames[idx[0]:idx[-1] + 1]
    inside = voiced[idx[0]:idx[-1] + 1]
    # pausas internas de más de 250 ms
    pauses, run = 0, 0
    for v in inside:
        run = 0 if v else run + 1
        if run == 9:
            pauses += 1
    pitches = [p for p in (_pitch(f) for f in span[inside][::2]) if p]
    speech_s = len(span) * FRAME / RATE
    return {
        "rate": len(VOWELS.findall(text)) / speech_s,          # sílabas por segundo (aprox.)
        "loud": float(np.median(db[voiced])),
        "pitch": float(np.median(pitches)) if pitches else None,
        "spread": float(np.std(12 * np.log2(np.array(pitches) / np.median(pitches)))) if len(pitches) > 5 else None,
        "pauses": pauses / speech_s,
    }


def _update(base, f):
    for k, v in f.items():
        if v is None:
            continue
        if k not in base:
            base[k] = [v, 0.0]   # media, varianza
            continue
        mean, var = base[k]
        d = v - mean
        a = ALPHA if base["n"] >= WARMUP else 1 / (base["n"] + 1)
        base[k] = [mean + a * d, (1 - a) * (var + a * d * d)]
    base["n"] += 1


def _z(base, f, k):
    if f.get(k) is None or k not in base:
        return 0.0
    mean, var = base[k]
    floor = {"rate": 0.8, "loud": 2.5, "pitch": 12.0, "spread": 0.6, "pauses": 0.15}[k]   # para no exagerar
    return (f[k] - mean) / max(np.sqrt(var), floor)


def read(audio, text):
    """Pista para el cerebro sobre cómo sonás ahora ("" si sonás como siempre). Aprende tu voz de paso."""
    try:
        f = features(audio, text)
        if not f:
            return ""
        base = _load()
        hint = _describe(base, f) if base["n"] >= WARMUP else ""
        _update(base, f)
        _save(base)
        log.info(f"Voz: {', '.join(f'{k} {v:.1f}' for k, v in f.items() if v is not None)} -> {hint or 'como siempre'}")
        return hint
    except Exception as e:
        log.warning(f"No pude leer la voz ({e})")
        return ""


def _describe(base, f):
    z = {k: _z(base, f, k) for k in ("rate", "loud", "pitch", "spread", "pauses")}
    low, flat = z["loud"] < -1.5 or z["pitch"] < -1.5, z["spread"] < -1.3
    slow, fast = z["rate"] < -2, z["rate"] > 2
    if (low or flat) and (slow or z["pauses"] > 1.5):
        mood, how = "más bajo, lento y apagado que de costumbre: puede que esté cansado o bajoneado", \
            "hablale suave y con calma, sin euforia"
    elif fast and (z["loud"] > 1.5 or z["pitch"] > 1.5):
        mood, how = "más rápido y fuerte que de costumbre: puede que esté entusiasmado o acelerado", \
            "acompañá su energía, pero si suena estresado, bajá un cambio"
    elif z["pauses"] > 2 and not fast:
        mood, how = "con más pausas y cortes que de costumbre: puede que esté dudando o que le cueste decirlo", \
            "dale tiempo, no lo apures y preguntá con tacto"
    elif fast:
        mood, how = "más rápido que de costumbre: puede que esté apurado", "respondé corto y al grano"
    elif slow or z["loud"] < -2:
        mood, how = "más lento o bajo que de costumbre: puede que esté cansado", "hablale tranquila"
    else:
        return ""
    return f"[Voz de ale: habla {mood} (no se lo digas así; {how}).]"
