"""MOTOR 2 · Hologramas (MOTORES.md): el núcleo se transforma en lo que explica, en 3D y manejable por voz.

Un pedido se convierte en una **escena declarativa** (JSON chico, ver hud/scene/render/holoScene.ts) que el HUD dibuja
con partículas que salen del núcleo. De dónde sale la escena:
  1. recetas locales con datos reales (planetas y sistema solar, átomos por elemento, moléculas comunes, ADN, formas);
  2. si no hay receta, Claude (Sonnet) arma la escena en el mismo JSON; se valida y se recorta antes de mandarla.
Funciones: 9 cualquier cosa en 3D («mostrame un holograma de Saturno», «mostrame una molécula de cafeína en 3D»)
· 54 manejarlo por voz («giralo», «acercá», «de arriba», «separá las piezas», «mostrame los anillos», «cerrá el
holograma») · 58 mapa conceptual («haceme un mapa conceptual de la fotosíntesis») y quiz con tarjeta en el HUD
(«tomame un quiz de la Revolución de Mayo»; se contesta «la B») · 10 la animación de mover ventanas está en winmove.py."""
import json
import logging
import math
import re
import threading
import time

import ui_bus

log = logging.getLogger("holo")

TTL = 180_000   # un holograma sin tocar se va solo a los 3 min
state = {"scene": None, "until": 0.0, "quiz": None}

# --- recetas locales -------------------------------------------------------------------------------------------
# Planetas: radio real (km), colores, textura y dato para contar. Las escalas del sistema solar se comprimen.
PLANETS = {
    "sol": dict(km=696340, c="#FFB347", c2="#FFF1A8", tex="swirl", fact="Una estrella enana amarilla: entra la Tierra 1,3 millones de veces."),
    "mercurio": dict(km=2440, c="#8C8C94", c2="#D8D2C8", tex="craters", d=0.39, per=0.24, fact="El más chico y el más cercano al Sol: un año dura 88 días."),
    "venus": dict(km=6052, c="#E8C07A", c2="#FFF0C8", tex="swirl", d=0.72, per=0.62, fact="El más caliente: 465 °C por el efecto invernadero."),
    "tierra": dict(km=6371, c="#1E5FD8", c2="#4FD07A", tex="continents", d=1.0, per=1.0, fact="Nuestro planeta: 71 % de la superficie es agua."),
    "luna": dict(km=1737, c="#9A9AA2", c2="#E6E6EA", tex="craters", fact="Está a 384.400 km y siempre nos muestra la misma cara."),
    "marte": dict(km=3390, c="#C1440E", c2="#F08A4B", tex="craters", d=1.52, per=1.88, fact="Tiene el volcán más alto del sistema solar: el Olimpo, 22 km."),
    "júpiter": dict(km=69911, c="#C99C6E", c2="#F3E1C3", tex="bands", d=5.2, per=11.9, fact="El gigante: entran 1.300 Tierras y su Gran Mancha Roja es una tormenta más grande que la Tierra."),
    "saturno": dict(km=58232, c="#D9B779", c2="#F7E7B9", tex="bands", d=9.5, per=29.4, ring=True, fact="Sus anillos miden 280.000 km de punta a punta, pero tienen apenas unos 10 metros de espesor."),
    "urano": dict(km=25362, c="#7FD6E0", c2="#C9F3F6", tex="plain", d=19.2, per=84, ring=True, fact="Gira acostado: su eje está inclinado 98 grados."),
    "neptuno": dict(km=24622, c="#3F66E8", c2="#8FB0FF", tex="bands", d=30.1, per=165, fact="Tiene los vientos más rápidos: más de 2.000 km/h."),
}
ALIASES = {"jupiter": "júpiter", "jupíter": "júpiter", "el sol": "sol", "la tierra": "tierra", "la luna": "luna", "planeta tierra": "tierra"}

