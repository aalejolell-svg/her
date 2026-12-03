"""Catálogo 376-380: documentos, presentaciones, planillas e informes (archivos de Office reales).

- 376 "escribime un documento sobre la historia del mate" / "armame una carta para el consorcio por la humedad"
       → Word (.docx) con título, secciones y viñetas.
- 377 "armame una presentación de 6 diapositivas sobre energía solar" → PowerPoint (.pptx) con notas del orador.
- 378 "armame una planilla de gastos del mes" / "una planilla para anotar mis lecturas" → Excel (.xlsx) con columnas,
       formatos y fila de totales con fórmulas, vacía para que la completes (nada inventado).
- 379 "¿cuánto suma la columna monto de gastos.xlsx?" / "leeme la planilla gastos" → lee tus planillas de Documentos,
       Descargas o Escritorio (suma, promedio, cuántas filas, qué columnas tiene).
- 380 "haceme un informe de la semana" → Word con lo que Her sabe de verdad: pendientes hechos y por hacer, objetivos,
       hábitos, compromisos y en qué programas estuviste.
- "cambialo: …" / "agregale una sección de conclusiones" → nueva versión (nunca pisa: "(2)", "(3)"…); "abrilo" lo abre.
Todo queda en Documentos\\Her documentos. Claude escribe de fondo; Her te avisa cuando está."""
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

import chats

log = logging.getLogger("office")
OUT = Path.home() / "Documents" / "Her documentos"
SEARCH = [Path.home() / d for d in ("Documents", "Downloads", "Desktop")]

DOC = re.compile(r"^(?:\w+,\s*)?(?:escrib[ií]me|arm[aá]me|redact[aá](?:me)?|hac[eé]me|prepar[aá](?:me)?)\s+(?:un|una)\s+"
                 r"(?P<kind>documento|carta|nota formal|ensayo|resumen|informe|monograf[ií]a|reglamento|curr[ií]culum|cv)\b(?!\s+de la semana)\s*(?P<topic>.*?)[.!]*$", re.I)
PPT = re.compile(r"^(?:\w+,\s*)?(?:arm[aá]me|hac[eé]me|cre[aá](?:me)?|prepar[aá](?:me)?)\s+una\s+presentaci[oó]n(?:\s+de\s+(?P<n>\d+)\s+(?:diapositivas|filminas|slides|p[aá]ginas))?\s*(?P<topic>.*?)[.!]*$", re.I)
XLS = re.compile(r"^(?:\w+,\s*)?(?:arm[aá]me|hac[eé]me|cre[aá](?:me)?|prepar[aá](?:me)?)\s+una\s+(?:planilla|hoja de c[aá]lculo|tabla de excel|excel)\s*(?P<topic>.*?)[.!]*$", re.I)
REPORT = re.compile(r"^(?:\w+,\s*)?(?:hac[eé]me|arm[aá]me|prepar[aá](?:me)?)\s+un\s+informe\s+de\s+(?:la|mi)\s+semana[.!]*$", re.I)
CHANGE = re.compile(r"^(?:\w+,\s*)?(?:cambialo|modificalo|correg[ií]lo|agreg[aá]le|sac[aá]le|hacelo m[aá]s|ponele)\b\s*:?\s*(?P<how>.*?)[.!]*$", re.I)
OPEN = re.compile(r"^(?:\w+,\s*)?(?:abr[ií]lo|abr[ií]la|mostr[aá]melo|mostr[aá]mela|abr[ií] (?:el documento|la presentaci[oó]n|la planilla))[.!]*$", re.I)
READ = re.compile(r"^(?:\w+,\s*)?(?:¿\s*)?(?:(?:cu[aá]nto (?:suma|da)|sum[aá](?:me)?|cu[aá]l es el promedio de|promedi[aá](?:me)?)\s+la columna\s+(?P<col>.+?)\s+(?:de|en)\s+(?:la planilla\s+)?(?P<f1>.+?)"
                  r"|le[eé]me la planilla\s+(?P<f2>.+?)|qu[eé] (?:tiene|columnas tiene) la planilla\s+(?P<f3>.+?))[?.!]*$", re.I)

_say = print
last = {"kind": None, "prompt": None, "data": None, "path": None}
state = {"busy": None}


def start(say):
    global _say
    _say = say


def _json(prompt, model="sonnet", timeout=180):
    out = chats._ask_claude_model(prompt + "\n\nDevolvé SOLO el JSON, sin ``` ni texto antes o después.", model, timeout)
    out = re.sub(r"^```(?:json)?\s*|\s*```$", "", out.strip())
    return json.loads(out[out.index("{"): out.rindex("}") + 1])


