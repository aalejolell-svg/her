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
import time
from pathlib import Path

log = logging.getLogger("control")
DB = Path(__file__).with_name("her.db")

# módulo → (categoría, nombre, ejemplo, riesgo). R0 = solo mira o charla; se puede «Probar» desde el panel.
TOOLS = {
    "stop": ("Control", "Parar todo", "pará todo", "R1"),
    "wake": ("Control", "Palabra de activación", "¿te tengo que llamar por tu nombre?", "R0"),
    "presence": ("Control", "Despedida y no molestar", "no molestes", "R1"),
    "style": ("Her", "Cómo hablarte (lo que le pediste)", "¿qué aprendiste de cómo hablarme?", "R0"),
    "recovery": ("Her", "Qué falló y reintentar", "¿qué falló?", "R0"),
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
    "decide": ("Agenda", "Ayuda para decidir", "¿qué había decidido sobre el viaje?", "R0"),
    "languages": ("Estudio", "Práctica de idiomas", "practiquemos inglés", "R0"),
    "notes": ("Estudio", "Apuntes por materia", "¿de qué materias tengo apuntes?", "R0"),
    "studyplan": ("Estudio", "Plan de estudio", "¿qué estudio hoy?", "R0"),
    "exams": ("Estudio", "Pruebas y simulacros", "¿cómo me fue en las pruebas?", "R0"),
    "tutor": ("Estudio", "Clases, ejercicios y corrección", "terminamos la clase", "R0"),
    "study": ("Estudio", "Tarjetas de estudio", "¿cómo vengo con inglés?", "R0"),
    "todos": ("Agenda", "Pendientes", "¿qué hago primero?", "R0"),
    "backup": ("Memoria", "Respaldo", "¿cuándo fue el último respaldo?", "R0"),
    "conditions": ("Agenda", "Avisos condicionales", "¿qué avisos tengo?", "R0"),
    "companion": ("Agenda", "Acompañamiento (estudio, trabajo, entreno)", "¿cuánto llevo?", "R0"),
    "week": ("Agenda", "Plan y balance de la semana", "¿cómo vengo esta semana?", "R0"),
    "audionotes": ("Archivos", "Transcribir audios", "transcribí el último audio", "R0"),
    "profiles": ("Sistema", "Perfiles: modo invitado", "modo invitado", "R1"),
    "core": ("HUD", "Formas del núcleo: forma, cara, alerta, baile", "mostrame tus formas", "R0"),
    "holo": ("HUD", "Hologramas 3D, mapas conceptuales y quiz", "mostrame un holograma de Saturno", "R0"),
    "sandbox": ("Sistema", "Caja para correr scripts", "¿cómo corrés los scripts?", "R0"),
    "checks": ("Sistema", "Comprobar y deshacer lo último", "deshacé lo último", "R1"),
    "safemode": ("Sistema", "Modo seguro", "modo seguro", "R0"),
    "audit": ("Sistema", "Informe de auditoría", "armame el informe de auditoría", "R0"),
    "guard": ("Sistema", "Órdenes escondidas en textos de afuera", "¿intentaron engañarte?", "R0"),
    "autonomy": ("Sistema", "Qué hice sola y modo supervisado", "¿qué hiciste sin preguntarme?", "R0"),
    "boot": ("Sistema", "Arranque y apagados", "¿por qué se apagó la compu?", "R0"),
    "storage": ("Sistema", "Qué ocupa lugar (solo mira)", "¿qué ocupa lugar?", "R0"),
    "calevents": ("Organización", "Agregar eventos al calendario", "agendá el dentista el jueves a las 15", "R0"),
    "emailer": ("Comunicación", "Redactar mails (no los manda)", "mandale un mail a Juan diciendo que llego tarde", "R0"),
    "scripts": ("Archivos", "Escribir, correr y revisar scripts", "escribime un script que cuente palabras", "R1"),
    "versions": ("Archivos", "Versiones de proyectos", "¿qué versiones tengo de la tesis?", "R0"),
    "office": ("Archivos", "Documentos, presentaciones y planillas", "armame una planilla de gastos del mes", "R0"),
    "classes": ("Estudio", "Horario de clases", "¿qué clases tengo hoy?", "R0"),
    "mediasort": ("Archivos", "Ordenar fotos, videos y música", "ordená mis fotos", "R1"),
    "research": ("Internet", "Investigar en la web con fuentes", "investigá cuándo es el próximo eclipse", "R0"),
    "troubleshoot": ("Charla", "Resolver problemas paso a paso", "no me anda el wifi", "R0"),
    "verify": ("Charla", "Verificar y corregirse", "¿estás segura?", "R0"),
    "planrun": ("Agenda", "Seguir un plan paso a paso", "¿cuál es el próximo paso?", "R0"),
    "breakdown": ("Agenda", "Dividir objetivos en pasos", "¿por dónde arranco con la mudanza?", "R0"),
    "creative": ("Charla", "Poemas, cuentos e ideas", "escribime un haiku de otoño", "R0"),
    "permissions": ("Sistema", "Permisos por voz", "¿qué podés hacer sin preguntarme?", "R0"),
    "security": ("Sistema", "Seguridad (Defender y firewall)", "¿la compu está segura?", "R0"),
    "activities": ("Agenda", "Ideas de qué hacer", "estoy aburrido", "R0"),
    "trips": ("Agenda", "Viajes y valija", "¿cuánto falta para el viaje?", "R0"),
    "meetings": ("Agenda", "Reuniones", "¿qué reuniones tengo?", "R0"),
    "messages": ("Agenda", "Borradores de mensajes", "leeme el borrador", "R0"),
    "people": ("Memoria", "Personas y cumpleaños", "¿qué cumpleaños hay este mes?", "R0"),
    "projects": ("Agenda", "Proyectos", "¿qué proyectos tengo?", "R0"),
    "promises": ("Agenda", "Compromisos", "¿qué compromisos tengo?", "R0"),
    "habits": ("Agenda", "Hábitos y rachas", "¿cómo vengo con mis hábitos?", "R0"),
    "goals": ("Agenda", "Objetivos", "¿cómo voy con mis objetivos?", "R0"),
    "lists": ("Agenda", "Listas y compras", "¿qué hay en la lista de compras?", "R0"),
    "commands": ("Control", "Historial, repetir, favoritos y alias", "historial de comandos", "R0"),
    "reminders": ("Agenda", "Alarmas y recordatorios", "¿qué tengo programado?", "R0"),
    "routines": ("Agenda", "Rutinas", "¿qué rutinas tengo?", "R0"),
    "missions": ("Agenda", "Misiones de Claude Code", "¿cómo van las misiones?", "R0"),
    "algebra": ("Info", "Álgebra", "resolvé 2x más 3 igual a 7", "R0"),
    "calc": ("Info", "Cuentas y estadística", "¿cuánto es 15 por 23?", "R0"),
    "news": ("Info", "Noticias", "¿qué noticias hay?", "R0"),
    "explain": ("Info", "Explicar errores", "explicame esto", "R0"),
    "sysinfo": ("PC", "Estado de la compu", "¿cómo está la compu?", "R0"),
    "cooling": ("PC", "Ventiladores", "¿cómo están los ventiladores?", "R0"),
    "pcinfo": ("PC", "Equipo y espacio", "¿cuánto espacio me queda?", "R0"),
    "activity": ("PC", "Registro de actividad", "¿en qué estuve hoy?", "R0"),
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
    "editfiles": ("Archivos", "Editar archivos de texto", "agregá al archivo ideas: probar pan casero", "R1"),
    "desktop": ("Escritorio", "Escritorios virtuales", "¿qué hay en el escritorio?", "R0"),
    "contextual": ("Escritorio", "Comandos según la app activa", "¿qué te puedo decir acá?", "R1"),
    "makefiles": ("Archivos", "Crear archivos y carpetas", "creá una nota en el escritorio que diga: hola", "R1"),
    "fileops": ("Archivos", "Notas y mover archivos", "leeme mis notas", "R0"),
    "tidy": ("Archivos", "Ordenar carpetas", "ordená Descargas", "R1"),
    "ajedrez": ("Juegos", "Ajedrez", "juguemos al ajedrez", "R1"),
}