# Elementos para el modelo de Bohr: símbolo, nombre, Z.
ELEMENTS = {"hidrógeno": ("H", 1), "hidrogeno": ("H", 1), "helio": ("He", 2), "litio": ("Li", 3), "carbono": ("C", 6), "nitrógeno": ("N", 7),
            "nitrogeno": ("N", 7), "oxígeno": ("O", 8), "oxigeno": ("O", 8), "neón": ("Ne", 10), "neon": ("Ne", 10), "sodio": ("Na", 11),
            "magnesio": ("Mg", 12), "aluminio": ("Al", 13), "silicio": ("Si", 14), "fósforo": ("P", 15), "azufre": ("S", 16), "cloro": ("Cl", 17),
            "argón": ("Ar", 18), "potasio": ("K", 19), "calcio": ("Ca", 20), "hierro": ("Fe", 26), "cobre": ("Cu", 29), "oro": ("Au", 79)}
CPK = {"H": "#EAF2FF", "C": "#7A8796", "O": "#FF4B3E", "N": "#4C7DFF", "S": "#FFD84A", "Cl": "#5CFF7A", "P": "#FF9A3D", "Na": "#A57CFF"}
# Moléculas comunes: átomos (elemento, x, y, z en Å aprox.) y enlaces (índices).
MOLECULES = {
    "agua": ([("O", 0, 0, 0), ("H", 0.76, -0.59, 0), ("H", -0.76, -0.59, 0)], [(0, 1), (0, 2)], "H₂O: el oxígeno tira de los electrones y la molécula queda en V, a 104,5°."),
    "dióxido de carbono": ([("C", 0, 0, 0), ("O", 1.16, 0, 0), ("O", -1.16, 0, 0)], [(0, 1), (0, 2)], "CO₂: lineal, con dos dobles enlaces."),
    "metano": ([("C", 0, 0, 0), ("H", 0.63, 0.63, 0.63), ("H", -0.63, -0.63, 0.63), ("H", -0.63, 0.63, -0.63), ("H", 0.63, -0.63, -0.63)],
               [(0, 1), (0, 2), (0, 3), (0, 4)], "CH₄: un tetraedro perfecto, 109,5° entre enlaces."),
    "amoníaco": ([("N", 0, 0.12, 0), ("H", 0.94, -0.27, 0), ("H", -0.47, -0.27, 0.81), ("H", -0.47, -0.27, -0.81)], [(0, 1), (0, 2), (0, 3)],
                 "NH₃: una pirámide, el nitrógeno arriba con su par de electrones libres."),
    "oxígeno": ([("O", 0.6, 0, 0), ("O", -0.6, 0, 0)], [(0, 1)], "O₂: dos oxígenos con doble enlace."),
    "etanol": ([("C", -0.75, 0, 0), ("C", 0.75, 0, 0), ("O", 1.25, 1.2, 0), ("H", 2.2, 1.2, 0), ("H", -1.15, 1.0, 0), ("H", -1.15, -0.5, 0.87),
                ("H", -1.15, -0.5, -0.87), ("H", 1.15, -0.5, 0.87), ("H", 1.15, -0.5, -0.87)],
               [(0, 1), (1, 2), (2, 3), (0, 4), (0, 5), (0, 6), (1, 7), (1, 8)], "C₂H₅OH: el alcohol de las bebidas."),
}
MOL_ALIAS = {"h2o": "agua", "co2": "dióxido de carbono", "dioxido de carbono": "dióxido de carbono", "ch4": "metano", "nh3": "amoníaco",
             "amoniaco": "amoníaco", "o2": "oxígeno", "alcohol": "etanol"}


def _benzene():
    atoms, bonds = [], []
    for i in range(6):
        a = i * math.pi / 3
        atoms.append(("C", 1.4 * math.cos(a), 1.4 * math.sin(a), 0))
    for i in range(6):
        a = i * math.pi / 3
        atoms.append(("H", 2.48 * math.cos(a), 2.48 * math.sin(a), 0))
        bonds += [(i, (i + 1) % 6), (i, i + 6)]
    return atoms, bonds, "C₆H₆: un anillo de seis carbonos con los electrones compartidos por todo el anillo."


MOLECULES["benceno"] = _benzene()


