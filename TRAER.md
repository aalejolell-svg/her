# Traer a Her todo lo del Jarvis viejo

Relevado de `jarvis2.0`: `main` y las 56 ramas (las que tienen cosas sin unir son la cadena
h2/rutinas → sistema → agenda → estudio → presencia → alertas → contexto, más me03-hybrid-rag, in09-agent-orchestration,
pro06-log-redaction, observability-pl07, comprension y h3/ajedrez). No hay PRs abiertos para revisar: `gh` no está
instalado y los PRs ya unidos están en `main`.

Lo que Her ya tiene (abrir y cerrar apps, recordatorios, bitácora, frases, presentación, despedida y no molestar,
confirmaciones, iniciativa, memoria, estado de la PC, archivos, ventanas, notificaciones, el HUD) no está en la lista.
Lo roto del viejo (la ventana transparente siempre encima) no se trae.

Orden: de más fácil a más difícil. ~~Tachado~~ = ya está en Her, probado y subido.

## Fácil (órdenes cortas)
1. ~~Silencio por un rato: "callate 10 minutos" (SILENCE_FOR).~~
2. ~~Parada de emergencia: "pará todo" corta la voz, la música que puso y lo pendiente (EMERGENCY_STOP).~~
3. ~~Traer una app al frente: "mostrame Discord" (APP_FOCUS).~~
4. ~~YouTube: "poné en YouTube lofi" (YOUTUBE_PLAY).~~
5. ~~Quién sos, qué podés hacer y cómo funcionás (SELF_WHO / SELF_CAPS / SELF_HOW).~~
6. ~~Nivel de sarcasmo por voz, de 0 a 100 (SARCASM_SET).~~
7. ~~Nivel de iniciativa por voz: "hablame menos" o "hablame más" (INITIATIVE_SET).~~
8. ~~Memoria: "olvidá lo último", "no guardes nada" y "ya podés guardar", "guardá esta charla".~~
9. ~~Modo susurro: "hablá bajito" y "hablá normal" (WHISPER_ON/OFF).~~
10. ~~Contexto: "más" o "menos" después del volumen, y corregir con "no, Discord".~~
11. ~~Portapapeles por voz: "¿qué copié?" y "copiá esto: …".~~

## Sistema por voz (rama h2/sistema)
12. ~~Apagar, reiniciar, suspender y bloquear, siempre con confirmación.~~
13. ~~Procesos: qué está consumiendo, y cerrar uno (con confirmación).~~
14. ~~Programas de inicio de Windows: listarlos y activar o desactivar cada uno.~~
15. ~~Info del equipo: versión de Windows, cuánto hace que está prendida y espacio en disco.~~
16. ~~Salud, solo lectura: servicios caídos, actualizaciones pendientes, antivirus y diagnóstico.~~
17. ~~Monitores por voz: cuáles hay y cambiar el principal o la resolución.~~
18. ~~Historial de rendimiento y alertas de recursos (RAM, disco o temperatura altos).~~
19. ~~Escribir texto, apretar teclas y hacer clic por voz.~~
20. ~~Archivos: leer un txt, escribir una nota y mover un archivo (dentro de tus carpetas).~~
21. ~~Captura de pantalla por voz: "sacá una captura".~~

## Pantalla (HUD): datos que el viejo mostraba y Her todavía no manda
22. ~~Lo que está sonando (media.now_playing).~~
23. ~~Espectro de audio (media.spectrum).~~
24. ~~Red, subida y bajada (system.network).~~
25. ~~Clima en el HUD (ambient.weather).~~
26. ~~Confirmaciones en pantalla (confirm.request).~~
27. ~~Tareas en curso (task.*).~~

## Funciones grandes del viejo
28. ~~Noticias: resumen, seguir o dejar temas, "contame más", "no me interesa".~~
29. ~~Agenda: pendientes con prioridad y "¿qué hago primero?".~~
30. ~~Estudio: tarjetas con repetición espaciada, repaso con corrección y progreso.~~
31. ~~Rutinas, macros y comandos propios (por voz, por horario o por evento, con condiciones e historial).~~
32. ~~Rutinas por inactividad (sin teclado ni mouse un rato).~~
33. ~~"¿Estás despierto?" de madrugada y protocolo casa limpia.~~
34. ~~Logs sin datos sensibles (redacción de claves, mails y rutas).~~
35. ~~Órdenes compuestas: "abrí Spotify y poné música" (h2/comprension).~~
36. ~~Palabra clave "Jarvis" (openWakeWord).~~
37. ~~Cortarle mientras habla (eco cancelado y barge-in).~~
38. ~~Memoria semántica: buscar por significado, no solo por palabras (me03-hybrid-rag).~~
39. ~~Tareas largas en segundo plano con Claude Code: misiones, estado y cancelar (in09).~~
40. ~~Ventiladores y refrigeración: lectura y aviso, sin tocar el hardware.~~
41. ~~Ajedrez holográfico contra Jarvis (Stockfish local, h3/ajedrez).~~
42. ~~Métricas internas de Her (observability-pl07).~~
43. ~~Paneles de preferencias, permisos y herramientas del HUD (prefs, policy y tool.*).~~
