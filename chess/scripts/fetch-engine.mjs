// Descarga Stockfish 18 "lite single-thread" (WASM, GPL-3) de la release oficial de
// stockfish.js y verifica su SHA-256. Queda en packages/games/engine/ (fuera de Git).
// Se ejecuta como proceso aparte: nuestro código solo le habla por mensajes UCI.
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile, rename } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const VERSION = 'v18.0.0';
const BASE = `https://github.com/nmrugg/stockfish.js/releases/download/${VERSION}`;
const FILES = {
  'stockfish-18-lite-single.js': '2278005057f381491f1c9bb3e44c9f5920b3a00bef9759e33cc6582769a1f1fe',
  'stockfish-18-lite-single.wasm': 'a8fbc05ec6920b56d7485826dcb02c5ffd2826bcbf751cf973046f237a9096f1',
};

const dir = join(dirname(fileURLToPath(import.meta.url)), '..', 'engine');
await mkdir(dir, { recursive: true });

const sha = (buf) => createHash('sha256').update(buf).digest('hex');

for (const [name, expected] of Object.entries(FILES)) {
  const dest = join(dir, name);
  if (existsSync(dest) && sha(await readFile(dest)) === expected) continue;
  process.stdout.write(`Descargando ${name}… `);
  const res = await fetch(`${BASE}/${name}`);
  if (!res.ok) throw new Error(`No se pudo descargar ${name}: HTTP ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  const got = sha(buf);
  if (got !== expected) throw new Error(`SHA-256 de ${name} no coincide (${got}). No se usa.`);
  await writeFile(`${dest}.tmp`, buf);
  await rename(`${dest}.tmp`, dest);
  console.log(`${(buf.length / 1e6).toFixed(1)} MB, verificado.`);
}
// El motor es un script clásico (no módulo ES): Node lo tiene que cargar como CommonJS.
await writeFile(join(dir, 'package.json'), '{ "type": "commonjs" }\n');
console.log(`Stockfish ${VERSION} listo en ${dir}`);
