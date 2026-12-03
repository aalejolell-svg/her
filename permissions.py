"""Catálogo 260: permisos.

De Her (los mismos de Ajustes → Permisos del HUD, ahora por voz):
- "¿qué podés hacer sin preguntarme?" / "¿qué tenés prohibido?" / "¿qué permisos tenés?"
- "podés mover archivos sin preguntarme" → pide confirmación y lo permite (lo que siempre pregunta, no se puede)
- "prohibido apagar la compu" / "no quiero que cierres programas" → lo prohíbe (sin confirmación: es más seguro)
- "preguntame antes de mover archivos" → vuelve a preguntar

De Windows (solo lectura):
- "¿qué apps usaron el micrófono?" / "¿quién está usando la cámara?" → del registro de privacidad de Windows."""
import re
import unicodedata
import winreg
from datetime import datetime, timedelta, timezone

import control

# palabras que nombran cada permiso de control.RULES
WORDS = {
    "editfiles": r"edit(?:ar|es|e)s? archivos|cambiar (?:el )?texto de archivos",
    "apps": r"(?:cerr|cierr)(?:ar|es) (?:programas|apps|aplicaciones)",
    "tidy": r"orden(?:ar|es) (?:carpetas|archivos)",
    "routines": r"borr(?:ar|es) rutinas?",
    "lists": r"(?:vaciar|vac[ií]es|borr(?:ar|es)) listas?",
    "goals": r"sac(?:ar|ques) objetivos?",
    "habits": r"dej(?:ar|es) h[aá]bitos?",
    "reminders": r"borr(?:ar|es) (?:todo lo programado|los recordatorios|recordatorios)",
    "fileops": r"(?:mov|muev)(?:er|as) archivos",
    "displays": r"cambi(?:ar|es) (?:la )?resoluci[oó]n|(?:los )?hz",
    "startup": r"(?:cambi(?:ar|es) )?(?:lo )?que arranca con windows|el inicio de windows|programas del inicio|(?:sacar|poner) (?:\w+ )?(?:del|en el) inicio",
    "missions": r"mand(?:ar|es) misiones|misiones a claude",
    "memory": r"olvid(?:ar|es) (?:recuerdos|cosas)",
    "backup": r"volver a un respaldo|restaur(?:ar|es) respaldos?",
    "procs": r"(?:forz|fuerc)(?:ar|es) el cierre|matar procesos",
    "power": r"apag(?:ar|ues) la (?:compu|pc)|reinici(?:ar|es)|suspend(?:er|as)|bloque(?:ar|es) la (?:compu|pc)",
    "nightly": r"(?:protocolo )?casa limpia",
}
LIST = re.compile(r"\bqu[eé] (?:pod[eé]s hacer sin preguntar(?:me)?|ten[eé]s prohibido|permisos ten[eé]s)\b|\btus permisos\b", re.I)
ALLOW = re.compile(r"^(?:\w+,\s*)?(?:pod[eé]s|te dejo|te permito|ten[eé]s permiso (?:para|de)) (?P<what>.+?) sin preguntar(?:me)?[.!]*$", re.I)
DENY = re.compile(r"^(?:\w+,\s*)?(?:prohibido|te prohíbo|te prohibo|no quiero que|nunca) (?P<what>.+?)[.!]*$", re.I)
ASK = re.compile(r"^(?:\w+,\s*)?(?:preguntame|pregunt[aá]me) antes de (?P<what>.+?)[.!]*$", re.I)
DEVICE = re.compile(r"\bqu[eé] (?:apps|programas|aplicaciones) (?:usaron|usan|tienen (?:acceso|permiso) (?:a|para)|acceden a) (?:el |la )?(?P<d>micr[oó]fono|c[aá]mara|ubicaci[oó]n)\b|"
                    r"\bqui[eé]n (?:est[aá] usando|us[oó]) (?:el |la )?(?P<d2>micr[oó]fono|c[aá]mara|ubicaci[oó]n)\b", re.I)
CAP = {"micr": ("microphone", "el micrófono"), "cama": ("webcam", "la cámara"), "cáma": ("webcam", "la cámara"), "ubic": ("location", "la ubicación")}


def _which(what):
    w = "".join(c for c in unicodedata.normalize("NFD", what.lower()) if unicodedata.category(c) != "Mn")   # "qué" = "que"
    hits = [m for m, rx in WORDS.items() if re.search(rx, w)]
    return hits[0] if len(hits) == 1 else None


def _label(m):
    return control.RULES[m][0].lower()


def summary():
    by = {"allow": [], "ask": [], "deny": []}
    for m in control.RULES:
        by[control.decision(m)].append(_label(m))
    out = []
    if by["allow"]:
        out.append("Hago sin preguntar: " + ", ".join(by["allow"]) + ".")
    if by["deny"]:
        out.append("Tengo prohibido: " + ", ".join(by["deny"]) + ".")
    if by["ask"] and not out:
        out.append(f"Nada sin preguntar y nada prohibido: las {len(by['ask'])} cosas delicadas (mover archivos, cerrar programas, "
                   "apagar…) te las pregunto antes. Decime «podés … sin preguntarme» o «prohibido …».")
    elif by["ask"]:
        out.append(f"Para lo demás ({len(by['ask'])} cosas) te pregunto antes.")
    return " ".join(x for x in out if x)


