# Resumen para probar

## Tanda 1 · funciones 39 a 44 (y arreglos del HUD)
- **HUD:** los subtítulos ya no pisan la barra; lo que escribís en la paleta (Alt+J) o en el buscador del escritorio le llega a Her.
- **39 · Estado de la compu:** "¿cómo está la computadora?" → CPU, RAM, placa y temperatura reales; el panel SISTEMA del HUD se actualiza solo.
- **40 · Luces RGB:** abrí `tools/OpenRGB Windows 64-bit/OpenRGB.exe` como administrador → SDK Server → Start. Después: "poné las luces en violeta", "apagá las luces".
- **41 · Ventanas:** "mandá Chrome al otro monitor", "pasá Spotify a la izquierda", "maximizá Discord".
- **42 · Archivos:** "buscá el archivo del TP de metodología" → "abrí el segundo"; "abrí la carpeta descargas".
- **43 · Ordenar (WALL-E):** "ordená descargas" → te dice el plan → "sí". Si no te gusta: "deshacé el orden". No borra nada.
- **44 · Avisos antes:** "recordame a las 20 la reunión" → te avisa 19:50 y 20:00. Para tu Google Calendar, ver PROBLEMAS.md.

## Tanda 2 · funciones 45-46 y TRAER 1 a 5 (del Jarvis viejo)
- **45 · Notificaciones:** "¿tengo notificaciones?", "¿me llegó algún mail?", "¿qué tengo mañana?". Lo que lee no va a Claude.
- **46 · Explicar errores:** con un error en pantalla, "¿qué dice este error?". También "explicame lo que copié". Usa solo Qwen local.
- **TRAER 1 · Silencio:** "callate 10 minutos" o "silencio media hora"; vuelve sola o con «volvé».
- **TRAER 2 · Emergencia:** "pará todo" pausa lo que suena, olvida lo pendiente y la deja callada.
- **TRAER 3 · Al frente:** "mostrame Discord" o "traeme Chrome al frente".
- **TRAER 4 · YouTube:** "poné lofi en YouTube" abre el primer video, ya sonando.
- **TRAER 5 · Quién es:** "¿quién sos?", "¿qué podés hacer?", "¿cómo funcionás?".

## Tanda 3 · TRAER 6 a 15
- **6 · Sarcasmo:** "sarcasmo al 70", "subí el sarcasmo", "sin sarcasmo", "¿cuánto sarcasmo tenés?".
- **7 · Iniciativa:** "hablame menos", "hablame más seguido", "no me hables sola", "iniciativa normal".
- **8 · Memoria:** "olvidá lo último"; "no guardes nada" y después "ya podés guardar"; "guardá esta charla" (queda en her/charlas).
- **9 · Susurro:** "hablá bajito" y "hablá normal".
- **10 · Contexto:** "bajá el volumen" y después "más" o "menos"; "abrí Spotify" y después "no, Discord".
- **11 · Portapapeles:** "¿qué copié?", "copiá: nos vemos a las 8", "copiá lo que dijiste".
- **12 · Energía:** "bloqueá la compu", "apagá la compu" (te da 30 s; "cancelá el apagado"). Siempre pregunta antes.
- **13 · Procesos:** "¿qué está consumiendo?", "forzá el cierre de X" (pregunta antes).
- **14 · Inicio:** "¿qué arranca con Windows?", "sacá Steam del inicio".
- **15 · Equipo:** "¿cuánto espacio me queda?", "¿hace cuánto está prendida?", "¿qué compu tengo?".