def _name(title, ext):
    import fileops
    OUT.mkdir(parents=True, exist_ok=True)
    base = re.sub(r'[<>:"/\\|?*]', "", title).strip()[:70] or "documento"
    return fileops._free(OUT / f"{base}{ext}")


# ── Word ──────────────────────────────────────────────────────────────────────
DOC_SCHEMA = ('{"title": "…", "blocks": [{"type": "heading", "text": "…"} | {"type": "paragraph", "text": "…"} | '
              '{"type": "bullets", "items": ["…"]}]}')


def write_docx(data):
    from docx import Document
    from docx.shared import Pt
    d = Document()
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(11)
    d.add_heading(data["title"], level=0)
    for b in data.get("blocks", []):
        if b.get("type") == "heading":
            d.add_heading(b["text"], level=1)
        elif b.get("type") == "bullets":
            for it in b.get("items", []):
                d.add_paragraph(it, style="List Bullet")
        elif b.get("text"):
            d.add_paragraph(b["text"])
    path = _name(data["title"], ".docx")
    d.save(path)
    return path


# ── PowerPoint ────────────────────────────────────────────────────────────────
PPT_SCHEMA = '{"title": "…", "subtitle": "…", "slides": [{"title": "…", "bullets": ["…"], "notes": "…"}]}'


def write_pptx(data):
    from pptx import Presentation
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[0])
    s.shapes.title.text = data["title"]
    if len(s.placeholders) > 1:
        s.placeholders[1].text = data.get("subtitle", "")
    for sl in data.get("slides", []):
        s = p.slides.add_slide(p.slide_layouts[1])
        s.shapes.title.text = sl.get("title", "")
        body = s.placeholders[1].text_frame
        body.clear()
        for i, b in enumerate(sl.get("bullets", [])):
            para = body.paragraphs[0] if i == 0 else body.add_paragraph()
            para.text = b
        if sl.get("notes"):
            s.notes_slide.notes_text_frame.text = sl["notes"]
    path = _name(data["title"], ".pptx")
    p.save(path)
    return path


# ── Excel ─────────────────────────────────────────────────────────────────────
XLS_SCHEMA = ('{"title": "…", "sheet": "…", "columns": [{"name": "…", "type": "texto|numero|moneda|fecha|porcentaje", '
              '"total": "suma|promedio|ninguno"}], "rows": 30, "notes": "…"}')


def write_xlsx(data):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = re.sub(r"[\[\]:*?/\\]", "", data.get("sheet") or "Hoja1")[:31] or "Hoja1"
    cols = data["columns"]
    rows = max(5, min(int(data.get("rows", 30)), 500))
    fmt = {"moneda": '"$" #,##0.00', "numero": "#,##0.##", "fecha": "DD/MM/YYYY", "porcentaje": "0%"}
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=j, value=c["name"])
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="4472C4")
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(j)].width = max(12, len(c["name"]) + 4)
        for i in range(2, rows + 2):
            if c.get("type") in fmt:
                ws.cell(row=i, column=j).number_format = fmt[c["type"]]
    total_row = rows + 2
    has_total = False
    for j, c in enumerate(cols, 1):
        kind = c.get("total", "ninguno")
        if kind in ("suma", "promedio") and c.get("type") in ("numero", "moneda", "porcentaje"):
            L = get_column_letter(j)
            ws.cell(row=total_row, column=j, value=f"={'SUM' if kind == 'suma' else 'AVERAGE'}({L}2:{L}{rows + 1})" if kind == "suma"
                    else f'=IFERROR(AVERAGE({L}2:{L}{rows + 1}),"")').font = Font(bold=True)
            ws.cell(row=total_row, column=j).number_format = fmt.get(c["type"], "General")
            has_total = True
    if has_total:
        ws.cell(row=total_row, column=1, value=ws.cell(row=total_row, column=1).value or "TOTAL").font = Font(bold=True)
    ws.freeze_panes = "A2"
    if data.get("notes"):
        ws.cell(row=total_row + 2, column=1, value=data["notes"]).font = Font(italic=True, color="808080")
    path = _name(data["title"], ".xlsx")
    wb.save(path)
    return path