def planet_scene(name):
    p = PLANETS[name]
    items = [{"type": "sphere", "id": name, "label": name.capitalize(), "r": 0.62, "color": p["c"], "color2": p["c2"], "texture": p["tex"],
              "spin": 0.25, "detail": 2}]
    if p.get("ring"):
        items.append({"type": "ring", "id": "anillos", "label": "Anillos", "r": 0.98, "width": 0.3 if name == "saturno" else 0.12,
                      "tilt": [0.45, 0, 0.12] if name == "saturno" else [1.45, 0, 0.1], "color": "#BFA77A" if name == "saturno" else "#7FB8C8",
                      "color2": "#F2E2B8", "detail": 3.2})
        items[0]["tilt"] = items[1]["tilt"]
    if name == "tierra":
        items.append({"type": "sphere", "id": "luna", "label": "Luna", "pos": [1.0, 0.12, 0], "r": 0.12, "color": "#9A9AA2", "color2": "#E6E6EA",
                      "texture": "craters", "orbit": 0.35, "detail": 0.5})
    if name == "júpiter":
        items.append({"type": "sphere", "id": "mancha", "label": "Gran Mancha Roja", "pos": [0.43, -0.22, 0.38], "r": 0.08,
                      "color": "#C8462E", "color2": "#F08A4B", "spin": 0.25, "detail": 0.25})
    return {"title": name.capitalize(), "items": items}, p["fact"]


def solar_scene():
    order = ["mercurio", "venus", "tierra", "marte", "júpiter", "saturno", "urano", "neptuno"]
    items = [{"type": "sphere", "id": "sol", "label": "Sol", "r": 0.2, "color": "#FFB347", "color2": "#FFF1A8", "texture": "swirl", "spin": 0.3, "detail": 2.2}]
    for i, n in enumerate(order):
        p = PLANETS[n]
        d = 0.32 + 0.95 * math.log10(1 + p["d"] * 3) / math.log10(1 + 30.1 * 3)   # distancias comprimidas (logarítmicas)
        r = 0.022 + 0.06 * (p["km"] / 69911) ** 0.5
        a = i * 2.3
        items.append({"type": "ring", "r": d, "width": 0.004, "color": "#1F4E6E", "color2": "#2F7FA8", "detail": 0.18, "glow": 0.7})
        items.append({"type": "sphere", "id": n, "label": n.capitalize(), "pos": [round(d * math.cos(a), 3), 0, round(d * math.sin(a), 3)], "r": r,
                      "color": p["c"], "color2": p["c2"], "texture": p["tex"], "orbit": round(0.5 / p["per"] ** 0.5, 3), "spin": 0.5, "detail": 0.4})
    return {"title": "Sistema solar", "items": items, "autorotate": 0.05, "pitch": 0.5}, "Ocho planetas; las distancias están comprimidas para que entren: en escala real, Neptuno estaría 77 veces más lejos que Mercurio."


def atom_scene(word):
    sym, z = ELEMENTS[word]
    shells, left = [], z
    for cap in (2, 8, 18, 32, 32, 18, 8):
        if left <= 0:
            break
        shells.append(min(cap, left))
        left -= cap
    items = [{"type": "points", "id": "núcleo", "label": f"Núcleo ({z} protones)", "r": 0.1 + 0.012 * z ** 0.5, "color": "#FF6A4A", "color2": "#5FA8FF", "detail": 0.8}]
    for s, n in enumerate(shells):
        R = 0.32 + s * (0.62 / max(1, len(shells)))
        items.append({"type": "ring", "r": round(R, 3), "width": 0.006, "color": "#2F6FA8", "color2": "#5FE8FF", "detail": 0.25})
        for e in range(n):
            a = e * 2 * math.pi / n
            items.append({"type": "sphere", "r": 0.028, "pos": [round(R * math.cos(a), 3), 0, round(R * math.sin(a), 3)], "color": "#9FF6FF",
                          "color2": "#EAF6FF", "orbit": round(0.9 / (s + 1), 3), "detail": 0.06})
    items[0]["label"] = f"Núcleo: {z} protones"
    name = word.capitalize()
    return {"title": f"Átomo de {name} ({sym})", "items": items, "autorotate": 0.1, "pitch": 0.75}, f"{name}: {z} electrones en {len(shells)} capa{'s' if len(shells) > 1 else ''} ({', '.join(map(str, shells))})."


