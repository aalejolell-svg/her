/**
 * ChessHolo: tablero holográfico de ajedrez en three.js.
 *
 * - Montaje: `mount(el)` crea su lienzo; con `{ externalTick: true }` no abre su
 *   propio bucle y el HUD llama `update(t, dt)` en su cuadro.
 * - Respeta `prefers-reduced-motion` (sin balanceo de cámara ni arcos largos).
 * - Se conecta a una `ChessMatch` con `attach(match)`; toda animación sale de
 *   eventos reales de la partida (jugadas, análisis del motor, jaque, fin).
 */
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Chess } from 'chess.js';
import { Spring, SPRING_PRESETS } from '@jarvis/hud-scene';
import { pieceGeometry, pieceEdges, type PieceType } from './pieces';
import { C, pieceMaterial, edgeMaterial, boardMaterial, pointsMaterial, ringMaterial, beamMaterial, LUMA_ALPHA_SHADER, type PieceUniforms } from './materials';
import type { ChessMatch, ChessEvent, ChessMoveInfo, Color } from '../ChessMatch';

export interface MountOptions {
  externalTick?: boolean;
  pixelRatio?: number;
  reducedMotion?: boolean;
  /** 'top' = vista cenital (por defecto, la más fácil de jugar); 'perspective' = vista inclinada. */
  camera?: CameraMode;
}

export type CameraMode = 'top' | 'perspective';

type ViewEvent =
  | { type: 'move-intent'; from: string; to: string; promotion?: string }
  | { type: 'select'; square: string | null };

interface PieceObj {
  id: number;
  type: PieceType;
  color: Color;
  square: string;
  group: THREE.Group;
  mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  edges: THREE.LineSegments;
  lift: Spring;
  anim: { from: THREE.Vector3; to: THREE.Vector3; t: number; dur: number; height: number } | null;
  dying: number;
  baseScale: number;
}

const FILES = 'abcdefgh';

export class ChessHolo {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(36, 16 / 9, 0.1, 200);
  private renderer: THREE.WebGLRenderer | null = null;
  private composer: EffectComposer | null = null;
  private bloom: UnrealBloomPass | null = null;
  private container: HTMLElement | null = null;
  private ro: ResizeObserver | null = null;
  private raf = 0;
  private reduced = false;
  private cameraMode: CameraMode = 'top';
  private camElev = new Spring(1.2, SPRING_PRESETS.core);
  private beamLine!: THREE.Mesh<THREE.CylinderGeometry, THREE.MeshBasicMaterial>;
  private beamGlow!: THREE.Mesh<THREE.CylinderGeometry, THREE.MeshBasicMaterial>;
  private time = 0;
  private listeners = new Set<(e: ViewEvent) => void>();

  private readonly board = new THREE.Group();
  private readonly piecesRoot = new THREE.Group();
  private marks = new Uint8Array(8 * 8 * 4);
  private marksTex = new THREE.DataTexture(this.marks, 8, 8, THREE.RGBAFormat);
  private boardMat = boardMaterial(this.marksTex);
  private ringMats: THREE.ShaderMaterial[] = [];
  private beam = beamMaterial();
  private pieces: PieceObj[] = [];
  private nextId = 1;
  private orientation: Color = 'w';
  private match: ChessMatch | null = null;
  private unsub: (() => void) | null = null;
  private selected: string | null = null;
  private hover: string | null = null;
  private legalTargets: { to: string; capture: boolean; promotion: boolean }[] = [];
  private lastMove: [string, string] | null = null;
  private checkSquare: string | null = null;
  private hintSquares: [string, string] | null = null;
  private thinking = new Spring(0, SPRING_PRESETS.param);
  private reveal = new Spring(0, SPRING_PRESETS.core);
  private camYaw = new Spring(0, SPRING_PRESETS.core);
  private pointer = new THREE.Vector2(-9, -9);
  private raycaster = new THREE.Raycaster();
  private plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  private dust!: THREE.Points;
  private orb!: THREE.Points;
  private orbEnergy = new Spring(0.3, SPRING_PRESETS.param);
  private burst!: { points: THREE.Points; pos: Float32Array; vel: Float32Array; life: Float32Array; col: Float32Array; alpha: Float32Array; size: Float32Array; cursor: number };
  private pvLines = new THREE.Group();
  private hintArrow = new THREE.Group();
  private promo: { group: THREE.Group; from: string; to: string; options: { mesh: THREE.Mesh; type: string }[] } | null = null;
  private graveyard: Record<Color, PieceObj[]> = { w: [], b: [] };
  private ripples: { mesh: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>; t: number }[] = [];

  constructor() {
    this.scene.add(this.board, this.piecesRoot, this.pvLines, this.hintArrow);
    this.marksTex.magFilter = THREE.NearestFilter;
    this.marksTex.minFilter = THREE.NearestFilter;
    this.buildBoard();
    this.buildProjector();
    this.buildDust();
    this.buildOrb();
    this.buildBurst();
    this.buildBeam();
    this.setFen(new Chess().fen());
  }

  // ───────────────────────── montaje ─────────────────────────

