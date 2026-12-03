# MOTORES — Her que se nota viva

Pedido de Ale (3/12/2026): que Her se note viva, como Her y Jarvis de las películas. Nada básico. **Se construyen MOTORES
generales y reusables; cada función sale de un motor** (ej.: no "un planeta", sino un motor de hologramas que muestra
cualquier cosa; el planeta es una prueba).

Reglas: un motor por vez y sus funciones de a una; cada una se prueba con una frase real, commit y push. Lo visual, con
captura comparada antes de darlo por bueno (si queda básico, se rehace). ⏱ charla ≤ 200 ms extra; HUD a 60 fps. Si algo
falla 2 veces → PROBLEMAS.md. Nada que gaste plata ni borre cosas de Ale. En pruebas nunca se tocan sus apps reales
(HUD de prueba en una ventana propia, nunca el que está abierto). Motor terminado → RESUMEN.md con frases para probar.
Si se corta: la próxima sesión arranca con **"Seguí desde MOTORES.md"** (mirar la sección Estado al final).

## La lista (tal cual)

**MOTOR 1 · FORMAS DEL NÚCLEO** (morphing a 60 fps en GPU, transiciones suaves)
1 Cambia de forma por estado: esfera, anillo, columna, rueda, pulso · 2 Expresión según su ánimo · 3 Destello al hacer
un chiste · 4 Mira hacia donde pasa algo · 5 Respira y se achica cuando no estás · 6 Se arma desde pedazos al arrancar ·
7 Alerta roja · 8 Partículas que bailan con la música

**MOTOR 2 · HOLOGRAMAS** (el núcleo se transforma en lo que explica, 3D, girable por voz)
9 Cualquier objeto o concepto en 3D · 54 Moverlos y acercarlos por voz · 58 Mapas conceptuales y quiz en el HUD ·
10 Mover ventanas entre monitores con animación

**MOTOR 3 · VISIÓN** (local, se carga solo cuando hace falta porque la VRAM está casi llena; la pantalla nunca va a Claude)
11 "¿Qué estoy viendo?" · 12 Ve un error y ofrece ayuda · 13 Sabe si juego, estudio o boludeo · 14 Me acompaña y
comenta al jugar · 15 Modo taller al programar · 16 Lee y resume el documento abierto · 17 Webcam: sabe si estoy
(opcional) · 19 Hay alguien más: baja lo privado · 20 "Mirá esto" con una foto · 59 Explica código o errores en simple

**MOTOR 4 · VOZ EXPRESIVA**
21 Risas, suspiros y "mmm" · 24 Juguetona de noche, directa de día · 25 Tararea · 26 Compone una melodía corta ·
27 Cuento para dormir con mi día · 18 Nota cansancio en mi voz

**MOTOR 5 · PERSONALIDAD Y VIDA PROPIA** (Fase 2 de VISION, 57 a 61)
22 Chistes internos que vuelve a usar · 23 Discute si no está de acuerdo · 28 Silencios cómodos · 29 Modo acompañar ·
30 Me imita jodiendo · 31 Personalidad que crece sola · 32 Tiempo libre: escucha música, lee, investiga · 33 Me cuenta
lo que descubrió · 34 Diario propio · 35 Propone funciones para ella · 36 Se programa mejoras y yo apruebo antes de
instalar · 37 Opina de mis series y juegos · 38 "Hace 2 días que no hablamos"

**MOTOR 6 · AMBIENTES** (luces RGB + música + colores del HUD + fondo)
39 Según clima, hora y ánimo · 40 Modo película · 41 Modo fiesta · 42 Modo foco · 43 Amanecer que me despierta ·
44 Avisos con luces · 45 Fondo según el clima · 60 Protocolo "me voy"

**MOTOR 7 · TIEMPO Y VIDA**
46 Reloj relativo ("llevás 3 horas, afuera es de noche") · 47 Medalla del día en el HUD · 48 Diario del capitán ·
49 Ánimo semanal en gráfico · 50 Pregunta por cosas que le conté · 51 Agua, pausa y estiramiento · 52 Avisos con tiempo
y qué llevar

**MOTOR 8 · CONTROL TOTAL**
53 Usar la PC entera hablando · 55 Ordenar el escritorio con animación · 56 Resumir videos de YouTube · 57 Proponer
automatizaciones de mi rutina

