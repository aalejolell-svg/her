"""Catálogo 384-389: programación con Her.

- 384 "escribime un script en Python que renombre las fotos con la fecha" / "programame una función que …"
       → Sonnet lo escribe (comentado, en castellano) en Documentos\\Her código\\<nombre>.py. No lo corre solo.
- 385 "corré el script" / "probalo" → te dice en una frase qué hace y pregunta; antes lo revisa y NO lo corre si borra,
       mueve o sobreescribe archivos, ejecuta otros programas o usa la red (eso lo corrés vos, si querés).
       Corre en su carpeta, con 30 s de tope; te dice la salida o el error.
- 386 "arreglalo" (después de un error) / "cambialo para que …" → versión nueva al lado (nunca pisa) y la explica.
- 387 "revisá mi código en Escritorio\\juego.py" / "revisá el archivo calculadora.py" → 3 observaciones concretas
       (errores probables primero), sin tocar el archivo.
- 388 "¿qué hace el script?" → te lo explica corto. "abrí el script" → en el editor (VS Code si está, si no el Bloc).
(Explicar un error que tenés en pantalla es la función 46: "¿qué dice este error?". Encargos largos: misiones.)"""
import ast
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import chats

log = logging.getLogger("code")
OUT = Path.home() / "Documents" / "Her código"
SEARCH = [Path.home() / d for d in ("Desktop", "Documents", "Downloads")]

WRITE = re.compile(r"^(?:\w+,\s*)?(?:escrib[ií]me|programame|hac[eé]me|arm[aá]me|cre[aá]me)\s+(?:un (?:script|programa|c[oó]digo)|una funci[oó]n)"
                   r"(?:\s+(?:en|de)\s+(?P<lang>python|javascript|js|powershell|bash))?\s+(?:que|para)\s+(?P<what>.+?)[.!]*$", re.I)
RUN = re.compile(r"^(?:\w+,\s*)?(?:corr[eé](?:lo)?|ejecut[aá](?:lo)?|prob[aá]lo|corr[eé] el (?:script|programa|c[oó]digo))[.!]*$", re.I)
FIX = re.compile(r"^(?:\w+,\s*)?(?:arregl[aá]lo|correg[ií]lo|cambi[aá]lo para que|hac[eé] que (?:el script )?)\s*(?P<how>.*?)[.!]*$", re.I)
REVIEW = re.compile(r"^(?:\w+,\s*)?(?:revis[aá](?:me)?|mir[aá](?:me)?|chequ?e[aá](?:me)?)\s+(?:mi c[oó]digo en|el (?:archivo|c[oó]digo|script)(?: de)?)\s+(?P<f>.+?)[.!]*$", re.I)
WHAT = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?qu[eé] hace (?:el|este|ese) (?:script|programa|c[oó]digo)\??$", re.I)
OPEN = re.compile(r"^(?:\w+,\s*)?abr[ií](?:me)? el (?:script|programa|c[oó]digo)[.!]*$", re.I)

# lo que Her no corre sola (lo corrés vos si querés): borrar, mover, procesos, red, registro
DANGER = re.compile(r"\b(?:os\.(?:remove|unlink|rmdir|removedirs|rename|replace|system|popen|exec\w*|spawn\w*|startfile|chmod|kill)|"
                    r"shutil\.(?:rmtree|move|copy\w*)|subprocess|send2trash|Path\([^)]*\)\.(?:unlink|rmdir|rename|replace|write_\w+)|"
                    r"\.unlink\(|\.rmdir\(|\.rename\(|\.replace\(\s*['\"]?[A-Z]:|open\([^)]*['\"][wax]\+?b?['\"]|"
                    r"requests|urllib|http\.client|socket|ctypes|winreg|__import__|eval\(|exec\()", re.I)

_say = print
last = {"path": None, "prompt": None, "lang": "python", "error": None}
state = {"busy": None}


def start(say):
    global _say
    _say = say


def _code_of(out):
    m = re.search(r"```(?:\w+)?\s*\n(.*?)```", out, re.S)
    return (m.group(1) if m else out).strip() + "\n"