def molecule_scene(name):
    atoms, bonds, fact = MOLECULES[name]
    span = max(max(abs(a[1]), abs(a[2]), abs(a[3])) for a in atoms) or 1
    k = 0.75 / span
    items = []
    for i, j in bonds:
        a, b = atoms[i], atoms[j]
        items.append({"type": "line", "from": [a[1] * k, a[2] * k, a[3] * k], "to": [b[1] * k, b[2] * k, b[3] * k], "color": "#5FA8C8", "color2": "#BFEFFF", "detail": 0.6})
    for el, x, y, z in atoms:
        r = 0.08 if el == "H" else 0.15
        items.append({"type": "sphere", "id": el, "label": el, "pos": [round(x * k, 3), round(y * k, 3), round(z * k, 3)], "r": r,
                      "color": CPK.get(el, "#C8C8C8"), "color2": "#FFFFFF", "detail": 0.6 if el == "H" else 1})
    return {"title": f"Molécula de {name}", "items": items, "autorotate": 0.25}, fact


def dna_scene():
    return {"title": "ADN", "items": [{"type": "helix", "id": "adn", "label": "Doble hélice", "r": 0.3, "h": 2.0, "turns": 3.2, "color": "#5FE8FF",
                                        "color2": "#A57CFF", "spin": 0.4, "detail": 3}]}, "Dos hebras enrolladas; los peldaños son pares de bases: A con T y C con G."


SHAPES = {"cubo": {"type": "box", "size": [1, 1, 1]}, "esfera": {"type": "sphere", "r": 0.7}, "cilindro": {"type": "cylinder", "r": 0.4, "h": 1.3},
          "cono": {"type": "cone", "r": 0.55, "h": 1.3}, "dona": {"type": "torus", "r": 0.6, "tube": 0.22}, "toro": {"type": "torus", "r": 0.6, "tube": 0.22},
          "pirámide": {"type": "cone", "r": 0.7, "h": 1.2}, "prisma": {"type": "box", "size": [1.2, 0.6, 0.6]}}


def recipe(what):
    w = what.lower().strip(" .¡!¿?")
    w = re.sub(r"^(?:el|la|los|las|un|una|del|de)\s+", "", w)
    w = ALIASES.get(w, w)
    if w in PLANETS:
        return planet_scene(w)
    if re.fullmatch(r"(?:el )?sistema solar|(?:los )?planetas", w):
        return solar_scene()
    if m := re.fullmatch(r"(?:un )?[aá]tomo de (\w+)", w):
        word = m.group(1)
        if word in ELEMENTS:
            return atom_scene(word)
    if m := re.fullmatch(r"(?:una )?mol[eé]cula de (.+)", w):
        n = MOL_ALIAS.get(m.group(1), m.group(1))
        if n in MOLECULES:
            return molecule_scene(n)
    if w in MOLECULES or w in MOL_ALIAS:
        return molecule_scene(MOL_ALIAS.get(w, w))
    if re.fullmatch(r"(?:el )?adn|(?:una )?doble h[eé]lice", w):
        return dna_scene()
    if w in SHAPES:
        it = {**SHAPES[w], "id": w, "label": w.capitalize(), "color": "#5FE8FF", "color2": "#EAF6FF", "detail": 3}
        return {"title": w.capitalize(), "items": [it]}, None
    return None


