/**
 * Tablero plano visto desde arriba: claro, grande y fácil de jugar.
 * DOM + SVG (sin WebGL): casi no usa GPU. Clic o arrastre para mover,
 * puntos en los destinos legales, última jugada, jaque y coronación.
 */
import { Chess } from 'chess.js';
import { PALETTE } from '@jarvis/hud-scene';
import { pieceSvg, type PieceKind } from './pieces';
import type { ChessMatch, ChessEvent, ChessMoveInfo, Color } from '../ChessMatch';

export interface Board2DTheme {
  light: string;
  dark: string;
  userFill: string;
  userStroke: string;
  jarvisFill: string;
  jarvisStroke: string;
  accent: string;
  check: string;
}

export const DEFAULT_THEME: Board2DTheme = {
  // Her: colores Jarvis (azul profundo y cian) en vez del tablero celeste claro
  light: '#1B3B5C',
  dark: '#0C1E33',
  userFill: PALETTE.iceWhite,
  userStroke: PALETTE.deepBlue,
  jarvisFill: PALETTE.cyan,
  jarvisStroke: '#03304A',
  accent: PALETTE.cyan,
  check: PALETTE.alertRed,
};

const FILES = 'abcdefgh';

interface PieceEl {
  el: HTMLDivElement;
  kind: PieceKind;
  color: Color;
  square: string;
}

export class ChessBoard2D {
  private root!: HTMLDivElement;
  private squaresEl!: HTMLDivElement;
  private piecesEl!: HTMLDivElement;
  private overlay!: HTMLDivElement;
  private pieces: PieceEl[] = [];
  private match: ChessMatch | null = null;
  private orientation: Color = 'w';
  private selected: string | null = null;
  private targets: { to: string; capture: boolean; promotion: boolean }[] = [];
  private lastMove: [string, string] | null = null;
  private check: string | null = null;
  private hint: [string, string] | null = null;
  private drag: { piece: PieceEl; startX: number; startY: number; moved: boolean } | null = null;
  private unsub: (() => void) | null = null;
  private reduced = false;
  readonly theme: Board2DTheme;

  constructor(theme: Partial<Board2DTheme> = {}) {
    this.theme = { ...DEFAULT_THEME, ...theme };
  }

