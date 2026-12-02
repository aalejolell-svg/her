# Problemas y pendientes

Lo que no se pudo terminar o probar del todo, y por qué.

## Función 40 · Luces RGB (OpenRGB)
- El código está hecho (`rgb.py`) y Her entiende los pedidos ("luces en rojo", "apagá las luces").
- Bajé OpenRGB portable (gratis) a `her/tools/OpenRGB Windows 64-bit/`, pero no me dejaron ejecutarlo
  desde acá. Para usarlo: abrí `OpenRGB.exe` **como administrador** (tu placa ASUS Aura lo necesita),
  pestaña *SDK Server* → *Start Server*. Con eso Her ya cambia las luces.
- No pude probar el cambio de color real: falta que OpenRGB esté abierto.

## Latencia: primer turno lento mientras abre el HUD
- Los primeros ~25 s (la apertura del HUD en dos ventanas) Whisper puede tardar 3-5 s en el primer turno.
  La placa queda justa de memoria (Qwen 5,6 GB + HUD 0,5 GB). Decidiste dejarlo así.

## Función 44 · Calendario
- Los avisos 10 minutos antes ya andan con los recordatorios que le pedís a Her.
- Para tu calendario de Google hace falta su enlace privado iCal (Google Calendar → Configuración → tu
  calendario → "Dirección secreta en formato iCal"). Pegalo en `her/calendar_url.txt` (no se sube a GitHub).
  No lo puedo sacar yo: es una clave tuya. Los eventos que se repiten (RRULE) todavía no se leen.

## TRAER 22-27 · Datos nuevos del HUD (música, espectro, red, clima, confirmaciones, tareas)
- Están conectados y el HUD los valida y los guarda, pero no pude verlos en pantalla: con tu HUD abierto, una
  segunda ventana de prueba pierde la GPU ("GPU state invalid") y queda en blanco. Para verlos: reiniciá Her y
  mirá el escritorio del monitor principal (panel de música, red y clima).

## Hecho a medias (anotado para más adelante)
- **TRAER 17 · Monitores:** cambia resolución y Hz, pero no el monitor principal: moverlo desarma el HUD (cada
  ventana está atada a su monitor). Lo dejo para cuando el HUD se reacomode solo.
- **TRAER 31 · Rutinas:** por voz, con horario y al arrancar andan; las "condiciones" del viejo (si llueve, si es
  finde…) todavía no.
- **TRAER 37 · Barge-in con eco:** probado en simulación (sin falsos cortes con volumen alto; te detecta encima de
  su voz o en sus pausas). Falta probarlo con el mic real: hablale encima mientras contesta, con volumen alto y bajo.
