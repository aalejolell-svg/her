# JARVIS 3 — Visión y hoja de ruta

## Qué es
Jarvis es un compañero de voz para Windows 11 que funciona como capa de sistema operativo sobre la PC.
Se inspira en Samantha de *Her*: cálido, curioso, con memoria emocional y con iniciativa para hablar solo.
De Iron Man toma el control total de la PC, el núcleo visual y la eficiencia.
La voz es la entrada principal; el mouse y el teclado quedan de respaldo.

## Reglas de construcción (obligatorias)
1. Se hace una función por vez, en el orden de esta lista.
2. No se pasa a la siguiente hasta que la anterior funcione en la PC de ale y él la haya probado.
3. Cada función tiene una prueba simple ("digo X, pasa Y") y una línea de log.
4. Hay que mantener el código chico y legible. Nada de piezas que no se usen todavía.
5. Todo lo posible corre en local. Los datos privados nunca salen de la PC.

## PC
Windows 11, Ryzen 9 5900X, 32 GB, RTX 3070, micrófono HyperX SoloCast.
Monitor izquierdo (1080p 60 Hz): núcleo visual. Monitor derecho (1080p 165 Hz): escritorio principal.

## Personalidad
- Cálida, cercana, con humor suave y español rioplatense.
- Habla sola cuando tiene algo para decir, no para llenar silencios.
- Recuerda cómo estabas y lo menciona con tacto.
- Tiene identidad propia: nombre, gustos, frases y opiniones.

---

## Lista de funciones, de más fácil a más difícil

### Nivel 1 — Base (voz que anda)
1. Detectar el micrófono HyperX y mostrar el nivel de audio en consola.
2. Detectar cuándo hablo (VAD).
3. Transcribir lo que digo en español (faster-whisper).
4. Responder con voz local (Kokoro, voz femenina `ef_dora` en español latino).
5. Charlar con un cerebro (Claude Code CLI, con Qwen3 8B local de respaldo si tarda más de 4 s).
6. Escribir un log claro de cada paso.
7. Arrancar con un doble clic y abrir solo al iniciar Windows.

### Nivel 2 — Comandos simples
8. Decir la hora, la fecha y el clima.
9. Subir y bajar el volumen, y pausar o seguir la música.
10. Abrir y cerrar programas ("abrí Chrome", "cerrá Discord").
11. Poner alarmas, timers y recordatorios.
12. Saludar según la hora (mañana, tarde y noche).
13. Pedir confirmación antes de algo importante ("¿lo cierro?").
14. Despedirse y tener un modo "no molestar".

### Nivel 3 — Memoria
15. Recordar datos que le cuento (nombres, gustos, planes).
16. Retomar la última charla ("ayer me contaste de la entrevista, ¿cómo fue?").
17. Llevar una bitácora diaria automática de lo que hicimos.
18. Tener un libro de frases propias, muletillas y chistes.
19. Hacer una charla de presentación la primera vez, para conocerme.
20. Que yo pueda ver, editar y borrar lo que recuerda.

### Nivel 4 — Conversación tipo Her
21. Charla natural sin palabra clave: le hablo y responde.
22. Poder interrumpirlo mientras habla (barge-in).
23. Responder en streaming, que empiece a hablar enseguida.
24. Tono según la hora: más bajo de noche y más directo de día.
25. Silencio elegante: si no contesto, no insiste.
26. Momentos de risa, pausa y compañía, no solo respuestas.
27. Iniciativa: que me hable cuando tiene algo útil o lindo para decir.
28. Que la charla madure: cada semana distinta porque aprendió de mí.
29. Memoria emocional: recordar cómo estaba y mencionarlo con tacto.
30. Detectar mi ánimo por la voz (ritmo, tono, cortes) y adaptarse.
31. Modo "charla honesta" sin filtro, solo si lo pido.

### Nivel 5 — Visual (escritorio Jarvis)
32. Núcleo de partículas a pantalla completa en el monitor izquierdo que reacciona a la voz.
33. Subtítulos de lo que dice debajo del núcleo, con modo oculto.
34. Escritorio principal liviano: hora, estado, avisos y charla.
35. Paneles minimizables y atajo Alt+J.
36. El núcleo cambia de color según el estado (escucha, piensa, habla).
37. Ventanas de programas con marco estilo Jarvis.
38. Modo día y noche automático.

### Nivel 6 — Control de la PC (sistema operativo)
39. Ver CPU, GPU, temperaturas y ventiladores (LibreHardwareMonitor).
40. Controlar las luces RGB (OpenRGB).
41. Ordenar ventanas entre los dos monitores por voz.
42. Buscar y abrir archivos por voz.
43. Ordenar carpetas y el escritorio, mostrando qué hizo (WALL-E).
44. Avisos anticipados ("en 10 minutos tenés la reunión") (Minority Report).
45. Leer y resumir notificaciones, mails y calendario.
46. Explicar en lenguaje simple un error o un programa (Matrix).
47. Música según el momento, con listas propias (Guardianes).

### Nivel 7 — Extras de compañero
48. Noticias personalizadas (IA y videojuegos).
49. Modo película: comentar o acompañar lo que estoy viendo.
50. Jugar al ajedrez contra Jarvis.
51. Resumen del día como logro o medalla (Ready Player One).
52. Analizar videos de YouTube que le paso.

### Nivel 8 — Lo más difícil
53. Ver mi pantalla y entender qué estoy haciendo (visión).
54. Control total de la PC por voz (clics, escritura, menús).
55. Automatizar tareas que repito y proponerlas solo.
56. Jarvis como capa completa de sistema operativo: le pido algo y decide qué abrir, dónde y cómo mostrarlo.

---

## Privacidad
- P0 público, P1 normal, P2 solo local, P3 nunca sale de la PC.
- Las conversaciones, la memoria emocional y la bitácora se guardan en local (SQLite).

## Cómo trabajar con Claude Code
- En cada sesión, una función de esta lista.
- Al terminar: qué cambió (3 líneas), cómo probarlo y qué muestra el log.
- No leer documentos largos ni usar subagentes salvo que haga falta.
