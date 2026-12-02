/**
 * El comentarista: decide SI Jarvis habla y QUÉ dice, con sarcasmo regulable,
 * memoria corta para no repetirse y prioridad para no tapar lo importante.
 */
import type { GameComment, SarcasmLevel } from '../../core/types';
import { LINES, type LineEvent } from './lines';

export interface CommentatorOptions {
  sarcasm?: SarcasmLevel;
  /** Cómo llama Jarvis al usuario. */
  address?: string;
  /** 0 = solo lo importante, 1 = normal, 2 = conversador. */
  chattiness?: 0 | 1 | 2;
  random?: () => number;
}

/** Evaluación en centipeones desde el punto de vista del usuario; el mate se mapea a ±(100000 - n). */
export type UserEval = number;

export const MATE_CP = 100000;

export function scoreToCp(score: { kind: 'cp' | 'mate'; value: number } | null): number | null {
  if (!score) return null;
  if (score.kind === 'cp') return score.value;
  return score.value > 0 ? MATE_CP - score.value : -MATE_CP - score.value;
}

/** Probabilidad de ganar (0..1) a partir de centipeones, curva logística usual. */
export function winChance(cp: number): number {
  const c = Math.max(-2000, Math.min(2000, cp));
  return 1 / (1 + Math.exp(-0.00368208 * c));
}

export type MoveQuality = 'brilliant' | 'good' | 'inaccuracy' | 'mistake' | 'blunder';

/** Clasifica por pérdida de probabilidad de ganar (robusto en posiciones ya decididas). */
export function classify(before: UserEval, after: UserEval): MoveQuality {
  const drop = winChance(before) - winChance(after);
  if (drop >= 0.3) return 'blunder';
  if (drop >= 0.15) return 'mistake';
  if (drop >= 0.07) return 'inaccuracy';
  if (drop <= -0.12) return 'brilliant';
  return 'good';
}

const PIECE_NAME: Record<string, string> = { p: 'el peón', n: 'el caballo', b: 'el alfil', r: 'la torre', q: 'la dama', k: 'el rey' };
const PIECE_SHORT: Record<string, string> = { p: 'Peón', n: 'Caballo', b: 'Alfil', r: 'Torre', q: 'Dama', k: 'Rey' };

export interface MoveFacts {
  san: string;
  to: string;
  captured?: string;
  promotion?: string;
  castle?: boolean;
  check?: boolean;
}

export class Commentator {
  sarcasm: SarcasmLevel;
  address: string;
  chattiness: 0 | 1 | 2;
  private readonly rnd: () => number;
  private recent: string[] = [];
  private movesSinceTalk = 0;
  private lastTrend: 'jarvis' | 'user' | 'even' = 'even';

  constructor(opts: CommentatorOptions = {}) {
    this.sarcasm = opts.sarcasm ?? 2;
    this.address = opts.address ?? 'señor';
    this.chattiness = opts.chattiness ?? 1;
    this.rnd = opts.random ?? Math.random;
  }

  say(event: LineEvent, vars: Record<string, string | number> = {}, mood: GameComment['mood'] = 'neutral', priority: GameComment['priority'] = 1): GameComment {
    const pool = LINES[event];
    let band = pool.filter((l) => l.lvl === this.sarcasm);
    for (let lvl = this.sarcasm - 1; !band.length && lvl >= 0; lvl--) band = pool.filter((l) => l.lvl === lvl);
    if (!band.length) band = pool;
    const fresh = band.filter((l) => !this.recent.includes(l.t));
    const choice = (fresh.length ? fresh : band)[Math.floor(this.rnd() * (fresh.length || band.length))]!;
    this.recent = [choice.t, ...this.recent].slice(0, 12);
    this.movesSinceTalk = 0;
    const text = choice.t.replace(/\{(\w+)\}/g, (_, k: string) => String(k === 'tratamiento' ? this.address : (vars[k] ?? '')));
    return { text: text.charAt(0).toUpperCase() + text.slice(1), mood, priority };
  }

  start(level: number, levelName: string, userColor: 'w' | 'b'): GameComment {
    this.lastTrend = 'even';
    return this.say(level >= 8 ? 'start_hard' : 'start', { nivel: `${level} (${levelName})`, color: userColor === 'w' ? 'blancas' : 'negras' }, 'pleased', 2);
  }

  /** Comentario sobre la jugada del usuario (antes de que Jarvis responda). */
  onUserMove(m: MoveFacts, before: UserEval | null, after: UserEval | null): GameComment | null {
    this.movesSinceTalk++;
    const q = before !== null && after !== null ? classify(before, after) : null;
    if (q === 'blunder') return this.say('user_blunder', {}, 'amused', 2);
    if (m.captured === 'q') return this.say('user_capture_queen', {}, 'concerned', 2);
    if (q === 'mistake') return this.say('user_mistake', {}, 'pleased', 1);
    if (q === 'brilliant') return this.say('user_brilliant', {}, 'impressed', 2);
    if (m.promotion) return this.say('promotion', {}, 'impressed', 1);
    if (m.check) return this.maybe('user_check', {}, 'neutral', 0.6);
    if (m.captured) return this.maybe('user_capture', { pieza: PIECE_SHORT[m.captured] ?? '', casilla: m.to }, 'neutral', 0.35);
    if (m.castle) return this.maybe('castle', {}, 'neutral', 0.4);
    if (q === 'inaccuracy') return this.maybe('user_inaccuracy', {}, 'amused', 0.55);
    if (q === 'good') return this.maybe('user_good', {}, 'neutral', 0.12);
    return null;
  }

  /** Comentario sobre la jugada de Jarvis; `evalUser` es la evaluación desde el usuario. */
  onJarvisMove(m: MoveFacts, evalUser: UserEval | null, mateIn: number | null): GameComment | null {
    this.movesSinceTalk++;
    if (mateIn !== null && mateIn > 0 && mateIn <= 6) return this.say('jarvis_mate_threat', { mate: mateIn }, 'triumphant', 2);
    if (m.check) return this.maybe('jarvis_check', {}, 'pleased', 0.7);
    if (m.captured === 'q') return this.say('jarvis_capture', { pieza: PIECE_NAME.q!, casilla: m.to }, 'pleased', 2);
    if (evalUser !== null) {
      const trend = evalUser < -250 ? 'jarvis' : evalUser > 250 ? 'user' : 'even';
      if (trend !== this.lastTrend && trend !== 'even') {
        this.lastTrend = trend;
        return this.say(trend === 'jarvis' ? 'jarvis_winning' : 'jarvis_losing', {}, trend === 'jarvis' ? 'pleased' : 'gracious', 1);
      }
      if (trend === 'even') this.lastTrend = 'even';
    }
    if (m.captured) return this.maybe('jarvis_capture', { pieza: PIECE_NAME[m.captured] ?? '', casilla: m.to }, 'pleased', 0.4);
    if (m.castle) return this.maybe('castle', {}, 'neutral', 0.25);
    if (this.chattiness === 2 && this.movesSinceTalk >= 6) return this.say('jarvis_quiet', {}, 'neutral', 0);
    return null;
  }

  private maybe(event: LineEvent, vars: Record<string, string | number>, mood: GameComment['mood'], p: number): GameComment | null {
    const factor = [0.25, 1, 1.6][this.chattiness];
    // Después de un silencio largo sube la chance de hablar, para que se sienta presente.
    const boost = this.movesSinceTalk >= 8 ? 1.5 : 1;
    return this.rnd() < Math.min(1, p * factor! * boost) ? this.say(event, vars, mood, 0) : null;
  }
}
