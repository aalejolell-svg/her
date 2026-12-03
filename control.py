"""TRAER 43 (del Jarvis viejo: prefs.*, policy.* y tool.*): los paneles «Comandos» y «Ajustes» del HUD.

- Comandos (tool.list / tool.try): lo que Her hace sola, con un ejemplo. «Probar» solo corre los de
  solo lectura (los que cambian algo se piden por voz, con su confirmación).
- Permisos (policy.list / policy.set): para lo que Her pregunta antes de hacer, elegís Preguntar,
  Permitir (lo hace sin preguntar) o Prohibir (no lo hace). Apagar, forzar cierres, casa limpia y
  olvidar recuerdos nunca se saltean la pregunta: se pueden prohibir, no permitir.
- Preferencias (prefs.get / prefs.set): cómo te llama, ciudad del clima y nivel de razonamiento
  (Rápido = Haiku, el de siempre; Equilibrado = Sonnet; Profundo = Opus: tardan más).
Todo queda en her.db (settings)."""
import json
import logging
import sqlite3
import sys
import threading
from pathlib import Path

log = logging.getLogger("control")
DB = Path(__file__).with_name("her.db")

# módulo → (categoría, nombre, ejemplo, riesgo). R0 = solo mira o charla; se puede «Probar» desde el panel.
TOOLS = {
    "stop": ("Control", "Parar todo", "pará todo", "R1"),
    "wake": ("Control", "Palabra de activación", "¿te tengo que llamar por tu nombre?", "R0"),
    "presence": ("Control", "Despedida y no molestar", "no molestes", "R1"),
    "metrics": ("Her", "Métricas internas", "¿qué tan rápido estás?", "R0"),
    "selfdesc": ("Her", "Quién es y qué hace", "¿qué podés hacer?", "R0"),
    "privacy": ("Her", "Privacidad", "esto es privado", "R1"),
    "honest": ("Her", "Charla honesta", "charla honesta", "R1"),
    "sarcasm": ("Her", "Nivel de sarcasmo", "¿cuánto sarcasmo tenés?", "R0"),
    "initiative": ("Her", "Iniciativa", "iniciativa normal", "R1"),
    "tone": ("Her", "Tono y susurro", "hablá bajito", "R1"),
    "screen": ("Pantalla", "Órdenes de pantalla", "ocultá los subtítulos", "R1"),
    "memory": ("Memoria", "Recuerdos", "¿qué sabés de mí?", "R0"),
    "memctl": ("Memoria", "Control de la memoria", "no guardes nada", "R1"),
    "journal": ("Memoria", "Bitácora", "¿qué hicimos ayer?", "R0"),
    "phrases": ("Memoria", "Frases y chistes", "contame un chiste", "R0"),
    "study": ("Estudio", "Tarjetas de estudio", "¿cómo voy con las tarjetas?", "R0"),
    "todos": ("Agenda", "Pendientes", "¿qué hago primero?", "R0"),
    "reminders": ("Agenda", "Alarmas y recordatorios", "¿qué tengo programado?", "R0"),
    "routines": ("Agenda", "Rutinas", "¿qué rutinas tengo?", "R0"),
    "missions": ("Agenda", "Misiones de Claude Code", "¿cómo van las misiones?", "R0"),
    "news": ("Info", "Noticias", "¿qué noticias hay?", "R0"),
    "explain": ("Info", "Explicar errores", "explicame esto", "R0"),
    "sysinfo": ("PC", "Estado de la compu", "¿cómo está la compu?", "R0"),
    "cooling": ("PC", "Ventiladores", "¿cómo están los ventiladores?", "R0"),
    "pcinfo": ("PC", "Equipo y espacio", "¿cuánto espacio me queda?", "R0"),
    "perf": ("PC", "Historial de rendimiento", "¿cómo anduvo la compu hoy?", "R0"),
    "health": ("PC", "Diagnóstico", "¿cómo está el antivirus?", "R0"),
    "procs": ("PC", "Procesos", "¿qué está consumiendo?", "R0"),
    "startup": ("PC", "Inicio de Windows", "¿qué arranca con Windows?", "R0"),
    "displays": ("PC", "Monitores", "¿qué monitores tengo?", "R0"),
    "power": ("PC", "Apagar y bloquear", "bloqueá la compu", "R3"),
    "nightly": ("PC", "Madrugada y casa limpia", "protocolo casa limpia", "R3"),
    "rgb": ("PC", "Luces RGB", "luces en azul", "R1"),
    "audioout": ("Sonido", "Salida de audio", "¿por dónde sale el sonido?", "R0"),
    "media": ("Sonido", "Volumen y música", "¿qué está sonando?", "R0"),
    "youtube": ("Sonido", "YouTube", "poné lofi en YouTube", "R1"),
    "clip": ("Escritorio", "Portapapeles", "¿qué copié?", "R0"),
    "notify": ("Escritorio", "Notificaciones", "¿tengo notificaciones?", "R0"),
    "apps": ("Escritorio", "Abrir y cerrar programas", "abrí la calculadora", "R1"),
    "winmove": ("Escritorio", "Ventanas entre monitores", "mandá Chrome al otro monitor", "R1"),
    "keys": ("Escritorio", "Teclado y mouse", "escribí: hola", "R2"),
    "shot": ("Escritorio", "Captura de pantalla", "sacá una captura", "R1"),
    "files": ("Archivos", "Buscar y abrir archivos", "buscá el archivo presupuesto", "R0"),
    "fileops": ("Archivos", "Notas y mover archivos", "leeme mis notas", "R0"),
    "tidy": ("Archivos", "Ordenar carpetas", "ordená Descargas", "R1"),
    "ajedrez": ("Juegos", "Ajedrez", "juguemos al ajedrez", "R1"),
}

