"""Catálogo 361 y 364: cuentas y estadística exactas, en la PC (sin cerebro, al instante).

361: "¿cuánto es 15 por 23?", "234 dividido 7", "2 a la 10", "raíz cuadrada de 2", "el 15 por ciento de 2300",
     "(3 más 4) por 5", "¿cuánto es 1500 menos el 20 %?".
364: "promedio de 4, 7 y 9", "mediana de 3, 8, 1 y 10", "desvío estándar de 2, 4, 4, 4, 5, 5, 7 y 9",
     "el máximo de …", "sumá 120, 45 y 80".
365: científica: "seno de 30" (grados; "en radianes" o con pi, radianes), coseno, tangente, arcoseno…,
     "logaritmo de 1000", "logaritmo natural de 10" / "ln de 10", "logaritmo en base 2 de 8", "factorial de 6",
     "combinaciones de 10 tomadas de a 3", "permutaciones de 5 tomadas de a 2", "pi por 2", "el número e al cuadrado",
     "e a la 3"…
Solo responde si hay números de verdad: "¿cuánto es el dólar?" sigue al cerebro."""
import ast
import math
import operator
import re
import statistics

OPS = [(r"\bm[aá]s\b", "+"), (r"\bmenos\b", "-"), (r"\b(?:por|multiplicado por|veces)\b", "*"), (r"[x×]", "*"),
       (r"\bdividido(?: por| en)?\b", "/"), (r"\bsobre\b", "/"), (r"÷", "/"), (r"\ba la\b", "**"), (r"\belevado a\b", "**"),
       (r"\bal cuadrado\b", "**2"), (r"\bal cubo\b", "**3")]
ASK = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:cu[aá]nto (?:es|da|son)|calcul[aá](?:me)?|hac[eé](?:me)? la cuenta(?: de)?|resolv[eé])\s+(?P<e>.+?)\s*\??$", re.I)
BARE = re.compile(r"^(?:¿\s*)?(?P<e>[\d(][\d\s.,()+\-*/x×÷^%]*(?:\s*(?:m[aá]s|menos|por|dividido(?: por| en)?|a la|sobre)\s*[\d(][\d\s.,()]*)+)\s*\??$", re.I)
PCT = re.compile(r"(?:el\s+)?(\d+(?:[.,]\d+)?)\s*(?:%|por ciento)\s+de\s+(\d+(?:[.,]\d+)?)", re.I)
MINUS_PCT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(m[aá]s|menos)\s+(?:el\s+)?(\d+(?:[.,]\d+)?)\s*(?:%|por ciento)", re.I)
ROOT = re.compile(r"ra[ií]z(?: cuadrada)? de\s+(\d+(?:[.,]\d+)?)", re.I)
CUBE = re.compile(r"ra[ií]z c[uú]bica de\s+(\d+(?:[.,]\d+)?)", re.I)
STAT = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:cu[aá]l es |calcul[aá](?:me)? |decime |sac[aá](?:me)? )?(?:el |la )?"
                  r"(?P<f>promedio|media|mediana|moda|desv[ií]o(?: est[aá]ndar)?|desviaci[oó]n(?: est[aá]ndar)?|varianza|m[aá]ximo|m[ií]nimo|suma|rango)"
                  r"\s+de\s+(?P<xs>[\d\s.,y\-]+?)\s*\??$", re.I)
ROOT_Q = re.compile(r"^(?:¿\s*)?(?P<e>(?:la\s+)?ra[ií]z (?:cuadrada |c[uú]bica )?de\s+\d+(?:[.,]\d+)?)\s*\??$", re.I)
SCI_Q = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?P<e>(?:el |la |las )?(?:seno|coseno|tangente|arco ?seno|arco ?coseno|arco ?tangente|logaritmo|ln|factorial|combinaciones|permutaciones|variaciones)\b.+?)\s*\??$", re.I)
SUM = re.compile(r"^(?:\w+,\s*)?sum[aá](?:me)?\s+(?P<xs>\d[\d\s.,y]+?)[.!]*$", re.I)