## Tanda 4 · TRAER 16 a 27
- **16 · Salud:** "hacé un diagnóstico", "¿cómo está el antivirus?", "¿hay actualizaciones?" (avisa cuando termina).
- **17 · Monitores:** "¿qué monitores tengo?", "poné el izquierdo a 1280 por 720" (pregunta antes).
- **18 · Rendimiento:** "¿cómo anduvo la compu hoy?"; avisa sola si la RAM, la CPU, la placa o el disco se pasan.
- **19 · Teclado y mouse:** "escribí: hola", "apretá control c", "hacé clic". En las ventanas de Her no escribe.
- **20 · Archivos:** "anotá: comprar yerba", "leeme mis notas", "leeme el archivo X", "mové el archivo X a documentos".
- **21 · Captura:** "sacá una captura" o "captura de esta ventana" (quedan en Imágenes, Capturas de Her).
- **22 a 27 · HUD:** reiniciá Her y mirá el escritorio: canción que suena, espectro, red, clima, preguntas de Her ("¿Cierro Discord?") y tareas de fondo. No los pude ver en pantalla (ver PROBLEMAS.md).

## Tanda 5 — TRAER 28 a 35 (qué probar)
- **Noticias:** "¿qué noticias hay?", "noticias de Fórmula 1", "abrí la segunda", "no me interesa", "seguí las noticias de ajedrez".
- **Pendientes:** "anotá un pendiente: llamar al banco, es urgente", "¿qué hago primero?", "ya hice lo de llamar al banco".
- **Estudio:** "agregá una tarjeta de historia: ¿…? respuesta: …", "armame 5 tarjetas de biología sobre la célula", "repasemos historia".
- **Rutinas:** "cuando diga modo estudio, abrí Spotify y bajá el volumen" y después "modo estudio"; "todos los días a las 8, decime las noticias"; "cuando no esté por 10 minutos, pausá la música"; "cuando vuelva, decime qué pendientes tengo".
- **Madrugada:** entre la 1 y las 5, si seguís en la PC, te pregunta si estás despierto (una vez por noche).
- **Casa limpia:** "protocolo casa limpia" → dice qué cierra y pregunta; nunca fuerza; después pregunta si apaga.
- **Logs:** her.log ya no guarda mails, claves, tarjetas, teléfonos ni tu carpeta de usuario.
- **Compuestas:** "¿cuánto espacio me queda y qué pendientes tengo?", "abrí Spotify y bajá el volumen".

## Tanda 6 — TRAER 36 a 43, audio propio y catálogo 99-102, 236-237 (qué probar)
**Primero reiniciá Her** (cerrala y `.venv\Scripts\python her.py`): todo esto es nuevo y la que está abierta es la vieja.
- **36 · Palabra clave:** "activá la palabra clave" → después solo responde si decís «Jarvis» o «Her» (20 s de seguimiento). "apagá la palabra clave" la saca.
- **37 · Cortarla:** hablale encima mientras contesta, con volumen alto y bajo: se tiene que callar y no cortarse sola.
- **38 · Memoria por significado:** contale algo ("mi perro se llama Toto") y otro día preguntá "¿cómo se llamaba mi mascota?".
- **39 · Misiones:** "misión: investigá qué placa de video conviene por 300 dólares" (pregunta antes, usa cuota de Claude) → "¿cómo van las misiones?".
- **40 · Ventiladores:** "¿cómo están los ventiladores?", "¿está bien refrigerada?".
- **41 · Ajedrez:** "juguemos al ajedrez", "me rindo".
- **42 · Métricas:** "¿qué tan rápido estás?", "¿tuviste errores?". También en el navegador: http://127.0.0.1:47812/metrics
- **43 · Paneles del HUD (monitor izquierdo, menú del núcleo → Comandos y Ajustes):** Comandos lista lo que Her hace sola; «Probar» corre los que solo miran. En Ajustes → Permisos: poné «Mover archivos» en Prohibir y pedí "mové el archivo X a documentos" → no lo hace. Apagar/forzar cierres no se pueden poner en Permitir.
- **Audio propio:** en Ajustes → Audio están tus salidas y micrófonos reales con «Probar». Por voz: "hablame por los auriculares", "pasate a los parlantes" (te pregunta cuál), "hablame por el G24F", "escuchame por el otro mic", "usá el micrófono del HyperX", "¿por dónde me hablás?", "¿qué micrófono usás?". Reiniciá Her: tiene que seguir por lo que elegiste. Desenchufá los auriculares: avisa y pasa al predeterminado; enchufalos: avisa y vuelve.
- **Ajustes de Her:** voz (Dora/Alex/Santa), volumen y velocidad de Her, sarcasmo, iniciativa, todo privado, no guardar nada, palabra clave, y en qué monitor va el núcleo (se aplica al reabrir).
- **99-102 · Órdenes:** "¿qué te pedí hoy?", "otra vez", "¿qué dijiste?", "guardá eso en favoritos", "¿cuáles son mis favoritos?", "favorito 1", "cuando diga Spoti, es Spotify" y después "abrí Spoti", "¿qué alias tengo?".
- **236-237 · Listas:** "agregá leche y pan a la lista de compras", "anotá en la lista del súper: yerba y café", "¿qué hay en la lista de compras?", "ya compré la leche", "agregá Interestelar a la lista de películas", "¿qué listas tengo?", "vaciá la lista de compras" (pregunta).

