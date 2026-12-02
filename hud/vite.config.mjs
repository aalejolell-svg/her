// Arma el HUD (copia del Jarvis viejo) en hud/dist, para que Her no dependa de esa carpeta al correr.
// Solo hace falta al cambiar main.ts, con el vite del viejo:
//   cd jarvis2.0/packages/hud-scene && ./node_modules/.bin/vite build --config <her>/hud/vite.config.mjs
import { fileURLToPath } from 'node:url';

const OLD = 'C:/Users/alejo/Desktop/jarvis2.0/packages/hud-scene/src';
export default {
  root: fileURLToPath(new URL('.', import.meta.url)),
  base: './',
  resolve: {
    alias: [
      { find: '@jarvis/hud-scene/render', replacement: `${OLD}/render/index.ts` },
      { find: '@jarvis/hud-scene', replacement: `${OLD}/index.ts` },
    ],
  },
  build: { outDir: 'dist', emptyOutDir: true, target: 'es2022' },
  logLevel: 'warn',
};
