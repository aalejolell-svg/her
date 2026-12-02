"""Función 45: leer y resumir notificaciones, mails y agenda.
"¿tengo notificaciones?" / "leeme las notificaciones" → cuántas hay por programa y lee las últimas tres.
"¿tengo mails?" → los avisos de correo (Gmail en el navegador, Outlook, Correo).
"¿qué tengo hoy?" / "¿qué tengo mañana?" → recordatorios y eventos del calendario (función 44).
Lee el centro de notificaciones de Windows (permiso ya dado). Es local: el contenido no va a Claude."""
import asyncio
import logging
import re
from datetime import datetime, timedelta

import anticipate
import reminders

log = logging.getLogger("notify")

NOTIF = re.compile(r"\b(notificaci[oó]n(es)?|avisos? (nuevos|de windows))\b", re.I)
MAIL = re.compile(r"\b(mails?|e-?mails?|correos?)\b", re.I)
ASKING = re.compile(r"^(?:\w+,\s*¿?)?(tengo|hay|le[eé](me)?|cu[aá]nt[oa]s|resum[ií](me)?|me lleg[oó]|lleg[oó])\b", re.I)
CHAT = re.compile(r"\b(ayer|jaja\w*|rar[oa]|bajón|bajon|onda)\b", re.I)
DAY = re.compile(r"\bqu[eé] tengo (para )?(hoy|ma[nñ]ana)\b|\b(mi )?agenda( de)? (hoy|ma[nñ]ana)\b|"
                 r"\bmi (agenda|calendario)\b", re.I)
MAIL_APPS = ("outlook", "correo", "mail", "gmail", "thunderbird")


async def _read():
    from winrt.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
    from winrt.windows.ui.notifications.management import UserNotificationListener
    listener = UserNotificationListener.current
    if listener.get_access_status() != 1:   # ALLOWED
        return None
    out = []
    for n in await listener.get_notifications_async(NotificationKinds.TOAST):
        try:
            app = n.app_info.display_info.display_name if n.app_info else "Windows"
        except OSError:
            app = "Windows"
        binding = n.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
        texts = [t.text.strip() for t in binding.get_text_elements() if t.text.strip()] if binding else []
        out.append({"app": app, "texts": texts, "at": n.creation_time})
    return out


def read():
    """[{app, texts, at}] de la más nueva a la más vieja, o None sin permiso."""
    try:
        items = asyncio.run(_read())
    except Exception as e:
        log.warning(f"No pude leer las notificaciones ({e})")
        return None
    if items is None:
        return None
    return sorted(items, key=lambda x: x["at"], reverse=True)


def is_mail(n):
    blob = " ".join([n["app"]] + n["texts"]).lower()
    return any(a in n["app"].lower() for a in MAIL_APPS) or "gmail" in blob or "mail.google" in blob


def _line(n):
    texts = [t for t in n["texts"] if "mail.google" not in t.lower()][:2]
    return f"{n['app']}: {'. '.join(texts)}" if texts else n["app"]


def _plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def notifications_text(items):
    if not items:
        return "No tenés notificaciones."
    by_app = {}
    for n in items:
        by_app[n["app"]] = by_app.get(n["app"], 0) + 1
    apps = ", ".join(f"{c} de {a}" for a, c in sorted(by_app.items(), key=lambda x: -x[1]))
    head = f"Tenés {_plural(len(items), 'notificación', 'notificaciones')}: {apps}."
    return head + " Las últimas: " + "; ".join(_line(n) for n in items[:3]) + "."


def mail_text(items):
    mails = [n for n in items if is_mail(n)]
    if not mails:
        return "No veo avisos de mails nuevos. Solo veo los que llegan como notificación."
    return f"Tenés {_plural(len(mails), 'aviso de mail', 'avisos de mail')}. " + "; ".join(_line(n) for n in mails[:3]) + "."


def day_text(text, now=None):
    now = now or datetime.now()
    tomorrow = re.search(r"ma[nñ]ana", text, re.I) is not None
    day = (now + timedelta(days=1)).date() if tomorrow else now.date()
    items = [(w, "Alarma" if k == "alarm" else m) for _, w, k, m in reminders.pending() if k != "timer" and w.date() == day]
    items += [(s, t) for _, s, t in anticipate._calendar if s.date() == day]
    when = "mañana" if tomorrow else "hoy"
    if not items:
        extra = "" if anticipate._calendar or anticipate.CAL_FILE.exists() else " (tu calendario todavía no está conectado)"
        return f"No tenés nada agendado para {when}{extra}."
    items.sort()
    return f"Para {when}: " + "; ".join(f"a las {w:%H:%M}, {t}" for w, t in items) + "."


def handle(text):
    if DAY.search(text):
        return day_text(text), None
    t = text.strip(" ¡¿")
    asking = ASKING.search(t) and not CHAT.search(t)
    wants_mail = MAIL.search(t) and asking
    wants_notif = NOTIF.search(t) and asking
    if not (wants_mail or wants_notif):
        return None, None
    items = read()
    if items is None:
        return "No puedo leer tus notificaciones: Windows no me dio permiso.", None
    log.info(f"Notificaciones: {len(items)}")
    return (mail_text(items) if wants_mail else notifications_text(items)), None
