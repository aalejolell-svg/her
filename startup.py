"""TRAER 14 (del Jarvis viejo, system.startup.list / set): programas que arrancan con Windows.
"¿qué arranca con Windows?" → la lista (activos y desactivados).
"sacá Discord del inicio" / "que Spotify no arranque solo" → lo desactiva, con confirmación.
"poné Discord en el inicio" / "activá Discord al inicio" → lo vuelve a activar.
Hace lo mismo que el Administrador de tareas (StartupApproved): no borra nada y se puede revertir."""
import logging
import re
import winreg

import confirm

log = logging.getLogger("startup")

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
LIST = re.compile(r"\bqu[eé] (programas )?(arranca|inicia|se abre)n? (solo|sola|solos)? ?(con|al (prender|iniciar|arrancar)) (windows|la (pc|compu))\b|"
                  r"\bprogramas (de|del) inicio\b", re.I)
OFF = re.compile(r"^(?:\w+,\s*)?(?:sac[aá]|desactiv[aá]|quit[aá])\s+(.+?)\s+del? (?:inicio|arranque)[.!]*$|"
                 r"^(?:\w+,\s*)?que\s+(.+?)\s+no (?:arranque|se abra|inicie) solo[.!]*$", re.I)
ON = re.compile(r"^(?:\w+,\s*)?(?:pon[eé]|activ[aá]|agreg[aá])\s+(.+?)\s+(?:en el|al|del) (?:inicio|arranque)[.!]*$|"
                r"^(?:\w+,\s*)?que\s+(.+?)\s+(?:arranque|se abra|inicie) solo[.!]*$", re.I)
HIVES = [(winreg.HKEY_CURRENT_USER, "tuyo"), (winreg.HKEY_LOCAL_MACHINE, "de todos")]


def entries():
    """[(nombre, hive, activo)] de las claves Run del usuario y de la máquina."""
    out = []
    for hive, _ in HIVES:
        try:
            with winreg.OpenKey(hive, RUN) as k:
                names = [winreg.EnumValue(k, i)[0] for i in range(winreg.QueryInfoKey(k)[1])]
        except OSError:
            continue
        for name in names:
            out.append((name, hive, enabled(hive, name)))
    return out


def enabled(hive, name):
    try:
        with winreg.OpenKey(hive, APPROVED) as k:
            data, _ = winreg.QueryValueEx(k, name)
        return not data or data[0] % 2 == 0   # 02/06 activo, 03/07 desactivado
    except OSError:
        return True


def set_enabled(hive, name, on):
    with winreg.CreateKeyEx(hive, APPROVED, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_BINARY, bytes([2 if on else 3]) + bytes(11))
    log.info(f"Inicio: {name} {'activado' if on else 'desactivado'}")


def _say(name):
    return re.sub(r"_[0-9A-F]{16,}$", "", name)   # "MicrosoftEdgeAutoLaunch_7C6F..." -> "MicrosoftEdgeAutoLaunch"


def _find(spoken):
    want = re.sub(r"[^a-z0-9]", "", spoken.lower())
    for name, hive, on in entries():
        if want and want in re.sub(r"[^a-z0-9]", "", name.lower()):
            return name, hive, on
    return None


def handle(text):
    t = text.strip(" ¡¿")
    if re.search(r"sin preguntar|preguntame antes|prohibido", t, re.I):
        return None, None   # es un permiso (catálogo 260), no un pedido de la lista
    if LIST.search(t):
        items = entries()
        on = [_say(n) for n, _, a in items if a]
        off = [_say(n) for n, _, a in items if not a]
        if not items:
            return "No arranca nada con Windows.", None
        out = f"Arrancan con Windows: {', '.join(on)}." if on else "No arranca nada solo."
        return out + (f" Desactivados: {', '.join(off)}." if off else ""), None
    for rx, turn_on in ((OFF, False), (ON, True)):
        if m := rx.match(t):
            spoken = next(g for g in m.groups() if g)
            hit = _find(spoken)
            if not hit:
                return f"{spoken.capitalize()} no está en los programas de inicio.", None
            name, hive, on = hit
            if on == turn_on:
                return f"{name} ya {'arranca' if on else 'no arranca'} con Windows.", None

            def do(name=name, hive=hive, turn_on=turn_on):
                try:
                    set_enabled(hive, name, turn_on)
                except PermissionError:
                    return f"{name} es de todos los usuarios: para cambiarlo necesito permisos de administrador."
                return f"Listo, {name} {'arranca' if turn_on else 'ya no arranca'} con Windows."
            q = f"¿{'Activo' if turn_on else 'Saco'} {name} {'en el' if turn_on else 'del'} inicio de Windows?"
            return confirm.ask(q, do), None
    return None, None