# Lo que Her pregunta antes de hacer (confirm.ask): módulo → (nombre, riesgo, se puede «Permitir»)
RULES = {
    "editfiles": ("Editar archivos de texto", "R1", True),
    "apps": ("Cerrar programas", "R1", True),
    "tidy": ("Ordenar carpetas en subcarpetas", "R1", True),
    "routines": ("Borrar una rutina", "R1", True),
    "lists": ("Vaciar o borrar una lista", "R1", True),
    "goals": ("Sacar un objetivo", "R1", True),
    "habits": ("Dejar un hábito", "R1", True),
    "reminders": ("Borrar todo lo programado", "R1", True),
    "fileops": ("Mover archivos", "R2", True),
    "displays": ("Cambiar resolución y Hz de un monitor", "R2", True),
    "startup": ("Cambiar qué arranca con Windows", "R2", True),
    "missions": ("Mandar misiones a Claude Code (usa cuota)", "R2", True),
    "memory": ("Olvidar recuerdos", "R2", False),
    "backup": ("Volver a un respaldo", "R2", False),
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


_fast = {}   # clave → (valor, cuándo): para lo que se consulta por cada handler en cada frase (modo seguro, invitado)


def fast_get(key, default=None, ttl=1.0):
    """Como _get, pero con un caché de `ttl` segundos (y _put lo actualiza al instante)."""
    hit = _fast.get(key)
    if hit and time.monotonic() - hit[1] < ttl:
        return hit[0]
    value = _get(key, default)
    _fast[key] = (value, time.monotonic())
    return value


def _get(key, default=None):
    with _db() as con:
        row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def _put(key, value):
    _fast.pop(key, None)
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
    """Al arrancar: ciudad del clima, nivel de razonamiento y voz guardados."""
    apply_voice()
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
    if kind == "her.settings":
        return her_settings()
    if kind == "her.set":
        return her_set(str(payload.get("key", "")), payload.get("value"))
    if kind == "audio.test":
        return audio_test("in" if payload.get("kind") == "in" else "out", str(payload.get("id") or ""))
    if kind == "prefs.set":
        try:
            return set_prefs(payload)
        except ValueError as e:
            raise Refused("invalid", str(e))
    raise Refused("not_implemented", "Her todavía no atiende este pedido.")


def run_later(after, delay=3.0):
    """Para lo permitido sin preguntar que dejaba algo para después de hablar."""
    threading.Timer(delay, after).start()


# ── Puerto local: el HUD corre en otro proceso (ui.py) y le reenvía acá los pedidos ─────
PORT = 47817


def serve():
    """En her.py: atiende /request y /metrics que hud_server.py (proceso de la pantalla) reenvía."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _json(self, out):
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/metrics":
                import metrics
                return self._json(metrics.snapshot())
            self.send_error(404)

        def do_POST(self):
            if self.path != "/request":
                return self.send_error(404)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except ValueError:
                body = {}
            self._json(answer(str(body.get("type", "")), body.get("payload")))

    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()


def answer(kind, payload):
    try:
        return {"ok": True, "result": request(kind, payload)}
    except Refused as e:
        return {"ok": False, "code": e.code, "message": str(e)}
    except Exception as e:
        log.warning(f"{kind} falló ({e})")
        return {"ok": False, "code": "internal", "message": f"Falló: {e}"}


def forward(method, path, body=None):
    """En ui.py: reenvía a her.py. Devuelve (status, bytes)."""
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=body, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except OSError:
        if path == "/request":
            return 200, json.dumps({"ok": False, "code": "not_connected", "message": "Her no está corriendo."}).encode()
        return 503, b"{}"


# ── Ajustes de Her (panel Ajustes, secciones generadas acá) ─────────────────────────────
VOICES = [("ef_dora", "Dora"), ("em_alex", "Alex"), ("em_santa", "Santa")]
INITIATIVE = [("apagada", "Apagada"), ("baja", "Baja"), ("normal", "Normal"), ("alta", "Alta")]


def _devs(kind):
    import audiodev
    cur = audiodev.chosen(kind)
    opts = [{"id": "", "label": "Predeterminado de Windows"}] + [{"id": d, "label": audiodev.short(d), "full": d} for d in audiodev.devices(kind)]
    if cur and cur not in audiodev.devices(kind):
        opts.append({"id": cur, "label": audiodev.short(cur), "full": cur, "missing": True})
    return {"options": opts, "value": cur, "gone": audiodev.gone[kind]}


def her_settings():
    import speak, sarcasm, initiative, wake, privacy, chats, screen
    return {"sections": [
        {"title": "Audio", "items": [
            {"key": "audio_out", "kind": "device", "label": "Salida de Her", "hint": "Por dónde te habla (no cambia la de Windows)", **_devs("out")},
            {"key": "audio_in", "kind": "device", "label": "Micrófono", "hint": "Por dónde te escucha (recalibra el ruido al cambiar)", **_devs("in")},
            {"key": "gain", "kind": "range", "label": "Volumen de Her", "hint": "Aparte del volumen de Windows", "min": 0.3, "max": 1.5, "step": 0.05, "value": speak.GAIN, "unit": "%"},
        ]},
        {"title": "Voz", "items": [
            {"key": "voice", "kind": "seg", "label": "Voz", "hint": "Kokoro, en tu PC", "options": VOICES, "value": speak.VOICE},
            {"key": "speed", "kind": "range", "label": "Velocidad", "hint": "De noche igual habla un poco más lento", "min": 0.8, "max": 1.3, "step": 0.05, "value": speak.SPEED, "unit": "x"},
        ]},
        {"title": "Personalidad", "items": [
            {"key": "sarcasm", "kind": "range", "label": "Sarcasmo", "hint": "0 = nada, 100 = a full", "min": 0, "max": 100, "step": 5, "value": sarcasm.level(), "unit": ""},
            {"key": "initiative", "kind": "seg", "label": "Iniciativa", "hint": "Cuánto te habla sola", "options": INITIATIVE, "value": initiative.level()},
        ]},
        {"title": "Privacidad", "items": [
            {"key": "private_all", "kind": "toggle", "label": "Todo privado", "hint": "Toda la charla con Qwen, en tu PC (más lenta, nada va a Claude)", "value": privacy.all_private()},
            {"key": "no_save", "kind": "toggle", "label": "No guardar nada", "hint": "Ni recuerdos ni charla, hasta que lo apagues o reinicies", "value": bool(chats.paused)},
        ]},
        {"title": "Escucha", "items": [
            {"key": "wake_word", "kind": "toggle", "label": "Palabra clave", "hint": "Solo contesta si decís «Jarvis» o «Her»", "value": wake.enabled()},
        ]},
        {"title": "Monitores", "items": [
            {"key": "core_monitor", "kind": "seg", "label": "Núcleo y paneles", "hint": "Se aplica la próxima vez que abras Her",
             "options": [("left", "Izquierdo"), ("right", "Derecho")], "value": screen.get("core_monitor", "left")},
        ]},
    ]}


def her_set(key, value):
    import speak, sarcasm, initiative, wake, privacy, chats, screen, audiodev
    if key in ("audio_out", "audio_in"):
        kind = key[6:]
        if value and value not in audiodev.devices(kind):
            raise Refused("invalid", "Ese dispositivo no está conectado.")
        audiodev.choose(kind, value or "")
    elif key == "gain":
        speak.GAIN = min(1.5, max(0.3, float(value))); screen.put("gain", speak.GAIN)
    elif key == "speed":
        speak.SPEED = min(1.3, max(0.8, float(value))); screen.put("speed", speak.SPEED)
    elif key == "voice":
        if value not in dict(VOICES):
            raise Refused("invalid", "Voz desconocida.")
        speak.VOICE = value; screen.put("voice", value)
    elif key == "sarcasm":
        v = int(min(100, max(0, float(value)))); screen.put("sarcasm", v); sarcasm._cache[:] = [v]
    elif key == "initiative":
        if value not in dict(INITIATIVE):
            raise Refused("invalid", "Nivel desconocido.")
        screen.put("initiative", value); initiative._level[:] = [value]
    elif key == "private_all":
        screen.put("private_all", bool(value)); privacy.everything[:] = [bool(value)]
    elif key == "no_save":
        chats.paused = bool(value)
    elif key == "wake_word":
        screen.put("wake_word", bool(value))
    elif key == "core_monitor":
        if value not in ("left", "right"):
            raise Refused("invalid", "Monitor desconocido.")
        screen.put("core_monitor", value)
    else:
        raise Refused("invalid", f"No conozco el ajuste {key}.")
    log.info(f"Ajuste: {key} = {value!r}")
    return her_settings()


def apply_voice():
    """Al arrancar: voz, velocidad y volumen guardados."""
    import speak, screen
    speak.VOICE = screen.get("voice", speak.VOICE)
    speak.SPEED = float(screen.get("speed", speak.SPEED))
    speak.GAIN = float(screen.get("gain", speak.GAIN))


def audio_test(kind, name):
    import audiodev, speak
    if kind == "in":
        ok, text = audiodev.test_in(name)
        return {"ok": ok, "summary": text} if ok else {"ok": False, "error": {"message": text}}
    if test_say is None:
        raise Refused("not_connected", "Her no está corriendo.")
    import sounddevice as sd
    api = audiodev._ds()
    idx = next((i for i, d in enumerate(sd.query_devices()) if d["hostapi"] == api and d["name"] == (name or audiodev.DEFAULT_OUT)
                and d["max_output_channels"] > 0), None)
    if idx is None:
        return {"ok": False, "error": {"message": "No lo encuentro: ¿está conectado?"}}
    test_say(f"Hola, te hablo por {audiodev.short(name)}.", idx)
    return {"ok": True, "summary": "Sonó una frase de prueba por ahí."}


test_say = None   # her.py: (texto, índice) → lo dice por ese dispositivo
