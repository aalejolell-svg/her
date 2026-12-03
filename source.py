"""Catálogo 124 y 125: de dónde salió un recuerdo y cuánta confianza tenerle.

"¿de dónde sacaste que tengo un perro?", "¿cómo sabés que vivo en Rosario?", "¿quién te dijo que…?" →
busca el recuerdo y la charla en que apareció (lo que dijo ale en ese momento, de her.db): "Me lo dijiste vos el 03/12,
cuando dijiste «…»", o "me pediste que lo anote". Si no encuentra de dónde salió, lo dice: no inventa una fuente.
Lo privado nunca se cita textual."""
import re
import sqlite3
from datetime import datetime, timedelta

import chats

ASK = re.compile(r"\b(?:de d[oó]nde (?:sacaste|sab[eé]s)|c[oó]mo sab[eé]s|qui[eé]n te dijo|por qu[eé] (?:cre[eé]s|pens[aá]s)|"
                 r"(?P<sure>qu[eé] tan segura est[aá]s|est[aá]s segura))\s+(?:de\s+)?que\s+(?P<what>.+?)\??$", re.I)
OLD_DAYS = 180


def origin(fact_id):
    """(cuándo, cómo, qué dijo ale) del recuerdo, con lo que haya."""
    import expiry, memory
    with memory._db() as con:
        row = con.execute("SELECT text, created, private FROM facts WHERE id = ?", (fact_id,)).fetchone()
    if not row:
        return None
    text, created, private = row
    when = expiry._created(created)
    if text.startswith("ale dijo: "):
        return when, "pedido", None
    said = None
    if when and not private:
        utc = datetime.strptime(created, "%Y-%m-%d %H:%M:%S")
        con = sqlite3.connect(chats.DB)
        try:
            got = con.execute("SELECT text FROM turns WHERE who = 'ale' AND private = 0 AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT 1",
                              ((utc - timedelta(minutes=3)).strftime("%Y-%m-%d %H:%M:%S"), created)).fetchone()
        except sqlite3.OperationalError:
            got = None
        finally:
            con.close()
        said = got[0] if got else None
    return when, "charla", said


def handle(text):
    m = ASK.search(text.strip(" ¡¿"))
    if not m:
        return None, None
    import memory
    hit = memory.find(m.group("what"))
    if not hit:
        return "No tengo eso guardado: si lo dije, lo deduje en el momento, sin un dato tuyo atrás.", None
    fid, fact = hit
    when, how, said = origin(fid)
    day = f"el {when:%d/%m/%y}" if when else "hace un tiempo"
    if how == "pedido":
        out, sure = f"Me pediste que lo anote {day}: «{memory.spoken(fact)}».", "bastante"
    elif said:
        out, sure = f"Lo saqué de lo que me contaste {day}: dijiste «{said[:140]}».", "bastante"
    elif private_fact(fid):
        out, sure = f"Me lo contaste {day}, en algo que marcaste como privado: no lo cito textual.", "bastante"
    else:   # catálogo 125: sin la frase tuya atrás, puede ser una interpretación mía
        out, sure = f"Lo anoté {day} de una charla con vos («{memory.spoken(fact)}»), pero no tengo guardado qué dijiste exactamente: puede ser una interpretación mía.", "medio"
    if when and (datetime.now() - when).days > OLD_DAYS:   # 125: lo viejo puede haber cambiado
        out += f" Es de hace {(datetime.now() - when).days // 30} meses: ¿sigue siendo así?"
        sure = "poco"
    if m.group("sure"):
        out = f"Estoy {sure} segura. " + out
    return out, None


def private_fact(fid):
    import memory
    with memory._db() as con:
        return bool(con.execute("SELECT private FROM facts WHERE id = ?", (fid,)).fetchone()[0])
