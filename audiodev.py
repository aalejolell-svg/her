"""Por dónde habla Her y por dónde te escucha (salida y micrófono propios, sin tocar el predeterminado de Windows).

- Por voz: "hablame por los auriculares", "pasate a los parlantes", "escuchame por el otro mic",
  "usá el micrófono del HyperX", "¿por dónde me hablás?", "¿qué micrófono usás?".
- Desde Ajustes del HUD: la lista real de Windows, con «Probar» para cada uno.
- Se guarda en her.db (screen.get/put): al reiniciar vuelve a lo que elegiste.
- Si se desconecta, pasa solo al predeterminado de Windows y avisa; si vuelve, lo retoma y avisa.
Usa DirectSound: nombres completos (los de MME vienen cortados a 31 letras) y convierte la frecuencia solo."""
import logging
import re
import threading
import time
import unicodedata

import sounddevice as sd

import screen

log = logging.getLogger("audiodev")

DEFAULT_OUT = "Controlador primario de sonido"            # DirectSound: sigue al predeterminado de Windows
DEFAULT_IN = "Controlador primario de captura de sonido"
LEGACY_MIC = ("hyperx", "solocast")   # antes de elegir nada, Her escuchaba por el HyperX
WATCH_S = 4

lock = threading.RLock()
restart = threading.Event()   # vad.py: cerrar y volver a abrir el micrófono (con PortAudio refrescado)
say = None                    # her.py: avisos ("se desconectaron los auriculares…")
gone = {"out": False, "in": False}   # lo elegido no está: se usa el predeterminado


