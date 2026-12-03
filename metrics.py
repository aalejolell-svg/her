"""TRAER 42 (del Jarvis viejo, observability-pl07): métricas internas de Her.

Cuánto tarda cada etapa de un turno (whisper, datos, cerebro, voz, total), qué órdenes locales
se usan y cuántas fallas hubo por módulo. Todo en memoria, acotado y sin texto de lo que dijiste:
solo nombres de etapa, duraciones y conteos. Nada sale de la PC.
"¿qué tan rápido estás?", "tus métricas", "¿tuviste errores?" · GET 127.0.0.1:47812/metrics (JSON)."""
from collections import deque, Counter
import logging
import re
import threading
import time

WINDOW = 512          # duraciones recientes por serie (percentiles sobre esta ventana)
MAX_SERIES = 64       # tope de series; lo que sobra va a "otras"
MAX_ERRORS = 64

_start = time.time()
_lock = threading.Lock()
_series = {}          # nombre → deque de ms
_counts = Counter()   # nombre → veces (acumulado desde el arranque)
_errors = Counter()   # módulo → avisos/fallas (WARNING o peor en el log)


def record(name, ms):
    with _lock:
        if name not in _series and len(_series) >= MAX_SERIES:
            name = "otras"
        _series.setdefault(name, deque(maxlen=WINDOW)).append(float(ms))
        _counts[name] += 1


def count(name):
    with _lock:
        _counts[name] += 1


class _ErrorCounter(logging.Handler):
    """Cuenta los avisos y errores del log por módulo (sin guardar el mensaje)."""
    def __init__(self):
        super().__init__(logging.WARNING)

    def emit(self, rec):
        name = rec.name if rec.name != "root" else rec.module
        with _lock:
            if name not in _errors and len(_errors) >= MAX_ERRORS:
                name = "otros"
            _errors[name] += 1


def install():
    root = logging.getLogger()
    if not any(isinstance(h, _ErrorCounter) for h in root.handlers):
        root.addHandler(_ErrorCounter())


def _pct(sorted_ms, p):   # nearest-rank, como el viejo
    if not sorted_ms:
        return None
    k = max(1, -(-p * len(sorted_ms) // 100))
    return sorted_ms[int(k) - 1]


def snapshot():
    with _lock:
        ops = {}
        for name, d in _series.items():
            s = sorted(d)
            ops[name] = {"count": _counts[name], "p50": _pct(s, 50), "p95": _pct(s, 95), "p99": _pct(s, 99),
                         "max": s[-1] if s else None, "window": len(s)}
        only = {n: {"count": c} for n, c in _counts.items() if n not in _series}
        return {"schema_version": 1, "generated_at": time.time(), "uptime_s": round(time.time() - _start),
                "operations": {**ops, **only}, "errors": dict(_errors),
                "limits": {"window": WINDOW, "series": MAX_SERIES, "errors": MAX_ERRORS}}


def _s(ms):
    return f"{ms / 1000:.1f} s".replace(".", ",") if ms >= 1000 else f"{ms:.0f} milisegundos"


def _ago(sec):
    if sec < 120:
        return "un minuto"
    if sec < 3600:
        return f"{sec // 60} minutos"
    h = sec // 3600
    return "una hora" if h == 1 else f"{h} horas"


ASK = re.compile(r"\b(?:tus|las) m[eé]tricas\b|\bqu[eé] tan r[aá]pid[ao] (?:est[aá]s|and[aá]s|respond[eé]s|contest[aá]s)\b|"
                 r"\bcu[aá]nto tard[aá]s(?: en (?:contestar|responder))?\b|\bc[oó]mo (?:vienen|est[aá]n) tus tiempos\b", re.I)
ERR = re.compile(r"\btuviste (?:alg[uú]n )?(?:errores|error|fallas|problemas)\b|\bqu[eé] (?:errores|fallas) tuviste\b", re.I)
NAMES = {"whisper": "escucharte", "claude": "Claude", "qwen": "Qwen", "voz": "empezar a hablar"}


def speed_text():
    snap = snapshot()
    ops = snap["operations"]
    tot = ops.get("turno")
    if not tot or not tot.get("p50"):
        return f"Arranqué hace {_ago(snap['uptime_s'])} y todavía no tengo turnos medidos."
    parts = [f"Arranqué hace {_ago(snap['uptime_s'])} y llevo {tot['count']} turnos. "
             f"Desde que te callás hasta que hablo tardo {_s(tot['p50'])} de mediana; "
             f"el 95 % de las veces, menos de {_s(tot['p95'])}."]
    stages = [f"{NAMES[k]} {_s(ops[k]['p50'])}" for k in ("whisper", "claude", "qwen", "voz") if ops.get(k, {}).get("p50")]
    if stages:
        parts.append("Por etapa: " + ", ".join(stages) + ".")
    loc = ops.get("local")
    if loc and loc.get("count"):
        parts.append(f"{loc['count']} los resolví sola sin el cerebro.")
    parts.append(errors_text(snap, short=True))
    return " ".join(parts)


def errors_text(snap=None, short=False):
    errs = (snap or snapshot())["errors"]
    if not errs:
        return "Sin errores." if short else "No tuve ningún error desde que arranqué."
    total = sum(errs.values())
    top = ", ".join(f"{n} {c}" for n, c in Counter(errs).most_common(3))
    return f"Avisos o fallas: {total} ({top})." if short else \
        f"Tuve {total} {'aviso' if total == 1 else 'avisos o fallas'} desde que arranqué: {top}. El detalle está en her.log."


def handle(text):
    if ERR.search(text):
        return errors_text(), None
    if ASK.search(text):
        return speed_text(), None
    return None, None
