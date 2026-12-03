"""Catálogo 407-409: perfiles y permisos.

- 407 Perfiles: Ale (dueño) e invitado. "modo invitado" / "le presto la compu a mi hermano" / "ahora habla otra persona"
  → Her pasa a invitado: charla y ayuda con lo general, pero no usa ni dice NADA tuyo (recuerdos, gente, pendientes,
  mensajes, archivos, notificaciones, calendario, portapapeles, pantalla) y no guarda nada de esa charla en tu historial.
  Tus avisos personales (recordatorios, compromisos) se guardan y te los dice cuando volvés.
- 408 Permisos por perfil: el invitado nunca puede cambiar ajustes, permisos ni modos, ni nada que pida confirmación.
  Lo demás lo elegís vos: "en modo invitado puede usar la música" / "en modo invitado no puede abrir programas"
  (música, programas, búsquedas). De fábrica: música y búsquedas sí, programas no.
- 409 Volver y clave: "soy Ale" / "volví" / "salí del modo invitado". Si pusiste clave ("la clave del modo invitado es
  girasol", solo en tu perfil), te la pide: "soy Ale, clave girasol" (o la decís después). "¿quién está hablando?" /
  "¿en qué perfil estás?" → te dice."""
import hashlib
import logging
import re
import time

log = logging.getLogger("profiles")

# lo que el invitado puede usar siempre (nada tuyo, nada que cambie ajustes)
GUEST_OK = {"stop", "wake", "profiles", "core", "holo", "calc", "algebra", "tutor", "creative", "activities", "languages", "selfdesc", "decide",
            "sysinfo", "pcinfo", "ajedrez", "phrases", "confirm", "autocomplete", "validate", "sandbox", "cooling", "health", "perf"}
OPTIONAL = {"música": {"media", "youtube", "audioout"}, "programas": {"apps"}, "búsquedas": {"research", "news"}}
DEFAULT = {"música": True, "programas": False, "búsquedas": True}
WORDS = {"música": r"m[uú]sica|spotify|youtube|volumen", "programas": r"programas|aplicaciones|apps", "búsquedas": r"b[uú]squedas|buscar|investigar|internet|noticias"}

GUEST_ON = re.compile(r"^(?:\w+,\s*)?(?:(?:pas[aá] a |entr[aá] en |activ[aá] el |pon[eé]te en )?modo invitado|"
                      r"le presto la (?:compu|pc|computadora) a .+|ahora (?:te )?habla otra persona|te va a hablar (?:otra persona|alguien m[aá]s|un amigo|una amiga|mi \w+))[.!]*$", re.I)
GUEST_OFF = re.compile(r"^(?:\w+,\s*)?(?:soy (?:yo,? )?ale|volv[ií](?:,? soy ale)?|ya volv[ií]|sal[ií] del modo invitado|"
                       r"(?:desactiv[aá]|sac[aá]) el modo invitado)(?:\s*,?\s*(?:la )?clave:?\s*(?P<pin>[\wáéíóúñ]+))?[.!]*$", re.I)
SET_PIN = re.compile(r"^(?:\w+,\s*)?(?:la )?clave (?:del|para (?:salir del)?) ?modo invitado (?:es|va a ser):?\s*(?P<pin>[\wáéíóúñ]+)[.!]*$", re.I)
NO_PIN = re.compile(r"^(?:\w+,\s*)?(?:sac[aá]|borr[aá]) la clave del modo invitado[.!]*$", re.I)
WHO = re.compile(r"\bqui[eé]n (?:est[aá] hablando|te habla)\b|\ben qu[eé] perfil (?:est[aá]s|estamos)\b|\best[aá]s en modo invitado\b", re.I)
OPT = re.compile(r"^(?:\w+,\s*)?(?:en modo invitado|el invitado|los invitados)\s+(?P<neg>no\s+)?(?:puede[n]? (?:usar|abrir|poner|hacer)|puede[n]?)\s+(?:la |los |las )?(?P<what>.+?)[.!]*$", re.I)
ANSWER_PIN = re.compile(r"^(?:\w+,\s*)?(?:la clave es\s+|clave:?\s*)?(?P<pin>[\wáéíóúñ]+)[.!]*$", re.I)

GUEST_SYSTEM = ("Sos Her, una asistente de voz cálida, en castellano rioplatense. Ahora te habla un INVITADO, no tu dueño (Ale). "
                "No sabés nada personal de Ale y no lo inventes: si te preguntan por Ale, sus cosas, su vida, su agenda, su gente o "
                "sus archivos, decí con amabilidad que eso es de Ale y no lo compartís. Ayudá con todo lo general. Respuestas cortas, "
                "para decir en voz alta, sin markdown.")

state = {"pending_pin": False, "tries": 0, "held": [], "history": []}


def _c():
    import control
    return control


