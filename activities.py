"""Catálogo 239: actividades (qué hacer).

- "estoy aburrido" / "¿qué puedo hacer?" / "¿qué hago esta tarde?" / "ideas para el finde"
  → 3 ideas concretas según la hora, el día, el clima de tu ciudad, lo que Her sabe de vos (memoria, sin lo privado)
    y lo pendiente (si hay algo urgente, lo dice primero, sin sermón).
- "algo para hacer adentro" / "algo gratis" / "algo con amigos" → filtra.
- "otra idea" → otra tanda, sin repetir.
"""
import re
from datetime import datetime

import chats

ASK = re.compile(r"^(?:\w+,\s*)?(?:estoy (?:re |muy |medio )?aburrid[oa]|me aburro|no s[eé] qu[eé] hacer|"
                 r"qu[eé] (?:puedo|podr[ií]a|podemos) hacer|qu[eé] hago (?:hoy|esta (?:tarde|noche|ma[ñn]ana)|el finde|este finde|ahora)|"
                 r"ideas? (?:de qu[eé] hacer|para (?:hacer|el finde|este finde|hoy|la tarde|la noche))|"
                 r"(?:dame|tir[aá]me|suger[ií]me) (?:una |algunas )?(?:idea|ideas|actividad|actividades|plan|planes)(?: (?:de qu[eé] hacer|para (?:hoy|hacer|salir|el finde|este finde|la tarde|la noche|un rato)\b.*))?)"
                 r"(?P<extra>(?:\s+(?:hoy|ahora|un rato|esta (?:tarde|noche|ma[ñn]ana)|el finde|este finde|con (?:amigos|mi \w+|la familia)))*)[.!?]*$", re.I)
MORE = re.compile(r"^(?:\w+,\s*)?(?:otra idea|otras ideas|m[aá]s ideas|otra cosa para hacer|alguna otra)[.!?]*$", re.I)
NARROW = re.compile(r"^(?:\w+,\s*)?algo (?P<how>(?:para hacer )?(?:adentro|afuera|gratis|barato|solo|sola|con amigos|en casa|tranqui|activo|con la familia))[.!?]*$", re.I)

last = {"ask": None, "said": [], "at": 0.0}


def _context(now):
    import memory, world, todos
    bits = [f"Es {['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'][now.weekday()]} a las {now:%H:%M}."]
    try:
        bits.append("Clima: " + world.weather(world.CITY) + ".")
    except Exception:
        pass
    known = [t for _, t in memory.facts(private=False)][-25:]
    if known:
        bits.append("Lo que sé de Ale: " + "; ".join(known) + ".")
    end = now.replace(hour=23, minute=59).timestamp()
    urgent = [r[1] for r in todos.ordered(now) if r[3] is not None and r[3] <= end]
    if urgent:
        bits.append("Pendientes que vencen hoy: " + "; ".join(urgent[:3]) + ".")
    return " ".join(bits)


def suggest(ask, now=None):
    now = now or datetime.now()
    again = bool(last["said"])
    avoid = (" IMPORTANTE: ya le propusiste esto y no le sirvió, así que las 3 tienen que ser actividades DISTINTAS (otro tipo de cosa, no "
             f"la misma con otras palabras): {' | '.join(last['said'])}." if again else "")
    prompt = (f"{_context(now)}\n\nAle pide: «{ask}». Proponé 3 actividades concretas y realistas para ahora (castellano rioplatense, de vos), "
              "que tengan en cuenta la hora, el clima y sus gustos si los conocés (sin que todas sean de sus gustos); nada que cueste mucha "
              "plata; si el pedido tiene una condición (gratis, adentro, con amigos…), las 3 la cumplen." +
              ("" if again else " Si tiene un pendiente que vence hoy, mencionalo en media línea al principio, sin sermonear.") + avoid +
              " Formato: una sola línea, las 3 ideas separadas por punto y coma, sin numerar ni introducción.")
    out = chats._ask_claude(prompt, timeout=40).strip()
    out = re.sub(r"(?:(?<=\s)|^)\d[).]\s+", "", out).replace("Opciones: ", "")   # sin "1) 2) 3)" (se lee en voz alta)
    last.update(ask=ask, at=now.timestamp())
    last["said"] = (last["said"] + [out])[-3:]
    return out


def handle(text):
    t = text.strip(" ¡¿")
    if m := ASK.match(t):
        last["said"] = []
        return suggest(t), None
    fresh = last["ask"] and datetime.now().timestamp() - last["at"] < 1800
    if fresh and MORE.match(t):
        return suggest(last["ask"]), None
    if fresh and (m := NARROW.match(t)):
        return suggest(f"{last['ask']} (que sea {m.group('how')})"), None
    return None, None