# --- escenas de Claude ----------------------------------------------------------------------------------------
SCHEMA = """Devolvé SOLO un JSON (sin markdown) con esta forma:
{"title": "...", "say": "una o dos frases para decir en voz alta explicándolo", "items": [ ... ]}
Cada item es una pieza 3D con "type" en: sphere(r, texture: plain|bands|continents|craters|swirl), ring(r, width, tilt), torus(r, tube),
box(size:[x,y,z]), cylinder(r,h), cone(r,h), helix(r,h,turns), points(r: nube), line(from,to, arrow:true|false), curve(points:[[x,y,z],...]),
surface(grid: matriz de alturas, hasta 24x24), bars(values:[...], labels:[...]).
Comunes: "id", "label" (corto, en castellano; solo en las piezas importantes, máximo 12), "pos":[x,y,z], "tilt":[rx,ry,rz] en radianes,
"color" y "color2" (hex), "spin" (giro propio, 0 a 1), "orbit" (giro alrededor del centro, 0 a 1), "detail" (0.2 a 3: cuánto de las
partículas le toca). Unidades: todo entra en una esfera de radio 1 (x a la derecha, y arriba, z hacia el que mira). Máximo 30 items.
Pensalo como un modelo didáctico lindo y reconocible, con colores realistas y las partes importantes con label."""


def _valid(scene):
    """Recorta lo que venga de Claude a algo seguro y dibujable."""
    ok_types = {"sphere", "ring", "torus", "box", "cylinder", "cone", "helix", "points", "line", "curve", "surface", "graph", "bars"}
    num = lambda v, lo, hi, d: max(lo, min(hi, float(v))) if isinstance(v, (int, float)) else d
    vec = lambda v: [num(x, -2, 2, 0) for x in v[:3]] if isinstance(v, list) and len(v) >= 3 else None
    items = []
    for it in (scene.get("items") or [])[:30]:
        if not isinstance(it, dict) or it.get("type") not in ok_types:
            continue
        out = {"type": it["type"]}
        for k in ("id", "label", "color", "color2", "texture"):
            if isinstance(it.get(k), str):
                out[k] = it[k][:40]
        for k, lo, hi in (("r", 0.01, 1.2), ("width", 0.002, 0.6), ("tube", 0.01, 0.5), ("h", 0.05, 2.2), ("turns", 0.5, 8), ("spin", -2, 2),
                          ("orbit", -2, 2), ("detail", 0.05, 4), ("glow", 0.2, 2)):
            if k in it:
                out[k] = num(it[k], lo, hi, None)
        for k in ("pos", "tilt", "size", "from", "to"):
            if (v := vec(it.get(k))) is not None:
                out[k] = v
        if isinstance(it.get("points"), list):
            out["points"] = [p for p in (vec(p) for p in it["points"][:64]) if p]
        if isinstance(it.get("grid"), list):
            out["grid"] = [[num(x, -10, 10, 0) for x in row[:24]] for row in it["grid"][:24] if isinstance(row, list)]
        if isinstance(it.get("values"), list):
            out["values"] = [num(x, -1e9, 1e9, 0) for x in it["values"][:16]]
            out["labels"] = [str(x)[:16] for x in (it.get("labels") or [])[:16]]
        if it["type"] == "graph":
            out["nodes"] = [{"id": str(n.get("id"))[:30], "label": str(n.get("label", n.get("id")))[:30], "group": int(num(n.get("group", 0), 0, 9, 0))}
                            for n in (it.get("nodes") or [])[:24] if isinstance(n, dict) and n.get("id")]
            out["edges"] = [[str(a)[:30], str(b)[:30]] for a, b in ((e if isinstance(e, list) and len(e) == 2 else (None, None)) for e in (it.get("edges") or [])[:48]) if a]
        items.append({k: v for k, v in out.items() if v is not None})
    return {"title": str(scene.get("title", ""))[:50], "items": items}


def _ask_json(prompt, model="sonnet", timeout=90):
    import chats
    out = chats._ask_claude_model(prompt, model, timeout) or ""
    m = re.search(r"\{.*\}", out, re.S)
    return json.loads(m.group(0)) if m else None


def claude_scene(what):
    data = _ask_json(f"Armá un holograma 3D didáctico de: {what}\n\n{SCHEMA}")
    if not data:
        return None, None
    scene = _valid(data)
    return (scene if scene["items"] else None), str(data.get("say", ""))[:400]


