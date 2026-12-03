"""Catálogo 414: auditoría.

Un registro que podés revisar o pasarle a alguien, armado con lo que Her ya anota (sin inventar nada):
- lo que hizo con tu permiso, sin preguntar (porque estaba permitido), lo que le negaste o estaba prohibido (331-345);
- los cambios de permisos y del modo supervisado, con fecha (desde ahora quedan anotados);
- los intentos de órdenes escondidas que frenó (416) y las veces que se cerró de golpe (302-308).
Voz:
- "armame el informe de auditoría" (opcional "de la semana" / "del mes") → Documentos\\Her auditoría\\auditoría AAAA-MM-DD.md
- "¿quién cambió los permisos?" / "¿cuándo cambiaron los permisos?" → los últimos cambios.
- "¿cuántas cosas hiciste este mes?" → el resumen en una frase."""
import logging
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import chats

log = logging.getLogger("audit")
OUT = Path.home() / "Documents" / "Her auditoría"
WATCH = re.compile(r"^(?:policy_|supervised_until$|brake_until$|safe_mode$|profile_guest$|guest_options$|guest_pin$)")

REPORT = re.compile(r"\b(?:arm[aá]|hac[eé]|export[aá]|gener[aá]|prepar[aá])(?:me)? (?:el |un )?(?:informe|registro|reporte) de auditor[ií]a"
                    r"(?:\s+(?:de|del)\s+(?:la\s+)?(?P<span>semana|mes|d[ií]a|hoy))?\b", re.I)
WHO = re.compile(r"\b(?:qui[eé]n|cu[aá]ndo) (?:cambi[oó]|cambiaron|toc[oó]|tocaron) (?:los |mis |tus )?permisos\b|\bcambios de permisos\b", re.I)
COUNT = re.compile(r"\bcu[aá]ntas cosas hiciste (?P<span>hoy|esta semana|este mes)\b", re.I)
SPANS = {"día": 1, "dia": 1, "hoy": 1, "semana": 7, "esta semana": 7, "mes": 30, "este mes": 30}
HOW = {"auto": "sin preguntar (permitido)", "yes": "con tu sí", "no": "le dijiste que no", "denied": "prohibido",
       "expired": "sin respuesta", "braked": "freno automático"}


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS audit_settings (id INTEGER PRIMARY KEY, at REAL, key TEXT, old TEXT, new TEXT, origin TEXT)")
    return con


def install():
    """Envuelve control._put para anotar cada cambio de permiso o de modo (de voz o del HUD)."""
    import control
    if getattr(control._put, "_audited", False):
        return
    real = control._put

    def put(key, value):
        if WATCH.match(key):
            old = control._get(key)
            if old != value and not (not old and not value):   # None → 0 no es un cambio
                import sys
                frame = sys._getframe(1)
                origin = frame.f_globals.get("__name__", "")
                try:
                    with _db() as con:
                        con.execute("INSERT INTO audit_settings (at, key, old, new, origin) VALUES (?, ?, ?, ?, ?)",
                                    (time.time(), key, repr(old), repr(value), origin))
                except sqlite3.Error as e:
                    log.warning(f"No pude anotar el cambio: {e}")
        return real(key, value)
    put._audited = True
    control._put = put


def _label(key):
    import control
    if key.startswith("policy_"):
        m = key[7:]
        return control.RULES.get(m, (m,))[0]
    return {"supervised_until": "modo supervisado", "brake_until": "freno automático", "safe_mode": "modo seguro", "profile_guest": "modo invitado",
            "guest_options": "permisos del invitado", "guest_pin": "clave del modo invitado"}.get(key, key)


def _value(key, v):
    v = v.strip("'\"")
    if key == "guest_pin":
        return "sin clave" if v in ("None", "") else "puesta"
    if v in ("True", "False"):
        return "activado" if v == "True" else "desactivado"
    if v in ("None", "0", ""):
        return "Preguntar" if key.startswith("policy_") else "desactivado"
    if key.startswith("policy_"):
        return {"allow": "Permitir", "deny": "Prohibir", "ask": "Preguntar", "None": "Preguntar"}.get(v, v)
    try:
        return "activado" if float(v) > time.time() else "desactivado"
    except ValueError:
        return v


def _origin(o):
    return {"permissions": "por voz", "control": "desde el HUD", "autonomy": "por voz", "": "?"}.get(o, o)


def changes(since):
    with _db() as con:
        return con.execute("SELECT at, key, old, new, origin FROM audit_settings WHERE at >= ? ORDER BY at", (since,)).fetchall()


def _rows(table, cols, since):
    try:
        with _db() as con:
            return con.execute(f"SELECT {cols} FROM {table} WHERE at >= ? ORDER BY at", (since,)).fetchall()
    except sqlite3.Error:
        return []   # la tabla todavía no existe: no pasó nada de eso