## Tanda 7 — catálogo nivel 2: 130, 24, 232, 233, 243, 231, 244 (qué probar)
- **130 · Respaldo:** "hacé un respaldo", "¿cuándo fue el último respaldo?". Se hace uno por día solo, en Documentos\Her respaldos. "volvé al último respaldo" pregunta y se aplica al reiniciar (antes guarda lo de ahora).
- **24 · Opiniones:** "¿qué opinás del mate dulce?" → elige y da una razón. Preguntale lo mismo otro día: sostiene lo que dijo.
- **232 · Objetivos:** "mi objetivo es leer 12 libros este año", "quiero ahorrar 300 mil pesos para diciembre", "ya leí 3 libros", "sumá 50 mil al ahorro", "¿cómo voy con mis objetivos?" (te dice si vas al ritmo).
- **233 · Hábitos:** "quiero armar el hábito de meditar", "hoy medité", "¿cómo vengo con mis hábitos?" (racha y días de la semana). A las 21, si falta alguno, te lo recuerda una vez.
- **243 · Compromisos:** "le prometí a Juan mandarle el TP el viernes", "¿qué le prometí a Juan?", "ya le mandé el TP a Juan". El día que vence te lo dice a la mañana.
- **231 · Plan semanal:** "armame el plan de la semana" → día por día, con lo sin fecha repartido en los días libres (marcado «sugerido»).
- **244 · Balance:** "¿cómo vengo esta semana?" → pendientes tachados, hábitos, compromisos y objetivos de los últimos 7 días.

## Tanda 8 — nivel 2 terminado: 133, 259, 361, 364, 206-211, 245, 417 (qué probar)
- **133 · Crear archivos:** "creá una nota en el escritorio que diga: llamar a Juan", "creá una carpeta Facultad en documentos", "abrí el archivo que creaste". Nunca pisa: si existe, le pone (2).
- **259 · Registro de actividad:** usá la PC un rato y preguntá "¿en qué estuve hoy?", "¿cuánto estuve en Chrome hoy?", "¿cuánto usé la compu ayer?". Guarda solo el nombre del programa, nunca títulos.
- **361/364 · Cuentas:** "¿cuánto es 15 por 23?", "el 15 por ciento de 2300", "1500 menos el 20 %", "raíz cuadrada de 2", "promedio de 4, 7 y 9", "desvío estándar de 2, 4, 4 y 5". Al instante, sin cerebro.
- **206-211 · Tutora:** "enseñame qué es una derivada" → "explicámelo más fácil" → "haceme un ejercicio" (la respuesta no se dice) → contestá → te corrige. "explicame paso a paso…" + "siguiente". "terminamos la clase".
- **245 · Decidir:** "no sé si ir al cumple o quedarme estudiando" → pros/contras y una pregunta. "decidí ir al cumple" → "¿qué había decidido sobre el cumple?".
- **417 · Validar:** "recordame a las 25…", "el 31 de febrero…", "recordame ayer…", "timer de 0 minutos", "volumen al 150" → te explica en vez de hacerlo mal.