# ── Lectura de planillas (379) ──────────────────────────────────────────────────
def find_sheet(name):
    w = [x for x in re.findall(r"\w+", name.lower().replace(".xlsx", "")) if len(x) > 1 and x not in ("la", "el", "de", "mi", "mis")]
    hits = []
    for d in SEARCH + [OUT]:
        if d.exists():
            for p in list(d.glob("*.xlsx")) + list(d.glob("*/*.xlsx")):
                if not p.name.startswith("~$") and all(x in p.stem.lower() for x in w):
                    hits.append(p)
    return max(hits, key=lambda p: p.stat().st_mtime) if hits else None


def _table(path):
    from openpyxl import load_workbook
    ws = load_workbook(path, data_only=True, read_only=True).active
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    rows = [r for r in rows if any(v not in (None, "") for v in r)]
    if not rows:
        return [], []
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    body = [r for r in rows[1:] if not (isinstance(r[0], str) and r[0].strip().upper() in ("TOTAL", "TOTALES"))
            and not (sum(v not in (None, "") for v in r) == 1 and isinstance(r[0], str) and len(r[0]) > 40)]   # fila de instrucciones
    return head, body


def _fmt(v):
    v = round(v, 2)
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.removesuffix(",00")


def read_sheet(m):
    fname = m.group("f1") or m.group("f2") or m.group("f3")
    path = find_sheet(fname)
    if not path:
        return f"No encontré una planilla «{fname}» en Documentos, Descargas ni Escritorio."
    head, body = _table(path)
    if not head:
        return f"«{path.name}» está vacía."
    if m.group("col"):
        want = m.group("col").lower().strip()
        j = next((i for i, h in enumerate(head) if h.lower() == want), None)
        j = j if j is not None else next((i for i, h in enumerate(head) if want[:5] in h.lower()), None)
        if j is None:
            return f"«{path.name}» no tiene una columna «{m.group('col')}». Tiene: {', '.join(h for h in head if h)}."
        nums = [r[j] for r in body if j < len(r) and isinstance(r[j], (int, float)) and not isinstance(r[j], bool)]
        if not nums:
            return f"La columna {head[j]} de «{path.name}» no tiene números cargados."
        if re.search(r"promedi", m.group(0), re.I):
            return f"El promedio de {head[j]} en «{path.name}» es {_fmt(sum(nums) / len(nums))} ({len(nums)} filas con número)."
        return f"La columna {head[j]} de «{path.name}» suma {_fmt(sum(nums))} ({len(nums)} filas con número)."
    filled = len(body)
    return f"«{path.name}» tiene {filled} fila{'s' if filled != 1 else ''} con datos y estas columnas: {', '.join(h for h in head if h)}."


# ── Informe de la semana (380) ──────────────────────────────────────────────────
def week_facts():
    out = []
    import todos
    now = time.time()
    with todos._db() as con:
        done = [t for (t,) in con.execute("SELECT text FROM todos WHERE done > ?", (now - 7 * 86400,))]
    pend = [r[1] for r in todos.ordered()]
    out.append(f"Pendientes terminados en la semana ({len(done)}): " + ("; ".join(done) or "ninguno"))
    out.append(f"Pendientes abiertos ({len(pend)}): " + ("; ".join(pend[:15]) or "ninguno"))
    for mod, phrase in (("goals", "¿cómo voy con mis objetivos?"), ("habits", "¿cómo vengo con mis hábitos?"),
                        ("promises", "¿qué compromisos tengo?"), ("activity", "¿en qué estuve esta semana?"),
                        ("week", "¿cómo vengo esta semana?")):
        try:
            ans, _ = __import__(mod).handle(phrase)
            if ans:
                out.append(f"{mod}: {ans}")
        except Exception as e:
            log.info(f"Informe: {mod} no respondió ({e})")
    return out


# ── Trabajo de fondo ────────────────────────────────────────────────────────────
def _make(kind, prompt):
    schema = {"doc": DOC_SCHEMA, "ppt": PPT_SCHEMA, "xls": XLS_SCHEMA}[kind]
    data = _json(prompt + f"\n\nFormato JSON exacto: {schema}")
    path = {"doc": write_docx, "ppt": write_pptx, "xls": write_xlsx}[kind](data)
    last.update(kind=kind, prompt=prompt, data=data, path=path)
    return data, path


def _done_msg(kind, data, path):
    if kind == "ppt":
        return f"Listo, la presentación «{data['title']}» con {len(data.get('slides', [])) + 1} diapositivas, en Documentos, Her documentos. Decime «abrila» si querés verla."
    if kind == "xls":
        return f"Listo, la planilla «{data['title']}» con las columnas {', '.join(c['name'] for c in data['columns'])}, vacía para que la completes. Decime «abrila» para verla."
    secs = sum(1 for b in data.get("blocks", []) if b.get("type") == "heading")
    return f"Listo, «{data['title']}» ({secs} secciones), en Documentos, Her documentos. Decime «abrilo» para verlo."