  mount(container: HTMLElement): void {
    this.reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    const t = this.theme;
    this.root = document.createElement('div');
    this.root.className = 'jv-board';
    this.root.innerHTML = `<style>
      .jv-board{position:relative;width:100%;aspect-ratio:1;user-select:none;touch-action:none;border-radius:10px;overflow:hidden;
        box-shadow:0 0 0 1px rgba(0,207,255,.35),0 0 40px rgba(8,123,255,.25),0 18px 60px rgba(0,0,0,.55)}
      .jv-sq,.jv-pc,.jv-mk{position:absolute;width:12.5%;height:12.5%}
      .jv-sq{display:block}
      .jv-co{position:absolute;font:600 clamp(9px,1.15vmin,14px)/1 "Segoe UI",Inter,system-ui,sans-serif;pointer-events:none}
      .jv-co.f{right:5%;bottom:4%}.jv-co.r{left:5%;top:4%}
      .jv-pc{will-change:transform;z-index:2;cursor:grab;transition:transform ${this.reduced ? 0 : 230}ms cubic-bezier(.2,.75,.25,1)}
      .jv-pc svg{width:100%;height:100%;display:block;filter:drop-shadow(0 2px 2px rgba(0,0,0,.35))}
      .jv-pc.drag{transition:none;z-index:5;cursor:grabbing}
      .jv-pc.drag svg{transform:scale(1.12)}
      .jv-pc.gone{opacity:0;transition:opacity 180ms}
      .jv-mk{pointer-events:none;z-index:1}
      .jv-mk.jv-last{background:${hexA(t.accent, 0.32)}}
      .jv-mk.jv-sel{background:${hexA(t.accent, 0.5)}}
      .jv-mk.jv-hint{background:${hexA('#FFFFFF', 0.28)};box-shadow:inset 0 0 0 4px ${hexA(t.accent, 0.9)}}
      .jv-mk.jv-dot::after{content:"";position:absolute;left:50%;top:50%;width:30%;height:30%;margin:-15% 0 0 -15%;border-radius:50%;background:${hexA(PALETTE.cyan, 0.45)}}
      .jv-mk.jv-cap::after{content:"";position:absolute;inset:4%;border-radius:50%;box-shadow:inset 0 0 0 0.55vmin ${hexA(PALETTE.cyan, 0.6)}}
      .jv-mk.jv-chk{background:radial-gradient(circle, ${hexA(t.check, 0.95)} 0%, ${hexA(t.check, 0.55)} 40%, transparent 75%)}
      .jv-promo{position:absolute;z-index:10;width:12.5%;display:flex;flex-direction:column;background:${hexA('#F7FCFF', 0.96)};border-radius:8px;
        box-shadow:0 10px 30px rgba(0,0,0,.5),0 0 0 2px ${t.accent}}
      .jv-promo button{all:unset;cursor:pointer;aspect-ratio:1;display:block}
      .jv-promo button:hover{background:${hexA(t.accent, 0.25)}}
      .jv-promo button svg{width:100%;height:100%}
    </style>`;
    this.squaresEl = document.createElement('div');
    this.piecesEl = document.createElement('div');
    this.overlay = document.createElement('div');
    this.root.append(this.squaresEl, this.overlay, this.piecesEl);
    container.appendChild(this.root);
    this.root.addEventListener('pointerdown', this.onDown);
    window.addEventListener('pointermove', this.onMove);
    window.addEventListener('pointerup', this.onUp);
    this.drawSquares();
    this.setFen(new Chess().fen());
  }

  dispose(): void {
    this.unsub?.();
    this.root?.removeEventListener('pointerdown', this.onDown);
    window.removeEventListener('pointermove', this.onMove);
    window.removeEventListener('pointerup', this.onUp);
    this.root?.remove();
  }

  attach(match: ChessMatch): void {
    this.unsub?.();
    this.match = match;
    this.setOrientation(match.userColor);
    this.setFen(match.fen);
    this.unsub = match.events.on((e) => this.onEvent(e));
  }

  setOrientation(c: Color): void {
    this.orientation = c;
    this.drawSquares();
    for (const p of this.pieces) this.place(p);
    this.drawMarks();
  }

  setFen(fen: string): void {
    this.piecesEl.textContent = '';
    this.pieces = [];
    for (const row of new Chess(fen).board()) for (const s of row) if (s) this.addPiece(s.type as PieceKind, s.color, s.square);
    this.selected = null;
    this.targets = [];
    this.check = kingInCheck(fen);
    this.drawMarks();
  }

  private onEvent(e: ChessEvent): void {
    switch (e.type) {
      case 'game.started':
        this.lastMove = null;
        this.hint = null;
        this.setOrientation(e.userSide as Color);
        this.setFen(this.match!.fen);
        break;
      case 'game.move':
        this.applyMove(e.move);
        break;
      case 'game.undo':
        this.lastMove = null;
        this.hint = null;
        this.setFen(e.fen);
        break;
      case 'game.hint':
        this.hint = [e.from, e.to];
        this.drawMarks();
        break;
      default:
        break;
    }
  }

  private applyMove(m: ChessMoveInfo): void {
    if (m.captured && m.capturedAt) {
      const victim = this.at(m.capturedAt);
      if (victim) this.remove(victim);
    }
    const mover = this.at(m.from);
    if (mover) {
      mover.square = m.to;
      this.place(mover);
      if (m.promotion) {
        const delay = this.reduced ? 0 : 200;
        setTimeout(() => {
          this.remove(mover, true);
          this.addPiece(m.promotion as PieceKind, m.color, m.to);
        }, delay);
      }
    }
    if (m.rook) {
      const rook = this.at(m.rook.from);
      if (rook) {
        rook.square = m.rook.to;
        this.place(rook);
      }
    }
    this.lastMove = [m.from, m.to];
    this.hint = null;
    this.selected = null;
    this.targets = [];
    this.check = kingInCheck(m.fen);
    this.drawMarks();
  }

