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

**Agregados el 3/12/2026 (segundo pedido de Ale):**

**MOTOR 10 · CONOCERME** (perfil que usan todos los demás motores)
- Entrevista inicial: la primera vez (o «conoceme») propone charlar media hora. Charla natural, no formulario: gustos
  (tecnología, actores, series, juegos, música, comida), rutina, qué estudia, qué lo pone bien o mal, metas. Repregunta
  y se engancha como una persona.
- Perfil vivo: se guarda en memoria y se actualiza solo en cada charla («me dijiste que te gusta X, ¿seguís?»).
  «¿Qué sabés de mí?» lo muestra en el HUD y se puede corregir o borrar.
- Noticias a su medida: «¿querés las noticias de hoy?» → solo lo que le importa, con datos concretos («la acción de
  Nvidia subió 4 %», «hay tráiler nuevo de Tom Holland»). Avisa sola si sale algo grande.
- Recomendaciones según el perfil; después pregunta qué le pareció, para aprender.
- No se cargan gustos a mano: salen de la entrevista. Lo íntimo queda local (Qwen).

**MOTOR 11 · BITÁCORA** (su libro de memoria)
- Le dicta el día: qué hizo y cómo se sintió («anotá en la bitácora…»), o a la noche Her pregunta «¿querés contarme el
  día?». Si no contesta, no insiste.
- Guarda por fecha: qué hizo, cómo se sintió y con quién, con sus palabras tal cual (solo corrige errores de transcripción).
- «¿Qué hice el martes?», «¿cuándo fui al gym?», «¿cómo estuve esta semana?» → lo busca y lo lee. Calendario en el
  HUD con el ánimo de cada día por color.
- ESCUCHA, NO OPINA: con lo que siente, solo entiende y anota. Nada de consejos, juicios ni «deberías». A lo sumo
  «anotado» o «entiendo». Opina solo si se lo pide.
- HUMOR NEGRO: entiende la joda («me quiero pegar un corchazo», «me mato si pierdo el parcial»). No dramatiza y NUNCA
  llama ni avisa a nadie (policía, emergencias, contactos). Solo si algo suena serio de verdad, pregunta una vez con
  tacto: «¿lo decís en joda o estás mal en serio?». Si está bien, sigue normal. Si está mal, lo escucha y le ofrece el
  número de ayuda gratis (135 en CABA o 0800-999-0091), sin insistir.
- PRIVACIDAD TOTAL: solo Qwen local, nunca a Claude ni a internet, guardada cifrada. Borrar pide confirmación.
- Exportar a PDF o txt.

**MOTOR 12 · OPINIÓN PROPIA** (como Samantha en Her)
- Opiniones de verdad sobre películas, música, juegos, tecnología, ideas y decisiones, dichas con personalidad, no
  «depende de cada uno».
- Puede no estar de acuerdo y discutir con argumentos, con respeto y humor. Si la convence, lo reconoce («ok, me
  ganaste»); si no, se mantiene.
- Sus gustos se forman con el tiempo según lo que «escucha», lee e investiga en su tiempo libre (Motor 5) y se guardan
  en su perfil propio: «¿cuál es tu peli favorita?» siempre da la misma, salvo que cambie de opinión y lo cuente.
- Opina sola cuando viene al caso, sin abusar (la regula la perilla de iniciativa).
- Se acuerda de las discusiones y las retoma («¿seguís pensando que Spider-Man 2 es mejor que No Way Home?»).
- Honestidad: si le pide opinión sincera sobre algo suyo, la da en serio, con tacto.
- Límite: con los sentimientos de Ale y la bitácora NO opina (Motor 11). Ahí solo escucha.

**MOTOR 9 · ESCENAS DE PELÍCULA**
- Interstellar: cuenta regresiva de misión con barra en el HUD («tesis: quedan 12 días»), «hagamos un trato» (negocia:
  estudiás 1 h y te pongo música), modo misión (voz seria, HUD de nave, reporte por fases), dilatación del tiempo en
  joda («1 h de juego = 2 días de tesis»).