  mount(el: HTMLElement, opts: MountOptions = {}): void {
    this.container = el;
    this.reduced = opts.reducedMotion ?? (typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches);
    this.setCamera(opts.camera ?? 'top', true);
    const r = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance', premultipliedAlpha: true });
    r.setClearColor(0x000000, 0);
    r.setPixelRatio(opts.pixelRatio ?? Math.min(2, devicePixelRatio || 1));
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.05;
    r.domElement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none';
    el.appendChild(r.domElement);
    this.renderer = r;
    const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, samples: 4 });
    const comp = new EffectComposer(r, rt);
    const rp = new RenderPass(this.scene, this.camera);
    rp.clearAlpha = 0;
    comp.addPass(rp);
    // Her: algunos sombreadores aditivos se pasan del rango de HalfFloat (Inf/NaN) en esta placa, y el bloom
    // desparrama ese píxel roto por toda la imagen: queda negra. Se recorta antes del bloom.
    comp.addPass(new ShaderPass({
      uniforms: { tDiffuse: { value: null } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ vec4 c = texture2D(tDiffuse, vUv); '
        + 'if (any(isnan(c)) || any(isinf(c))) c = vec4(0.0); gl_FragColor = clamp(c, 0.0, 16.0); }',
    }));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.62, 0.5, 0.32);
    comp.addPass(this.bloom);
    comp.addPass(new ShaderPass(LUMA_ALPHA_SHADER));
    comp.addPass(new OutputPass());
    this.composer = comp;
    this.resize();
    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(el);
    const cv = r.domElement;
    cv.addEventListener('pointermove', this.onPointerMove);
    cv.addEventListener('pointerdown', this.onPointerDown);
    cv.addEventListener('pointerleave', this.onPointerLeave);
    this.reveal.setTarget(1);
    if (this.reduced) this.reveal.snap(1);
    if (!opts.externalTick) {
      let last = performance.now();
      const loop = (now: number) => {
        this.raf = requestAnimationFrame(loop);
        const dt = Math.min(0.1, (now - last) / 1000);
        last = now;
        this.update(now / 1000, dt);
      };
      this.raf = requestAnimationFrame(loop);
    }
  }

  dispose(): void {
    cancelAnimationFrame(this.raf);
    this.unsub?.();
    this.ro?.disconnect();
    const cv = this.renderer?.domElement;
    if (cv) {
      cv.removeEventListener('pointermove', this.onPointerMove);
      cv.removeEventListener('pointerdown', this.onPointerDown);
      cv.removeEventListener('pointerleave', this.onPointerLeave);
      cv.remove();
    }
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry && !(m.userData.sharedGeometry)) m.geometry.dispose();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose();
    });
    this.composer?.dispose();
    this.renderer?.dispose();
    this.listeners.clear();
  }

  on(fn: (e: ViewEvent) => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit(e: ViewEvent): void {
    for (const fn of this.listeners) fn(e);
  }

  private resize(): void {
    if (!this.container || !this.renderer || !this.composer) return;
    const w = Math.max(1, this.container.clientWidth);
    const h = Math.max(1, this.container.clientHeight);
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.bloom?.setSize(w, h);
    this.camera.aspect = w / h;
    // En ventanas angostas se aleja la cámara para que el tablero entre entero.
    this.camera.userData.fit = Math.max(1, 1.3 / this.camera.aspect);
    this.camera.updateProjectionMatrix();
    const pr = this.renderer.getPixelRatio();
    for (const p of [this.dust, this.orb, this.burst.points]) (p.material as THREE.ShaderMaterial).uniforms.uPixelRatio!.value = pr;
  }

  // ───────────────────────── partida ─────────────────────────

  /** Conecta la vista a una partida: jugadas, análisis en vivo, jaque y fin. */
  attach(match: ChessMatch): void {
    this.unsub?.();
    this.match = match;
    this.setOrientation(match.userColor);
    this.setFen(match.fen);
    const offView = this.on((e) => {
      if (e.type === 'move-intent') void match.userMove(e);
    });
    const offMatch = match.events.on((e) => this.onMatchEvent(e));
    this.unsub = () => {
      offView();
      offMatch();
    };
  }

  private onMatchEvent(e: ChessEvent): void {
    switch (e.type) {
      case 'game.started':
        this.setOrientation(e.userSide as Color);
        this.setFen(this.match!.fen);
        this.lastMove = null;
        this.checkSquare = null;
        this.hintSquares = null;
        this.clearGraveyard();
        this.setPv([]);
        this.reveal.snap(0);
        this.reveal.setTarget(1);
        if (this.reduced) this.reveal.snap(1);
        break;
      case 'game.move':
        this.hintSquares = null;
        this.setPv([]);
        this.playMove(e.move);
        this.orbEnergy.setTarget(e.by === 'jarvis' ? 1 : 0.5);
        break;
      case 'game.thinking':
        this.thinking.setTarget(e.active ? 1 : 0);
        if (!e.active) this.setPv([]);
        break;
      case 'game.analysis':
        this.setPv(e.pv.slice(0, 4));
        break;
      case 'game.hint':
        this.hintSquares = [e.from, e.to];
        this.showHint(e.from, e.to);
        break;
      case 'game.undo':
        this.setFen(e.fen);
        this.lastMove = null;
        this.hintSquares = null;
        this.updateCheck();
        break;
      case 'game.comment':
        this.orbEnergy.setTarget(e.comment.priority === 2 ? 1.2 : 0.8);
        break;
      case 'game.ended':
        this.thinking.setTarget(0);
        if (e.result.reason === 'checkmate') {
          const k = this.pieces.find((p) => p.type === 'k' && p.color !== e.result.winner);
          if (k) this.spawnBurst(this.squarePos(k.square), C.red, 260, 3.2);
        }
        break;
      default:
        break;
    }
    this.syncMarks();
  }

  /** Cambia el ángulo de cámara con una transición suave. */
  setCamera(mode: CameraMode, instant = false): void {
    this.cameraMode = mode;
    this.camElev.setTarget(mode === 'top' ? 1.2 : 0.84);
    if (instant || this.reduced) this.camElev.snap();
  }

  setOrientation(c: Color): void {
    this.orientation = c;
    this.camYaw.setTarget(c === 'w' ? 0 : Math.PI);
    if (this.reduced) this.camYaw.snap();
    this.relayout();
  }

  /** Coloca todas las piezas según un FEN, sin animación. */
  setFen(fen: string): void {
    for (const p of this.pieces) this.piecesRoot.remove(p.group);
    this.pieces = [];
    const board = new Chess(fen).board();
    for (const row of board) for (const sq of row) if (sq) this.addPiece(sq.type as PieceType, sq.color, sq.square);
    this.selected = null;
    this.legalTargets = [];
    this.updateCheck();
    this.syncMarks();
  }

  private addPiece(type: PieceType, color: Color, square: string): PieceObj {
    const side = color === (this.match?.userColor ?? 'w') ? 'user' : 'jarvis';
    const mat = pieceMaterial(side);
    const mesh = new THREE.Mesh(pieceGeometry(type), mat);
    mesh.userData.sharedGeometry = true;
    const edges = new THREE.LineSegments(pieceEdges(type), edgeMaterial(side));
    edges.userData.sharedGeometry = true;
    const group = new THREE.Group();
    group.add(mesh, edges);
    // Aro de luz en la base.
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.33, 0.37, 48), new THREE.MeshBasicMaterial({ color: side === 'user' ? C.ice : C.cyan, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.012;
    group.add(ring);
    group.position.copy(this.squarePos(square));
    // Los caballos miran al rival.
    // Los caballos se ven de perfil, con el hocico apuntando en diagonal hacia el rival.
    const facing = type === 'n' ? (color === 'w' ? Math.PI - Math.PI / 6 : -Math.PI / 6) : color === 'w' ? 0 : Math.PI;
    group.rotation.y = facing;
    const p: PieceObj = { id: this.nextId++, type, color, square, group, mesh, edges, lift: new Spring(0, SPRING_PRESETS.light), anim: null, dying: -1, baseScale: 1 };
    this.pieces.push(p);
    this.piecesRoot.add(group);
    return p;
  }

  private relayout(): void {
    for (const p of this.pieces) if (!p.anim) p.group.position.copy(this.squarePos(p.square));
    this.layoutGraveyard();
  }

  squarePos(sq: string, y = 0): THREE.Vector3 {
    const f = FILES.indexOf(sq[0]!);
    const r = Number(sq[1]) - 1;
    return new THREE.Vector3(f - 3.5, y, 3.5 - r);
  }

  private posToSquare(v: THREE.Vector3): string | null {
    const f = Math.floor(v.x + 4);
    const r = Math.floor(4 - v.z);
    if (f < 0 || f > 7 || r < 0 || r > 7) return null;
    return `${FILES[f]}${r + 1}`;
  }

  private pieceAt(sq: string): PieceObj | undefined {
    return this.pieces.find((p) => p.square === sq && p.dying < 0);
  }

  private playMove(m: ChessMoveInfo): void {
    const dur = this.reduced ? 0.12 : m.color === this.match?.userColor ? 0.62 : 0.95;
    if (m.captured && m.capturedAt) {
      const victim = this.pieceAt(m.capturedAt);
      if (victim) this.kill(victim, m.color === this.match?.userColor ? C.cyan : C.ice);
    }
    const mover = this.pieceAt(m.from);
    if (mover) {
      mover.square = m.to;
      const height = this.reduced ? 0 : m.piece === 'n' ? 1.35 : 0.55 + 0.1 * dist(m.from, m.to);
      mover.anim = { from: mover.group.position.clone(), to: this.squarePos(m.to), t: 0, dur: dur + (m.piece === 'n' ? 0.08 : 0), height };
      if (m.promotion) {
        const at = m.to;
        setTimeout(() => {
          const idx = this.pieces.indexOf(mover);
          if (idx >= 0) {
            this.piecesRoot.remove(mover.group);
            this.pieces.splice(idx, 1);
          }
          this.addPiece(m.promotion as PieceType, m.color, at);
          this.spawnBurst(this.squarePos(at, 0.6), C.ice, 220, 2.4);
        }, dur * 1000);
      }
    }
    if (m.rook) {
      const rook = this.pieceAt(m.rook.from);
      if (rook) {
        rook.square = m.rook.to;
        rook.anim = { from: rook.group.position.clone(), to: this.squarePos(m.rook.to), t: -0.18, dur, height: this.reduced ? 0 : 0.8 };
      }
    }
    this.lastMove = [m.from, m.to];
    this.selected = null;
    this.legalTargets = [];
    this.updateCheck(m.fen);
  }

  private kill(p: PieceObj, color: THREE.Color): void {
    p.dying = 0;
    this.spawnBurst(p.group.position.clone().setY(0.5), color, 320, 2.6);
    setTimeout(() => {
      p.dying = -2;
      this.graveyard[p.color].push(p);
      p.mesh.material.uniforms.uDissolve!.value = 0;
      this.layoutGraveyard();
    }, this.reduced ? 50 : 720);
  }

  private clearGraveyard(): void {
    for (const c of ['w', 'b'] as const) {
      for (const p of this.graveyard[c]) this.piecesRoot.remove(p.group);
      this.graveyard[c] = [];
    }
  }

  private layoutGraveyard(): void {
    for (const c of ['w', 'b'] as const) {
      const list = this.graveyard[c];
      // Las piezas que perdió el usuario van del lado de Jarvis y viceversa, a la derecha del tablero.
      const userLost = c === (this.match?.userColor ?? 'w');
      list.forEach((p, i) => {
        const col = Math.floor(i / 8);
        const row = i % 8;
        const zSide = userLost ? -1 : 1;
        const local = new THREE.Vector3(4.75 + col * 0.5, 0, zSide * (3.6 - row * 0.5));
        if (this.orientation === 'b') local.multiplyScalar(-1);
        p.group.position.copy(local);
        p.group.scale.setScalar(0.42);
        p.mesh.material.uniforms.uOpacity!.value = 0.55;
        if (!p.group.parent) this.piecesRoot.add(p.group);
      });
    }
  }

  private updateCheck(fen?: string): void {
    const c = new Chess(fen ?? this.match?.fen ?? new Chess().fen());
    this.checkSquare = null;
    if (c.inCheck()) {
      const turn = c.turn();
      for (const row of c.board()) for (const s of row) if (s && s.type === 'k' && s.color === turn) this.checkSquare = s.square;
    }
  }

  // ───────────────────────── entrada ─────────────────────────

  private onPointerMove = (ev: PointerEvent): void => {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    this.pointer.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    const sq = this.squareUnderPointer();
    if (sq !== this.hover) {
      this.hover = sq;
      this.syncMarks();
    }
    const canPick = sq && this.isUserTurn() && (this.pieceAt(sq)?.color === this.match!.userColor || this.legalTargets.some((t) => t.to === sq));
    (ev.currentTarget as HTMLElement).style.cursor = canPick || this.promo ? 'pointer' : 'default';
  };

  private onPointerLeave = (): void => {
    this.hover = null;
    this.pointer.set(-9, -9);
    this.syncMarks();
  };

  private onPointerDown = (ev: PointerEvent): void => {
    this.onPointerMove(ev);
    if (this.promo) return this.pickPromotion();
    const sq = this.squareUnderPointer();
    if (!sq || !this.isUserTurn()) return;
    const target = this.legalTargets.find((t) => t.to === sq);
    if (this.selected && target) {
      if (target.promotion) return this.openPromotion(this.selected, sq);
      this.emit({ type: 'move-intent', from: this.selected, to: sq });
      return;
    }
    const p = this.pieceAt(sq);
    if (p && p.color === this.match!.userColor) this.select(sq === this.selected ? null : sq);
    else this.select(null);
  };

  private isUserTurn(): boolean {
    return !!this.match && this.match.status === 'user-turn' && this.match.turn === this.match.userColor;
  }

  select(sq: string | null): void {
    if (this.selected) {
      const prev = this.pieceAt(this.selected);
      prev?.lift.setTarget(0);
    }
    this.selected = sq;
    this.legalTargets = [];
    if (sq && this.match) {
      this.legalTargets = this.match.legalMoves(sq).map((m) => ({ to: m.to, capture: !!m.captured, promotion: !!m.promotion }));
      this.pieceAt(sq)?.lift.setTarget(0.28);
    }
    this.emit({ type: 'select', square: sq });
    this.syncMarks();
  }

  private squareUnderPointer(): string | null {
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const hit = new THREE.Vector3();
    if (!this.raycaster.ray.intersectPlane(this.plane, hit)) return null;
    return this.posToSquare(hit);
  }

  private openPromotion(from: string, to: string): void {
    const g = new THREE.Group();
    const color = this.match!.userColor;
    const options = (['q', 'r', 'b', 'n'] as const).map((t, i) => {
      const mesh = new THREE.Mesh(pieceGeometry(t), pieceMaterial('user'));
      mesh.userData.sharedGeometry = true;
      mesh.position.set((i - 1.5) * 0.9, 1.4, 0);
      mesh.rotation.y = color === 'w' ? 0 : Math.PI;
      g.add(mesh);
      return { mesh: mesh as THREE.Mesh, type: t };
    });
    const pad = new THREE.Mesh(new THREE.PlaneGeometry(3.9, 1.6), new THREE.MeshBasicMaterial({ color: C.deep, transparent: true, opacity: 0.7, depthWrite: false }));
    pad.position.set(0, 1.95, -0.3);
    g.add(pad);
    g.position.copy(this.squarePos(to));
    g.position.x = THREE.MathUtils.clamp(g.position.x, -2.2, 2.2);
    g.lookAt(this.camera.position.x, g.position.y, this.camera.position.z);
    this.scene.add(g);
    this.promo = { group: g, from, to, options };
  }

  private pickPromotion(): void {
    if (!this.promo) return;
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const hit = this.raycaster.intersectObjects(this.promo.options.map((o) => o.mesh), false)[0];
    const { from, to, group } = this.promo;
    this.scene.remove(group);
    this.promo = null;
    if (!hit) return this.select(null);
    const type = (['q', 'r', 'b', 'n'] as const)[group.children.indexOf(hit.object)] ?? 'q';
    this.emit({ type: 'move-intent', from, to, promotion: type });
  }

  // ───────────────────────── marcas del tablero ─────────────────────────

  private setMark(sq: string, ch: 0 | 1 | 2 | 3, v: number): void {
    const f = FILES.indexOf(sq[0]!);
    const r = Number(sq[1]) - 1;
    // El plano tiene uv (0,0) en la esquina a1 (abajo-izquierda vista por blancas).
    const idx = (r * 8 + f) * 4 + ch;
    this.marks[idx] = Math.max(this.marks[idx]!, Math.round(v * 255));
  }

  private syncMarks(): void {
    this.marks.fill(0);
    if (this.lastMove) for (const s of this.lastMove) this.setMark(s, 0, 0.5);
    if (this.selected) this.setMark(this.selected, 0, 1);
    for (const t of this.legalTargets) {
      if (t.capture) this.setMark(t.to, 2, 1);
      else this.setMark(t.to, 1, 1);
    }
    if (this.hover && this.isUserTurn()) this.setMark(this.hover, 2, 0.5);
    if (this.checkSquare) this.setMark(this.checkSquare, 3, 1);
    if (this.hintSquares) for (const s of this.hintSquares) this.setMark(s, 3, 0.5);
    this.marksTex.needsUpdate = true;
  }

  // ───────────────────────── escenografía ─────────────────────────

  private buildBoard(): void {
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(8, 8), this.boardMat);
    plane.rotation.x = -Math.PI / 2;
    this.board.add(plane);
    // Marco: doble filete y graduación.
    const frameMat = new THREE.LineBasicMaterial({ color: C.cyan, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending });
    for (const [s, o] of [[8.18, 0.7], [8.62, 0.28]] as const) {
      const g = new THREE.EdgesGeometry(new THREE.PlaneGeometry(s, s));
      const l = new THREE.LineSegments(g, frameMat.clone());
      (l.material as THREE.LineBasicMaterial).opacity = o;
      l.rotation.x = -Math.PI / 2;
      l.position.y = 0.002;
      this.board.add(l);
    }
    // Placa de cristal bajo el tablero (da cuerpo y profundidad).
    const slab = new THREE.Mesh(
      new THREE.BoxGeometry(8.62, 0.14, 8.62),
      new THREE.MeshBasicMaterial({ color: C.deep, transparent: true, opacity: 0.35, depthWrite: false }),
    );
    slab.position.y = -0.08;
    this.board.add(slab);
    const slabEdges = new THREE.LineSegments(new THREE.EdgesGeometry(slab.geometry), new THREE.LineBasicMaterial({ color: C.blue, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending }));
    slabEdges.position.copy(slab.position);
    this.board.add(slabEdges);
    // Coordenadas.
    for (let i = 0; i < 8; i++) {
      for (const [txt, pos] of [
        [FILES[i]!.toUpperCase(), new THREE.Vector3(i - 3.5, 0.01, 4.42)],
        [FILES[i]!.toUpperCase(), new THREE.Vector3(i - 3.5, 0.01, -4.42)],
        [String(i + 1), new THREE.Vector3(-4.42, 0.01, 3.5 - i)],
        [String(i + 1), new THREE.Vector3(4.42, 0.01, 3.5 - i)],
      ] as const) {
        const s = label(txt);
        s.position.copy(pos);
        this.board.add(s);
      }
    }
  }

  private buildProjector(): void {
    const g = new THREE.Group();
    g.position.y = -0.9;
    const defs: [number, number, THREE.Color, number, number, number][] = [
      [6.1, 6.35, C.cyan, 120, 0.55, 0.012],
      [6.55, 6.62, C.ice, 360, 0.4, -0.006],
      [7.1, 7.5, C.blue, 72, 0.35, 0.02],
      [4.0, 4.12, C.cyan, 48, 0.4, -0.03],
    ];
    for (const [ri, ro, col, ticks, op, speed] of defs) {
      const m = ringMaterial(col.clone(), ticks, op);
      m.uniforms.uSpeed!.value = speed;
      this.ringMats.push(m);
      const ring = new THREE.Mesh(new THREE.RingGeometry(ri, ro, 160, 1), m);
      ring.rotation.x = -Math.PI / 2;
      g.add(ring);
    }
    // Haz que sube del emisor al tablero.
    const cone = new THREE.Mesh(new THREE.CylinderGeometry(6.0, 3.2, 0.9, 96, 1, true), this.beam);
    cone.position.y = 0.45;
    g.add(cone);
    // Núcleo del emisor.
    const glow = new THREE.Mesh(new THREE.CircleGeometry(3.0, 64), new THREE.MeshBasicMaterial({ color: C.blue, transparent: true, opacity: 0.08, blending: THREE.AdditiveBlending, depthWrite: false }));
    glow.rotation.x = -Math.PI / 2;
    g.add(glow);
    this.scene.add(g);
  }

  private buildDust(): void {
    const n = 2600;
    const pos = new Float32Array(n * 3);
    const col = new Float32Array(n * 3);
    const size = new Float32Array(n);
    const alpha = new Float32Array(n);
    const palette = [C.cyan, C.ice, C.blue];
    for (let i = 0; i < n; i++) {
      const r = 6 + Math.pow(Math.random(), 0.7) * 22;
      const a = Math.random() * Math.PI * 2;
      pos.set([Math.cos(a) * r, -4 + Math.random() * 14, Math.sin(a) * r], i * 3);
      const c = palette[i % 3]!;
      col.set([c.r, c.g, c.b], i * 3);
      size[i] = 0.4 + Math.random() * 1.4;
      alpha[i] = 0.12 + Math.random() * 0.4;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    g.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1));
    this.dust = new THREE.Points(g, pointsMaterial({ size: 1, twinkle: true }));
    this.scene.add(this.dust);
  }

  /** Presencia de Jarvis del otro lado del tablero: esfera de partículas en capas. */
  private buildOrb(): void {
    const n = 2400;
    const pos = new Float32Array(n * 3);
    const col = new Float32Array(n * 3);
    const size = new Float32Array(n);
    const alpha = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const shell = i % 4;
      const r = [0.42, 0.62, 0.8, 1.05][shell]!;
      const u = Math.random() * 2 - 1;
      const t = Math.random() * Math.PI * 2;
      let x = Math.sqrt(1 - u * u) * Math.cos(t) * r;
      let y = u * r;
      let z = Math.sqrt(1 - u * u) * Math.sin(t) * r;
      if (shell === 3) {
        // Anillo orbital inclinado.
        const a = Math.random() * Math.PI * 2;
        x = Math.cos(a) * 1.45;
        y = Math.sin(a) * 0.32;
        z = Math.sin(a) * 1.3;
      }
      pos.set([x, y, z], i * 3);
      const c = shell === 0 ? C.ice : shell === 3 ? C.cyan : C.blue;
      col.set([c.r, c.g, c.b], i * 3);
      size[i] = shell === 0 ? 1.4 : 0.9 + Math.random() * 0.6;
      alpha[i] = shell === 0 ? 0.9 : 0.45;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    g.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1));
    this.orb = new THREE.Points(g, pointsMaterial({ size: 1 }));
    this.orb.position.set(0, -0.1, -6.6);
    this.scene.add(this.orb);
  }

  /** Haz de luz de Jarvis: baja de la esfera a la pieza que está moviendo. */
  private buildBeam(): void {
    const geo = new THREE.CylinderGeometry(0.02, 0.02, 1, 8, 1, true);
    geo.translate(0, 0.5, 0);
    const mk = (r: number, color: THREE.Color, opacity: number) => {
      const g = geo.clone();
      g.scale(r / 0.02, 1, r / 0.02);
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false }));
      m.visible = false;
      m.frustumCulled = false;
      this.scene.add(m);
      return m;
    };
    this.beamLine = mk(0.02, C.ice, 0.9);
    this.beamGlow = mk(0.16, C.cyan, 0.18);
  }

  private updateBeam(t: number): void {
    const mover = this.pieces.find((p) => p.anim && p.color !== this.match?.userColor);
    const show = !!mover && !this.reduced;
    this.beamLine.visible = this.beamGlow.visible = show;
    if (!show || !mover) return;
    const from = this.orb.getWorldPosition(new THREE.Vector3());
    const to = mover.group.position.clone().setY(mover.group.position.y + 0.9);
    const dir = to.clone().sub(from);
    const len = dir.length();
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
    for (const m of [this.beamLine, this.beamGlow]) {
      m.position.copy(from);
      m.quaternion.copy(q);
      m.scale.set(1, len, 1);
    }
    this.beamGlow.material.opacity = 0.14 + 0.08 * Math.sin(t * 30);
  }

  private buildBurst(): void {
    const n = 3000;
    const pos = new Float32Array(n * 3).fill(9999);
    const g = new THREE.BufferGeometry();
    const col = new Float32Array(n * 3);
    const alpha = new Float32Array(n);
    const size = new Float32Array(n);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    g.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1));
    const points = new THREE.Points(g, pointsMaterial({ size: 1 }));
    points.frustumCulled = false;
    this.scene.add(points);
    this.burst = { points, pos, vel: new Float32Array(n * 3), life: new Float32Array(n), col, alpha, size, cursor: 0 };
  }

  private spawnBurst(at: THREE.Vector3, color: THREE.Color, count: number, speed: number): void {
    if (this.reduced) count = Math.round(count * 0.25);
    const b = this.burst;
    const n = b.life.length;
    for (let k = 0; k < count; k++) {
      const i = b.cursor;
      b.cursor = (b.cursor + 1) % n;
      const u = Math.random() * 2 - 1;
      const t = Math.random() * Math.PI * 2;
      const s = speed * (0.3 + Math.random() * 0.7);
      b.pos.set([at.x + (Math.random() - 0.5) * 0.3, at.y + Math.random() * 0.6, at.z + (Math.random() - 0.5) * 0.3], i * 3);
      b.vel.set([Math.sqrt(1 - u * u) * Math.cos(t) * s, Math.abs(u) * s * 0.9 + 0.4, Math.sqrt(1 - u * u) * Math.sin(t) * s], i * 3);
      b.life[i] = 0.7 + Math.random() * 0.9;
      const c = Math.random() < 0.3 ? C.ice : color;
      b.col.set([c.r, c.g, c.b], i * 3);
      b.size[i] = 0.8 + Math.random() * 1.6;
    }
  }

  private emitTrail(at: THREE.Vector3, color: THREE.Color): void {
    const b = this.burst;
    const n = b.life.length;
    for (let k = 0; k < (this.reduced ? 0 : 5); k++) {
      const i = b.cursor;
      b.cursor = (b.cursor + 1) % n;
      b.pos.set([at.x + (Math.random() - 0.5) * 0.18, at.y + Math.random() * 0.5, at.z + (Math.random() - 0.5) * 0.18], i * 3);
      b.vel.set([(Math.random() - 0.5) * 0.3, 0.25 + Math.random() * 0.3, (Math.random() - 0.5) * 0.3], i * 3);
      b.life[i] = 0.4 + Math.random() * 0.5;
      b.col.set([color.r, color.g, color.b], i * 3);
      b.size[i] = 0.6 + Math.random() * 0.9;
    }
  }

  private ripple(sq: string, color: THREE.Color): void {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.3, 0.36, 64), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2;
    m.position.copy(this.squarePos(sq, 0.02));
    this.scene.add(m);
    this.ripples.push({ mesh: m, t: 0 });
  }

  /** Línea que está calculando Jarvis (datos reales del motor). */
  setPv(pv: string[]): void {
    for (const c of [...this.pvLines.children]) {
      this.pvLines.remove(c);
      (c as THREE.Mesh).geometry.dispose();
      ((c as THREE.Mesh).material as THREE.Material).dispose();
    }
    pv.forEach((uci, i) => {
      const from = this.squarePos(uci.slice(0, 2), 0.05);
      const to = this.squarePos(uci.slice(2, 4), 0.05);
      const mid = from.clone().lerp(to, 0.5).setY(0.6 + from.distanceTo(to) * 0.18);
      const curve = new THREE.QuadraticBezierCurve3(from, mid, to);
      const jarvisPly = i % 2 === 0;
      const mat = new THREE.MeshBasicMaterial({ color: jarvisPly ? C.cyan : C.ice, transparent: true, opacity: (jarvisPly ? 0.75 : 0.35) / (1 + i * 0.6), blending: THREE.AdditiveBlending, depthWrite: false });
      this.pvLines.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.022, 6, false), mat));
    });
  }

  private showHint(from: string, to: string): void {
    for (const c of [...this.hintArrow.children]) this.hintArrow.remove(c);
    const a = this.squarePos(from, 0.08);
    const b = this.squarePos(to, 0.08);
    const mid = a.clone().lerp(b, 0.5).setY(0.9);
    const curve = new THREE.QuadraticBezierCurve3(a, mid, b);
    const mat = new THREE.MeshBasicMaterial({ color: C.ice, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false });
    this.hintArrow.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 40, 0.045, 8, false), mat));
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.3, 16), mat);
    const tan = curve.getTangent(1);
    head.position.copy(b).addScaledVector(tan, -0.05);
    head.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tan);
    this.hintArrow.add(head);
  }

  // ───────────────────────── cuadro ─────────────────────────

  update(t: number, dt: number): void {
    if (!this.renderer || !this.composer) return;
    this.time = t;
    this.thinking.step(dt);
    this.reveal.step(dt);
    this.camYaw.step(dt);
    this.orbEnergy.step(dt);
    this.orbEnergy.setTarget(Math.max(0.3, this.orbEnergy.target * 0.985));

    // Cámara: órbita del lado del usuario, balanceo mínimo.
    const fit = (this.camera.userData.fit as number) ?? 1;
    const sway = this.reduced ? 0 : Math.sin(t * 0.13) * 0.06;
    const yaw = this.camYaw.value + sway;
    this.camElev.step(dt);
    const elev = this.camElev.value;
    const top = THREE.MathUtils.clamp((elev - 0.84) / (1.2 - 0.84), 0, 1);
    const dist = (15.5 + top * 1.8) * fit;
    this.camera.position.set(Math.sin(yaw) * Math.cos(elev) * dist, Math.sin(elev) * dist, Math.cos(yaw) * Math.cos(elev) * dist);
    this.camera.lookAt(0, -0.35, (0.55 - top * 1.35) * (this.orientation === 'w' ? 1 : -1));

    const th = this.thinking.value;
    const u = this.boardMat.uniforms;
    u.uTime!.value = t;
    u.uThinking!.value = th;
    u.uScan!.value = this.reduced ? -1 : ((t * 0.55) % 1.4) - 0.2;
    if (this.orientation === 'b') u.uScan!.value = 1 - (u.uScan!.value as number);
    u.uReveal!.value = this.reveal.value;
    for (const m of this.ringMats) m.uniforms.uTime!.value = t * (1 + th * 3);
    this.beam.uniforms.uTime!.value = t;
    this.beam.uniforms.uStrength!.value = 0.14 + th * 0.12;
    (this.dust.material as THREE.ShaderMaterial).uniforms.uTime!.value = t;
    if (!this.reduced) this.dust.rotation.y = t * 0.008;

    // Presencia de Jarvis: gira más rápido y brilla cuando piensa o habla.
    const e = this.orbEnergy.value + th * 0.6;
    if (!this.reduced) {
      this.orb.rotation.y += dt * (0.25 + th * 1.6);
      this.orb.rotation.z = Math.sin(t * 0.3) * 0.15;
    }
    this.orb.scale.setScalar(0.92 + e * 0.1 + Math.sin(t * 2.2) * 0.015 * e);
    (this.orb.material as THREE.ShaderMaterial).uniforms.uSize!.value = 0.8 + e * 0.5;
    this.orb.position.z = (this.orientation === 'w' ? -1 : 1) * (6.3 - top * 0.9);
    this.orb.position.y = -0.1 + top * 1.6;
    this.updateBeam(t);

    for (const p of this.pieces) {
      p.lift.step(dt);
      const uni = p.mesh.material.uniforms as PieceUniforms;
      uni.uTime.value = t;
      uni.uHighlight.value = p.square === this.selected ? 0.6 : 0;
      if (p.anim) {
        p.anim.t += dt / p.anim.dur;
        const k = THREE.MathUtils.clamp(p.anim.t, 0, 1);
        const s = k * k * (3 - 2 * k);
        p.group.position.lerpVectors(p.anim.from, p.anim.to, s);
        p.group.position.y = Math.sin(Math.PI * s) * p.anim.height;
        if (k > 0 && k < 1) this.emitTrail(p.group.position, p.color === this.match?.userColor ? C.ice : C.cyan);
        if (p.anim.t >= 1) {
          p.group.position.copy(p.anim.to);
          p.anim = null;
          this.ripple(p.square, p.color === this.match?.userColor ? C.ice : C.cyan);
        }
      } else if (p.dying < 0) {
        p.group.position.y = p.lift.value + (p.square === this.selected && !this.reduced ? Math.sin(t * 3) * 0.04 : 0);
      }
      if (p.dying >= 0) {
        p.dying += dt / 0.7;
        uni.uDissolve.value = Math.min(1, p.dying);
        p.group.position.y += dt * 0.6;
      }
    }

    // Partículas.
    const b = this.burst;
    for (let i = 0; i < b.life.length; i++) {
      if (b.life[i]! <= 0) {
        b.alpha[i] = 0;
        continue;
      }
      b.life[i]! -= dt;
      const j = i * 3;
      b.vel[j + 1]! -= dt * 1.4;
      b.vel[j]! *= 1 - dt * 1.2;
      b.vel[j + 2]! *= 1 - dt * 1.2;
      b.pos[j]! += b.vel[j]! * dt;
      b.pos[j + 1]! += b.vel[j + 1]! * dt;
      b.pos[j + 2]! += b.vel[j + 2]! * dt;
      b.alpha[i] = Math.min(1, b.life[i]! * 1.6);
    }
    const ga = b.points.geometry.attributes;
    ga.position!.needsUpdate = true;
    ga.aAlpha!.needsUpdate = true;
    ga.aColor!.needsUpdate = true;
    ga.aSize!.needsUpdate = true;

    for (const r of [...this.ripples]) {
      r.t += dt / 0.8;
      r.mesh.scale.setScalar(1 + r.t * 1.6);
      r.mesh.material.opacity = 0.9 * (1 - r.t);
      if (r.t >= 1) {
        this.scene.remove(r.mesh);
        r.mesh.geometry.dispose();
        r.mesh.material.dispose();
        this.ripples.splice(this.ripples.indexOf(r), 1);
      }
    }
    for (const c of this.hintArrow.children) ((c as THREE.Mesh).material as THREE.MeshBasicMaterial).opacity = 0.55 + 0.35 * Math.sin(t * 4);
    if (this.promo) this.promo.options.forEach((o, i) => (o.mesh.rotation.y = t * 0.8 + i));

    this.composer.render(dt);
  }
}

function dist(a: string, b: string): number {
  return Math.hypot(a.charCodeAt(0) - b.charCodeAt(0), Number(a[1]) - Number(b[1]));
}

function label(text: string): THREE.Mesh {
  const cv = document.createElement('canvas');
  cv.width = 64;
  cv.height = 64;
  const ctx = cv.getContext('2d')!;
  ctx.font = '600 34px "Segoe UI", "Inter", system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#BDEFFF';
  ctx.shadowColor = '#00CFFF';
  ctx.shadowBlur = 8;
  ctx.fillText(text, 32, 34);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.34), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending }));
  m.rotation.x = -Math.PI / 2;
  return m;
}
