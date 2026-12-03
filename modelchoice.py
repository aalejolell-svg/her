"""Catálogo 11: elegir modelo según la pregunta.

Lo normal va a Haiku (rápido, en streaming). Si la pregunta es difícil, Her avisa ("lo pienso bien") y la resuelve con
Sonnet, con la charla reciente como contexto:
- pedido explícito: "pensalo bien", "en profundidad", "paso a paso", "con detalle", "usá el modelo grande"
- tareas de razonamiento: analizá, demostrá, compará … con …, pros y contras, ventajas y desventajas, qué conviene más
- código: "escribime una función…", "por qué falla este código", "cómo programo…"
- razonamiento (catálogo 4): acertijos, problemas de lógica, "cuántos … si cada …" con números
- preguntas largas (más de 45 palabras)
Si el nivel de razonamiento ya está en Sonnet u Opus (Ajustes), no hace falta: ya contesta el grande.
"haiku" / "rápido" al principio fuerza el chico."""
import re

HARD = re.compile(
    r"\bpens[aá]lo bien\b|\bpens[aá] bien\b|\ben profundidad\b|\bpaso a paso\b|\bcon (?:mucho )?detalle\b|\bdetalladamente\b|"
    r"\bus[aá] (?:el modelo grande|sonnet|opus)\b|\brazon[aá]lo\b|"
    r"\banaliz[aá](?:me)?\b|\bdemostr[aá](?:me)?\b|\bdemostraci[oó]n\b|\bcompar[aá](?:me)?\b.+\bcon\b|\bpros y contras\b|"
    r"\bventajas y desventajas\b|\bqu[eé] (?:me )?conviene m[aá]s\b|\bcu[aá]l (?:me )?conviene\b|"
    r"\b(?:escrib[ií]me|hac[eé]me|arm[aá]me) (?:una funci[oó]n|un (?:script|programa|c[oó]digo|algoritmo))\b|"
    r"\bpor qu[eé] (?:falla|no anda|no compila|tira error) (?:este|mi|el) c[oó]digo\b|\bc[oó]mo (?:programo|implemento)\b|"
    # catálogo 4: razonamiento: acertijos, problemas de lógica y de matemática con enunciado
    r"\bacertijo\b|\bproblema de (?:l[oó]gica|matem[aá]tica|f[ií]sica)\b|\bresolv[eé] este problema\b", re.I)
WORDY = re.compile(r"\bcu[aá]nt[oa]s?\b|\bprobabilidad\b|\bqu[eé] porcentaje\b", re.I)
FAST = re.compile(r"^(?:\w+,\s*)?(?:haiku|r[aá]pido)\s*[:,]", re.I)
LONG_WORDS = 45


def pick(text, current="haiku"):
    """'sonnet' si conviene el modelo grande para esta pregunta; None para seguir con el de siempre."""
    if current != "haiku" or FAST.match(text):
        return None
    word_problem = WORDY.search(text) and len(re.findall(r"\d+(?:[.,]\d+)?", text)) >= 2   # catálogo 4: "si tengo 3 cajas de 12…"
    if HARD.search(text) or word_problem or len(text.split()) > LONG_WORDS:
        return "sonnet"
    return None


def strip(text):
    """Saca el 'rápido:' del principio."""
    return FAST.sub("", text, count=1).strip()
