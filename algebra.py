"""Catálogo 362: álgebra exacta en la PC (sympy), dicho en castellano.

"resolvé 2x más 3 igual a 7", "resolvé x al cuadrado menos 4 igual a 0", "derivada de x al cubo más 2x",
"integral de 2x", "factorizá x al cuadrado menos 1", "simplificá (x al cuadrado menos 1) sobre (x menos 1)",
"expandí (x más 1) al cuadrado". sympy tarda ~0,5 s en cargar: se carga de fondo al arrancar."""
import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError

log = logging.getLogger("algebra")

VERB = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:cu[aá]l es |calcul[aá](?:me)? |sac[aá](?:me)? |decime )?(?:la |el )?"
                  r"(?P<op>resolv[eé]|despej[aá]|derivada|deriv[aá]|integral|integr[aá]|factoriz[aá]|factore[aá]|simplific[aá]|expand[ií]|desarroll[aá])"
                  r"(?:\s+(?:la ecuaci[oó]n|de|la expresi[oó]n))?\s*:?\s+(?P<e>.+?)\s*[.?!]*$", re.I)
WORDS = [(r"\bigual a\b|\bes igual a\b", "="), (r"\bm[aá]s\b", "+"), (r"\bmenos\b", "-"), (r"\bmultiplicado por\b|\bpor\b", "*"),
         (r"\bdividido(?: por| en)?\b|\bsobre\b", "/"), (r"\bal cuadrado\b", "**2"), (r"\bal cubo\b", "**3"),
         (r"\belevado a(?: la)?\b|\ba la\b", "**"), (r"\bra[ií]z(?: cuadrada)? de\b", "sqrt"), (r"\bseno de\b|\bsen\b|\bseno\b", "sin"),
         (r"\bcoseno de\b|\bcoseno\b", "cos"), (r"\btangente de\b", "tan"), (r"\blogaritmo(?: natural)? de\b", "log"),
         (r"\be a la\b", "exp"), (r"\bpi\b", "pi")]
_pool = ThreadPoolExecutor(max_workers=1)
_sp = {}


def warm():
    def load():
        import sympy
        from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application, parse_expr,
                                                standard_transformations)
        _sp.update(sympy=sympy, parse=parse_expr, tr=standard_transformations + (implicit_multiplication_application, convert_xor))
    threading.Thread(target=load, daemon=True, name="sympy").start()


def to_text(e):
    e = e.lower().replace("²", "**2").replace("³", "**3").replace("^", "**").replace(",", ".")
    for pat, rep in WORDS:
        e = re.sub(pat, f" {rep} ", e)
    e = re.sub(r"\b(sqrt|sin|cos|tan|log|exp)\s+([\w.]+)", r"\1(\2)", e)   # "seno de x por x" = sin(x)*x
    return re.sub(r"\s+", " ", e).strip()


def _parse(s):
    return _sp["parse"](s, transformations=_sp["tr"])


def say(expr):
    s = str(expr).replace("**2", " al cuadrado").replace("**3", " al cubo").replace("**", " a la ")
    s = s.replace("sqrt(", "raíz de (").replace("*", " por ").replace("/", " sobre ").replace(" - ", " menos ")
    s = s.replace(" + ", " más ").replace("-", "menos ").replace("I", "i").replace(".", ",")
    s = re.sub(r"raíz de \((\w+)\)", r"raíz de \1", s)
    for f, w in (("sin", "seno"), ("cos", "coseno"), ("tan", "tangente"), ("log", "logaritmo"), ("exp", "e a la")):
        s = re.sub(rf"\b{f}\((\w+)\)", rf"{w} de \1", s).replace(f"{f}(", f"{w} de (")
    return re.sub(r"\s+", " ", s).strip()


def solve(op, e):
    sp = _sp["sympy"]
    op = op.lower()
    text = to_text(e)
    if op.startswith(("resol", "despej")):
        left, _, right = text.partition("=")
        eq = _parse(left) - (_parse(right) if right.strip() else 0)
        syms = sorted(eq.free_symbols, key=lambda s: (s.name != "x", s.name))
        if not syms:
            return "Eso no tiene incógnita: no hay nada que despejar."
        v = syms[0]
        sols = sp.solve(eq, v)
        if not sols:
            return f"No tiene solución{' real' if eq.is_polynomial() else ''}."
        sols = [sp.nsimplify(s) for s in sols]
        nice = " o ".join(say(s) + (f" (unos {float(s):.4g})".replace(".", ",").replace("-", "menos ") if s.is_number and not s.is_Integer and s.is_real else "") for s in sols)
        return f"{v} vale {nice}."
    expr = _parse(text.split("=")[0])
    syms = sorted(expr.free_symbols, key=lambda s: (s.name != "x", s.name))
    v = syms[0] if syms else sp.Symbol("x")
    if op.startswith("deriv"):
        return f"La derivada es {say(sp.simplify(sp.diff(expr, v)))}."
    if op.startswith("integr"):
        return f"La integral es {say(sp.integrate(expr, v))} más una constante."
    if op.startswith("factor"):
        return f"Factorizado: {say(sp.factor(expr))}."
    if op.startswith("simplif"):
        return f"Simplificado: {say(sp.simplify(expr))}."
    return f"Desarrollado: {say(sp.expand(expr))}."


def handle(text):
    m = VERB.match(text.strip(" ¡"))
    if not m or not re.search(r"\d|\bx\b|\by\b", m.group("e"), re.I):
        return None, None
    if not _sp:
        warm()
        threading.Event().wait(1.5)
        if not _sp:
            return "Dame un segundo que cargo la parte de álgebra y preguntame de nuevo.", None
    try:
        return _pool.submit(solve, m.group("op"), m.group("e")).result(timeout=4), None
    except TimeoutError:
        return "Esa cuenta es muy pesada: me rindo a los 4 segundos.", None
    except Exception as e:
        log.info(f"No pude interpretar {m.group('e')!r}: {e}")
        return None, None   # no lo entendí como fórmula: que conteste el cerebro
