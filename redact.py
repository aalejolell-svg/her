"""TRAER 34 (del Jarvis viejo, PRO-06): her.log sin datos sensibles.
Antes de escribir cada línea del log se tapan: claves y tokens (sk-, ghp_, AKIA, AIza, xox, JWT, Bearer, contraseñas
en URLs o "contraseña: …"), tarjetas, CBU/IBAN, mails y teléfonos, y la carpeta de tu usuario (queda «~»).
Lo que Her dice y escucha no cambia: solo lo que queda guardado en el log."""
import logging
import re
from pathlib import Path

PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"), "[clave privada]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "[clave]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[clave]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[token]"),
    (re.compile(r"\bxox[abposr]-[A-Za-z0-9\-]{10,}\b"), "[token]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"), "[clave]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"), "[token]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}\b"), "Bearer [token]"),
    (re.compile(r"\b([a-z][a-z0-9+.\-]*://)[^\s:/@]+:[^\s@/]+@"), r"\1[usuario:clave]@"),
    (re.compile(r"(?i)\b(contrase[ñn]a|password|clave|pin)\b(\s*(?:es|:|=)\s*)\S+"), r"\1\2[oculto]"),
    (re.compile(r"\b\d{22}\b"), "[cbu]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}\b"), "[iban]"),
    (re.compile(r"\b(?:\d[ \-]?){13,19}\b"), "[tarjeta]"),
    (re.compile(r"\b[\w.+\-]+@[\w\-]+\.[\w.\-]+\b"), "[mail]"),
    # teléfonos, sin confundir fechas (2026-12-02), horas (18:49) ni versiones (1.463.576)
    (re.compile(r"(?<![\d.:\-])(?!\d{4}-\d{2}-\d{2})(?:\+?\d[\d\s\-()]{8,}\d)(?![\d.:])"), "[teléfono]"),
]
HOME = str(Path.home())
HOME_RX = re.compile(re.escape(HOME).replace(r"\\", r"[\\/]"), re.I)


def clean(text):
    text = HOME_RX.sub("~", text)
    for rx, repl in PATTERNS:
        text = rx.sub(repl, text)
    return text


class Redactor(logging.Filter):
    def filter(self, record):
        try:
            msg = record.getMessage()
        except Exception:
            return True
        record.msg, record.args = clean(msg), ()
        if record.exc_text:
            record.exc_text = clean(record.exc_text)
        return True


def install():
    """Se engancha a todos los destinos del log (el archivo y la consola)."""
    root = logging.getLogger()
    for h in root.handlers:
        if not any(isinstance(f, Redactor) for f in h.filters):
            h.addFilter(Redactor())