def guest():
    return bool(_c().fast_get("profile_guest", False))


def _hash(pin):
    return hashlib.sha256(("her-perfil:" + pin.strip().lower()).encode()).hexdigest()


def _opts():
    return {**DEFAULT, **(_c()._get("guest_options", {}) or {})}


def allowed(module):
    """¿El invitado puede usar este módulo de LOCAL?"""
    if module in GUEST_OK:
        return True
    return any(on and module in OPTIONAL[k] for k, on in _opts().items())


def blocks(module):
    return guest() and not allowed(module)


def refusal():
    return "Eso es de Ale y no lo puedo usar en modo invitado. ¿Te ayudo con otra cosa?"


def hold(text):
    """Avisos personales mientras hay un invitado: se guardan para cuando vuelve Ale. True si lo guardó."""
    if not guest():
        return False
    state["held"].append((time.time(), text))
    log.info("Aviso guardado para cuando vuelva Ale")
    return True


def answer(text):
    """Charla del invitado: Claude (Haiku) sin nada de Ale y sin el historial de Ale."""
    import chats, guard
    hist = "".join(f"\n{'Invitado' if r == 'u' else 'Her'}: {t}" for r, t in state["history"][-8:])
    out = chats._ask_claude_model(f"{GUEST_SYSTEM}\n\nCharla hasta ahora:{hist or ' (recién empieza)'}\n\nInvitado: {text}\nHer:", "haiku", 60)
    out = guard.clean(out).strip() or "Perdón, no te escuché bien. ¿Me lo repetís?"
    state["history"] += [("u", text), ("h", out)]
    return out


def _leave():
    _c()._put("profile_guest", False)
    state.update(pending_pin=False, tries=0, history=[])
    held = state["held"]
    state["held"] = []
    msg = "¡Hola de nuevo, Ale! Volví a tu perfil."
    if held:
        msg += f" Mientras no estabas, te guardé {len(held)} aviso{'s' if len(held) != 1 else ''}: " + " ".join(t for _, t in held)
    return msg


def handle(text):
    c = _c()
    t = text.strip(" ¡¿?")
    if guest() and state["pending_pin"] and (m := ANSWER_PIN.match(t)):
        if _hash(m.group("pin")) == c._get("guest_pin"):
            return _leave(), None
        state["tries"] += 1
        state["pending_pin"] = state["tries"] < 3
        log.warning("Clave del modo invitado equivocada")
        return ("Esa no es la clave." + ("" if state["pending_pin"] else " Sigo en modo invitado.")), None
    if m := GUEST_OFF.match(t):
        if not guest():
            return ("Ya estoy en tu perfil, Ale." if re.search(r"invitado", t, re.I) else None), None
        pin = c._get("guest_pin")
        if pin and not (m.group("pin") and _hash(m.group("pin")) == pin):
            state["pending_pin"] = True
            return ("Esa clave no es." if m.group("pin") else "¿Cuál es la clave?"), None
        return _leave(), None
    if guest():
        if WHO.search(t):
            return "Estoy en modo invitado: no uso nada de Ale.", None
        if SET_PIN.match(t) or NO_PIN.match(t) or OPT.match(t):
            return "Eso solo lo puede cambiar Ale desde su perfil.", None
        return None, None
    if GUEST_ON.match(t):
        c._put("profile_guest", True)
        state.update(history=[], held=[], tries=0, pending_pin=False)
        on = [k for k, v in _opts().items() if v]
        return ("Listo, modo invitado: hablo con quien sea sin usar nada tuyo ni guardar la charla. " +
                (f"Puede usar {', '.join(on)}. " if on else "") +
                ("Para volver, decí «soy Ale» y la clave." if c._get("guest_pin") else "Para volver, decí «soy Ale».")), None
    if m := SET_PIN.match(t):
        c._put("guest_pin", _hash(m.group("pin")))
        return "Listo, guardé la clave del modo invitado (no la anoto en ningún lado legible).", None
    if NO_PIN.match(t):
        c._put("guest_pin", None)
        return "Saqué la clave: para volver alcanza con «soy Ale».", None
    if m := OPT.match(t):
        what = next((k for k, rx in WORDS.items() if re.search(rx, m.group("what"), re.I)), None)
        if not what:
            return "En modo invitado puedo dejar o no: la música, abrir programas y las búsquedas. Lo tuyo nunca.", None
        opts = _c()._get("guest_options", {}) or {}
        opts[what] = not m.group("neg")
        c._put("guest_options", opts)
        return f"Listo: en modo invitado {'se puede' if opts[what] else 'no se puede'} usar {what}.", None
    if WHO.search(t):
        return ("Estás vos, Ale: tu perfil." + (" Tenés clave para el modo invitado." if c._get("guest_pin") else "")), None
    return None, None
