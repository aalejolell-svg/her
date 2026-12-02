# @jarvis/games — Juegos de JARVIS

Ajedrez holográfico contra Jarvis (disponible). Truco: siguiente módulo, mismo contrato (`src/core/types.ts`).

## Probarlo
```
pnpm install
pnpm --filter @jarvis/games dev      # baja Stockfish (verificado) y abre http://localhost:5207
```
Parámetros de la URL: `level=1..10`, `sarcasm=0..3`, `side=w|b`, `address=Ale`, `tts=0` (sin voz).

## Piezas
- `ChessMatch`: reglas (chess.js), turno de Jarvis con Stockfish 18 por UCI, deshacer, pista, rendirse, tablas;
  si el motor no carga emite `game.error` y no inventa jugadas.
- `engine/`: cliente UCI (`UciEngine`), transporte por Web Worker, 10 niveles (`difficulty.ts`).
- `commentary/`: comentarista con sarcasmo 0..3, tratamiento configurable, clasificación de jugadas por
  probabilidad de ganar y memoria para no repetir.
- `voice/parseMove.ts`: "caballo a f3", "e por d5", "enroque largo", "peón a e8 corona dama", "de g1 a f3",
  "deshacer", "pista", "me rindo". Si es ambiguo devuelve candidatas para preguntar.
- `board2d/ChessBoard2D`: vista principal, tablero plano visto desde arriba (DOM + SVG, piezas propias), clic o arrastre, puntos de destino, última jugada, jaque y coronación. Casi no usa GPU.
- `render/ChessHolo` (vista opcional "Holográfica"): tablero 3D (three.js) con piezas procedurales, bloom, partículas, arcos de movimiento,
  disolución en capturas, jaque, barrido y línea real que calcula el motor mientras piensa, selector de coronación,
  presencia de Jarvis. `mount(el, { externalTick: true })` + `update(t, dt)` para compartir el cuadro del HUD;
  respeta `prefers-reduced-motion`.

## Eventos
`game.started`, `game.move {by: user|jarvis, move}`, `game.thinking`, `game.analysis {pv, evalUser}`,
`game.comment {text, mood, priority}`, `game.hint`, `game.undo`, `game.ended {result}`, `game.error`.
Pensados para mapearse a los contratos v1 (`game.*`) cuando el hilo de arquitectura los sume.

## Capturas
`node tools/shot.cjs salida.png partida|seleccion|pensando` con el servidor de desarrollo corriendo.

Licencias de terceros: [THIRD_PARTY.md](THIRD_PARTY.md).