def _save(name, code, ext=".py"):
    import fileops
    OUT.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^\w\- ]", "", name).strip().replace(" ", "_")[:50] or "script"
    dest = fileops._free(OUT / f"{base}{ext}")
    dest.write_text(code, encoding="utf-8")
    return dest


def _ask(prompt, model="sonnet", timeout=180):
    return chats._ask_claude_model(prompt, model, timeout)


def _name_for(what):
    words = [w for w in re.findall(r"[a-záéíóúñ]+", what.lower()) if len(w) > 3][:4]
    return "_".join(words) or "script"


def _work_write(what, lang, base_prompt=None):
    try:
        prompt = base_prompt or (
            f"Escribí un script en {lang} que {what}. Para Windows, Python 3.14 si es Python, solo biblioteca estándar salvo que "
            "sea imprescindible. Comentarios en castellano, nombres claros, un main() y un `if __name__ == '__main__'`. "
            "Si necesita datos de Ale (rutas, nombres), ponelos como constantes arriba con un comentario «cambiá esto». "
            "Devolvé SOLO el código en un bloque ```.")
        code = _code_of(_ask(prompt))
        if lang == "python":
            ast.parse(code)   # que al menos sea Python válido
        dest = _save(_name_for(what), code, {"python": ".py", "javascript": ".js", "js": ".js", "powershell": ".ps1", "bash": ".sh"}[lang])
        last.update(path=dest, prompt=prompt, lang=lang, error=None)
        summary = _ask(f"En UNA frase corta en castellano rioplatense, para decir en voz alta: qué hace este código y cómo se usa.\n\n{code}", "haiku", 60)
        msg = f"Listo, «{dest.name}» en Documentos, Her código: {summary.strip()} Decime «correlo» para probarlo o «abrí el script»."
    except SyntaxError as e:
        msg = f"Me salió código con un error de sintaxis (línea {e.lineno}); pedímelo de nuevo."
    except Exception as e:
        log.warning(f"No pude escribir el script: {e}")
        msg = "No me salió escribir el script esta vez; probá de nuevo."
    state["busy"] = None
    _say(msg)


def _launch(target, args, what):
    if state["busy"]:
        return f"Estoy terminando {state['busy']}; después sigo."
    state["busy"] = what
    threading.Thread(target=target, args=args, daemon=True, name="code").start()
    return f"Dale, {what}. Te aviso."


def check_safe(code):
    """None si Her lo puede correr sola; si no, qué tiene de riesgoso."""
    if m := DANGER.search(code):
        return m.group(0).strip("( ")
    return None


def run(path, timeout=30):
    """Catálogo 405: corre en la caja (carpeta temporal, sin claves, 512 MB, sin otros procesos, tope de CPU y de tiempo)."""
    import sandbox
    code, out, err, why = sandbox.run_python(path, wall=timeout)
    if why:
        if "segundos" in why and "procesador" not in why:
            raise subprocess.TimeoutExpired(str(path), timeout)
        last["why"] = why
    return code, out, err


def _run_now(path):
    try:
        code, out, err = run(path)
    except subprocess.TimeoutExpired:
        last["error"] = "se pasó de 30 segundos"
        return "Lo corté: tardó más de 30 segundos (¿espera algo o tiene un bucle?). Decime «arreglalo» si querés."
    why = last.pop("why", None)
    if why:
        last["error"] = f"La caja lo cortó: {why}.\n{err[-1200:]}"
        return f"Lo corté: {why}. Decime «arreglalo» si querés."
    if code == 0:
        last["error"] = None
        shown = out[-400:] if out else "no imprimió nada"
        return f"Corrió bien. Salida: {shown}"
    last["error"] = err[-1500:]
    tail = err.strip().splitlines()[-1] if err.strip() else f"código de salida {code}"
    return f"Falló: {tail}. Decime «arreglalo» y lo corrijo."


