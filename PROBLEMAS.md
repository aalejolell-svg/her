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