# Lo que Her pregunta antes de hacer (confirm.ask): módulo → (nombre, riesgo, se puede «Permitir»)
RULES = {
    "apps": ("Cerrar programas", "R1", True),
    "tidy": ("Ordenar carpetas en subcarpetas", "R1", True),
    "routines": ("Borrar una rutina", "R1", True),
    "reminders": ("Borrar todo lo programado", "R1", True),
    "fileops": ("Mover archivos", "R2", True),
    "displays": ("Cambiar resolución y Hz de un monitor", "R2", True),
    "startup": ("Cambiar qué arranca con Windows", "R2", True),
    "missions": ("Mandar misiones a Claude Code (usa cuota)", "R2", True),
    "memory": ("Olvidar recuerdos", "R2", False),
    "procs": ("Forzar el cierre de un programa", "R3", False),
    "power": ("Apagar, reiniciar, suspender o bloquear", "R3", False),
    "nightly": ("Protocolo casa limpia", "R3", False),
}
LOCKED_WHY = "siempre pregunta; se puede prohibir"

LEVELS = {"low": "haiku", "medium": "sonnet", "high": "opus"}
PREF_KEYS = ("address_as", "weather_city", "reasoning_level", "presence_display_id")

_cache = {}
try_hook = None    # her.py: texto → respuesta, sin decirla
brain = None       # her.py: el Brain, para cambiar de modelo


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    return con


def _get(key, default=None):
    with _db() as con:
        row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def _put(key, value):
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, json.dumps(value)))


# ── Permisos ───────────────────────────────────────────────────────────────────────────
def decision(module):
    if module not in RULES:
        return "ask"
    d = _get("policy_" + module, "ask")
    return "ask" if d == "allow" and not RULES[module][2] else d


def caller_module(depth=2):
    """De qué módulo viene la llamada a confirm.ask."""
    return sys._getframe(depth).f_globals.get("__name__", "")


def _rule(module):
    label, risk, can_allow = RULES[module]
    r = {"action_type": module, "label": label, "risk": risk, "decision": decision(module)}
    if not can_allow:
        r["locked_reason"] = LOCKED_WHY
    return r


# ── Preferencias ───────────────────────────────────────────────────────────────────────
def prefs():
    return {"address_as": _get("pref_address_as"), "weather_city": _get("pref_weather_city"),
            "reasoning_level": _get("pref_reasoning_level", "low"), "presence_display_id": None}


def address_hint():
    """Para el mensaje al cerebro: cómo llamarte (si lo elegiste en Ajustes)."""
    if "address_as" not in _cache:
        _cache["address_as"] = _get("pref_address_as")
    name = _cache["address_as"]
    return f"\n[Llamalo «{name}».]" if name else ""


