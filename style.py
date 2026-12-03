"""Catálogo 35: personalidad evolutiva (aprende cómo hablarte, solo de correcciones tuyas explícitas).

- "no me digas «che»", "no uses tantos signos de pregunta", "dejá de preguntarme todo el tiempo cómo estoy"
- "de ahora en más, respondeme más corto" / "a partir de ahora contame chistes cuando estoy bajón"
- "me gusta cuando me hablás con humor" / "no me gusta que me digas campeón"
Cada una queda como regla en her.db y va al cerebro en todas las charlas. "¿qué aprendiste de cómo hablarme?" las lista,
"olvidate de la regla de los chistes" / "borrá las reglas de cómo hablarme" (con confirmación) las saca.
No aprende nada por su cuenta: solo lo que le decís."""
import re
import sqlite3
import time

import chats
import confirm

RULE = re.compile(r"^(?:\w+,\s*)?(?:(?P<p1>de ahora en m[aá]s|a partir de ahora|desde ahora)\s*,?\s*(?P<a>.+?)"
                  r"|(?P<neg>no me (?:digas|llames|hables|trates)\b.+?|no uses\b.+?|dej[aá] de\b.+?|nunca me\b.+?|no me gusta (?:que|cuando)\b.+?)"
                  r"|(?P<pos>me gusta (?:que|cuando)\b.+?|prefiero que\b.+?))[.!]*$", re.I)
LIST = re.compile(r"\bqu[eé] (?:aprendiste|sab[eé]s) de c[oó]mo hablarme\b|\btus reglas\b|\bc[oó]mo te ped[ií] que me hables\b", re.I)
FORGET = re.compile(r"^(?:\w+,\s*)?(?:olvidate|borr[aá]|sac[aá]) (?:de )?la regla (?:de |del |de la |sobre )?(?P<what>.+?)[.!]*$", re.I)
FORGET_ALL = re.compile(r"\b(?:borr[aá]|olvidate de) (?:todas )?las reglas de c[oó]mo hablarme\b", re.I)
NOT_STYLE = re.compile(r"\b(?:record|avis|alarma|timer|apag|prend|abr[ií]|cerr[aá]|volumen|anot|guard|pon[eé])", re.I)
CUE = re.compile(r"\b(?:me (?:digas|dig[aá]s|hables|llames|preguntes|contestes|respondas|trates|cuentes|interrumpas|tutees|retes|corrijas|"
                 r"saludes|des)|habl[aá]s?|hables|habl[aá]me|digas|dec[ií]s|us[aá]s?|uses|respond[eé]|respondas|respondeme|contest[aá]|contestes|"
                 r"contestame|pregunt[aá]s|preguntes|preguntarme|seas|s[eé]|chistes?|emojis?|sarcasmo|formal|corto|largo|"
                 r"cont[aá]me|cont[aá]s|repitas|repet[ií]s)\b", re.I)
MAX_IN_PROMPT = 20


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS style_rules (id INTEGER PRIMARY KEY, text TEXT, at REAL, active INTEGER DEFAULT 1)")
    return con


def rules():
    with _db() as con:
        return con.execute("SELECT id, text FROM style_rules WHERE active = 1 ORDER BY id").fetchall()


def hint():
    rs = rules()[-MAX_IN_PROMPT:]
    if not rs:
        return ""
    return "\n[Cómo le gusta a Ale que le hables (te lo pidió explícitamente, respetalo siempre): " + "; ".join(t for _, t in rs) + ".]"


def _stems(t):
    return {w[:5] for w in re.findall(r"[\wáéíóúñ]+", t.lower()) if len(w) > 3}


def handle(text):
    t = text.strip(" ¡¿")
    if LIST.search(t):
        rs = rules()
        if not rs:
            return "Todavía no me pediste nada sobre cómo hablarte. Si algo no te gusta, decime «no me digas…» o «de ahora en más…».", None
        return f"Me pediste {len(rs)} cosa{'s' if len(rs) != 1 else ''}: " + "; ".join(t for _, t in rs) + ".", None
    if FORGET_ALL.search(t):
        rs = rules()
        if not rs:
            return "No tengo reglas tuyas de cómo hablarte.", None

        def drop():
            with _db() as con:
                con.execute("UPDATE style_rules SET active = 0")
            return "Listo, vuelvo a hablarte como al principio."
        return confirm.ask(f"¿Me olvido de las {len(rs)} cosas que me pediste sobre cómo hablarte?", drop), None
    if m := FORGET.match(t):
        want = _stems(m.group("what"))
        hit = max(((len(want & _stems(x)), i, x) for i, x in rules()), default=(0, None, None))
        if not hit[0]:
            return "No encuentro esa regla. Preguntame «¿qué aprendiste de cómo hablarme?».", None
        with _db() as con:
            con.execute("UPDATE style_rules SET active = 0 WHERE id = ?", (hit[1],))
        return f"Listo, ya no: «{hit[2]}».", None
    if (m := RULE.match(t)) and not NOT_STYLE.search(m.group("a") or "") and CUE.search(t):
        rule = (m.group("a") or m.group("neg") or m.group("pos")).strip()
        if len(rule) < 6:
            return None, None
        with _db() as con:
            if con.execute("SELECT 1 FROM style_rules WHERE active = 1 AND lower(text) = lower(?)", (rule,)).fetchone():
                return "Eso ya lo tengo anotado.", None
            con.execute("INSERT INTO style_rules (text, at) VALUES (?, ?)", (rule, time.time()))
        plain = rule.replace("«", "").replace("»", "")
        return f"Anotado: «{plain[0].lower() + plain[1:]}». Lo tengo en cuenta desde ahora.", None
    return None, None
