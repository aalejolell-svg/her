// Prueba con el Stockfish real (si se descargó con `pnpm --filter @jarvis/games engine:fetch`).
import { describe, expect, it } from 'vitest';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { UciEngine, type EngineTransport } from '../src/chess/engine/UciEngine';
import { ChessMatch } from '../src/chess/ChessMatch';

const enginePath = fileURLToPath(new URL('../engine/stockfish-18-lite-single.js', import.meta.url));

function nodeTransport(): EngineTransport {
  const p = spawn(process.execPath, [enginePath], { stdio: 'pipe' });
  let buf = '';
  let fn: (l: string) => void = () => {};
  p.stdout.on('data', (d: Buffer) => {
    buf += d.toString();
    const lines = buf.split('\n');
    buf = lines.pop() ?? '';
    for (const l of lines) if (l.trim()) fn(l.trim());
  });
  return { post: (c) => p.stdin.write(`${c}\n`), onLine: (f) => (fn = f), onError: (f) => p.on('error', f), terminate: () => p.kill() };
}

describe.skipIf(!existsSync(enginePath))('Stockfish 18 real', () => {
  it('encuentra el mate en 1 y juega una partida corta', async () => {
    const engine = new UciEngine(nodeTransport());
    engine.setLevel(10);
    const res = await engine.search('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1', { movetime: 300 });
    expect(res.bestmove).toBe('d1d8');
    expect(res.score).toEqual({ kind: 'mate', value: 1 });
    const m = new ChessMatch({ engine, level: 3, minThinkMs: 0 });
    await m.start();
    await m.voice('peón e4');
    await m.voice('caballo a f3');
    expect(m.chess.history().length).toBeGreaterThanOrEqual(3);
    expect(engine.name).toMatch(/Stockfish/);
    engine.dispose();
  }, 30000);
});