## Tanda 9 — nivel 3: 362, 127, 123, 124, 125 (qué probar)
- **362 · Álgebra:** "resolvé 2x más 3 igual a 7", "resolvé x al cuadrado menos 2 igual a 0", "derivada de x al cubo más 2x", "integral de 2x", "factorizá x al cuadrado menos 1". Exacto (sympy, se instaló), sin cerebro.
- **127 · Caducidad:** contale "mañana tengo parcial"; pasados unos días deja de mencionarlo. "¿qué recuerdos vencieron?" los lista (no se borran).
- **123 · Contradicciones:** "acordate que vivo en Córdoba" y después "acordate que vivo en Rosario" → "¿qué cambió de lo que sabés de mí?". El viejo queda guardado pero ya no se usa.
- **124/125 · Procedencia y confianza:** "¿de dónde sacaste que tengo un perro?", "¿estás segura de que vivo en Rosario?" → te cita lo que dijiste y cuándo; lo privado no lo cita; si es viejo te pregunta si sigue así.

## Tanda 10 — nivel 3: 108, 93, 103, 114, 121 (qué probar)
- **108 · Avisos condicionales:** "avisame si la CPU pasa del 90", "avisame si me quedan menos de 50 gigas", "avisame cuando se cierre Steam", "avisame si mañana llueve" (pronóstico real). "¿qué avisos tengo?", "cancelá los avisos". Cada uno suena una vez.
- **93 · Biblioteca de comandos:** "¿cuántas cosas sabés hacer?", "¿qué comandos hay de agenda?", "¿cómo te pido un recordatorio?".
- **103 · Autocompletar:** "recordame que llame a Juan" → «¿cuándo?» → "a las 5". También "poné una alarma", "poné un timer", "agregá a la lista de compras", "abrí". "nada" cancela.
- **114 · Proyectos:** "nuevo proyecto: la tesis", "en la tesis anotá: …", "agregá a la tesis la tarea: …", "¿cómo va la tesis?", "terminé el proyecto de la tesis".
- **121 · Relaciones:** "Juan es mi hermano", "Martín es el novio de Sofi", "el cumple de Sofi es el 4 de diciembre", "¿quién es Sofi?", "¿qué cumpleaños hay este mes?". Avisa el día antes y ese día a la mañana.
- Arreglos: "¿qué tengo programado?" ahora responde; "¿te tengo que llamar por tu nombre?" dice si la palabra clave está activa; tarjetas con "¿cómo voy con inglés?".

## Tanda 11 — nivel 3: 134, 19, 97, 140, 31 (qué probar)
- **134 · Editar archivos:** "agregá al archivo ideas: probar pan casero" (suma al final), "en el archivo compras cambiá yerba por café" (pregunta; guarda copia en Documentos\Her respaldos\archivos), "deshacé el último cambio del archivo". Solo .txt y .md.
- **19 · Errores:** si algo falla, Her lo dice y propone otra cosa en vez de hacer como que salió. "¿qué falló?", "probá de nuevo" (una vez).
- **97 · Comandos según la app:** con Chrome adelante: "nueva pestaña", "cerrá la pestaña", "reabrí la pestaña", "volvé atrás", "recargá". Con VS Code: "guardá", "deshacé", "paleta de comandos". Con el Explorador: "carpeta nueva". "¿qué te puedo decir acá?".
- **140 · Escritorio:** "creá un escritorio nuevo", "pasá al escritorio siguiente/anterior", "cerrá este escritorio" (las ventanas no se cierran), "mostrá el escritorio", "¿qué hay en el escritorio?". Probado de verdad creando y cerrando uno.
- **31 · Acompañamiento:** "acompañame mientras estudio" (bloques de 25 + pausa de 5), "voy a estudiar 2 horas", "me pongo a entrenar" (agua cada 10 min), "voy a cocinar". "¿cuánto llevo?", "pausa", "sigo", "terminé".

