// Arma el HUD en hud/dist. El código visual es una copia del Jarvis viejo (hud/scene, hud/contracts);
// de jarvis2.0 solo se usan vite y three (sus node_modules) para compilar:
//   cd jarvis2.0/packages/hud-scene && ./node_modules/.bin/vite build --config <her>/hud/vite.config.mjs
import { fileURLToPath } from 'node:url';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const NM = 'C:/Users/alejo/Desktop/jarvis2.0/packages/hud-scene/node_modules';
export default {
  root: here('.'),
  base: './',
  resolve: {
    alias: [
      { find: '@jarvis/hud-scene/render', replacement: here('./scene/render/index.ts') },
      { find: '@jarvis/hud-scene', replacement: here('./scene/index.ts') },
      { find: '@jarvis/contracts', replacement: here('./contracts/index.ts') },
      { find: 'three/webgpu', replacement: `${NM}/three/build/three.webgpu.js` },
      { find: 'three/tsl', replacement: `${NM}/three/build/three.tsl.js` },
      { find: /^three\/addons\/(.*)$/, replacement: `${NM}/three/examples/jsm/$1` },
      { find: /^three$/, replacement: `${NM}/three/build/three.module.js` },
    ],
  },
  build: { outDir: 'dist', emptyOutDir: true, target: 'es2022' },
  logLevel: 'warn',
};