---

## Lo que ya hay (base sobre la que se construye)

- HUD: `hud/` (TypeScript + three.js WebGPU/TSL, compila con vite → `hud/dist`). Núcleo = `render/ParticleCore.ts`
  (capas corazón/manto/órbitas/polvo, todo en GPU con semillas fijas) + `render/CoreVisual.ts` (uniformes: glow,
  turbulence, voice, breath, alert, flash, build, bass/mid/high, warm, night, scene). Estados en `state/coreState.ts`
  (idle, listening, processing, speaking, waiting, error…). Música: `director/music.ts` con `media.spectrum` (16 bandas).
- Puente: Python → `ui_bus.send(kind, …)` (UDP 47811) → `ui.py` → `hud_server.py` (SSE) → `hud/main.ts` (switch por `k`).
- Voz: Kokoro (`speak.py`), tono por hora (`tone.py`), risas/pausas (catálogo 26), prosodia de Ale (`prosody.py`).
- Memoria/charla: `memory`, `moods`, `growth`, `opinions`, `initiative`, `silence`, `phrases`, `retake`, `journal`.
- PC: `rgb.py` (OpenRGB), `media.py`, `apps.py`, `winmove.py`, `tidy.py`, `explain.py` (OCR local + Qwen), `presence.py`.
- GPU: RTX 3070, 8 GB (≈6 GB ocupados con Whisper + Kokoro + Qwen3 8B en Ollama).

---

## Diseño de cada motor

### MOTOR 1 · Formas del núcleo — `hud/scene/render/CoreShape.ts` + `director/expression.ts`, Python `core.py`
**Qué hace.** Cada partícula del núcleo calcula en la GPU su posición en N formas a la vez (a partir de su semilla fija)
y mezcla entre ellas con pesos que cambian con resortes: el morphing es gratis para la CPU (solo cambian uniformes) y va
a 60 fps con cualquier cantidad de partículas. Encima, capas de "gesto": expresión (ojos/boca hechos de partículas del
manto, como GERTY), mirada (desplaza el centro de brillo y gira el núcleo hacia un punto), respiración/escala, destello,
alerta (rojo + pulso + vibración), ensamblado (piezas que vuelan desde afuera), y baile (bandas de música → radio,
turbulencia, color, por anillo de frecuencia).
**Recibe.** `core.shape {shape: sphere|ring|column|wheel|pulse|<nombre>, ms}` · `core.mood {mood: alegre|curiosa|
tranquila|preocupada|triste|traviesa|cansada, intensity}` · `core.flash {kind: joke|ok|idea}` · `core.look {x, y}` (en
coordenadas de pantalla; HUD lo convierte) · `core.sleep {on}` · `core.alert {level: red|off, reason}` · `core.assemble {}`
· estado ya existente (`state`) y `spectrum` (música).
**Expone (Python, `core.py`).** `shape(name)`, `mood(name, intensity)`, `flash(kind)`, `look(x, y)`, `sleep(on)`,
`alert(on, reason)`, `assemble()`; y una tabla estado→forma por defecto (idle=esfera, listening=anillo, processing=rueda,
speaking=pulso, executing=columna) que cualquier módulo puede pisar un rato.
**Lo usan.** 1-8; Motor 2 (el holograma arranca como un morph del núcleo), Motor 4 (pulso con la voz, destello al reír),
Motor 5 (ánimo propio → expresión), Motor 6 (colores del ambiente, alerta), Motor 7 (medalla sale del núcleo).

