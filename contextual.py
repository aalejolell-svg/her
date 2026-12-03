"""Catálogo 97: comandos según la app que tenés adelante.

Con el navegador al frente: "nueva pestaña", "cerrá la pestaña", "reabrí la pestaña", "volvé atrás", "adelante",
"recargá", "siguiente pestaña", "pestaña anterior", "pantalla completa".
Con VS Code / Word / Excel / Bloc de notas: "guardá", "deshacé", "rehacé"; en VS Code también "paleta de comandos".
Con el Explorador: "carpeta nueva", "subí una carpeta", "volvé atrás".
"¿qué te puedo decir acá?" lista lo de la app activa. Si la app de adelante no es de esas, no hace nada (sigue el resto).
Nunca manda teclas a las ventanas de Her."""
import re

import activity
import keys

BROWSERS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi"}
EDITORS = {"code", "winword", "excel", "powerpnt", "notepad", "notepad++", "sublime_text", "obsidian"}

C = lambda p: re.compile(r"^(?:\w+,\s*)?(?:" + p + r")[.!]*$", re.I)
SAVE = (C(r"guard[aá](?:lo)?|guard[aá] (?:el archivo|los cambios)"), "ctrl s", "Guardado.")
UNDO = (C(r"deshac[eé](?:lo)?|deshac[eé] eso"), "ctrl z", "Deshecho.")
REDO = (C(r"rehac[eé](?:lo)?"), "ctrl y", "Rehecho.")
BACK = (C(r"volv[eé] atr[aá]s|atr[aá]s|p[aá]gina anterior"), "alt izquierda", "Atrás.")
COMMANDS = {
    "browser": [(C(r"(?:abr[ií] (?:una )?)?nueva pesta[ñn]a"), "ctrl t", "Nueva pestaña."),
                (C(r"cerr[aá] (?:la|esta) pesta[ñn]a"), "ctrl w", "Cerrada."),
                (C(r"reabr[ií] la pesta[ñn]a|volv[eé] a abrir la pesta[ñn]a"), "ctrl shift t", "Reabierta."),
                BACK, (C(r"adelante|p[aá]gina siguiente"), "alt derecha", "Adelante."),
                (C(r"recarg[aá](?: la p[aá]gina)?|actualiz[aá] la p[aá]gina"), "f5", "Recargando."),
                (C(r"siguiente pesta[ñn]a|pesta[ñn]a siguiente"), "ctrl tab", None),
                (C(r"pesta[ñn]a anterior"), "ctrl shift tab", None),
                (C(r"pantalla completa"), "f11", None)],
    "editor": [SAVE, UNDO, REDO],
    "code": [SAVE, UNDO, REDO, (C(r"(?:abr[ií] la )?paleta de comandos"), "ctrl shift p", None),
             (C(r"cerr[aá] (?:la|esta) pesta[ñn]a"), "ctrl w", "Cerrada.")],
    "explorer": [(C(r"(?:cre[aá] una )?carpeta nueva|nueva carpeta"), "ctrl shift n", "Carpeta nueva: decime el nombre o escribilo."),
                 (C(r"sub[ií] una carpeta|carpeta de arriba"), "alt arriba", None), BACK],
}
NAMES = {"browser": "el navegador", "editor": "este programa", "code": "VS Code", "explorer": "el Explorador"}
HELP = re.compile(r"\bqu[eé] (?:te )?puedo (?:decir|pedir)(?:te)? (?:ac[aá]|en esta app|en este programa)\b|\bcomandos de esta app\b", re.I)


def kind_of(app):
    if app in BROWSERS:
        return "browser"
    if app == "code":
        return "code"
    if app in EDITORS:
        return "editor"
    if app == "explorer":
        return "explorer"
    return None


def handle(text, app=None):
    t = text.strip(" ¡¿")
    kind = kind_of(app or activity.foreground_app())
    if not kind or keys._target_is_her():
        return None, None
    if HELP.search(t):
        examples = {"browser": "nueva pestaña, cerrá la pestaña, reabrí la pestaña, volvé atrás, adelante, recargá, siguiente pestaña, pantalla completa",
                    "editor": "guardá, deshacé, rehacé", "code": "guardá, deshacé, rehacé, paleta de comandos, cerrá la pestaña",
                    "explorer": "carpeta nueva, subí una carpeta, volvé atrás"}[kind]
        return f"Con {NAMES[kind]} adelante podés decirme: {examples}.", None
    for rx, combo, reply in COMMANDS[kind]:
        if rx.match(t):
            if not keys.press(combo):
                raise RuntimeError(f"no pude mandar {combo}")
            return reply or "Listo.", None
    return None, None
