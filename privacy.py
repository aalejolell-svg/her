"""Privacidad (opción A): lo privado nunca va a Claude. Salud, plata, contraseñas, datos íntimos o lo que
ale marque ("esto es privado") se guarda marcado en her.db y esa charla la responde Qwen, en la PC.
La detección es local (palabras clave): ante la duda, va a Qwen."""
import re

import memory

TOPICS = re.compile(
    r"\b(salud|m[eé]dic[oa]s?|doctor[a]?|psic[oó]log[oa]|psiquiatra|terapia|terapeuta|enferm[oa]|enfermedad|"
    r"diagn[oó]stico|medicamento|remedio|pastillas?|dolor|ansiedad|depresi[oó]n|hospital|cl[ií]nica|an[aá]lisis|"
    r"s[ií]ntomas?|duele|duelen|embaraz|cirug[ií]a|operaci[oó]n|dentista|odont[oó]log|"
    r"plata|dinero|sueldo|salario|deudas?|debo|pr[eé]stamo|banco|cuenta bancaria|tarjeta|cbu|ahorros?|"
    r"inversi[oó]n|invertir|d[oó]lares|pesos|cobr[eéoa]|factura|impuestos?|afip|hipoteca|alquiler|"
    r"contrase[ñn]as?|clave|password|pin|token|c[oó]digo de seguridad|usuario y contrase|"
    r"sexo|sexual|[ií]ntim[oa]|desnud|infiel|infidelidad|cuernos|me separ[eé]|separaci[oó]n|divorcio)\b", re.I)
MARK = re.compile(r"\b(es privado|esto es privado|privad[oa]|secreto|entre nos|no se lo (digas|cuentes) a nadie)\b", re.I)
MARK_LAST = re.compile(r"^(?:\w+,\s*)?(eso|lo que te dije|lo [uú]ltimo) es privado[.!]*$", re.I)
COMMON = {"tengo", "quiero", "estoy", "puedo", "hacer", "sobre", "porque", "cuando", "donde", "mañana", "ahora",
          "siempre", "nunca", "también", "todavía", "después", "contame", "decime", "sabés", "sabes"}


def _words(text):
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) >= 5 and w not in COMMON}


everything = []   # Ajustes: «todo privado» = toda la charla con Qwen, en la PC (se guarda en her.db)


def all_private():
    if not everything:
        import screen
        everything.append(bool(screen.get("private_all", False)))
    return everything[0]


def is_private(text):
    """¿Esta frase toca algo privado? Por tema, porque ale lo marcó, o porque nombra un recuerdo privado."""
    if all_private() or TOPICS.search(text) or MARK.search(text):
        return True
    said = _words(text)
    return any(said & _words(fact) for _, fact in memory.facts(private=True))


def handle(text):
    """'Eso es privado': lo último que contaste pasa a privado (recuerdo y charla)."""
    if not MARK_LAST.match(text.strip("¡¿ ")):
        return None, None
    import chats
    chats.mark_last_private()
    memory.mark_last_private()
    # Claude ya lo vio en ese turno; desde ahora no se le vuelve a mandar y se le pide no mencionarlo
    memory._notes.append("ale marcó como privado lo último que te contó: no lo menciones más")
    return "Listo, quedó como privado: de ahora en más solo lo sé yo, acá en tu compu.", None
