"""Catálogo 418-420: validación y recuperación (la 417, validar lo que pedís, está en validate.py).

- 418 Comprobar que se hizo: después de actuar, Her mira el resultado en vez de suponerlo.
  · "abrí X": si a los 10 segundos no aparece ninguna ventana de X, te avisa ("Ojo, Spotify no aparece abierto") y
    "probá de nuevo" lo reintenta (catálogo 19).
  · volumen: lo vuelve a leer; si no quedó donde pediste, reintenta una vez y si no, lo dice.
  · ordenar carpetas/fotos: revisa que cada archivo movido esté en su lugar nuevo.
- 419 Reintentos: si Claude devuelve vacío o falla por algo pasajero (no por tardar), espera un poco y reintenta
  una vez, sin que lo notes.
- 420 Volver atrás: "deshacé lo último" / "deshacé lo que hiciste" → deshace la última acción que se pueda deshacer
  (cerrar lo que abrió, volver el volumen, desordenar lo ordenado, volver un archivo editado).
  "¿qué podés deshacer?" → la lista (de las últimas 2 horas)."""
import logging
import re
import threading
import time

log = logging.getLogger("checks")

UNDO_LAST = re.compile(r"^(?:\w+,\s*)?(?:deshac[eé]|volv[eé] atr[aá]s|revert[ií])\s+(?:lo [uú]ltimo|lo que (?:hiciste|acab[aá]s de hacer)|eso [uú]ltimo)[.!]*$", re.I)
WHAT_UNDO = re.compile(r"\bqu[eé] (?:pod[eé]s|se puede) deshacer\b", re.I)
BY_MODULE = {"tidy": ("el orden de la carpeta", "deshacé el orden"), "mediasort": ("el orden de fotos o música", "deshacé el orden"),
             "editfiles": ("el último cambio en un archivo", "deshacé el último cambio del archivo")}
KEEP_S = 2 * 3600

_say = print
run_local = None      # lo pone her.py: local_command
stack = []            # [(cuándo, qué, frase que lo deshace)]


def start(say, local):
    global _say, run_local
    _say, run_local = say, local
    install()


def push(what, phrase):
    stack.append((time.time(), what, phrase))
    del stack[:-20]


def note(module):
    """local_command avisa qué módulo acaba de actuar."""
    if module in BY_MODULE:
        push(*BY_MODULE[module])


# ── 418: comprobar resultados ────────────────────────────────────────────────────
def _watch_open(spoken, name, before):
    import apps
    for _ in range(10):
        time.sleep(1)
        try:
            if apps.windows_of(spoken):
                if not before:
                    push(f"abrir {name}", f"cerrá {spoken}")
                return
        except Exception:
            return
    if before:
        return
    log.warning(f"{name} no apareció después de abrirlo")
    import recovery
    recovery.failed("apps", f"abrí {spoken}", RuntimeError(f"pedí abrir {name} y a los 10 segundos no apareció ninguna ventana"))
    _say(f"Ojo, {name} no aparece abierto. Si querés, decime «probá de nuevo».")


def install():
    import apps, media, tidy, chats
    if getattr(apps.open_app, "_checked", False):
        return
    real_open = apps.open_app

    def open_app(spoken):
        app = apps.find_app(spoken)
        before = bool(app) and bool(apps.windows_of(spoken))
        out = real_open(spoken)
        if app:
            threading.Thread(target=_watch_open, args=(spoken, app[0], before), daemon=True, name="check-open").start()
        return out
    open_app._checked = True
    apps.open_app = open_app

    real_vol = media._set_volume

    def set_volume(pct):
        prev = media._get_volume()
        want = max(0, min(100, round(pct)))
        real_vol(pct)
        if abs(media._get_volume() - want) > 2:
            time.sleep(0.2)
            real_vol(pct)
            if abs(media._get_volume() - want) > 2:
                raise RuntimeError(f"pedí el volumen en {want} y quedó en {media._get_volume()}")
        if prev != want:
            push(f"volumen de {prev} a {want}", f"poné el volumen en {prev}")
    media._set_volume = set_volume

    real_apply = tidy.apply

    def apply(moves):
        from pathlib import Path
        done = real_apply(moves)
        bad = [d for s, d in done if not Path(d).exists() or Path(s).exists()]
        if bad:
            log.warning(f"Orden: {len(bad)} archivos no quedaron donde debían: {bad[:3]}")
        if len(done) < len(moves):
            log.warning(f"Orden: moví {len(done)} de {len(moves)}")
        return done
    tidy.apply = apply

    # 419: un reintento si Claude vuelve vacío o falla rápido (no si se pasó de tiempo: sería esperar el doble)
    real_ask = chats._ask_claude_model

    def ask(prompt, model, timeout):
        t = time.time()
        try:
            out = real_ask(prompt, model, timeout)
        except Exception as e:
            if "Timeout" in type(e).__name__ or time.time() - t > 20:
                raise
            log.warning(f"Claude falló ({e}); reintento")
            time.sleep(2)
            return real_ask(prompt, model, timeout)
        if not out.strip() and time.time() - t < 20:
            log.warning("Claude devolvió vacío; reintento")
            time.sleep(2)
            out = real_ask(prompt, model, timeout)
        return out
    chats._ask_claude_model = ask


# ── 420: volver atrás ─────────────────────────────────────────────────────────────
def _fresh():
    return [x for x in stack if time.time() - x[0] < KEEP_S]


def handle(text):
    t = text.strip(" ¡¿?")
    if WHAT_UNDO.search(t):
        items = _fresh()
        if not items:
            return "No tengo nada reciente para deshacer.", None
        return "Puedo deshacer (de lo último a lo primero): " + "; ".join(w for _, w, _ in reversed(items[-5:])) + ".", None
    if UNDO_LAST.match(t):
        items = _fresh()
        if not items or not run_local:
            return "No tengo nada reciente para deshacer.", None
        entry = items[-1]
        stack.remove(entry)
        n = len(stack)
        answer, after = run_local(entry[2])
        del stack[n:]   # deshacer no se anota como algo nuevo para deshacer
        if not answer:
            return f"Quise deshacer {entry[1]} pero no me salió.", None
        return f"Deshice {entry[1]}: {answer}", after
    return None, None
