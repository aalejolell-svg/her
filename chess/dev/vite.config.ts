import { defineConfig } from 'vite';

// El motor (GPL-3) se sirve como archivo estático desde engine/ (lo baja scripts/fetch-engine.mjs).
export default defineConfig({
  root: new URL('.', import.meta.url).pathname,
  publicDir: new URL('../engine', import.meta.url).pathname,
  server: { port: 5207, strictPort: true },
  build: { outDir: '../dist-dev', emptyOutDir: true, target: 'es2022' },
});
