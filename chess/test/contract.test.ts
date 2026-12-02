import { describe, expect, it } from 'vitest';
import { ChessMatch, type ChessEvent } from '../src/chess/ChessMatch';
import { toContractEvent, handleGameCommand, type GameContractEvent } from '../src/chess/contract';
import { UciEngine, type EngineTransport } from '../src/chess/engine/UciEngine';
import { Chess } from 'chess.js';

function fake(): EngineTransport {
  let line: (l: string) => void = () => {};
  let fen = '';
  return {
    post(cmd: string) {
      queueMicrotask(() => {
        if (cmd === 'uci') line('uciok');
        else if (cmd === 'isready') line('readyok');
        else if (cmd.startsWith('position fen ')) fen = cmd.slice(13);
        else if (cmd.startsWith('go')) {
          const mv = new Chess(fen).moves({ verbose: true })[0]!;
          line(`info depth 3 multipv 1 score cp 10 pv ${mv.from}${mv.to}`);
          line(`bestmove ${mv.from}${mv.to}`);
        }
      });
    },
    onLine: (fn: (l: string) => void) => (line = fn),
    onError: () => {},
    terminate: () => {},
  };
}

describe('contratos game.*', () => {
  it('traduce jugadas y fin de partida a snake_case', async () => {
    const m = new ChessMatch({ engine: new UciEngine(fake()), minThinkMs: 0 });
    const out: GameContractEvent[] = [];
    m.events.on((e: ChessEvent) => {
      const c = toContractEvent(e, m.userColor);
      if (c) out.push(c);
    });
    await m.start();
    await handleGameCommand(m, { game: 'chess', text: 'caballo a f3' });
    const move = out.find((c) => c.type === 'game.move');
    expect(move?.payload).toMatchObject({ game: 'chess', by: 'user', move: { notation: 'Nf3', from_sq: 'g1', to_sq: 'f3', piece: 'n', check: false } });
    expect(out[0]?.type).toBe('game.started');
    m.resign();
    expect(out.find((c) => c.type === 'game.ended')?.payload).toMatchObject({ winner: 'jarvis', reason: 'resign' });
  });

  it('sin partida responde no_session', async () => {
    expect((await handleGameCommand(null, { game: 'chess', text: 'e4' }))?.code).toBe('no_session');
    expect((await handleGameCommand(null, { game: 'truco', text: 'envido' }))?.code).toBe('unsupported_game');
  });
});