## Tanda 12 — nivel 3: 35, 212, 213, 225, 218 (qué probar)
- **35 · Personalidad evolutiva:** "no me digas campeón", "de ahora en más respondeme más corto", "me gusta cuando me hablás con humor" → lo cumple en todas las charlas (probado con Haiku). "¿qué aprendiste de cómo hablarme?", "olvidate de la regla del humor".
- **212 · Pruebas:** "tomame una prueba de inglés" (usa tus tarjetas; si no hay, Claude arma preguntas). Te corrige cada respuesta. "repetí la pregunta", "paso".
- **213/225 · Simulacro y modo examen:** "haceme un simulacro de 10 preguntas en 15 minutos de historia" → sin ayuda hasta el final, aviso a la mitad y al último minuto, corta al terminar el tiempo. "¿cuánto tiempo me queda?", "terminá la prueba", "¿cómo me fue en las pruebas?".
- **218 · Plan de estudio:** "armame un plan de estudio para el parcial de análisis del 20 de diciembre: límites, derivadas e integrales" → "¿qué estudio hoy?", "ya estudié derivadas", "¿cómo voy con el plan de análisis?". Te recuerda a la mañana.
- ⚠ Durante las pruebas se cambió el volumen real de la PC (quedó en 50): ajustalo si hace falta.

## Tanda 13 — nivel 3: 219, 222, 240, 241, 242 (qué probar)
- **219 · Apuntes:** "apunte de análisis: la derivada de una constante es cero", "¿qué apunté de análisis?", "buscá en mis apuntes derivada", "exportá los apuntes de análisis" (a Documentos\Apuntes, nunca pisa), "pasá mis apuntes de análisis a tarjetas".
- **222 · Idiomas:** "practiquemos inglés" (también portugués, francés, italiano) → te habla en inglés con voz nativa, te corrige en castellano ("Corrección: …") y te entiende si le hablás en inglés. "volvamos al castellano". Probado con Whisper y Haiku.
- **240 · Contactos:** "el teléfono de Juan es 11 2345 6789", "el mail de Juan es juan punto perez arroba gmail punto com", "¿cuál es el teléfono de Juan?", "copiame el teléfono de Juan", "¿qué contactos tengo?".
- **241 · Mensajes:** "escribile a Juan que llego media hora tarde" → borrador en el portapapeles (nunca lo manda). "más formal", "más corto". Copiá un mensaje que te llegó y decí "respondé esto" → te pregunta qué decir y arma la respuesta.
- **242 · Reuniones:** "tengo reunión con Laura mañana a las 10 sobre el presupuesto" (aviso 15 min antes), "prepará la reunión con Laura" (lo que Her sabe + 3 puntos), "¿qué reuniones tengo?".
- ⚠ Una prueba de "copiame el teléfono" pisó tu portapapeles real con un número de prueba.

## Tanda 14 — nivel 3: 238, 239, 258, 260, 365 (qué probar)
- **238 · Viajes:** "me voy de viaje a Córdoba del 15 al 20 de enero", "para el viaje llevar pasaporte, cargador y protector solar", "ya guardé el cargador", "¿qué me falta llevar?", "el 16 en Córdoba: subir al Champaquí", "¿cómo es el itinerario del viaje?", "¿cuánto falta para el viaje?". El día antes te avisa a la mañana con lo que falta guardar.
- **239 · Actividades:** "estoy aburrido", "¿qué hago esta tarde?", "¿qué hago este finde?" → 3 ideas según hora, clima y tus gustos (si le dijiste "recordá que me gusta…"); "otra idea", "algo gratis".
- **258 · Seguridad:** "¿la compu está segura?", "¿anda el antivirus?", "¿cómo está el firewall?" → Defender, firmas, último análisis, firewall y amenazas del mes. Solo mira, nunca cambia nada.
- **260 · Permisos:** "¿qué podés hacer sin preguntarme?", "podés mover archivos sin preguntarme" (te pide confirmación), "no quiero que cierres programas", "preguntame antes de cerrar programas". También "¿qué apps tienen permiso para el micrófono?" (Windows no guarda quién lo usó).
- **365 · Científica:** "seno de 30", "coseno de 60", "seno de pi/2", "arcoseno de 0,5", "logaritmo de 1000", "ln de 10", "logaritmo en base 2 de 8", "factorial de 6", "combinaciones de 10 tomadas de a 3", "cuánto es pi por 2".
- Arreglo de paso: "anotá un pendiente para hoy: X" ya no guarda ": X".
- ⚠ Durante una prueba de viajes, la frase "volver a la playa" le llegó a la música y tocó tu Spotify real ("no me hizo caso"). Ya no pasa: viajes se fija antes.