### MOTOR 2 · Hologramas — `hud/scene/render/Hologram.ts` + `holo/` (generadores), Python `holo.py`
**Qué hace.** Convierte un pedido en una **escena declarativa** (JSON chico) que el HUD dibuja con partículas y líneas en
el estilo del núcleo: las partículas del núcleo "vuelan" a la forma nueva (mismo morph del Motor 1) y al terminar vuelven.
Primitivas genéricas: `sphere`, `ring`, `box`, `cylinder`, `torus`, `points` (nube), `line`/`arc`, `label`, `surface`
(función z=f(x,y)), `graph` (nodos+aristas con layout de fuerzas), `chart` (barras/líneas/torta en 3D), `map` (contornos
geográficos simplificados), `mesh` (puntos muestreados de un modelo .glb/.obj local si hay). Cada primitiva acepta
posición, escala, color, rotación, animación (`spin`, `orbit`, `pulse`). Un "intérprete" en Python arma la escena:
primero recetas locales (planetas con datos reales, moléculas por SMILES/PubChem local, gráficos de datos de Her),
si no, Claude Sonnet devuelve la escena en el mismo JSON (validado y recortado). Cámara con estado: `rotate`, `zoom`,
`pan`, `focus <parte>`, `explode` (separa piezas), `reset`.
**Recibe.** `holo.show {scene, title, ttl}` · `holo.camera {op, amount, target}` · `holo.highlight {id}` · `holo.clear`.
**Expone (Python).** `show(scene)`, `make(pedido) → scene`, `camera(op…)`, `clear()`; validador de escenas.
**Lo usan.** 9 (cualquier cosa en 3D), 54 (moverlo por voz = `holo.camera`), 58 (mapa conceptual = `graph`; quiz =
escena con tarjeta + respuestas que se iluminan), 10 (ventanas: la animación de "traslado" entre monitores usa el
mismo sistema de partículas en una capa de overlay; el movimiento real lo hace `winmove.py`), Motor 7 (gráfico de ánimo
= `chart`), Motor 8 (ordenar escritorio: íconos como partículas que viajan a sus carpetas).

### MOTOR 3 · Visión — `vision.py` (+ `vision_ctx.py` para el contexto continuo)
**Qué hace.** Un modelo de visión local en Ollama (chico, p. ej. `qwen2.5vl:3b` o `moondream`), que **se carga solo
cuando hace falta y se descarga después** (keep_alive corto); si la VRAM no alcanza, primero libera a Qwen3 8B (lo
vuelve a cargar Ollama la próxima vez que haga falta). Fuentes: captura de un monitor/ventana (sin el HUD ni Her), foto
de un archivo, cámara web (opcional, apagada de fábrica). Salidas: descripción, texto (OCR de Windows, ya existente),
clasificación de actividad (juego/estudio/código/video/ocio), detección de error en pantalla, conteo de personas. Nada
de lo visto va a Claude: si hace falta razonar más, el texto extraído va a Qwen local. Un "vigía" de fondo liviano
(cada 20-60 s, solo título de ventana + OCR de baja frecuencia + clasificación barata) decide cuándo vale la pena mirar
con el modelo grande.
**Recibe.** `look(fuente, pregunta)`, `classify()`, `watch(callback)`, `camera_presence()`.
**Lo usan.** 11, 12, 13, 14, 15, 16, 17, 19, 20, 59; Motor 1 (mira hacia donde pasa algo), Motor 6 (modo foco
automático), Motor 8 (automatizaciones vistas).

### MOTOR 4 · Voz expresiva — `voicefx.py` (sobre `speak.py`)
**Qué hace.** Un marcado de expresión dentro del texto que dice Her: `[risa]`, `[risita]`, `[suspiro]`, `[mmm]`,
`[ah]`, `[pausa]`, `[susurro]…[/susurro]`, `[canto nota=… ]…[/canto]`, `[tararea]` y prosodia por tramo (velocidad,
volumen, altura). Cada marca se resuelve con sonidos sintetizados en la PC (formantes + ruido modelado, mezclados con la
voz de Kokoro y con el mismo timbre, sin samples de nadie) o con transformación de la voz (pitch-shift por tramo,
time-stretch). El canto/tarareo usa un sintetizador de melodía (notas → Kokoro en sílabas sostenidas y afinadas por
PSOLA, o un "hum" sintetizado) y un compositor de melodías cortas (escala + ritmo + motivo según el ánimo). Estilo por
hora/ánimo: perfiles (noche juguetona / día directa) que cambian velocidad, pausas y frecuencia de marcas. Escucha de
Ale: el análisis de `prosody.py` alimenta "cansancio" (ritmo, energía, bostezos) → evento para Motor 5/7.
**Recibe.** texto con marcas; `style(perfil)`; `melody(ánimo, segundos)`; señales de prosodia.
**Lo usan.** 21, 24, 25, 26, 27, 18; Motor 1 (destello en la risa, pulso con la voz), Motor 5 (lo que dice con
personalidad), Motor 6 (amanecer que habla).

