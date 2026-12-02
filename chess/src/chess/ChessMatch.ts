/**
 * Partida de ajedrez contra Jarvis: reglas (chess.js), motor (Stockfish por UCI),
 * comentarista y voz. No sabe nada de three.js: la vista escucha sus eventos.
 */
import { Chess, type Move, type Square } from 'chess.js';
import { Emitter, type GameComment, type GameEvent, type SarcasmLevel, type VoiceParse } from '../core/types';
import { Commentator, scoreToCp, MATE_CP } from './commentary/Commentator';
import { difficulty, DEFAULT_LEVEL } from './engine/difficulty';
import type { SearchResult, UciEngine } from './engine/UciEngine';
import { parseSpokenMove, type ChessVoiceAction } from './voice/parseMove';

export type Color = 'w' | 'b';

export interface ChessMoveInfo {
  san: string;
  from: string;
  to: string;
  piece: string;
  color: Color;
  captured?: string;
  promotion?: string;
  flags: string;
  check: boolean;
  fen: string;
  /** Casilla real de la pieza capturada (difiere de `to` en captura al paso). */
  capturedAt?: string;
  /** Movimiento de la torre en el enroque. */
  rook?: { from: string; to: string };
}

export type ChessResult =
  | { winner: Color | null; reason: 'checkmate' | 'resign' | 'stalemate' | 'repetition' | 'insufficient' | 'fifty-moves' | 'draw-agreed' };

export type ChessEvent = GameEvent<ChessMoveInfo, ChessResult> | { type: 'game.undo'; game: 'chess'; sessionId: string; fen: string; at: number } | { type: 'game.hint'; game: 'chess'; sessionId: string; from: string; to: string; san: string; at: number }
  | { type: 'game.analysis'; game: 'chess'; sessionId: string; depth: number; pv: string[]; evalUser: number | null; at: number };

export type MatchStatus = 'idle' | 'user-turn' | 'jarvis-thinking' | 'ended' | 'engine-down';

