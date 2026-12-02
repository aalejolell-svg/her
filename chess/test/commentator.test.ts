import { describe, expect, it } from 'vitest';
import { Commentator, classify, scoreToCp } from '../src/chess/commentary/Commentator';
import { LINES } from '../src/chess/commentary/lines';

describe('comentarista', () => {
  it('clasifica por probabilidad de ganar', () => {
    expect(classify(30, 20)).toBe('good');
    expect(classify(30, -700)).toBe('blunder');
    expect(classify(0, -150)).toBe('inaccuracy');
    expect(classify(0, -300)).toBe('mistake');
    expect(classify(-400, 200)).toBe('brilliant');
    // En posición ya ganada, perder 300 cp no es un "error grave".
    expect(classify(1500, 1200)).toBe('good');
  });

  it('mate a centipeones', () => {
    expect(scoreToCp({ kind: 'mate', value: 3 })).toBeGreaterThan(90000);
    expect(scoreToCp({ kind: 'mate', value: -2 })).toBeLessThan(-90000);
  });

  it('respeta el nivel de sarcasmo y el tratamiento', () => {
    const c = new Commentator({ sarcasm: 0, address: 'Ale', random: () => 0 });
    const s = c.say('user_blunder');
    expect(LINES.user_blunder.filter((l) => l.lvl === 0).map((l) => l.t.replace('{tratamiento}', 'Ale'))).toContain(s.text);
  });

  it('no repite la misma frase seguida', () => {
    const c = new Commentator({ sarcasm: 3, random: () => 0 });
    const a = c.say('user_blunder').text;
    const b = c.say('user_blunder').text;
    expect(a).not.toBe(b);
  });

  it('todos los eventos tienen al menos una línea por nivel o un respaldo', () => {
    for (const [ev, lines] of Object.entries(LINES)) expect(lines.length, ev).toBeGreaterThan(0);
  });
});
