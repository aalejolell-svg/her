"""Catálogo 133: crear archivos y carpetas por voz (en tus carpetas: Escritorio, Documentos, Descargas…).

- "creá un archivo de texto llamado ideas en el escritorio"
- "creá un archivo llamado compras.txt en documentos con: yerba, café y pan"
- "creá una nota en el escritorio que diga: llamar a Juan" (archivo nuevo con ese texto)
- "creá una carpeta Facultad en documentos"
Nunca pisa nada: si ya existe, le pone (2), (3)… Después: "abrí el archivo que creaste"."""
import logging
import os
import re
from pathlib import Path

from fileops import SAFE, HOME, _free

log = logging.getLogger("makefiles")

WHERE = r"(?:\s+(?:en|al|a)\s+(?:el\s+|la\s+|mis\s+)?(?P<where>escritorio|documentos|descargas|im[aá]genes|videos|m[uú]sica))?"
FILE = re.compile(r"^(?:\w+,\s*)?(?:cre[aá]|hac[eé]|arm[aá])(?:me)?\s+un\s+(?:archivo|documento|txt)(?:\s+de\s+texto)?"
                  r"(?:\s+(?:llamado|que se llame|con el nombre)\s+[«\"']?(?P<name>[\w .\-áéíóúñÁÉÍÓÚÑ]+?)[»\"']?)?" + WHERE +
                  r"(?:\s*(?:,\s*)?(?:con|que diga|diciendo)\s*:?\s*(?P<body>.+))?[.!]*$", re.I)
NOTE = re.compile(r"^(?:\w+,\s*)?(?:cre[aá]|hac[eé]|dej[aá])(?:me)?\s+una\s+nota" + WHERE + r"\s*(?:,\s*)?(?:que diga|con|diciendo)\s*:?\s*(?P<body>.+?)[.!]*$", re.I)
FOLDER = re.compile(r"^(?:\w+,\s*)?(?:cre[aá]|hac[eé]|arm[aá])(?:me)?\s+una\s+carpeta\s+(?:llamada\s+|que se llame\s+)?[«\"']?(?P<name>[\w .\-áéíóúñÁÉÍÓÚÑ]+?)[»\"']?" + WHERE + r"[.!]*$", re.I)
OPEN = re.compile(r"\babr[ií](?:me)?\s+(?:el archivo|la nota|la carpeta) que (?:creaste|hiciste)\b", re.I)
BAD = re.compile(r'[<>:"/\\|?*]')

last = [None]


def _folder(where):
    return HOME / SAFE.get((where or "escritorio").lower(), "Desktop")


def _clean(name):
    name = BAD.sub("", name).strip(" .")
    return name[:80] or "Nuevo archivo"


def _spoken(p):
    where = next((k for k, v in SAFE.items() if (HOME / v) == p.parent), p.parent.name)
    return f"«{p.name}» en {where}"


def handle(text):
    t = text.strip(" ¡¿")
    if OPEN.search(t):
        if not last[0] or not last[0].exists():
            return "No creé nada todavía (o ya no está).", None
        os.startfile(last[0])
        return f"Abro {_spoken(last[0])}.", None
    if m := FOLDER.match(t):
        p = _free(_folder(m.group("where")) / _clean(m.group("name")))
        p.mkdir(parents=False)
        last[0] = p
        log.info(f"Carpeta creada: {p}")
        return f"Listo, creé la carpeta {_spoken(p)}.", None
    m = NOTE.match(t)
    if m or (m := FILE.match(t)):
        name = m.groupdict().get("name") or ("Nota" if NOTE.match(t) else "Nuevo archivo")
        name = _clean(name)
        if not Path(name).suffix:
            name += ".txt"
        p = _free(_folder(m.group("where")) / name)
        body = (m.group("body") or "").strip()
        p.write_text(body + ("\n" if body else ""), encoding="utf-8")
        last[0] = p
        log.info(f"Archivo creado: {p} ({len(body)} letras)")
        return f"Listo, creé {_spoken(p)}{' con ese texto' if body else ', vacío'}.", None
    return None, None