export interface ChessMatchOptions {
  engine: UciEngine | null;
  level?: number;
  userColor?: Color;
  sarcasm?: SarcasmLevel;
  address?: string;
  chattiness?: 0 | 1 | 2;
  /** Pausa mínima de "pensar" para que la respuesta no sea instantánea (ms). */
  minThinkMs?: number;
  random?: () => number;
  now?: () => number;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export class ChessMatch {
  readonly events = new Emitter<ChessEvent>();
  readonly chess = new Chess();
  readonly commentator: Commentator;
  status: MatchStatus = 'idle';
  userColor: Color;
  level: number;
  result: ChessResult | null = null;
  sessionId = '';
  /** Evaluación (centipeones, punto de vista del usuario) de la posición actual según la última búsqueda. */
  evalUser = 0;
  private generation = 0;
  private readonly now: () => number;

  constructor(private readonly opts: ChessMatchOptions) {
    this.level = opts.level ?? DEFAULT_LEVEL;
    this.userColor = opts.userColor ?? 'w';
    this.now = opts.now ?? Date.now;
    this.commentator = new Commentator({
      sarcasm: opts.sarcasm ?? 2,
      address: opts.address ?? 'señor',
      chattiness: opts.chattiness ?? 1,
      ...(opts.random ? { random: opts.random } : {}),
    });
    opts.engine?.setLevel(this.level);
  }

  get fen(): string {
    return this.chess.fen();
  }
  get turn(): Color {
    return this.chess.turn();
  }
  get jarvisColor(): Color {
    return this.userColor === 'w' ? 'b' : 'w';
  }

  setLevel(level: number): void {
    this.level = difficulty(level).level;
    this.opts.engine?.setLevel(this.level);
  }

  async start(opts: { userColor?: Color; level?: number } = {}): Promise<void> {
    this.generation++;
    if (opts.level) this.setLevel(opts.level);
    if (opts.userColor) this.userColor = opts.userColor;
    this.chess.reset();
    this.result = null;
    this.evalUser = this.userColor === 'w' ? 25 : -25;
    this.sessionId = `chess-${this.now().toString(36)}-${Math.floor(Math.random() * 1e6).toString(36)}`;
    this.emit({ type: 'game.started', userSide: this.userColor });
    const lvl = difficulty(this.level);
    this.comment(this.commentator.start(lvl.level, lvl.name, this.userColor));
    if (!this.opts.engine) return this.engineDown('No hay motor de ajedrez configurado.');
    try {
      await this.opts.engine.newGame();
    } catch (e) {
      return this.engineDown((e as Error).message);
    }
    this.status = 'user-turn';
    if (this.turn === this.jarvisColor) await this.jarvisTurn(null);
  }

  legalMoves(from?: string): Move[] {
    return from ? this.chess.moves({ square: from as Square, verbose: true }) : this.chess.moves({ verbose: true });
  }

  /** Jugada del usuario. Devuelve false si no es su turno o es ilegal. */
  async userMove(m: { from: string; to: string; promotion?: string }): Promise<boolean> {
    if (this.status !== 'user-turn' || this.turn !== this.userColor) return false;
    let mv: Move;
    try {
      mv = this.chess.move({ from: m.from, to: m.to, ...(m.promotion ? { promotion: m.promotion } : {}) });
    } catch {
      return false;
    }
    const info = this.info(mv);
    this.emit({ type: 'game.move', by: 'user', move: info });
    if (this.checkEnd()) return true;
    await this.jarvisTurn(info);
    return true;
  }

  private async jarvisTurn(userMove: ChessMoveInfo | null): Promise<void> {
    const engine = this.opts.engine;
    if (!engine) return this.engineDown('No hay motor de ajedrez configurado.');
    const gen = this.generation;
    this.status = 'jarvis-thinking';
    this.emit({ type: 'game.thinking', by: 'jarvis', active: true });
    const t0 = this.now();
    let res: SearchResult;
    let lastEmit = 0;
    engine.onProgress = (p) => {
      if (gen !== this.generation || this.now() - lastEmit < 120 || !p.pv.length) return;
      lastEmit = this.now();
      const cp = scoreToCp(p.score);
      this.emit({ type: 'game.analysis', depth: p.depth, pv: p.pv, evalUser: cp === null ? null : -cp });
    };
    try {
      res = await engine.search(this.fen);
    } catch (e) {
      if (gen !== this.generation) return;
      return this.engineDown((e as Error).message);
    } finally {
      engine.onProgress = null;
    }
    if (gen !== this.generation) return;
    const wait = (this.opts.minThinkMs ?? 650) - (this.now() - t0);
    if (wait > 0) await sleep(wait);
    if (gen !== this.generation) return;

    const jarvisCp = scoreToCp(res.score);
    const before = this.evalUser;
    const afterUser = jarvisCp === null ? null : -jarvisCp;
    if (userMove) {
      const c = this.commentator.onUserMove(
        { san: userMove.san, to: userMove.to, check: userMove.check, castle: /[kq]/.test(userMove.flags), ...(userMove.captured ? { captured: userMove.captured } : {}), ...(userMove.promotion ? { promotion: userMove.promotion } : {}) },
        before,
        afterUser,
      );
      if (c) this.comment(c);
    }

    const uci = res.bestmove;
    let mv: Move;
    try {
      mv = this.chess.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), ...(uci[4] ? { promotion: uci[4] } : {}) });
    } catch {
      return this.engineDown(`El motor devolvió una jugada inválida (${uci}).`);
    }
    this.emit({ type: 'game.thinking', by: 'jarvis', active: false });
    const info = this.info(mv);
    this.emit({ type: 'game.move', by: 'jarvis', move: info });

    // Si jugó la línea principal, la evaluación vale para la posición nueva.
    const playedMain = res.pv[0] === uci;
    if (afterUser !== null) this.evalUser = playedMain ? afterUser : Math.round(afterUser * 0.6);
    const mateIn = playedMain && res.score?.kind === 'mate' && res.score.value > 1 ? res.score.value - 1 : null;
    if (this.checkEnd()) return;
    const c = this.commentator.onJarvisMove(
      { san: info.san, to: info.to, check: info.check, castle: /[kq]/.test(info.flags), ...(info.captured ? { captured: info.captured } : {}) },
      this.evalUser,
      mateIn,
    );
    if (c) this.comment(c);
    this.status = 'user-turn';
  }

  /** Deshace la última jugada del usuario (y la respuesta de Jarvis). */
  undo(): boolean {
    if (this.status === 'jarvis-thinking' || this.status === 'idle') return false;
    const hist = this.chess.history({ verbose: true });
    if (!hist.length) return false;
    // Hasta que vuelva a ser turno del usuario y se haya quitado una jugada suya.
    let removedUser = false;
    while (this.chess.history().length && (!removedUser || this.turn !== this.userColor)) {
      const mv = this.chess.undo();
      if (mv?.color === this.userColor) removedUser = true;
    }
    if (this.turn !== this.userColor) return false;
    this.generation++;
    this.result = null;
    this.status = 'user-turn';
    this.emit({ type: 'game.undo', fen: this.fen });
    this.comment(this.commentator.say('undo', {}, 'amused', 1));
    return true;
  }

  /** Sugerencia para el usuario a fuerza alta y poco tiempo. */
  async hint(): Promise<{ from: string; to: string; san: string } | null> {
    if (this.status !== 'user-turn' || !this.opts.engine) return null;
    const engine = this.opts.engine;
    const keep = this.level;
    engine.setLevel(9);
    try {
      const res = await engine.search(this.fen, { movetime: 700 });
      const probe = new Chess(this.fen);
      const mv = probe.move({ from: res.bestmove.slice(0, 2), to: res.bestmove.slice(2, 4), ...(res.bestmove[4] ? { promotion: res.bestmove[4] } : {}) });
      this.emit({ type: 'game.hint', from: mv.from, to: mv.to, san: mv.san });
      this.comment(this.commentator.say('hint', { casilla: mv.san }, 'neutral', 1));
      return { from: mv.from, to: mv.to, san: mv.san };
    } catch {
      return null;
    } finally {
      engine.setLevel(keep);
    }
  }

  resign(): void {
    if (this.status === 'ended') return;
    this.generation++;
    this.finish({ winner: this.jarvisColor, reason: 'resign' });
    this.comment(this.commentator.say('user_resigns', {}, 'gracious', 2));
  }

  /** Interpreta y ejecuta una frase dicha por el usuario. */
  async voice(text: string): Promise<VoiceParse<ChessVoiceAction>> {
    const parsed = parseSpokenMove(text, this.status === 'user-turn' ? this.legalMoves() : []);
    if (!parsed.ok) {
      if (this.status === 'user-turn') this.comment({ ...this.commentator.say('voice_unclear', {}, 'neutral', 2), text: `${parsed.reason}${parsed.candidates?.length ? ` (${parsed.candidates.join(', ')})` : ''}` });
      return parsed;
    }
    const a = parsed.action;
    if (a.kind === 'move') await this.userMove(a);
    else if (a.kind === 'undo') this.undo();
    else if (a.kind === 'resign') this.resign();
    else if (a.kind === 'hint') await this.hint();
    else if (a.kind === 'new-game') await this.start();
    else if (a.kind === 'offer-draw') {
      // Jarvis acepta tablas solo si está peor o la posición está muerta.
      if (this.status === 'user-turn' && this.evalUser > -50) {
        this.generation++;
        this.finish({ winner: null, reason: 'draw-agreed' });
        this.comment(this.commentator.say('draw', {}, 'gracious', 2));
      } else this.comment({ text: 'Tablas rechazadas, con todo respeto. La posición me interesa.', mood: 'amused', priority: 2 });
    }
    return parsed;
  }

  private checkEnd(): boolean {
    const c = this.chess;
    if (!c.isGameOver()) return false;
    let result: ChessResult;
    if (c.isCheckmate()) result = { winner: c.turn() === 'w' ? 'b' : 'w', reason: 'checkmate' };
    else if (c.isStalemate()) result = { winner: null, reason: 'stalemate' };
    else if (c.isThreefoldRepetition()) result = { winner: null, reason: 'repetition' };
    else if (c.isInsufficientMaterial()) result = { winner: null, reason: 'insufficient' };
    else result = { winner: null, reason: 'fifty-moves' };
    this.emit({ type: 'game.thinking', by: 'jarvis', active: false });
    this.finish(result);
    if (result.winner === this.userColor) this.comment(this.commentator.say('user_wins', {}, 'gracious', 2));
    else if (result.winner) this.comment(this.commentator.say('jarvis_wins', {}, 'triumphant', 2));
    else this.comment(this.commentator.say('draw', {}, 'gracious', 2));
    return true;
  }

  private finish(result: ChessResult): void {
    this.status = 'ended';
    this.result = result;
    this.emit({ type: 'game.ended', result });
  }

  private engineDown(message: string): void {
    this.status = 'engine-down';
    this.emit({ type: 'game.thinking', by: 'jarvis', active: false });
    this.emit({ type: 'game.error', code: 'engine_unavailable', message });
    this.comment(this.commentator.say('engine_down', {}, 'concerned', 2));
  }

  private info(mv: Move): ChessMoveInfo {
    const flags = mv.flags;
    const info: ChessMoveInfo = { san: mv.san, from: mv.from, to: mv.to, piece: mv.piece, color: mv.color, flags, check: this.chess.inCheck(), fen: this.chess.fen() };
    if (mv.captured) {
      info.captured = mv.captured;
      info.capturedAt = flags.includes('e') ? `${mv.to[0]}${mv.from[1]}` : mv.to;
    }
    if (mv.promotion) info.promotion = mv.promotion;
    const rank = mv.color === 'w' ? '1' : '8';
    if (flags.includes('k')) info.rook = { from: `h${rank}`, to: `f${rank}` };
    if (flags.includes('q')) info.rook = { from: `a${rank}`, to: `d${rank}` };
    return info;
  }

  private comment(comment: GameComment): void {
    this.emit({ type: 'game.comment', comment });
  }

  private emit(e: DistributiveOmit<ChessEvent, 'game' | 'sessionId' | 'at'>): void {
    this.events.emit({ ...e, game: 'chess', sessionId: this.sessionId, at: this.now() } as ChessEvent);
  }

  /** Para pruebas o para que el núcleo dibuje: cantidad máxima de mate. */
  static readonly MATE_CP = MATE_CP;
}

type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never;