ARG = r"(-?\d+(?:[.,]\d+)?|pi(?:\s*/\s*\d+)?|\([^()]*\))"
FUNCS = [  # (regex, nombre en grados, nombre en radianes)
    (r"arco ?seno de\s+|arcsen\s*|asen\s*", "asind", "asin"),
    (r"arco ?coseno de\s+|arccos\s*|acos\s*", "acosd", "acos"),
    (r"arco ?tangente de\s+|arctan\s*|atan\s*", "atand", "atan"),
    (r"seno de\s+|sen\s*(?=[\d(-]|pi)|sin\s*(?=[\d(-]|pi)", "sind", "sin"),
    (r"coseno de\s+|cos\s*(?=[\d(-]|pi)", "cosd", "cos"),
    (r"tangente de\s+|tan\s*(?=[\d(-]|pi)|tg\s*(?=[\d(-]|pi)", "tand", "tan"),
    (r"logaritmo natural de\s+|ln\s*(?:de\s+)?", "ln", "ln"),
    (r"logaritmo (?:en )?base (\d+) de\s+", "logb", "logb"),
    (r"logaritmo(?: decimal)? de\s+|log\s*(?:de\s+)?(?=[\d(])", "log10", "log10"),
    (r"factorial de\s+", "fact", "fact"),
]
COMB = re.compile(r"(combinaciones|permutaciones|variaciones) de (\d+) (?:tomad[oa]s )?(?:de a|de) (\d+)", re.I)
SCI = {"sind": lambda x: round(math.sin(math.radians(x)), 12), "cosd": lambda x: round(math.cos(math.radians(x)), 12),
       "tand": lambda x: _tan(math.radians(x)), "asind": lambda x: math.degrees(math.asin(x)),
       "acosd": lambda x: math.degrees(math.acos(x)), "atand": lambda x: math.degrees(math.atan(x)),
       "sin": lambda x: round(math.sin(x), 12), "cos": lambda x: round(math.cos(x), 12), "tan": lambda x: _tan(x),
       "asin": math.asin, "acos": math.acos, "atan": math.atan, "ln": math.log, "log10": math.log10,
       "fact": lambda x: math.factorial(_small_int(x)), "sqrt": math.sqrt, "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v)}
SCI2 = {"logb": lambda b, x: math.log(x, b), "comb": lambda n, k: math.comb(_small_int(n), _small_int(k)),
        "perm": lambda n, k: math.perm(_small_int(n), _small_int(k))}
NAMES = {"pi": math.pi, "eu": math.e}


def _tan(x):
    if abs(math.cos(x)) < 1e-12:
        raise ValueError("la tangente no existe ahí")
    return round(math.tan(x), 12)


def _small_int(x):
    if float(x) != int(x) or x < 0 or x > 1000:
        raise ValueError("factorial solo de enteros de 0 a 1000")
    return int(x)


def _sci(e, radians):
    """'seno de 30' → 'sind(30)'; las funciones toman el número (o paréntesis) que sigue."""
    e = COMB.sub(lambda m: f"{'comb' if m.group(1).lower().startswith('comb') else 'perm'}({m.group(2)}, {m.group(3)})", e)
    e = re.sub(r"(\d+)\s*(?:!|factorial\b)", r"fact(\1)", e)
    e = re.sub(r"\b(?:el )?n[uú]mero e\b|\be(?=\s*(?:a la|al cuadrado|al cubo|elevado|\*\*|\^))", "eu", e)
    for rx, deg, rad in FUNCS:
        name = rad if radians else deg
        def sub(m, name=name):
            arg = m.group(m.lastindex)
            return f"logb({m.group(1)}, {arg})" if name == "logb" else f"{name}({arg})"
        e = re.sub(r"\b(?:" + rx + r")" + ARG, sub, e, flags=re.I)
    return e


BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}