def concept_map(topic):
    data = _ask_json(f"Mapa conceptual de «{topic}» para estudiar. Devolvé SOLO JSON (sin markdown): {{\"title\": \"...\", \"say\": \"una frase que "
                     f"resuma la idea central\", \"nodes\": [{{\"id\": \"a\", \"label\": \"concepto corto (máx 3 palabras)\", \"group\": 0}}], "
                     f"\"edges\": [[\"a\", \"b\"]]}}. Entre 8 y 14 nodos; el primero es el concepto central (group 0); agrupá con group 1..4 "
                     f"por subtema. En castellano.", "sonnet", 90)
    if not data or not data.get("nodes"):
        return None, None
    scene = _valid({"title": data.get("title") or topic, "items": [{"type": "graph", "nodes": data["nodes"], "edges": data.get("edges", [])}]})
    scene["autorotate"] = 0.08
    return scene, str(data.get("say", ""))[:300]


# --- mandar al HUD -----------------------------------------------------------------------------------------------
def show(scene, ttl=TTL):
    state["scene"] = scene
    state["until"] = time.time() + ttl / 1000
    ui_bus.send("holo", op="show", scene=scene, ttl=ttl)


def active():
    return state["scene"] is not None and time.time() < state["until"]


def touch():
    """Cada orden de voz le da otros 3 minutos."""
    state["until"] = time.time() + TTL / 1000


def camera(action, **kw):
    touch()
    ui_bus.send("holo", op="camera", action=action, **kw)


def clear():
    state["scene"] = None
    state["quiz"] = None
    ui_bus.send("holo", op="clear")


def labels():
    return [it.get("label") or it.get("id") for it in (state["scene"] or {}).get("items", []) if it.get("label") or it.get("id")]


# --- quiz -----------------------------------------------------------------------------------------------------------
def make_quiz(topic, n=5):
    data = _ask_json(f"Quiz de {n} preguntas de opción múltiple sobre «{topic}», en castellano, para estudiar. Devolvé SOLO JSON (sin markdown): "
                     f"{{\"title\": \"...\", \"questions\": [{{\"q\": \"pregunta corta\", \"options\": [\"a\", \"b\", \"c\", \"d\"], \"answer\": 0, "
                     f"\"why\": \"explicación de una frase\"}}]}}. Cuatro opciones cortas; answer es el índice correcto (0 a 3); variá la posición.",
                     "sonnet", 90)
    qs = [q for q in (data or {}).get("questions", []) if isinstance(q, dict) and len(q.get("options", [])) == 4 and q.get("answer") in (0, 1, 2, 3)]
    return qs[:n] or None


def _quiz_card(chosen=None, correct=None, note=None):
    qz = state["quiz"]
    if not qz or qz["i"] >= len(qz["qs"]):   # el quiz se cortó mientras esperaba para pasar de pregunta
        return
    q = qz["qs"][qz["i"]]
    ui_bus.send("holo", op="quiz", q=q["q"], options=q["options"], chosen=chosen, correct=correct, score=qz["score"], i=qz["i"] + 1, n=len(qz["qs"]), note=note)


def _say_question():
    qz = state["quiz"]
    q = qz["qs"][qz["i"]]
    return f"Pregunta {qz['i'] + 1}: {q['q']} " + " ".join(f"{'ABCD'[i]}: {o}." for i, o in enumerate(q["options"]))


LETTER = re.compile(r"^(?:\w+,\s*)?(?:es |la |opci[oó]n |respuesta )*(?P<l>[abcd])[.!]*$", re.I)
ORDINAL = re.compile(r"\b(?:la )?(?P<o>primera|segunda|tercera|cuarta)\b", re.I)