def _work_fix(how):
    path = last["path"]
    try:
        code = path.read_text(encoding="utf-8")
        problem = (f"Al correrlo dio este error:\n{last['error']}\n" if last["error"] else "") + (f"Ale pide: {how}\n" if how else "")
        prompt = f"Este es un script en {last['lang']}:\n```\n{code}\n```\n{problem}Devolvé la versión corregida completa en un bloque ```, y después una línea CAMBIO: con qué cambiaste, en castellano."
        out = _ask(prompt)
        new = _code_of(out)
        if last["lang"] == "python":
            ast.parse(new)
        change = re.search(r"CAMBIO:\s*(.+)", out)
        import fileops
        dest = fileops._free(path)
        dest.write_text(new, encoding="utf-8")
        last.update(path=dest, error=None)
        msg = f"Listo, versión nueva «{dest.name}»" + (f": {change.group(1).strip()}" if change else ".") + " Decime «correlo» para probarla."
    except Exception as e:
        log.warning(f"No pude arreglarlo: {e}")
        msg = "No me salió arreglarlo esta vez."
    state["busy"] = None
    _say(msg)


def find_file(name):
    t = name.strip().strip('"«»')
    p = Path(t)
    if not p.is_absolute():
        parts = re.split(r"[\\/]|,?\s*carpeta\s+", t)
        roots = {"escritorio": Path.home() / "Desktop", "documentos": Path.home() / "Documents", "descargas": Path.home() / "Downloads"}
        if parts[0].lower().strip() in roots:
            p = roots[parts[0].lower().strip()].joinpath(*[x.strip() for x in parts[1:] if x.strip()])
        else:
            hits = [q for d in SEARCH + [OUT] if d.exists() for q in list(d.glob(f"*{t}*")) + list(d.glob(f"*/*{t}*")) if q.is_file()]
            p = max(hits, key=lambda q: q.stat().st_mtime) if hits else p
    try:
        p.resolve().relative_to(Path.home().resolve())
    except (ValueError, OSError):
        return None
    return p if p.is_file() and p.stat().st_size < 300_000 else None


def handle(text):
    t = text.strip(" ¡¿")
    if m := WRITE.match(t):
        lang = (m.group("lang") or "python").lower()
        lang = "javascript" if lang == "js" else lang
        return _launch(_work_write, (m.group("what"), lang), "escribo el script"), None
    if m := REVIEW.match(t):
        path = find_file(m.group("f"))
        if not path:
            return f"No encontré «{m.group('f')}» en Escritorio, Documentos ni Descargas.", None
        code = path.read_text(encoding="utf-8", errors="replace")
        import guard   # catálogo 416
        out = _ask(f"Revisá este código ({path.name}). Dame exactamente 3 observaciones concretas, de la más importante a la menos "
                   "(primero errores probables, después claridad), cada una con la línea aproximada y cómo arreglarla. Castellano "
                   f"rioplatense, para decir en voz alta, sin markdown, una línea por observación.\n\n{guard.wrap(code[:60000], path.name)}", "sonnet", 180)
        out = guard.clean(out)
        return f"Sobre «{path.name}»: " + " ".join(l.strip() for l in out.splitlines() if l.strip()) + guard.warning(code), None
    if not last["path"]:
        return None, None
    if RUN.match(t):
        path = last["path"]
        if last["lang"] != "python":
            return f"Solo corro Python yo sola; «{path.name}» lo podés correr vos.", None
        code = path.read_text(encoding="utf-8")
        if risky := check_safe(code):
            return (f"Ese no lo corro yo: usa «{risky}», que puede tocar archivos, programas o internet. Si querés, "
                    f"abrilo y correlo vos sabiendo qué hace."), None
        import confirm
        return confirm.ask(f"Voy a correr «{path.name}» en la caja (aislado, 30 segundos de tope). ¿Dale?", lambda: _run_now(path)), None
    if m := FIX.match(t):
        if not (last["error"] or m.group("how")):
            return "Todavía no falló nada: decime qué querés que cambie.", None
        return _launch(_work_fix, (m.group("how"),), "lo corrijo"), None
    if WHAT.match(t):
        code = last["path"].read_text(encoding="utf-8")
        return _ask(f"En 2 frases cortas, castellano rioplatense, para decir en voz alta: qué hace este código.\n\n{code}", "haiku", 60).strip(), None
    if OPEN.match(t):
        editor = shutil.which("code")
        if editor:
            subprocess.Popen([editor, str(last["path"])], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            subprocess.Popen(["notepad.exe", str(last["path"])])
        return f"Te abro «{last['path'].name}».", None
    return None, None