def _ev(node):
    if isinstance(node, ast.Expression):
        return _ev(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BIN:
        a, b = _ev(node.left), _ev(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 1000:
            raise ValueError("exponente muy grande")
        return BIN[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return -_ev(node.operand) if isinstance(node.op, ast.USub) else _ev(node.operand)
    if isinstance(node, ast.Name) and node.id in NAMES:
        return NAMES[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SCI and len(node.args) == 1:
        return SCI[node.func.id](_ev(node.args[0]))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SCI2 and len(node.args) == 2:
        return SCI2[node.func.id](_ev(node.args[0]), _ev(node.args[1]))
    raise ValueError("no es una cuenta")


def _num(s):
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):   # 1.500.000
        return s.replace(".", "")
    return s.replace(",", ".")


def to_python(e):
    e = e.lower().strip(" ?¿")
    radians = bool(re.search(r"\ben radianes\b", e)) or bool(re.search(r"(?:seno|coseno|tangente|sen|cos|tan)\s*(?:de\s+)?\(?pi", e))
    e = re.sub(r"\s*\ben (?:radianes|grados)\b", "", e)
    e = re.sub(r"(\d),(\d)", r"\1.\2", e) if re.search(r"(?:combinaciones|permutaciones|variaciones)", e) is None else e
    e = _sci(e, radians)
    e = CUBE.sub(lambda m: f"cbrt({_num(m.group(1))})", e)
    e = ROOT.sub(lambda m: f"sqrt({_num(m.group(1))})", e)
    e = MINUS_PCT.sub(lambda m: f"({_num(m.group(1))}*(1{'-' if m.group(2).lower() == 'menos' else '+'}{_num(m.group(3))}/100))", e)
    e = PCT.sub(lambda m: f"({_num(m.group(1))}/100*{_num(m.group(2))})", e)
    e = re.sub(r"\d{1,3}(?:\.\d{3})+(?!\d)|\d+,\d+", lambda m: _num(m.group(0)), e)
    for pat, op in OPS:
        e = re.sub(pat, f" {op} ", e)
    e = e.replace("^", "**")
    e = re.sub(r"\b(?:el|la|los|las)\b", " ", e)   # "la raíz de 144", "el 15 %"
    allowed = "|".join(sorted(list(SCI) + list(SCI2) + list(NAMES), key=len, reverse=True))
    if not re.fullmatch(r"[\d\s.,+\-*/()%a-z0-9]*", e) or re.search(r"[a-z]", re.sub(r"\b(?:" + allowed + r")\b", "", e)):
        raise ValueError("no es una cuenta")
    return e.strip()


def fmt(v):
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        v = int(v)
    if isinstance(v, int):
        return f"{v:,}".replace(",", ".")
    s = f"{v:.6g}" if abs(v) >= 1e-4 else f"{v:.3e}"
    if "e" in s:
        return s.replace(".", ",")
    whole, _, dec = s.partition(".")
    return f"{int(whole):,}".replace(",", ".") + ("," + dec if dec else "") if whole.lstrip("-").isdigit() else s.replace(".", ",")


def calc(expr):
    py = to_python(expr)
    if not re.search(r"\d|\bpi\b|\beu\b", py) or not re.search(r"[+\-*/]|\w\(|\bpi\b|\beu\b", py):
        raise ValueError("no es una cuenta")
    return _ev(ast.parse(py, mode="eval"))


def _nums(xs):
    parts = re.split(r"\s*(?:,(?!\d)|\by\b|\s)\s*", xs.strip())
    return [float(_num(p)) for p in parts if re.fullmatch(r"-?\d+(?:[.,]\d+)?|\d{1,3}(?:\.\d{3})+", p or "")]


def stat(f, xs):
    f = f.lower()
    if f in ("promedio", "media"):
        return "El promedio es", statistics.fmean(xs)
    if f == "mediana":
        return "La mediana es", statistics.median(xs)
    if f == "moda":
        modes = statistics.multimode(xs)
        if len(modes) == len(set(xs)):
            raise statistics.StatisticsError("sin moda")
        return ("La moda es" if len(modes) == 1 else "Hay varias modas; la primera es"), modes[0]
    if f.startswith("desv"):
        return "El desvío estándar (muestral) es", statistics.stdev(xs)
    if f == "varianza":
        return "La varianza (muestral) es", statistics.variance(xs)
    if f.startswith("m") and "x" in f:
        return "El máximo es", max(xs)
    if f.startswith("m"):
        return "El mínimo es", min(xs)
    if f == "suma":
        return "La suma da", sum(xs)
    if f == "rango":
        return "El rango es", max(xs) - min(xs)


def handle(text):
    t = text.strip(" ¡")
    if m := STAT.match(t) or SUM.match(t):
        xs = _nums(m.group("xs"))
        f = m.groupdict().get("f") or "suma"
        if len(xs) < (2 if f.lower().startswith(("desv", "varian")) else 1):
            return None, None
        try:
            what, v = stat(f, xs)
        except statistics.StatisticsError:
            return "No hay moda: ningún número se repite más que otro.", None
        return f"{what} {fmt(v)}.", None
    m = ASK.match(t) or BARE.match(t) or ROOT_Q.match(t) or SCI_Q.match(t)
    if not m:
        return None, None
    try:
        v = calc(m.group("e"))
    except ZeroDivisionError:
        return "No se puede dividir por cero.", None
    except ValueError as err:
        if "tangente" in str(err) or "factorial" in str(err):
            return str(err).capitalize() + ".", None
        if "domain" in str(err) or "expected" in str(err):
            return "Esa cuenta no tiene resultado real (fuera del dominio de la función).", None
        return None, None
    except (SyntaxError, TypeError, OverflowError):
        return None, None   # no era una cuenta: que conteste el cerebro
    return f"Da {fmt(v)}.", None
