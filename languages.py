"""Catálogo 222: práctica de idiomas (inglés, portugués, francés, italiano).

"practiquemos inglés" / "hablemos en portugués" / "quiero practicar francés":
- Her te habla en ese idioma, simple y de a una o dos frases, con una pregunta para seguir la charla;
- si te equivocás, al final te corrige corto en castellano («Corrección: …»);
- lo dice con una voz nativa de ese idioma (Kokoro) y te entiende aunque le hables en ese idioma (Whisper detecta solo);
- "¿cómo se dice … ?" y "¿qué significa … ?" siguen andando; "volvamos al castellano" termina.
Para vocabulario con nota: "tomame una prueba de vocabulario de inglés" (catálogo 212)."""
import re

LANGS = {   # nombre: (Whisper, Kokoro lang, Kokoro voz, palabras frecuentes para reconocer el idioma)
    "inglés": ("en", "en-us", "af_heart", {"the", "is", "are", "you", "i", "to", "and", "what", "do", "it", "my", "your", "how", "was",
                                            "did", "have", "a", "of", "in", "that", "this", "with", "for", "be", "can", "like", "about", "let's", "great",
                                            "nice", "good", "yes", "well", "so", "really", "wow", "cool", "awesome", "sounds", "fun",
                                            "today", "day", "tell", "me", "practice", "there", "we", "they", "he", "she", "would", "will",
                                            "where", "when", "why", "who", "go", "went", "were", "not", "don't", "it's", "i'm", "that's"}),
    "portugués": ("pt", "pt-br", "pf_dora", {"você", "voce", "não", "nao", "é", "o", "os", "que", "de", "um", "uma", "como", "muito", "está",
                                               "eu", "seu", "sua", "foi", "tudo", "bem", "obrigado", "fazer", "isso", "dia"}),
    "francés": ("fr", "fr-fr", "ff_siwis", {"le", "la", "les", "est", "vous", "tu", "je", "et", "que", "qui", "pas", "une", "des", "comment",
                                             "très", "avec", "pour", "c'est", "bonjour", "ça", "votre", "nous"}),
    "italiano": ("it", "it", "if_sara", {"il", "lo", "gli", "è", "sei", "sono", "che", "non", "una", "come", "molto", "della", "ciao",
                                          "tuo", "tua", "cosa", "fatto", "oggi", "bene", "grazie", "anche"}),
}
ALIAS = {"ingles": "inglés", "english": "inglés", "portugues": "portugués", "brasilero": "portugués", "brasileño": "portugués",
         "frances": "francés", "italiano": "italiano"}
START = re.compile(r"^(?:\w+,\s*)?(?:practiquemos|practicemos|hablemos en|quiero practicar|quiero hablar en|hablame en|habl[aá] en)\s+(?P<l>[\wáéíóú]+)[.!]*$", re.I)
STOP = re.compile(r"\b(?:volvamos al|habl[aá](?:me)? en|pas[aá] al) (?:castellano|espa[ñn]ol)\b|\bbasta de (?:ingl[eé]s|portugu[eé]s|franc[eé]s|italiano)\b|"
                  r"\bterminamos la pr[aá]ctica\b|\blet'?s (?:stop|speak spanish)\b", re.I)

state = {"lang": None}


def _norm(word):
    w = word.lower()
    return ALIAS.get(w, w) if ALIAS.get(w, w) in LANGS else None


def active():
    return state["lang"]


def pick(text):
    """Para speak.py: (lang, voz) de Kokoro para este pedazo, o None (castellano)."""
    name = state["lang"]
    if not name or re.match(r"\s*correcci[oó]n\b", text, re.I):
        return None
    bare = re.sub(r"[\"“«][^\"”»]*[\"”»]", " ", text)   # lo citado no cuenta: «en inglés se dice "It was fun"» es castellano
    words = re.findall(r"[\w'çãõéèêàâîïôûüíóúá]+", (bare if bare.strip() else text).lower())
    if not words:
        return None
    _, lang, voice, common = LANGS[name]
    spanish = {"el", "los", "las", "es", "que", "de", "y", "en", "un", "una", "no", "por", "con", "para", "se", "lo", "como", "pero", "vos", "sos",
               "dale", "bien", "bueno", "sí", "si", "hola", "gracias", "listo", "muy", "más", "te", "tu", "mi", "está", "al", "del", "ya"}
    if sum(w in common for w in words) > sum(w in spanish and w not in common for w in words):
        return lang, voice
    return None


def handle(text):
    t = text.strip(" ¡¿")
    if state["lang"] and STOP.search(t):
        name, state["lang"] = state["lang"], None
        _apply()
        return f"Listo, volvemos al castellano. ¡Buena práctica de {name}!", None
    if m := START.match(t):
        name = _norm(m.group("l"))
        if not name:
            return None, None
        state["lang"] = name
        _apply()
        first = {"inglés": "Great! Let's practice. How was your day today?", "portugués": "Ótimo! Vamos praticar. Como foi o seu dia hoje?",
                 "francés": "Super ! On pratique. Comment s'est passée ta journée ?", "italiano": "Perfetto! Pratichiamo. Com'è andata la tua giornata?"}[name]
        return f"Dale, practicamos {name}. Si te equivocás te corrijo al final; «volvamos al castellano» para terminar. {first}", None
    return None, None


def _apply():
    import transcribe
    transcribe.LANG = None if state["lang"] else "es"


def hint():
    if not state["lang"]:
        return ""
    return (f"\n[Práctica de {state['lang']}: respondé SOLO en {state['lang']}, simple (nivel intermedio), una o dos frases, y terminá con una "
            f"pregunta para seguir la charla. Si Ale cometió un error en {state['lang']}, agregá al final una línea en castellano que empiece "
            "con «Corrección:» y la forma correcta, corta. Si te habla en castellano, contestale en {0} igual y ayudalo a decirlo.]".format(state["lang"]))