  // ── dibujo ──

  private xy(sq: string): [number, number] {
    const f = FILES.indexOf(sq[0]!);
    const r = Number(sq[1]) - 1;
    return this.orientation === 'w' ? [f, 7 - r] : [7 - f, r];
  }

  private drawSquares(): void {
    if (!this.squaresEl) return;
    const t = this.theme;
    let html = '';
    for (let r = 0; r < 8; r++)
      for (let f = 0; f < 8; f++) {
        const sq = `${FILES[f]}${r + 1}`;
        const [x, y] = this.xy(sq);
        const light = (f + r) % 2 === 1;
        const bg = light ? t.light : t.dark;
        const fg = hexA(t.accent, light ? 0.8 : 0.6);   // Her: coordenadas en cian, legibles en los dos colores
        let co = '';
        if (y === 7) co += `<span class="jv-co f" style="color:${fg}">${FILES[f]}</span>`;
        if (x === 0) co += `<span class="jv-co r" style="color:${fg}">${r + 1}</span>`;
        html += `<div class="jv-sq" style="left:${x * 12.5}%;top:${y * 12.5}%;background:${bg}">${co}</div>`;
      }
    this.squaresEl.innerHTML = html;
  }

  private addPiece(kind: PieceKind, color: Color, square: string): void {
    const el = document.createElement('div');
    el.className = 'jv-pc';
    const user = color === (this.match?.userColor ?? 'w');
    el.innerHTML = pieceSvg(kind, user ? this.theme.userFill : this.theme.jarvisFill, user ? this.theme.userStroke : this.theme.jarvisStroke);
    const p: PieceEl = { el, kind, color, square };
    this.pieces.push(p);
    this.piecesEl.appendChild(el);
    this.place(p);
  }

  private place(p: PieceEl): void {
    const [x, y] = this.xy(p.square);
    p.el.style.transform = `translate(${x * 100}%, ${y * 100}%)`;
  }

  private remove(p: PieceEl, instant = false): void {
    this.pieces.splice(this.pieces.indexOf(p), 1);
    if (instant || this.reduced) return p.el.remove();
    p.el.classList.add('gone');
    setTimeout(() => p.el.remove(), 200);
  }

  private at(sq: string): PieceEl | undefined {
    return this.pieces.find((p) => p.square === sq);
  }

  private drawMarks(): void {
    if (!this.overlay) return;
    const marks: string[] = [];
    const mk = (sq: string, cls: string) => {
      const [x, y] = this.xy(sq);
      marks.push(`<div class="jv-mk ${cls}" style="left:${x * 12.5}%;top:${y * 12.5}%"></div>`);
    };
    if (this.lastMove) for (const s of this.lastMove) mk(s, 'jv-last');
    if (this.hint) for (const s of this.hint) mk(s, 'jv-hint');
    if (this.check) mk(this.check, 'jv-chk');
    if (this.selected) mk(this.selected, 'jv-sel');
    for (const t of this.targets) mk(t.to, t.capture ? 'jv-cap' : 'jv-dot');
    this.overlay.innerHTML = marks.join('');
  }

  // ── entrada ──

  private squareAt(clientX: number, clientY: number): string | null {
    const r = this.root.getBoundingClientRect();
    const x = Math.floor(((clientX - r.left) / r.width) * 8);
    const y = Math.floor(((clientY - r.top) / r.height) * 8);
    if (x < 0 || x > 7 || y < 0 || y > 7) return null;
    const f = this.orientation === 'w' ? x : 7 - x;
    const rank = this.orientation === 'w' ? 7 - y : y;
    return `${FILES[f]}${rank + 1}`;
  }

