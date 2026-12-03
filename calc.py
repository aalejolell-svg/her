"""Catálogo 361 y 364: cuentas y estadística exactas, en la PC (sin cerebro, al instante).

361: "¿cuánto es 15 por 23?", "234 dividido 7", "2 a la 10", "raíz cuadrada de 2", "el 15 por ciento de 2300",
     "(3 más 4) por 5", "¿cuánto es 1500 menos el 20 %?".
364: "promedio de 4, 7 y 9", "mediana de 3, 8, 1 y 10", "desvío estándar de 2, 4, 4, 4, 5, 5, 7 y 9",
     "el máximo de …", "sumá 120, 45 y 80".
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
SUM = re.compile(r"^(?:\w+,\s*)?sum[aá](?:me)?\s+(?P<xs>\d[\d\s.,y]+?)[.!]*$", re.I)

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
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("sqrt", "cbrt") and len(node.args) == 1:
        v = _ev(node.args[0])
        return math.sqrt(v) if node.func.id == "sqrt" else math.copysign(abs(v) ** (1 / 3), v)
    raise ValueError("no es una cuenta")


def _num(s):
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):   # 1.500.000
        return s.replace(".", "")
    return s.replace(",", ".")


def to_python(e):
    e = e.lower().strip(" ?¿")
    e = CUBE.sub(lambda m: f"cbrt({_num(m.group(1))})", e)
    e = ROOT.sub(lambda m: f"sqrt({_num(m.group(1))})", e)
    e = MINUS_PCT.sub(lambda m: f"({_num(m.group(1))}*(1{'-' if m.group(2).lower() == 'menos' else '+'}{_num(m.group(3))}/100))", e)
    e = PCT.sub(lambda m: f"({_num(m.group(1))}/100*{_num(m.group(2))})", e)
    e = re.sub(r"\d{1,3}(?:\.\d{3})+(?!\d)|\d+,\d+", lambda m: _num(m.group(0)), e)
    for pat, op in OPS:
        e = re.sub(pat, f" {op} ", e)
    e = e.replace("^", "**")
    e = re.sub(r"\b(?:el|la|los|las)\b", " ", e)   # "la raíz de 144", "el 15 %"
    if not re.fullmatch(r"[\d\s.+\-*/()%a-z]*", e) or re.search(r"[a-z]", re.sub(r"sqrt|cbrt", "", e)):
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
    if not re.search(r"\d", py) or not re.search(r"[+\-*/]|sqrt|cbrt", py):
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
    m = ASK.match(t) or BARE.match(t) or ROOT_Q.match(t)
    if not m:
        return None, None
    try:
        v = calc(m.group("e"))
    except ZeroDivisionError:
        return "No se puede dividir por cero.", None
    except (ValueError, SyntaxError, TypeError, OverflowError):
        return None, None   # no era una cuenta: que conteste el cerebro
    return f"Da {fmt(v)}.", None