- Jarvis: taller holográfico («desarmá esta idea», piezas flotantes con el Motor 2), escaneo de la PC estilo traje
  (animación por CPU, GPU, discos y temperatura con diagnóstico), «a ver qué tenemos» (briefing cinematográfico de un
  tema con paneles).
- Matrix: lluvia de código en el núcleo cuando programa o busca.

**ORDEN (pedido de Ale):** terminar Motor 2 → 10 → 11 → 12 → 3, 4, 5, 6, 7, 8 → al final el 9.

**Agregados el 3/12/2026 (tercer pedido de Ale):**

**MOTOR 14 · VISOR DE PROCESOS** (va después del Motor 2)
- Estilo E.V. (Spider-Man: Brand New Day): blueprint azul noche, líneas cian de 1 px, esquinas en L, títulos en
  mayúsculas con fuente monoespaciada, menú FILE/EDIT/VIEW/TOOLS/SYSTEM/HELP arriba y TERMINAL/SENSORS/WATCH + IP y
  reloj abajo, columnas de números tenues a los costados.
- Cada herramienta o cosa que Her usa abre una MINI VENTANA animada (aparece dibujándose, de líneas a relleno) con
  ícono de línea fina y estado abajo («AGENT ACTIVE», «SENDING», «LOADED»). Se conectan entre sí y con el núcleo con
  líneas de puntos animadas en la dirección de la orden.
- Panel de progreso: título («COMPILANDO…»), etiqueta LOADING en rojo, porcentaje grande, barra y pasos con OK.
- El núcleo NO se va: queda en el centro y las ventanas se abren alrededor. Al terminar, se cierran animadas.
- Tema «E.V.»: «poné el modo E.V.» pasa TODO el HUD a este estilo; «volvé a Jarvis» lo vuelve atrás. Se recuerda el elegido.
- Captura comparando con el estilo de antes antes de darlo por bueno.

**MOTOR 15 · HER EN EL CELULAR**
- Bot de Telegram (gratis) para hablarle y mandarle tareas desde el celu cuando Ale no está en la PC.
- Solo responde a la cuenta de Ale. Lo privado sigue sin ir a Claude.

**ORDEN ACTUALIZADO:** Motor 2 → 14 → 10 → 11 → 12 → 3 → 4 → 5 → 6 → 7 → 8 → 15 → 9.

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

### MOTOR 10 · Conocerme — `profile.py` (perfil) + `interview.py` (entrevista) + `foryou.py` (noticias y recomendaciones)
**Qué hace.** Un perfil estructurado en her.db (`profile_facts`: tema, clave, valor, confianza, fuente = entrevista /
charla / corrección, fecha, privado sí/no, vigente). La **entrevista** es un modo de charla con un guion de temas
(no de preguntas): Her sabe qué temas le faltan cubrir y cuánto, y deja que el cerebro charle libre con una consigna
(«estás conociendo a Ale: preguntá de a una cosa, repreguntá lo interesante, contá algo tuyo»); después de cada turno,
un extractor saca hechos del intercambio (Qwen local si es íntimo, si no Haiku) y los guarda. Se puede pausar y
retomar («seguimos después») y avanza por temas hasta ~30 min. El **perfil vivo**: en charlas normales el mismo
extractor actualiza o marca cambios; si algo es viejo o se contradice, Her lo confirma una vez («¿seguís con X?»).
«¿Qué sabés de mí?» → panel en el HUD (tarjetas por tema) + resumen hablado; «eso no», «borrá lo de X», «ya no me
gusta X» corrigen. **Para vos**: un selector de intereses (perfil → consultas) que alimenta noticias (`news.py` ya
trae titulares; acá se filtran y se buscan datos concretos: cotizaciones, estrenos, tráilers, resultados) y
recomendaciones (series, pelis, música, juegos) con feedback que ajusta la confianza.
**Lo usan.** Motor 5/12 (de qué hablar, qué opinar), 6 (gustos de música por ambiente), 7 (rutina), 3 (qué juego es).