def _answer(t):
    qz = state["quiz"]
    q = qz["qs"][qz["i"]]
    if m := LETTER.match(t):
        pick = "abcd".index(m.group("l").lower())
    elif m := ORDINAL.search(t):
        pick = ["primera", "segunda", "tercera", "cuarta"].index(m.group("o").lower())
    elif re.search(r"\bno (?:s[eé]|tengo idea)\b|\bpaso\b", t, re.I):
        pick = None
    else:
        low = t.lower()
        pick = next((i for i, o in enumerate(q["options"]) if o.lower() in low or low in o.lower()), -1)
        if pick == -1:
            return None
    right = pick == q["answer"]
    qz["score"] += right
    _quiz_card(chosen=pick, correct=q["answer"], note=q.get("why"))
    head = "¡Bien!" if right else (f"No, era la {'ABCD'[q['answer']]}: {q['options'][q['answer']]}." if pick is not None else
                                   f"Era la {'ABCD'[q['answer']]}: {q['options'][q['answer']]}.")
    msg = f"{head} {q.get('why', '')}".strip()
    qz["i"] += 1
    if qz["i"] >= len(qz["qs"]):
        total = len(qz["qs"])
        msg += f" Terminamos: {qz['score']} de {total}." + (" ¡Impecable!" if qz["score"] == total else "")
        state["quiz"] = None
        threading.Timer(6, lambda: ui_bus.send("holo", op="quiz_end")).start()
        return msg
    threading.Timer(3.5, _quiz_card).start()   # deja ver la correcta y pasa a la siguiente
    return msg + " " + _say_question()


# --- voz --------------------------------------------------------------------------------------------------------
SHOW = re.compile(r"^(?:\w+,\s*)?(?:mostrame|haceme|armame|dibujame|proyect[aá]me|quiero ver)\s+(?:un |el )?holograma (?:de |del )?(?P<a>.+?)[.!?]*$|"
                  r"^(?:\w+,\s*)?(?:mostrame|haceme|armame|dibujame|quiero ver)\s+(?P<b>.+?)\s+en (?:3d|3 d|tres d|tres dimensiones|holograma)[.!?]*$|"
                  r"^(?:\w+,\s*)?holograma (?:de |del )(?P<c>.+?)[.!?]*$", re.I)
MAP = re.compile(r"\b(?:haceme|armame|mostrame|dibujame)\s+un mapa conceptual (?:de |del |sobre )(?P<t>.+?)[.!?]*$", re.I)
QUIZ = re.compile(r"\b(?:tomame|haceme|armame|dame)\s+un (?:quiz|cuestionario|test)\s+(?:de |del |sobre )(?P<t>.+?)[.!?]*$", re.I)
QUIZ_END = re.compile(r"\b(?:cort[aá]|termin[aá]|par[aá]|cancel[aá]) (?:el |con el )?(?:quiz|cuestionario|test)\b", re.I)
CLOSE = re.compile(r"\b(?:cerr[aá]|sac[aá]|apag[aá]|borr[aá]|guard[aá])\s+(?:el )?holograma\b|^(?:listo,? )?sac[aá]lo[.!]*$", re.I)
ROT = re.compile(r"\b(?:gir[aá]lo|rot[aá]lo|d[aá]lo vuelta|gir[aá](?:lo)? (?:a|para|hacia) la (?P<d>derecha|izquierda)|gir[aá] un poco)\b", re.I)
ZOOM_IN = re.compile(r"\b(?:acerc[aá](?:lo|me|melo)?|agrand[aá]lo|hac[eé] zoom|zoom|m[aá]s cerca|m[aá]s grande)\b", re.I)
ZOOM_OUT = re.compile(r"\b(?:alej[aá](?:lo)?|achic[aá]lo|m[aá]s lejos|m[aá]s chico)\b", re.I)
VIEW = re.compile(r"\b(?:mostr[aá](?:me)?(?:lo)?|ve(?:rlo)?|mir[aá](?:lo)?)\s+(?:desde )?(?:de |por )?(?P<v>arriba|abajo|costado|frente|atr[aá]s)\b", re.I)
EXPLODE = re.compile(r"\b(?:separ[aá](?:lo| las piezas| las partes)|desarm[aá]lo|explot[aá]lo|abr[ií]lo)\b", re.I)
JOIN = re.compile(r"\b(?:junt[aá](?:lo| las piezas| las partes)|arm[aá]lo|cerr[aá]lo de nuevo)\b", re.I)
STILL = re.compile(r"\b(?:par[aá] de girar|dej[aá] de girar|quieto|frenalo|fren[aá]lo)\b", re.I)
SPIN = re.compile(r"\b(?:segu[ií] girando|que gire|hacelo girar|hac[eé]lo girar)\b", re.I)
RESET = re.compile(r"\b(?:volv[eé] a como estaba|centr[aá]lo|reset(?:e[aá])?lo|como al principio)\b", re.I)
HIGHLIGHT = re.compile(r"\b(?:mostrame|marc[aá](?:me)?|resalt[aá](?:me)?|señal[aá](?:me)?|d[oó]nde (?:est[aá]n?|queda))\s+(?:el |la |los |las )?(?P<p>[\wáéíóúñ ]+?)[.!?]*$", re.I)
NO_HL = re.compile(r"\b(?:sac[aá] el resaltado|mostr[aá] todo|todo de nuevo)\b", re.I)


