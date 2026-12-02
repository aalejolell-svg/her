import { describe, expect, it } from 'vitest';
import { Chess } from 'chess.js';
import { parseSpokenMove, normalize } from '../src/chess/voice/parseMove';

const legal = (fen?: string) => new Chess(fen).moves({ verbose: true });
const move = (text: string, fen?: string) => {
  const r = parseSpokenMove(text, legal(fen));
  return r.ok && r.action.kind === 'move' ? r.action.san : r.ok ? r.action.kind : `!${r.reason}`;
};

describe('voz → jugada', () => {
  it('jugadas básicas', () => {
    expect(move('caballo a f3')).toBe('Nf3');
    expect(move('Caballo a F3')).toBe('Nf3');
    expect(move('caballo af3')).toBe('Nf3');
    expect(move('caballo a efe tres')).toBe('Nf3');
    expect(move('peón e4')).toBe('e4');
    expect(move('e cuatro')).toBe('e4');
    expect(move('e4')).toBe('e4');
    expect(move('de e2 a e4')).toBe('e4');
    expect(move('e2e4')).toBe('e4');
    expect(move('caballo de g1 a f3')).toBe('Nf3');
  });

  it('capturas y desambiguación', () => {
    const fen = 'rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 2';
    expect(move('peón come d5', fen)).toBe('exd5');
    expect(move('e por d5', fen)).toBe('exd5');
    expect(move('exd5', fen)).toBe('exd5');
    // Dos caballos pueden ir a d2
    const two = '4k3/8/8/8/8/8/8/1N2KN2 w - - 0 1';
    const r = parseSpokenMove('caballo a d2', legal(two));
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.candidates).toEqual(expect.arrayContaining(['Nbd2', 'Nfd2']));
    expect(move('caballo efe a d2', two)).toBe('Nfd2');
    expect(move('caballo de b1 a d2', two)).toBe('Nbd2');
  });

  it('enroque y coronación', () => {
    const castle = 'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1';
    expect(move('enroque corto', castle)).toBe('O-O');
    expect(move('enroque largo', castle)).toBe('O-O-O');
    expect(parseSpokenMove('enroque', legal(castle)).ok).toBe(false);
    const promo = '8/4P3/8/8/8/8/k7/4K3 w - - 0 1';
    expect(move('peón a e8 corona dama', promo)).toBe('e8=Q');
    expect(move('e8 caballo', promo)).toBe('e8=N');
    expect(move('e ocho', promo)).toMatch(/^!¿A qué pieza/);
  });

  it('órdenes', () => {
    expect(move('deshacer')).toBe('undo');
    expect(move('me rindo')).toBe('resign');
    expect(move('dame una pista')).toBe('hint');
    expect(move('caballo a e5')).toMatch(/^!No hay jugada legal/);
    expect(move('hola jarvis')).toMatch(/^!No escuché/);
  });

  it('normaliza', () => {
    expect(normalize('Peón A E8=D')).toEqual(['peon', 'a', 'e8', 'corona', 'd']);
  });
});
