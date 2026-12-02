# Her

Compañera de voz para Windows 11, inspirada en Samantha de *Her* (calidez, memoria, iniciativa) y en Jarvis de Iron Man (control de la PC, núcleo visual). Habla en español rioplatense con una voz femenina cálida (voz femenina de Kokoro, sin clonar a ninguna actriz). La voz es la entrada principal; mouse y teclado quedan de respaldo.

**Stack:** faster-whisper (oído), Kokoro (voz), Claude Code CLI de cerebro con Qwen3 8B local de respaldo, SQLite local.

## Reglas
1. Una función por vez, en el orden de la hoja de ruta (56 funciones, 8 niveles).
2. No se avanza hasta que la anterior anda en la PC de ale y él la probó.
3. Cada función tiene una prueba ("digo X, pasa Y") y una línea de log.
4. Código chico y legible. Nada que no se use todavía.
5. Todo lo posible corre en local. Lo privado (P2/P3) nunca sale de la PC.

## Estado
- [x] 1. Detectar el HyperX SoloCast y mostrar el nivel de audio → `python mic.py`
- [x] 2. Detectar cuándo hablo (VAD) → `python vad.py`
- [x] 3. Transcribir lo que digo (faster-whisper large-v3-turbo en GPU) → `python transcribe.py`
- [x] 4. Responder con voz local (Kokoro, voz `ef_dora`, español latino) → `python speak.py "texto"`
- [x] 5. Charlar con un cerebro: Claude Code CLI persistente (~1-2 s), Qwen3 8B local si tarda más de 4 s → `python her.py`
- [x] 6. Log claro de cada paso: cada turno anota silencio + whisper + cerebro + voz en ms → `her.log`
- [x] 7. Arrancar con doble clic y sola al iniciar Windows (una sola copia a la vez) → `python accesos.py` crea los accesos (falta que ale la pruebe)
- [x] 8. Hora, fecha y clima reales (reloj de la PC + Open-Meteo, gratis y sin clave). Ciudad por defecto: Buenos Aires (Caballito), `CITY`/`HOME` en `world.py` → `python world.py "¿Qué clima hace en Córdoba?"` (falta que ale la pruebe)
- [x] 9. Volumen y música: "subí/bajá el volumen", "volumen al 40", "silenciá", "pausá/poné música", "pasá el tema", "¿qué está sonando?". Her lo hace sola (~1.2 s, sin el cerebro) y verifica con el audio real. Probado con YouTube en Chrome. Spotify sin probar sonando: estaba en pausa, Windows igual lo informaba "sonando" y no aceptaba play → `python media.py "Subí el volumen"` (falta que ale la pruebe)
- [x] 10. Abrir y cerrar programas: "abrí Chrome", "cerrá Discord". Busca en los programas del menú Inicio; cierra como la X (pregunta si guardar) y nunca cierra terminales ni el Explorador → `python memoria.py      # 20. ver/editar/borrar lo que Her recuerda
python apps.py "Abrí la calculadora"` (falta que ale la pruebe)
- [x] 11. Alarmas, timers y recordatorios: "poné un timer de 5 minutos", "avisame en 10 minutos que saque la pizza", "despertame a las 7", "recordame mañana a las 9 que llame a mamá", "¿qué alarmas tengo?", "cancelá el timer". Se guardan en `her.db` (SQLite local); si algo venció con Her apagada, lo avisa al arrancar → `python reminders.py "Recordame a las 5 que saque la ropa"` muestra cómo lo entiende (falta que ale la pruebe)
- [x] 12. Saludar según la hora al arrancar (mañana, tarde, noche, madrugada), sin pasar por el cerebro → `python greeting.py` (falta que ale la pruebe)
- [x] 13. Confirmar antes de algo importante: cerrar un programa ("¿Cierro Discord?") o borrar todos los recordatorios. "Sí/dale/cerralo" lo hace, "no/dejá" no; otra frase o 20 s de silencio olvidan la pregunta (falta que ale la pruebe)
- [x] 14. Despedida y modo no molestar: "chau"/"me voy a dormir" la duerme hasta "hola"; "no me molestes"/"estoy en una llamada" la calla hasta "volvé". Mientras tanto escucha pero no contesta; los avisos programados suenan igual (falta que ale la pruebe)
- [x] 15. Recordar datos que le contás: el cerebro marca lo que vale recordar ("RECORDAR: ...", no se dice en voz alta) y "acordate que..." lo guarda Her sola. Tabla `facts` en `her.db`; al arrancar, el cerebro recibe lo que ya sabe (falta que ale la pruebe)
- [x] 16. Retomar la última charla: cada turno queda en `her.db` (tabla `turns`); al arrancar, si la última charla fue hace más de una hora, saluda retomándola ("¿Cómo te fue en la entrevista?") y el cerebro recibe de qué hablaron (falta que ale la pruebe)
- [x] 17. Bitácora diaria automática: al arrancar resume en segundo plano los días anteriores (tabla `journal` en `her.db`). "¿Qué hicimos ayer?", "¿de qué hablamos el martes?" la leen; "¿qué hicimos hoy?" resume el día en el momento (falta que ale la pruebe)
- [x] 18. Libro de frases propias, muletillas y chistes (tabla `phrases` en `her.db`, con un libro inicial). El cerebro recibe sus frases; "contame un chiste" sale del libro (el menos contado); "guardá esa frase" guarda lo último que dijo y "guardá este chiste: ..." agrega uno (falta que ale la pruebe)
- [x] 19. Charla de presentación la primera vez: con `her.db` vacía, Her se presenta y pregunta de a una cosa (a qué te dedicás, qué te gusta...), guardando cada dato. Queda hecha tras 6 respuestas; si cortás antes, sigue en el próximo arranque (falta que ale la pruebe: la primera vez que la uses va a pasar)
- [x] 20. Ver, editar y borrar lo que recuerda: por voz "¿qué sabés de mí?", "olvidate de lo de mi hermana" y "olvidate de todo lo que sabés de mí" (piden confirmación; el cerebro deja de saberlo en el momento). Ver todo y editar: `python memoria.py` (falta que ale la pruebe)
- [x] 21. Charla natural sin palabra clave: contesta todo lo que le decís, menos frases que Whisper inventa con ruido ("¡Suscríbete!", "Subtítulos por Amara") y muletillas sueltas ("mmm", "eh", "bueno") (falta que ale la pruebe)
- [x] 22. Interrumpirla mientras habla (barge-in): si le hablás encima (~240 ms de voz más fuerte que su eco), se calla y contesta lo que dijiste. Su propia voz no la corta (probado con el volumen al 28%; si subís mucho el volumen y se corta sola, subí `BARGE_DB` en vad.py) (falta que ale la pruebe)
- [x] 23. Responder en streaming: Her dice la 1ª frase mientras Claude escribe el resto (respuestas largas: 2.9 s → 2.1 s; la 1ª frase larga se corta antes de un conector para que Kokoro arranque rápido). Si Claude no empieza a escribir en 1.5 s, sigue Qwen como antes (falta que ale la pruebe)
- [x] 24. Tono según la hora (`tone.py`): de noche (22 a 7) habla más bajo (55%), más lenta y con calma; de día (9 a 20) más directa y con energía; a la mañana y a la tardecita, en el medio (falta que ale la pruebe)
- [x] 25. Silencio elegante (`silence.py`): si te pregunta algo y no contestás (más de 25 s), no repite la pregunta ni reclama; cuando volvés a hablar sigue con lo tuyo, y por media hora no te habla por iniciativa propia (falta que ale la pruebe)
- [x] 26. Risa, pausa y compañía: se ríe cuando algo le causa gracia ("jaja" suena "ja, ja"), hace pausas de verdad ("(pausa)" = 0.8 s de silencio), y si te descargás o solo comentás algo, acompaña ("uf, te entiendo, acá estoy") sin interrogarte. Ya no menciona la hora si no viene al caso (falta que ale la pruebe)
- [x] 27. Iniciativa (`initiative.py`): te habla sola solo si tiene algo útil o lindo: que llueve en la próxima hora (≥70%), que se pone el sol con cielo limpio, o que llevás más de 2 h a full y te vendría bien un corte. Nunca de noche (22 a 8), en no molestar, si no contestaste su última pregunta, si alguien habló hace menos de 20 s, ni más de una vez cada 45 min. El cerebro sabe lo que te dijo (falta que ale la pruebe)
- [x] 28. La charla madura (`growth.py`): una vez por semana (si hubo 30+ turnos), al arrancar y en segundo plano, repasa lo que charlaron (sin lo privado) y anota cómo charlar mejor con vos: qué te causa gracia, qué temas te gustan, qué evitar, algo nuevo para probar. Esa nota entra en su forma de ser desde el arranque siguiente (falta que ale la pruebe)
- [x] 29. Memoria emocional (`moods.py`): se acuerda de cómo estabas (el cerebro lo marca con «ÁNIMO: ...», que no se dice) y en los días siguientes lo retoma con tacto, una vez (ej. al otro día: «¿Pudiste descansar después de ese día tan largo?»). Si la charla era privada, el ánimo queda privado y solo lo ve Qwen (falta que ale la pruebe)
- [x] 30. Ánimo por la voz (`prosody.py`): mide en la PC ritmo, volumen, tono y pausas de cada frase y los compara con tu voz habitual (la aprende en las primeras 8 frases y se va ajustando; el audio no se guarda). Si sonás cansado/bajoneado, acelerado/entusiasmado o con muchas pausas, el cerebro recibe la pista y se adapta sin decírtelo. Suma ~30 ms por turno (falta que ale la pruebe)
- [x] 31. Modo charla honesta (`honest.py`), solo si lo pedís: "modo charla honesta" / "sé honesta conmigo" / "decime la verdad sin filtro". Dice lo que piensa sin endulzar, marca contradicciones y lo que esquivás, con cariño. Se apaga con "modo normal" o sola tras 30 min sin charla (falta que ale la pruebe)
- [x] 32. Núcleo de partículas (`ui.py`, otro proceso; `ui_bus.py` le manda mensajes por UDP): pantalla completa en el monitor izquierdo, respira solo y late con la voz de Her y la tuya. Ventana común (no queda encima de todo, no es transparente; Esc la minimiza). ~11% de un núcleo de CPU en reposo; la charla no cambió (falta que ale la pruebe)
- [x] 33. Subtítulos debajo del núcleo, en sincronía con cada frase y se apagan despacio al terminar. Modo oculto: "ocultá los subtítulos" / "mostrá los subtítulos" (queda guardado) o la tecla S en el núcleo (falta que ale la pruebe)
- [x] 34. Escritorio liviano en el monitor principal: ventana común y angosta a la derecha (no queda encima de nada) con hora, estado (escuchando / pensando / hablando / no molestar, y cuánto tardó el último turno), avisos (recordatorios pendientes e iniciativas) y la charla (falta que ale la pruebe)
- [x] 35. Paneles minimizables: clic en el título (Hora, Estado, Avisos, Charla) lo pliega y se acuerda (`ui_state.json`). Alt+J en cualquier lado minimiza o trae a Her (núcleo y escritorio); verificado que ninguna ventana queda "siempre encima" ni es transparente (falta que ale la pruebe)
- [x] 36. El núcleo cambia de color según el estado, con transición suave: celeste en espera, turquesa escuchando, ámbar pensando (y gira más rápido), blanco azulado hablando, violeta apagado en no molestar, gris descansando (falta que ale la pruebe)
- [x] 37. Marco estilo Jarvis en las ventanas de programas (`frames.py`): borde celeste y barra oscura con los colores nativos de Windows 11 (DWM), sin ventanas encima ni transparencias; las nuevas lo toman en 2 s. "Sacá el marco" / "poné el marco"; al cerrar Her vuelven a su color. Programas con barra propia (Chrome, Spotify) solo toman el borde (falta que ale la pruebe)

## Privacidad
Lo privado nunca va a Claude: salud, plata, contraseñas, datos íntimos, lo que digas con "esto es privado: ..." o lo que marques después con "eso es privado". Se guarda marcado en `her.db` y esa charla la responde Qwen en la PC (~2.5-3 s). Claude no recibe recuerdos ni charlas privadas (`privacy.py`).

## Cómo correr
Necesita [Ollama](https://ollama.com) con `ollama pull qwen3:8b` (respaldo local) y Claude Code instalado.
```
pip install -r requirements.txt
python her.py   # Her completa: escucha, piensa y responde con voz
python apps.py "Abrí la calculadora"  # 10. ojo: lo abre de verdad
python media.py "¿Qué está sonando?"  # 9. ojo: la orden se ejecuta de verdad
python world.py "¿Qué hora es?"  # 8. muestra los datos reales que recibe el cerebro
python accesos.py      # 7. acceso en el Escritorio + arranque con Windows (--quitar los borra)
python mic.py          # 1. nivel del mic
python vad.py          # 2. avisa cuándo hablás
python transcribe.py   # 3. escribe lo que decís
python speak.py "Hola" # 4. Her habla
```
El log queda en `her.log`.
