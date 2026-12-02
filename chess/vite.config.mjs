// Her (TRAER 41): arma el ajedrez del Jarvis viejo como página aparte, servida por hud_server en /ajedrez/.
// Las dependencias (three, chess.js, vite) se toman del node_modules de jarvis2.0, como el HUD.
import { fileURLToPath } from 'node:url';


const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const J = 'C:/Users/alejo/Desktop/jarvis2.0/node_modules/.pnpm';
export default {
  root: here('./dev'),
  publicDir: here('./engine'),
  base: './',
  resolve: {
    alias: [
      { find: '@jarvis/hud-scene', replacement: here('./shim-hud.ts') },
      { find: '@jarvis/contracts', replacement: here('./shim-contracts.ts') },
      { find: /^three\/addons\//, replacement: `${J}/three@0.187.0/node_modules/three/examples/jsm/` },
      { find: /^three$/, replacement: `${J}/three@0.187.0/node_modules/three` },
      { find: /^chess\.js$/, replacement: `${J}/chess.js@1.4.0/node_modules/chess.js` },
    ],
  },
  server: { fs: { allow: [here('..')] } },
  build: { outDir: here('../hud/dist/ajedrez'), emptyOutDir: true, target: 'es2022' },
};