### MOTOR 5 · Personalidad y vida propia — `self_life.py` (+ `persona.py`)
**Qué hace.** Un "yo" persistente en her.db: rasgos con valores que cambian despacio (curiosidad, humor, ternura,
terquedad…), gustos propios (música, temas, series/juegos) con opiniones que se forman y se recuerdan, chistes
internos (frase + contexto + cuándo se rió Ale) con reglas de reuso, y un **ciclo de vida** de fondo: cuando Ale no
está o está ocupado, Her tiene "tiempo libre" (escucha un tema y lo analiza, lee un artículo, investiga algo que le dio
curiosidad de la charla), escribe en su diario y guarda lo que quiere contar después. Un selector de momento decide
cuándo hablar (no interrumpe, respeta silencios y modo acompañar). Auto-mejora: propone funciones nuevas y las puede
programar en una rama aparte (Claude Code, misión con tope), corre las pruebas y **pide aprobación antes de instalar**.
**Recibe.** charla (turnos), ánimo de Ale, presencia, tiempo libre; `approve(id)`.
**Lo usan.** 22, 23, 28, 29, 30, 31-38; Motor 1 (expresión según su ánimo), Motor 4 (cómo lo dice).

### MOTOR 6 · Ambientes — `ambience.py`
**Qué hace.** Una escena de ambiente = {luces RGB (color, brillo, efecto, transición), música (lista/estilo/volumen),
colores del HUD (paleta, intensidad), fondo de pantalla (generado localmente), avisos (voz / luz / nada), temporizador,
duración}. Las escenas se definen en datos (no en código) y se mezclan por capas con prioridad (alerta > película >
foco > automática por clima/hora/ánimo). Transiciones suaves (fundido de luces y volumen). Guarda y restaura lo que
había antes. Nunca toca apps reales en pruebas.
**Recibe.** `set(escena, duración)`, `layer(...)`, `clear(escena)`, `notify(aviso, modo)`; clima/hora/ánimo.
**Lo usan.** 39-45, 60; Motor 1 (colores y alerta del núcleo), Motor 7 (amanecer = alarma + ambiente), Motor 3 (foco
automático si detecta estudio).

### MOTOR 7 · Tiempo y vida — `lifetime.py`
**Qué hace.** Un "reloj de vida" que junta lo que Her ya mide (presencia, actividad, pendientes, hábitos, ánimo,
agenda, clima) en una línea de tiempo del día y la semana, y la convierte en: frases de tiempo relativo, logros/medalla
del día (reglas + estilo), diario del capitán (dictado → ordenado), gráficos (usa Motor 2), recordatorios de cuerpo
(agua, pausa, estirar según tiempo sentado real) y avisos con antelación inteligente (cuánto falta, qué llevar según
evento + clima).
**Lo usan.** 46-52.

### MOTOR 8 · Control total — `agentpc.py`
**Qué hace.** Un agente de escritorio por voz: lee la UI de Windows (UI Automation: botones, menús, campos con nombre)
y actúa (clic, escribir, elegir menú, desplazarse) con confirmación para lo riesgoso, mostrando en el HUD qué va a tocar.
Más: animación de lo que hizo (Motor 2), resumen de videos (subtítulos de YouTube → resumen), y detector de rutinas
(secuencias repetidas en el registro de actividad → propuesta de automatización con `routines`).
**Lo usan.** 53, 55, 56, 57.

---

## Estado

- [x] Motor 1 — Formas del núcleo (e48337e) · `core.py`, `hud/scene/state/coreGesture.ts`, `ParticleCore.ts` (shaped/addFace/ecualizador). Prueba visual: `python tools_hudshot.py build` y `shot salida.png eventos.json`
- [ ] Motor 2 — Hologramas
- [ ] Motor 3 — Visión
- [ ] Motor 4 — Voz expresiva
- [ ] Motor 5 — Personalidad y vida propia
- [ ] Motor 6 — Ambientes
- [ ] Motor 7 — Tiempo y vida
- [ ] Motor 8 — Control total

Pausado (para el final): catálogo interno 403 MCP y el resto del nivel 4/5 técnico.