### MOTOR 11 · Bitácora — `diary.py` (+ cifrado con DPAPI de Windows)
**Qué hace.** Entradas por fecha `{fecha, texto tal cual (corregido de transcripción), qué hizo, cómo se sintió,
ánimo -2..+2, con quién, etiquetas}` en `diary.db` aparte, **cifradas con DPAPI** (atadas a tu usuario de Windows;
nada de claves en archivos). Todo el procesamiento con **Qwen local**; el módulo se marca privado para que nunca pase
nada a Claude ni a internet. Modos: dictado («anotá en la bitácora…», o la pregunta de la noche, una vez y sin
insistir), consulta (fechas relativas, búsqueda por actividad/persona/ánimo, resumen de la semana leído con sus
palabras), calendario del mes en el HUD con color por ánimo, exportar (txt/PDF a Documentos). Regla de tono: en este
motor Her **no aconseja ni juzga**: responde «anotado» / «entiendo» / un reflejo corto. **Detector de riesgo** de dos
niveles: (1) joda/humor negro reconocido por contexto → nada; (2) algo serio de verdad (varias señales: sin tono de
joda, desesperanza, plan, repetición) → una sola pregunta con tacto; si está mal, escucha y ofrece 135 (CABA) /
0800-999-0091, sin insistir. **Nunca** llama, avisa ni manda nada a nadie. Borrar pide confirmación.
**Lo usan.** Motor 7 (diario del capitán y ánimo semanal salen de acá), 10 (perfil), 12 (límite: acá no opina).

### MOTOR 12 · Opinión propia — `stance.py` (sobre `opinions.py` y `growth.py`)
**Qué hace.** Un perfil de Her (`her_taste`: tema, objeto, postura, fuerza, razones, de dónde salió, fecha, historial
de cambios) que se consulta **antes** de opinar: si ya tiene postura la mantiene (consistencia); si no, la forma una
vez (con razones, inspirada en sus rasgos y en lo que «leyó» en su tiempo libre) y la guarda. Discusiones guardadas
(`debates`: tema, su postura, la de Ale, argumentos, resultado = ganó/cedió/empate) con reglas: cede solo ante un
argumento nuevo y bueno, y lo dice («ok, me ganaste») cambiando la postura con historial. Retoma discusiones viejas
de vez en cuando (perilla de iniciativa). Honestidad con tacto cuando le piden crítica sincera. Filtro de límite: si
el tema es un sentimiento de Ale o viene de la bitácora → no opina.
**Lo usan.** Motor 5 (vida propia), 4 (tono), 10 (recomendaciones con opinión).

### MOTOR 9 · Escenas de película — `scenes.py` + capas del HUD
**Qué hace.** Escenas = combinación declarativa de los otros motores: forma del núcleo (1), hologramas/paneles (2),
voz (4), ambiente (6), tiempo (7). Interstellar: misiones con fecha y barra persistente en el HUD, «tratos» (contrato
con condición medible y premio, verificado con actividad real), modo misión (fases + reportes), dilatación en joda.
Jarvis: taller holográfico (Motor 2 con piezas que se separan), escaneo de la PC (secuencia animada sobre sensores
reales: CPU, GPU, discos, temperaturas, con diagnóstico), briefing «a ver qué tenemos». Matrix: capa de lluvia de
código en el núcleo mientras programa o busca.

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
- [ ] Motor 10 — Conocerme
- [ ] Motor 11 — Bitácora
- [ ] Motor 12 — Opinión propia
- [ ] Motor 9 — Escenas de película
- [ ] Motor 14 — Visor de procesos (estilo E.V.)
- [ ] Motor 15 — Her en el celular (Telegram)

**Orden de trabajo:** Motor 2 → 14 → 10 → 11 → 12 → 3 → 4 → 5 → 6 → 7 → 8 → 15 → 9. (Motor 15: dónde ubicarlo lo puede cambiar Ale.)

Pausado (para el final): catálogo interno 403 MCP y el resto del nivel 4/5 técnico.
