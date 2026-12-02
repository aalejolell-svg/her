# Software de terceros en @jarvis/games

| Componente | Versión | Licencia | Cómo se usa |
|---|---|---|---|
| [Stockfish](https://github.com/official-stockfish/Stockfish) vía [stockfish.js](https://github.com/nmrugg/stockfish.js) (build "lite single-thread", WASM) | 18 (release v18.0.0) | GPL-3.0 | Programa aparte: corre en un Web Worker (HUD) o proceso hijo (Node) y se le habla solo por texto UCI. No se enlaza ni se modifica. |
| [chess.js](https://github.com/jhlywa/chess.js) | 1.4.0 | BSD-2-Clause | Dependencia npm: reglas y generación de jugadas legales. |
| [three.js](https://github.com/mrdoob/three.js) | 0.187.0 | MIT | Render 3D del tablero. |

## Stockfish (GPL-3)
- No está en Git. `pnpm --filter @jarvis/games engine:fetch` lo descarga de
  `https://github.com/nmrugg/stockfish.js/releases/download/v18.0.0/` y verifica el SHA-256 de cada archivo
  (`scripts/fetch-engine.mjs`).
- Código fuente correspondiente: https://github.com/nmrugg/stockfish.js/tree/v18.0.0 y https://github.com/official-stockfish/Stockfish (tag `sf_18`).
- Al distribuir Jarvis con el motor incluido, se debe acompañar la licencia GPL-3 (`Copying.txt` del proyecto) y el
  enlace al código fuente anterior. Nuestro código no deriva del motor: se comunica con él como proceso separado.
