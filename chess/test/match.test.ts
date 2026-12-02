import { describe, expect, it } from 'vitest';
import { ChessMatch, type ChessEvent } from '../src/chess/ChessMatch';
import { UciEngine, type EngineTransport, parseInfo } from '../src/chess/engine/UciEngine';
import { Chess } from 'chess.js';

/** Motor falso que responde UCI y juega la primera jugada legal. */
function fakeTransport(opts: { dead?: boolean } = {}): EngineTransport {
  let line: (l: string) => void = () => {};
  let fen = '';
  return {
    post(cmd) {
      if (opts.dead) return;
      queueMicrotask(() => {
        if (cmd === 'uci') line('id name FakeFish'), line('uciok');
        else if (cmd === 'isready') line('readyok');
        else if (cmd.startsWith('position fen ')) fen = cmd.slice(13);
        else if (cmd.startsWith('go')) {
          const mv = new Chess(fen).moves({ verbose: true })[0]!;
          const uci = mv.from + mv.to + (mv.promotion ?? '');
          line(`info depth 5 seldepth 7 multipv 1 score cp -40 nodes 10 pv ${uci}`);
          line(`bestmove ${uci}`);
        }
      });
    },
    onLine: (fn) => (line = fn),
    onError: () => {},
    terminate: () => {},
  };
}

describe('partida', () => {
  it('parsea info UCI', () => {
    expect(parseInfo('info depth 12 seldepth 18 multipv 1 score mate 3 nodes 1 pv e2e4 e7e5')).toMatchObject({ depth: 12, score: { kind: 'mate', value: 3 }, pv: ['e2e4', 'e7e5'] });
    expect(parseInfo('info depth 3 score cp 25 lowerbound pv d2d4')?.pv).toEqual(['d2d4']);
  });

  it('el usuario mueve y Jarvis responde', async () => {
    const m = new ChessMatch({ engine: new UciEngine(fakeTransport()), minThinkMs: 0, random: () => 0 });
    const evs: ChessEvent[] = [];
    m.events.on((e) => evs.push(e));
    await m.start();
    expect(m.status).toBe('user-turn');
    expect(await m.userMove({ from: 'e2', to: 'e4' })).toBe(true);
    expect(m.chess.history()).toHaveLength(2);
    expect(evs.filter((e) => e.type === 'game.move').map((e) => (e as { by: string }).by)).toEqual(['user', 'jarvis']);
    expect(evs.some((e) => e.type === 'game.comment')).toBe(true);
    expect(await m.userMove({ from: 'e4', to: 'e6' })).toBe(false);
  });

  it('por voz, deshacer y rendirse', async () => {
    const m = new ChessMatch({ engine: new UciEngine(fakeTransport()), minThinkMs: 0 });
    await m.start();
    const r = await m.voice('caballo a f3');
    expect(r.ok).toBe(true);
    expect(m.chess.history()[0]).toBe('Nf3');
    expect(m.undo()).toBe(true);
    expect(m.chess.history()).toHaveLength(0);
    m.resign();
    expect(m.result).toEqual({ winner: 'b', reason: 'resign' });
  });

  it('con negras, Jarvis abre', async () => {
    const m = new ChessMatch({ engine: new UciEngine(fakeTransport()), minThinkMs: 0, userColor: 'b' });
    await m.start();
    expect(m.chess.history()).toHaveLength(1);
    expect(m.turn).toBe('b');
  });

  it('sin motor: error real, sin jugadas inventadas', async () => {
    const m = new ChessMatch({ engine: new UciEngine(fakeTransport({ dead: true }), { initTimeoutMs: 50 }), minThinkMs: 0 });
    const evs: ChessEvent[] = [];
    m.events.on((e) => evs.push(e));
    await m.start();
    expect(m.status).toBe('engine-down');
    expect(evs.find((e) => e.type === 'game.error')).toBeTruthy();
    expect(await m.userMove({ from: 'e2', to: 'e4' })).toBe(false);
    expect(m.chess.history()).toHaveLength(0);
  });
});