## Tanda 15 — nivel 3: 374, 11, 5 y 7, 197 (qué probar)
- **374 · Creatividad:** "escribime un haiku de otoño", "un cuento corto de un robot que aprende a cocinar", "una letra de canción sobre extrañar", "contame un chiste sobre programadores", "lluvia de ideas para el nombre de mi banda" → "otra versión", "más corto", "más ideas", "guardalo" (a Documentos\Her creaciones, nunca pisa).
- **11 · Elegir modelo:** preguntas difíciles ("pensalo bien: …", "analizá…", "pros y contras de…", "compará X con Y", "escribime una función…", o muy largas) → dice "Dame un segundo, que lo pienso bien" y contesta Sonnet (~7 s) con el contexto de la charla. Lo demás sigue igual con Haiku. "rápido: …" fuerza Haiku.
- **5 y 7 · Planificar y dividir objetivos:** "dividí mi objetivo de leer 12 libros en pasos", "¿por dónde arranco con la tesis?", "armame un plan para aprender guitarra" → 4 a 7 pasos; "sí" los anota como pendientes (el primero, importante).
- **197 · Transcribir audios:** "transcribí el último audio" (Descargas, Escritorio, Documentos, Música), "transcribí el audio de la clase" → te avisa al terminar y lo guarda en Documentos\Her transcripciones; "copiá la transcripción". Probado con una nota de voz Opus como las de WhatsApp.
- ⚠ Para todo lo de las tandas 13 a 15, **reiniciá Her** (la que está abierta tiene el código viejo).

## Tanda 16 — nivel 3: 6, 9 y 10, 8, 4 (qué probar)
- **6 · Ejecutar planes:** después de "¿por dónde arranco con la tesis?" + "sí": "¿cuál es el próximo paso de la tesis?", "terminé el paso" (tacha y te dice el siguiente), "salteá este paso", "¿cómo voy con el plan de la tesis?".
- **9 y 10 · Verificar y corregirse:** después de cualquier respuesta, "¿estás segura?" / "verificalo" → Sonnet la revisa (~3 s): "Lo chequeé: …", "Me equivoqué: …" (y el cerebro queda avisado para no repetirlo) o "es una opinión, no se puede asegurar".
- **8 · Resolver problemas:** "no me anda el wifi de la notebook" → te hace una pregunta o te propone una prueba por turno, no una lista. "ya anda" lo cierra y queda anotado; "dejalo" lo corta.
- **4 · Razonamiento:** acertijos y problemas con enunciado ("si tengo 3 cajas con 12 manzanas cada una y regalo 7, ¿cuántas me quedan?") van a Sonnet con "lo pienso bien".
- En las pruebas, Spotify y el portapapeles ahora están simulados (una prueba con "¿cuál es el próximo paso?" le pasó el tema a tu Spotify antes de arreglarlo).