def handle(text):
    t = text.strip(" ¡¿?")
    if state["quiz"]:
        if QUIZ_END.search(t):
            qz = state["quiz"]
            state["quiz"] = None
            ui_bus.send("holo", op="quiz_end")
            return f"Cortamos el quiz: {qz['score']} de {qz['i']}.", None
        if (r := _answer(t)) is not None:
            return r, None
    if m := QUIZ.search(t):
        topic = m.group("t")
        qs = make_quiz(topic)
        if not qs:
            return f"No me salió armar el quiz de {topic}. ¿Probamos con otro tema?", None
        state["quiz"] = {"qs": qs, "i": 0, "score": 0, "topic": topic}
        _quiz_card()
        return f"Dale, {len(qs)} preguntas de {topic}. Contestame con la letra. " + _say_question(), None
    if m := MAP.search(t):
        topic = m.group("t")
        scene, say = concept_map(topic)
        if not scene:
            return f"No me salió el mapa conceptual de {topic}.", None
        show(scene)
        return say or f"Ahí tenés el mapa conceptual de {topic}.", None
    if m := SHOW.match(t):
        what = (m.group("a") or m.group("b") or m.group("c")).strip()
        got = recipe(what)
        if got:
            scene, fact = got
        else:
            scene, fact = claude_scene(what)
            if not scene:
                return f"No me salió el holograma de {what}. ¿Me lo pedís de otra forma?", None
        show(scene)
        return (fact or f"Ahí lo tenés: {scene.get('title') or what}.") + " Podés decirme «giralo», «acercá» o «separá las piezas».", None
    if not active():
        return None, None
    # Con un holograma en pantalla: manejarlo por voz.
    if CLOSE.search(t):
        clear()
        return "Listo, lo guardo.", None
    if m := ROT.search(t):
        d = (m.group("d") or "derecha").lower()
        camera("rotate", dx=1.1 if d == "derecha" else -1.1, dy=0)
        return "Ahí va.", None
    if ZOOM_IN.search(t):
        camera("zoom", factor=1.5)
        return "Más cerca.", None
    if ZOOM_OUT.search(t):
        camera("zoom", factor=0.66)
        return "Más lejos.", None
    if m := VIEW.search(t):
        v = {"arriba": "top", "abajo": "below", "costado": "side", "frente": "front", "atrás": "back", "atras": "back"}[m.group("v").lower()]
        camera("view", view=v)
        return {"top": "Desde arriba.", "below": "Desde abajo.", "side": "De costado.", "front": "De frente.", "back": "Desde atrás."}[v], None
    if EXPLODE.search(t):
        camera("explode", on=True)
        return "Separo las piezas.", None
    if JOIN.search(t):
        camera("explode", on=False)
        return "Las junto.", None
    if STILL.search(t):
        camera("spin", on=False)
        return "Quieto.", None
    if SPIN.search(t):
        camera("spin", on=True)
        return "Gira de nuevo.", None
    if RESET.search(t):
        camera("reset")
        return "Como al principio.", None
    if NO_HL.search(t):
        touch()
        ui_bus.send("holo", op="highlight", id=None)
        return "Todo de nuevo.", None
    if m := HIGHLIGHT.search(t):
        part = m.group("p").strip().lower()
        hit = next((l for l in labels() if part in l.lower() or l.lower() in part), None)
        if hit:
            touch()
            ui_bus.send("holo", op="highlight", id=hit)
            return f"Ahí: {hit}.", None
    return None, None