def _set(m, d):
    control._put("policy_" + m, d)


def _exe_name(key):
    name = key.replace("#", "\\").rsplit("\\", 1)[-1]
    return re.sub(r"\.exe$", "", name, flags=re.I)


def device_use(cap, now=None):
    """[(app, última vez (datetime) o None si está en uso ahora)] desde el registro de privacidad (solo lectura)."""
    now = now or datetime.now()
    out = []
    for hive, sub in ((winreg.HKEY_CURRENT_USER, "NonPackaged"), (winreg.HKEY_CURRENT_USER, "")):
        path = rf"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{cap}" + (f"\\{sub}" if sub else "")
        try:
            root = winreg.OpenKey(hive, path)
        except OSError:
            continue
        i = 0
        while True:
            try:
                name = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            if name == "NonPackaged":
                continue
            try:
                with winreg.OpenKey(root, name) as k:
                    start = winreg.QueryValueEx(k, "LastUsedTimeStart")[0]
                    stop = winreg.QueryValueEx(k, "LastUsedTimeStop")[0]
            except OSError:
                continue
            if not start:
                continue
            when = None if stop == 0 or stop < start else (datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=stop / 10)).astimezone().replace(tzinfo=None)
            app = _exe_name(name) if sub else re.sub(r"_[a-z0-9]{13}$", "", name).split(".")[-1]
            out.append((app, when))
    return sorted(out, key=lambda x: x[1] or datetime.max, reverse=True)


def device_perms(cap):
    """(apps de la tienda con permiso, ¿las de escritorio tienen permiso?, ¿está prendido en general?) — solo lectura."""
    base = rf"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{cap}"
    def val(path):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                return winreg.QueryValueEx(k, "Value")[0]
        except OSError:
            return None
    on = val(base) != "Deny"
    desktop = val(base + r"\NonPackaged") == "Allow"
    apps = []
    try:
        root = winreg.OpenKey(winreg.HKEY_CURRENT_USER, base)
        i = 0
        while True:
            try:
                name = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            if name != "NonPackaged" and val(base + "\\" + name) == "Allow":
                app = re.sub(r"_[a-z0-9]{13}$", "", name).split(".")[-1]
                apps.append(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", app.removesuffix("Desktop").removeprefix("Windows")))
    except OSError:
        pass
    return sorted(set(apps)), desktop, on


def _ago(when, now):
    s = (now - when).total_seconds()
    return "recién" if s < 120 else f"hace {int(s // 60)} minutos" if s < 3600 else f"hace {int(s // 3600)} h" if s < 86400 else f"hace {int(s // 86400)} días"


def handle(text):
    t = text.strip(" ¡¿")
    if m := DEVICE.search(t):
        d = (m.group("d") or m.group("d2")).lower()
        cap, said = next(v for k, v in CAP.items() if d.startswith(k))
        uses = device_use(cap)
        now = datetime.now()
        live = [a for a, w in uses if w is None]
        recent = [(a, w) for a, w in uses if w and now - w < timedelta(days=7)][:5]
        if not uses:   # este Windows no guarda el historial de uso: digo quién tiene permiso
            apps, desktop, on = device_perms(cap)
            if not on:
                return f"{said.capitalize()} está bloqueado para todas las apps en Windows.", None
            return (f"Windows no guarda quién usó {said}, pero sí quién tiene permiso: "
                    + (", ".join(apps) if apps else "ninguna app de la tienda")
                    + ("; y los programas de escritorio también pueden" if desktop else "; los programas de escritorio no") + "."
                    + " Se cambia en Configuración → Privacidad."), None
        if not live and not recent:
            return f"Nadie usó {said} en la última semana.", None
        return ((f"Ahora mismo usa {said}: {', '.join(live)}. " if live else f"Nadie está usando {said} ahora. ") +
                ("En la semana: " + ", ".join(f"{a} ({_ago(w, now)})" for a, w in recent) + "." if recent else "")).strip(), None
    if LIST.search(t):
        return summary(), None
    if m := ASK.match(t):
        if (mod := _which(m.group("what"))):
            _set(mod, "ask")
            return f"Listo: antes de {_label(mod)} te pregunto.", None
        return None, None
    if m := ALLOW.match(t):
        mod = _which(m.group("what"))
        if not mod:
            return None, None
        if not control.RULES[mod][2]:
            return f"«{control.RULES[mod][0]}» siempre lo pregunto: se puede prohibir, no saltear la pregunta.", None
        import confirm
        def go():
            _set(mod, "allow")
            return f"Hecho: {_label(mod)} lo hago sin preguntarte. Decí «preguntame antes de …» para volver atrás."
        return confirm.ask(f"¿Seguro? «{control.RULES[mod][0]}» lo haría sin preguntarte.", go), None
    if m := DENY.match(t):
        if (mod := _which(m.group("what"))):
            _set(mod, "deny")
            return f"Prohibido: {_label(mod)}. Si te arrepentís, decí «preguntame antes de …».", None
    return None, None