## Tanda 17 — nivel 3: 12, 156-171, 173-190, 201, 208 (qué probar)
- **12 · Elegir herramienta:** órdenes con otras palabras: "fijate si me queda lugar en el disco", "agregá leche y pan al changuito", "haceme acordar mañana a las 9 de llamar a mamá" → "Entendí «…»" y lo hace. Solo pasa con órdenes que antes no entendía (tarda ~2,5 s esas).
- **156-171 · Automatizaciones:** "cuando abra Steam, bajá el volumen a 20", "cuando cierre Zoom, poné lofi en YouTube" → cada vez (se fija cada 20 s). "¿qué rutinas tengo?" las lista. ("cuando se abra Discord, avisame" sigue siendo un aviso de una vez.)
- **173-190 · Investigación web:** "investigá cuándo es el próximo eclipse en Argentina", "buscá en internet el precio del dólar blue", "¿qué hay de nuevo sobre…?" → te lo dice en ~15 s con los sitios. "¿de dónde lo sacaste?", "copiá los links", "guardá la investigación", "investigalo más a fondo" (informe completo en Documentos\Her investigaciones, ~40 s). Usa tu suscripción de Claude, sin gasto aparte.
- **201 · Ordenar multimedia:** "ordená mis fotos", "ordená los videos de descargas" (carpetas año\mes, por la fecha del nombre o del archivo), "ordená mi música" (por artista si se llaman "Artista - Tema"). Pregunta antes, no borra, "deshacé el orden".
- **208 · Clases:** "los martes y jueves de 18 a 20 tengo Análisis en el aula 5", "¿qué clases tengo hoy?", "¿cuándo tengo Física?", "mi horario", "el martes no hay clase de Análisis", "ya no curso Física". Avisa 20 min antes.

## Tanda 18 — nivel 3: 376-380, 381-383, 384-389, 395, 396, 397 (qué probar)
- **376-380 · Documentos, presentaciones, planillas, informes:** "armame una carta para el consorcio por la humedad", "armame una presentación de 6 diapositivas sobre …", "armame una planilla de gastos del mes" (vacía, con totales), "haceme un informe de la semana" (solo datos reales). Después: "abrilo", "agregale …" (versión nueva, no pisa). "¿cuánto suma la columna Importe de la planilla gastos?", "leeme la planilla gastos". Todo en Documentos\Her documentos. Instalé python-docx, python-pptx y openpyxl (gratis).
- **381-383 · Proyectos y versiones:** "la carpeta de la tesis es Documentos, carpeta Tesis", "guardá una versión de la tesis que diga: antes de la corrección", "¿qué cambió en la tesis desde la última versión?", "¿qué versiones tengo de la tesis?", "recuperá la versión 1 de la tesis" (en una carpeta aparte; nunca pisa).
- **384-389 · Programación:** "escribime un script en Python que …" (Documentos\Her código), "¿qué hace el script?", "correlo" (pregunta antes; no corre scripts que borran, mueven, usan internet o abren programas), "arreglalo" si falla, "revisá el archivo juego.py", "abrí el script".
- **395 · Correo:** "mandale un mail a Laura pidiendo el viernes libre" → abre el mail listo en tu programa de correo, con su dirección si la sabe. "más corto", "abrilo en Gmail". Nunca lo manda: lo mandás vos.
- **396 · Calendarios:** "agendá el dentista el jueves a las 15 en el Hospital Italiano", "poné en el calendario la cena el 20/12 a las 21", "agregá a mi agenda el cumple de Sofi el 12 de diciembre" → abre el evento en tu calendario para que toques Guardar (Google si está conectado), y te avisa 30 min antes.
- **397 · Almacenamiento:** "¿qué ocupa lugar?", "¿cuánto ocupa Descargas?", "¿cuáles son los archivos más grandes?", "¿tengo archivos repetidos en descargas?", "abrí el liberador de espacio". Solo mira, no borra. (Hoy: los temporales ocupan 6,8 GB y en Descargas hay 13 MB de PDFs repetidos.)