def _work(kind, prompt):
    try:
        data, path = _make(kind, prompt)
        msg = _done_msg(kind, data, path)
        log.info(f"Creado {path}")
    except Exception as e:
        log.warning(f"No pude armar el archivo: {e}")
        msg = "No me salió armar el archivo esta vez; probá de nuevo en un rato."
    state["busy"] = None
    _say(msg)


def _launch(kind, prompt, what):
    if state["busy"]:
        return f"Estoy terminando {state['busy']}; después sigo con esto."
    state["busy"] = what
    threading.Thread(target=_work, args=(kind, prompt), daemon=True, name="office").start()
    return f"Dale, armo {what}. Te aviso cuando esté."


def _about_me():
    import memory
    known = [t for _, t in memory.facts(private=False)][-12:]
    return ("Datos de Ale por si hacen falta (nombre, contexto): " + "; ".join(known) + ".") if known else ""


def handle(text):
    t = text.strip(" ¡¿")
    if m := READ.match(t):
        return read_sheet(m), None
    if REPORT.match(t):
        facts = week_facts()
        prompt = ("Escribí un informe semanal en castellano rioplatense, para Ale, SOLO con estos datos reales (no inventes nada; "
                  "si una sección no tiene datos, decilo en una línea). Secciones: Resumen, Lo que hice, Lo que falta, Objetivos y hábitos, "
                  "Para la semana que viene (sugerencias concretas basadas en los datos). Título: «Informe de la semana del "
                  f"{time.strftime('%d/%m/%Y')}».\nDatos:\n" + "\n".join(f"- {f}" for f in facts))
        return _launch("doc", prompt, "el informe de la semana"), None
    if m := DOC.match(t):
        kind, topic = m.group("kind").lower(), m.group("topic").strip()
        if not topic and kind not in ("currículum", "curriculum", "cv"):
            return f"¿Sobre qué querés {'la' if kind in ('carta', 'nota formal', 'monografía', 'monografia') else 'el'} {kind}?", None
        prompt = (f"Escribí un {kind} {topic}, en castellano rioplatense (registro acorde: formal si es carta o informe). Bien "
                  f"estructurado, con secciones claras, concreto y sin relleno; si es carta, con lugar y fecha ({time.strftime('%d/%m/%Y')}), "
                  f"saludo y firma de Ale. Datos que no sepas, dejalos como [completar]. {_about_me()}")
        art = "la" if kind in ("carta", "nota formal", "monografía", "monografia") else "el"
        return _launch("doc", prompt, f"{art} {kind}"), None
    if m := PPT.match(t):
        n = int(m.group("n") or 7)
        topic = m.group("topic").strip()
        if not topic:
            return "¿Sobre qué querés la presentación?", None
        prompt = (f"Armá una presentación {topic}, con {max(3, min(n, 20)) - 1} diapositivas de contenido (más la portada). Castellano "
                  "rioplatense; cada diapositiva con título corto y 3 a 5 viñetas breves (máx. 12 palabras), y notas del orador con lo "
                  "que hay que decir. Datos verificables; si algo es estimado, decilo en las notas.")
        return _launch("ppt", prompt, "la presentación"), None
    if m := XLS.match(t):
        topic = m.group("topic").strip()
        if not topic:
            return "¿Para qué querés la planilla?", None
        prompt = (f"Diseñá una planilla de Excel {topic}, en castellano. Elegí las columnas justas y útiles (4 a 8), el tipo de cada "
                  "una y si lleva total (suma o promedio) abajo. Sin datos de ejemplo: va vacía para que Ale la complete. En notes, "
                  "una línea de cómo usarla.")
        return _launch("xls", prompt, "la planilla"), None
    if last["path"] and (m := CHANGE.match(t)) and m.group("how"):
        how = t
        prompt = last["prompt"] + f"\n\nVersión anterior (JSON): {json.dumps(last['data'], ensure_ascii=False)[:6000]}\n\nCambio pedido por Ale: {how}. Devolvé la versión completa nueva."
        return _launch(last["kind"], prompt, "la versión nueva"), None
    if last["path"] and OPEN.match(t):
        os.startfile(str(last["path"]))
        return f"Te abro «{last['path'].name}».", None
    return None, None