  private userTurn(): boolean {
    return !!this.match && this.match.status === 'user-turn' && this.match.turn === this.match.userColor;
  }

  select(sq: string | null): void {
    this.selected = sq;
    this.targets = sq && this.match ? this.match.legalMoves(sq).map((m) => ({ to: m.to, capture: !!m.captured, promotion: !!m.promotion })) : [];
    this.drawMarks();
  }

  private onDown = (ev: PointerEvent): void => {
    if (ev.button !== 0) return;
    const sq = this.squareAt(ev.clientX, ev.clientY);
    if (!sq || !this.userTurn() || this.root.querySelector('.jv-promo')) return;
    const p = this.at(sq);
    if (this.selected && this.targets.some((t) => t.to === sq)) return this.tryMove(this.selected, sq);
    if (p && p.color === this.match!.userColor) {
      this.select(sq);
      this.drag = { piece: p, startX: ev.clientX, startY: ev.clientY, moved: false };
      ev.preventDefault();
    } else this.select(null);
  };

  private onMove = (ev: PointerEvent): void => {
    const d = this.drag;
    if (!d) return;
    const dx = ev.clientX - d.startX;
    const dy = ev.clientY - d.startY;
    if (!d.moved && Math.hypot(dx, dy) < 4) return;
    d.moved = true;
    d.piece.el.classList.add('drag');
    const [x, y] = this.xy(d.piece.square);
    const size = this.root.getBoundingClientRect().width / 8;
    d.piece.el.style.transform = `translate(${x * 100 + (dx / size) * 100}%, ${y * 100 + (dy / size) * 100}%)`;
  };

  private onUp = (ev: PointerEvent): void => {
    const d = this.drag;
    this.drag = null;
    if (!d) return;
    d.piece.el.classList.remove('drag');
    if (!d.moved) return;
    const to = this.squareAt(ev.clientX, ev.clientY);
    if (to && to !== d.piece.square && this.targets.some((t) => t.to === to)) {
      // Queda donde la soltó, sin volver atrás antes de animar.
      const [x, y] = this.xy(to);
      d.piece.el.style.transition = 'none';
      d.piece.el.style.transform = `translate(${x * 100}%, ${y * 100}%)`;
      requestAnimationFrame(() => (d.piece.el.style.transition = ''));
      this.tryMove(d.piece.square, to);
    } else this.place(d.piece);
  };

  private tryMove(from: string, to: string): void {
    const t = this.targets.find((x) => x.to === to);
    if (t?.promotion) return this.openPromotion(from, to);
    void this.match?.userMove({ from, to });
  }

  private openPromotion(from: string, to: string): void {
    const [x, y] = this.xy(to);
    const box = document.createElement('div');
    box.className = 'jv-promo';
    box.style.left = `${x * 12.5}%`;
    box.style[y < 4 ? 'top' : 'bottom'] = '0';
    const color = this.match!.userColor;
    for (const k of ['q', 'r', 'b', 'n'] as const) {
      const b = document.createElement('button');
      b.title = { q: 'Dama', r: 'Torre', b: 'Alfil', n: 'Caballo' }[k];
      b.innerHTML = pieceSvg(k, this.theme.userFill, this.theme.userStroke);
      b.onclick = (e) => {
        e.stopPropagation();
        box.remove();
        void this.match?.userMove({ from, to, promotion: k });
      };
      box.appendChild(b);
    }
    void color;
    box.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.root.appendChild(box);
  }
}

function kingInCheck(fen: string): string | null {
  const c = new Chess(fen);
  if (!c.inCheck()) return null;
  for (const row of c.board()) for (const s of row) if (s && s.type === 'k' && s.color === c.turn()) return s.square;
  return null;
}

function hexA(hex: string, a: number): string {
  const n = Number.parseInt(hex.replace('#', ''), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