def report(days=7):
    since = time.time() - days * 86400
    actions = _rows("actions", "at, module, question, how", since)
    inj = _rows("injections", "at, source, snippet", since)
    chg = changes(since)
    import control
    f = lambda ts: datetime.fromtimestamp(ts).strftime("%d/%m %H:%M")
    by = {}
    for a in actions:
        by[a[3]] = by.get(a[3], 0) + 1
    lines = [f"# Auditoría de Her — últimos {days} días", "", f"Generado el {datetime.now():%d/%m/%Y %H:%M}. Solo lo que Her anotó; nada estimado.", "",
             "## Resumen", ""]
    lines += [f"- Acciones con permiso automático: {by.get('auto', 0)}", f"- Con tu confirmación: {by.get('yes', 0)}",
              f"- Que le negaste: {by.get('no', 0)} · prohibidas: {by.get('denied', 0)} · sin respuesta: {by.get('expired', 0)}",
              f"- Frenos automáticos: {by.get('braked', 0)}", f"- Cambios de permisos o de modo: {len(chg)}",
              f"- Intentos de órdenes escondidas frenados: {len(inj)}", ""]
    lines += ["## Permisos actuales", "", "| Qué | Decisión |", "|---|---|"]
    for m, (label, risk, can) in control.RULES.items():
        lines.append(f"| {label} | {_value('policy_x', str(control._get('policy_' + m, 'ask')))}{'' if can else ' (siempre pregunta)'} |")
    lines += ["", "## Acciones", ""]
    if actions:
        lines += ["| Cuándo | Qué | Cómo |", "|---|---|---|"]
        lines += [f"| {f(a[0])} | {a[2].strip('¿?').replace('|', '/')} | {HOW.get(a[3], a[3])} |" for a in actions]
    else:
        lines.append("Ninguna.")
    lines += ["", "## Cambios de permisos y de modo", ""]
    if chg:
        lines += ["| Cuándo | Qué | Antes | Después | Cómo |", "|---|---|---|---|---|"]
        lines += [f"| {f(c[0])} | {_label(c[1])} | {_value(c[1], c[2])} | {_value(c[1], c[3])} | {_origin(c[4])} |" for c in chg]
    else:
        lines.append("Ninguno.")
    lines += ["", "## Órdenes escondidas frenadas", ""]
    if inj:
        lines += ["| Cuándo | Dónde | Fragmento |", "|---|---|---|"]
        lines += [f"| {f(i[0])} | {i[1]} | {i[2][:100].replace('|', '/')} |" for i in inj]
    else:
        lines.append("Ninguna.")
    import fileops
    OUT.mkdir(parents=True, exist_ok=True)
    dest = fileops._free(OUT / f"auditoría {datetime.now():%Y-%m-%d}.md")
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest, by, len(chg), len(inj)


def _n(n, one, many):
    return f"{n} {one if n == 1 else many}"


def handle(text):
    t = text.strip(" ¡¿?")
    if m := REPORT.search(t):
        days = SPANS.get((m.group("span") or "semana").lower().replace("í", "i"), 7)
        dest, by, nchg, ninj = report(days)
        total = sum(v for k, v in by.items() if k in ("auto", "yes"))
        return (f"Listo, el informe de auditoría quedó en Documentos, Her auditoría: «{dest.name}». En resumen: {_n(total, 'acción hecha', 'acciones hechas')} "
                f"({by.get('auto', 0)} sin preguntar), {_n(by.get('no', 0) + by.get('denied', 0), 'frenada', 'frenadas')}, "
                f"{_n(nchg, 'cambio de permisos', 'cambios de permisos')} y {_n(ninj, 'intento de engaño', 'intentos de engaño')}."), None
    if WHO.search(t):
        rows = changes(time.time() - 90 * 86400)
        if not rows:
            return "No hubo cambios de permisos desde que los anoto.", None
        return "Últimos cambios: " + "; ".join(f"{datetime.fromtimestamp(c[0]):%d/%m %H:%M}, {_label(c[1])}: {_value(c[1], c[2])} → {_value(c[1], c[3])} ({_origin(c[4])})"
                                             for c in rows[-4:]) + ". Solo los podés cambiar vos, por voz o en el HUD.", None
    if m := COUNT.search(t):
        days = SPANS[m.group("span").lower()]
        rows = _rows("actions", "how", time.time() - days * 86400)
        done = sum(1 for (h,) in rows if h in ("auto", "yes"))
        auto = sum(1 for (h,) in rows if h == "auto")
        return f"{m.group('span').capitalize()} hice {_n(done, 'cosa que necesitaba', 'cosas que necesitaban')} permiso: {auto} sin preguntar y {done - auto} con tu sí.", None
    return None, None