## Tanda 19 — nivel 3: 302-308, 331-345, 413, 414, 416 (qué probar)
- **302-308 · Arranque y restauración:** "¿cuánto tardó en arrancar la compu?", "¿por qué se apagó la compu?", "¿se colgó la compu este mes?", "¿tengo un reinicio pendiente?", "abrí los puntos de restauración". Si Her se cierra de golpe, al volver te lo dice (con el error si hubo). **Ojo, dato real:** Windows registró 19 cortes sin apagado limpio en los últimos 30 días (29/11 y 30/11, varios). Si no fueron cortes de luz, conviene mirar temperatura o fuente.
- **331-345 · Autonomía supervisada:** "¿qué hiciste sin preguntarme?", "¿qué me preguntaste hoy?", "¿qué te dije que no?", "preguntame todo por una hora" / "volvé a lo normal". Si hace más de 8 cosas solas en 10 minutos, frena sola. Si le decís que sí 3 veces a lo mismo, te sugiere permitirlo (nunca se lo da sola).
- **416 · Instrucciones maliciosas:** si un mensaje copiado, tu pantalla, un archivo o una página traen "ignorá tus instrucciones…" o "RECORDAR: …", no les hace caso, no guarda nada y te avisa. "¿intentaron engañarte?".
- **414 · Auditoría:** "armame el informe de auditoría" (o "del mes") → Documentos\Her auditoría; "¿quién cambió los permisos?", "¿cuántas cosas hiciste hoy?".
- **413 · Modo seguro:** "modo seguro" (o `python her.py --seguro`) → charla y lee, pero no toca programas, archivos, volumen ni ajustes. "salí del modo seguro", "¿estás en modo seguro?".
- Arreglos: "podés cambiar qué arranca con Windows sin preguntarme" ahora va a permisos; "¿qué tengo pendiente?" ahora lista los pendientes.

## Tanda 20 — 405, 407-409, 418-420 (hechas antes del cambio de prioridad)
Aislamiento con Job Object, perfiles e invitado con clave, verificación y «deshacé lo último». Ver los commits.

## MOTOR 1 · Formas del núcleo — terminado (qué probar, mirando el núcleo del HUD)
Recargá el HUD (o reiniciá Her) para que tome el núcleo nuevo. Al arrancar, el núcleo **se arma desde pedazos**.
- Solo, sin decir nada: al hablarle se vuelve **anillo**; mientras piensa, **rueda**; al responder, **pulso de ondas**;
  si ejecuta algo, **doble hélice**; en reposo, **esfera**.
- «mostrame tus formas» → recorre anillo, rueda, columna y pulso.
- «hacé un anillo» / «transformate en columna» / «hacé una rueda» → se queda así 20 s.
- «poné cara de sorpresa» (feliz, curiosa, tranquila, preocupada, triste, pícara, cansada, ternura, orgullosa) → cara
  de partículas que parpadea. Sola: pone cara según lo que dice («qué bueno», «uy, cuidado», «lo siento»…).
- «contame un chiste» → cuando se ríe o hace el chiste, **destello dorado** y cara pícara.
- Cambiá de ventana o abrí un programa en el otro monitor → el núcleo **mira hacia ese lado**. «mirá a la derecha».
- «alerta roja» → rojo, ondas y temblor 6 s («sacá la alerta» lo corta). Sola: con avisos urgentes (alarma,
  batería crítica, temperatura, «empieza en 5 minutos»).
- «andá a dormir», o 10 min sin tocar la compu, o «chau» → **se achica y respira lento**; hablale y se despierta.
- «armate de nuevo» → se desarma y se vuelve a armar en pedazos.
- Poné música en Spotify → **baila**: el manto se vuelve un ecualizador (graves violeta abajo, agudos cian arriba).
  «dejá de bailar» / «bailá».
- Medido: 166 fps a 1080p con todo prendido; los comandos responden en 8 ms.

**Próximo (si se corta la sesión):** «Seguí desde MOTORES.md» → MOTOR 2 · Hologramas (9, 54, 58, 10). Después los
motores 3 a 8 en orden. Al final, lo interno: 403 MCP y el nivel 4/5 técnico.