def apply_saved():
    """Al arrancar: ciudad del clima y nivel de razonamiento guardados."""
    city = _get("pref_weather_city")
    if city:
        _set_city(city, check=False)
    lvl = _get("pref_reasoning_level", "low")
    if lvl != "low":
        _set_level(lvl)


def _set_city(city, check=True):
    import world
    place = world.place_of(city) if check else _get("pref_weather_place")
    if not place:
        raise ValueError(f"No encontré la ciudad {city}.")
    world.CITY, world.HOME = city, {"name": place.get("name", city), "latitude": place["latitude"], "longitude": place["longitude"]}
    world.place_of.cache_clear()
    if check:
        _put("pref_weather_place", world.HOME)


def _set_level(level):
    import brain as b
    model = LEVELS[level]
    if b.CLAUDE_MODEL == model:
        return
    b.CLAUDE_MODEL = model
    if brain is not None and getattr(brain, "claude", None) is not None:
        brain.claude.terminate()   # en el próximo turno se reinicia con el modelo nuevo (con la memoria del arranque)
    log.info(f"Razonamiento: {level} ({model})")


def set_prefs(change):
    for key, value in change.items():
        if key not in PREF_KEYS:
            raise ValueError(f"preferencia desconocida: {key}")
        if key == "presence_display_id":
            raise ValueError("El núcleo vive en el monitor izquierdo: se cambia en ui.py.")
        if isinstance(value, str):
            value = value.strip()[:60] or None
        if key == "reasoning_level":
            if value not in LEVELS:
                raise ValueError("Nivel inválido.")
            _set_level(value)
        if key == "weather_city":
            if value:
                _set_city(value)
            else:
                import world, importlib
                importlib.reload(world)   # vuelve a Caballito
        _put("pref_" + key, value)
        _cache.pop(key, None)
    return prefs()


# ── Pedidos del HUD ────────────────────────────────────────────────────────────────────
class Refused(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _try(tool_id):
    if tool_id not in TOOLS:
        raise Refused("bad_payload", "No conozco esa herramienta.")
    example, risk = TOOLS[tool_id][2], TOOLS[tool_id][3]
    if risk != "R0":
        return {"ok": False, "summary": None, "error": {"message": f"Esto cambia algo: pedíselo por voz («{example}»)."}}
    if try_hook is None:
        raise Refused("not_connected", "Her no está corriendo.")
    answer = try_hook(example)
    if not answer:
        return {"ok": False, "summary": None, "error": {"message": f"«{example}» no lo resolvió sola."}}
    return {"ok": True, "summary": answer}


def request(kind, payload):
    """Atiende un pedido del HUD: devuelve el resultado o levanta Refused."""
    payload = payload if isinstance(payload, dict) else {}
    if kind == "tool.list":
        return {"tools": [{"id": m, "category": c, "label": l, "description": f"Por voz: «{e}».",
                           "status": "available", "risk": r, "example": e} for m, (c, l, e, r) in TOOLS.items()]}
    if kind == "tool.try":
        return _try(str(payload.get("tool_id", "")))
    if kind == "policy.list":
        return {"rules": [_rule(m) for m in RULES]}
    if kind == "policy.set":
        m, d = payload.get("action_type"), payload.get("decision")
        if m not in RULES or d not in ("allow", "ask", "deny"):
            raise Refused("bad_payload", "Pedido mal formado.")
        if d == "allow" and not RULES[m][2]:
            raise Refused("always_asks", "Esto siempre pregunta antes: se puede prohibir, no saltear la pregunta.")
        _put("policy_" + m, d)
        log.info(f"Permiso: {m} = {d}")
        return _rule(m)
    if kind == "prefs.get":
        return prefs()
    if kind == "prefs.set":
        try:
            return set_prefs(payload)
        except ValueError as e:
            raise Refused("invalid", str(e))
    raise Refused("not_implemented", "Her todavía no atiende este pedido.")


def run_later(after, delay=3.0):
    """Para lo permitido sin preguntar que dejaba algo para después de hablar."""
    threading.Timer(delay, after).start()