def _plain(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def short(name):
    if not name:
        return "el predeterminado de Windows"
    name = re.sub(r"\s*\((?:NVIDIA )?High Definition Audio(?: Device)?\)", "", name)
    name = re.sub(r"^(?:Micr[oó]fono|Altavoces|Aud[ií]fono) (?:de los auriculares con micr[oó]fono )?\((?:\d+- )?(.+)\)$", r"\1", name)
    return name.strip()


def _ds():
    try:
        return next(i for i, h in enumerate(sd.query_hostapis()) if "DirectSound" in h["name"])
    except StopIteration:
        return None


def devices(kind):
    """Nombres reales (DirectSound) de salidas o micrófonos, sin los «primarios» (= predeterminado)."""
    api, ch = _ds(), ("max_output_channels" if kind == "out" else "max_input_channels")
    return [d["name"] for d in sd.query_devices() if d["hostapi"] == api and d[ch] > 0
            and d["name"] not in (DEFAULT_OUT, DEFAULT_IN)]


def chosen(kind):
    """Lo que elegiste ("" = predeterminado de Windows)."""
    v = screen.get("audio_" + kind, None)
    if v is None and kind == "in":   # nunca elegiste: el HyperX si está, como siempre
        v = next((d for d in devices("in") if any(k in _plain(d) for k in LEGACY_MIC)), "")
    return v or ""


def active(kind):
    """Nombre del dispositivo que se usa ahora ("" = predeterminado)."""
    name = chosen(kind)
    return "" if gone[kind] else name


_idx = {}


def index(kind):
    """Índice de sounddevice para abrir el stream (guardado hasta que algo cambie)."""
    if kind not in _idx:
        _idx[kind] = _find(kind)
    return _idx[kind]


def _find(kind):
    name = active(kind) or (DEFAULT_OUT if kind == "out" else DEFAULT_IN)
    api, ch = _ds(), ("max_output_channels" if kind == "out" else "max_input_channels")
    for i, d in enumerate(sd.query_devices()):
        if d["hostapi"] == api and d["name"] == name and d[ch] > 0:
            return i
    return None   # PortAudio no lo ve (se enchufó después): sounddevice usa el predeterminado


def choose(kind, name):
    """Elegir ("" = predeterminado). Devuelve el texto para decir."""
    with lock:
        screen.put("audio_" + kind, name)
        gone[kind] = False
        _idx.clear()
    log.info(f"Audio {kind}: {name or 'predeterminado'}")
    if kind == "in":
        restart.set()   # el mic se reabre con el nuevo (y recalibra el ruido)
    what = "Te hablo" if kind == "out" else "Te escucho"
    return f"Listo. {what} por {short(name)}."


def refresh():
    """Vuelve a leer la lista de Windows (lo enchufado después de arrancar). Solo con el mic cerrado
    y sin que Her esté hablando: PortAudio cierra todo lo abierto."""
    import speak
    with speak._speaking:
        sd._terminate()
        sd._initialize()
        _idx.clear()


# ── Desconexiones ──────────────────────────────────────────────────────────────────────
def present_names():
    """Lo que Windows tiene activo ahora (pycaw, siempre al día)."""
    from pycaw.pycaw import AudioUtilities as A
    return {d.FriendlyName for d in A.GetAllDevices() if str(d.state).endswith("Active")}


def check(present):
    """Compara lo elegido con lo que hay. Devuelve los avisos (y deja todo listo para usar)."""
    notes = []
    for kind, what in (("out", "Te hablo"), ("in", "Te escucho")):
        name = chosen(kind)
        if not name:
            continue
        here = name in present
        if not here and not gone[kind]:
            gone[kind] = True
            notes.append(f"Se desconectó {short(name)}. {what} por el predeterminado de Windows.")
        elif here and gone[kind]:
            gone[kind] = False
            notes.append(f"Volvió {short(name)}. {what} por ahí de nuevo.")
        else:
            continue
        _idx.clear()
        log.info(notes[-1])
        if kind == "in" or here:
            restart.set()   # reabre el mic y refresca la lista (para la salida que volvió)
    return notes


def watch():
    def loop():
        import comtypes
        comtypes.CoInitialize()
        while True:
            try:
                for n in check(present_names()):
                    if say:
                        say(n)
            except Exception as e:
                log.warning(f"No pude revisar los dispositivos ({e})")
            time.sleep(WATCH_S)
    threading.Thread(target=loop, daemon=True, name="audiodev").start()


# ── Probar ─────────────────────────────────────────────────────────────────────────────
def failed(kind):
    """El stream no abrió (se desenchufó recién): desde ahora, el predeterminado."""
    if chosen(kind) and not gone[kind]:
        gone[kind] = True
        _idx.clear()
        log.warning(f"{short(chosen(kind))} no responde: paso al predeterminado")
        return True
    return False


def test_in(name, seconds=2.0):
    """Graba un poco de ese micrófono y dice qué tan fuerte llega."""
    import numpy as np
    i = next((j for j, d in enumerate(sd.query_devices()) if d["hostapi"] == _ds() and d["name"] == (name or DEFAULT_IN)
              and d["max_input_channels"] > 0), None)
    if i is None:
        return False, "No lo encuentro: ¿está conectado?"
    rec = sd.rec(int(seconds * 16000), samplerate=16000, channels=1, device=i, dtype="float32", blocking=True)
    peak = 20 * np.log10(max(float(np.abs(rec).max()), 1e-6))
    if peak < -60:
        return True, f"Llega silencio ({peak:.0f} dB): ¿está muteado?"
    return True, f"Te escucha: pico {peak:.0f} dB{' (hablá cerca para probar)' if peak < -35 else ''}."


# ── Voz ────────────────────────────────────────────────────────────────────────────────
HEADSET = ("auricular", "headset", "headphone", "audifono", "jbl", "quantum", "vincha")
SPEAKERS = ("parlante", "altavoz", "altavoces", "bafle", "monitor")
SAY_OUT = re.compile(r"\b(?:habl[aá]me|hablame|habl[aá]|contest[aá]me|pas[aá]te|cambi[aá]te|us[aá]|sal[ií])\s+"
                     r"(?:(?:por|a|en|con|desde)\s+)(?:los |las |el |la )?(?P<to>.+?)[.!?]*$", re.I)
SAY_IN = re.compile(r"\b(?:escuch[aá]me|o[ií]me|us[aá]|cambi[aá]|pas[aá]te)\s+(?:(?:por|a|con|desde|al)\s+)?(?:el |la |los )?"
                    r"(?P<to>(?:otro |otra )?(?:mic|micro|micr[oó]fono)\b.*?)[.!?]*$|\bescuch[aá]me\s+por\s+(?:el |la |los )?(?P<to2>.+?)[.!?]*$", re.I)
ASK_OUT = re.compile(r"\bpor d[oó]nde (?:me )?(?:habl[aá]s|sal[eí]s|est[aá]s hablando)\b", re.I)
ASK_IN = re.compile(r"\bqu[eé] micr[oó]fono (?:us[aá]s|est[aá]s usando|ten[eé]s)\b|\bpor d[oó]nde me (?:escuch[aá]s|o[ií]s)\b", re.I)


def match(words, kind):
    """Dispositivo que nombra `words`: (nombre, dudas)."""
    w = _plain(words)
    devs = devices(kind)
    if re.search(r"\b(?:predeterminad[oa]|normal|de windows|el de siempre)\b", w):
        return "", []
    if kind == "in" and re.search(r"\botr[oa]\b", w):
        others = [d for d in devs if d != active("in")]
        return (others[0], []) if len(others) == 1 else (None, others)
    if any(k in w for k in HEADSET) and kind == "out":
        hits = [d for d in devs if any(k in _plain(d) for k in HEADSET[3:])]   # JBL / Quantum
        hits = [d for d in hits if "game" in _plain(d)] or hits   # el Game suena mejor que el Chat
        return (hits[0], []) if len(hits) == 1 else (None, hits)
    if any(k in w for k in SPEAKERS) and kind == "out":
        hits = [d for d in devs if not any(k in _plain(d) for k in HEADSET[3:] + ("digital",))]
        return (hits[0], []) if len(hits) == 1 else (None, hits)
    keys = [k for k in re.findall(r"\w{2,}", w) if k not in {"mic", "micro", "microfono", "por", "del", "de", "los", "las"}]
    scored = sorted(((sum(1 for k in keys if k in _plain(d)), d) for d in devs), key=lambda x: -x[0])
    if not scored or scored[0][0] == 0:
        return None, []
    best = [d for s, d in scored if s == scored[0][0]]
    return (best[0], []) if len(best) == 1 else (None, best)


def handle(text):
    t = text.strip(" ¡¿")
    if ASK_OUT.search(t):
        return f"Te hablo por {short(active('out'))}.", None
    if ASK_IN.search(t):
        return f"Te escucho por {short(active('in'))}.", None
    m = SAY_IN.search(t)
    kind = "in" if m else None
    if not m and (m := SAY_OUT.search(t)):
        kind = "out"
    if not m:
        return None, None
    words = m.group("to") or (m.groupdict().get("to2") or "")
    dev, doubt = match(words, kind)
    if doubt:
        return "¿Cuál? " + ", ".join(short(d) for d in doubt[:4]) + ".", None
    if dev is None:
        return None, None   # "usá el tono de siempre" no es un dispositivo
    if dev == active(kind) and not gone[kind]:
        return f"Ya {'te hablo' if kind == 'out' else 'te escucho'} por {short(dev)}.", None
    return choose(kind, dev), None
