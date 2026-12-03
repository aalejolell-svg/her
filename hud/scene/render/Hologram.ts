/**
 * MOTOR 2 · Hologramas: el render.
 *
 * Un solo sprite instanciado con un pool fijo de partículas. Cuando llega una escena (holoScene.buildScene) se cargan
 * una vez los destinos y colores; después todo lo anima la GPU: las partículas salen del núcleo y vuelan a su lugar,
 * cada pieza gira y orbita según su grupo, hay líneas de barrido de holograma, resaltado, piezas que se separan
 * (explode). Girar, acercar o mirar desde arriba son resortes sobre el grupo raíz: no se recalcula nada.
 * Rótulos y tarjeta de quiz van en HTML encima (texto nítido), proyectados cada cuadro.
 */
import * as THREE from 'three/webgpu';
import {
  add, clamp, cos, float, Fn, instancedBufferAttribute, int, length, mix, pow, sin, smoothstep, step, sub, uniform, uniformArray, uv, vec3, vec4,
} from 'three/tsl';
import { buildScene, MAX_GROUPS, type BuiltScene, type HoloSceneSpec } from './holoScene';
import { coreGesture } from '../state/coreGesture';

type U = THREE.UniformNode<'float', number>;
type N1 = THREE.Node<'float'>;
type N3 = THREE.Node<'vec3'>;
type N4 = THREE.Node<'vec4'>;

export interface HoloCommand {
  op: 'show' | 'camera' | 'highlight' | 'clear' | 'quiz' | 'quiz_end';
  scene?: HoloSceneSpec; ttl?: number;
  action?: 'rotate' | 'zoom' | 'view' | 'explode' | 'spin' | 'reset' | 'pan';
  dx?: number; dy?: number; factor?: number; view?: 'front' | 'top' | 'side' | 'back' | 'below'; on?: boolean; id?: string | null;
  q?: string; options?: string[]; chosen?: number | null; correct?: number | null; score?: number; i?: number; n?: number; note?: string;
}

const queue: HoloCommand[] = [];
/** main.ts empuja acá los mensajes `holo` de Her. */
export function pushHolo(c: HoloCommand): void { queue.push(c); }

class Spring {
  x: number; v = 0;
  constructor(public target: number, private k = 6) { this.x = target; }
  step(dt: number): number { const a = this.k * this.k * (this.target - this.x) - 2 * this.k * this.v; this.v += a * dt; this.x += this.v * dt; return this.x; }
}

const CAP = 52000;

export class Hologram {
  readonly root = new THREE.Group();
  private readonly spin = new THREE.Group();
  private readonly sprite: THREE.Sprite;
  private readonly tAttr: THREE.InstancedBufferAttribute;
  private readonly cAttr: THREE.InstancedBufferAttribute;
  private readonly gA = uniformArray(Array.from({ length: MAX_GROUPS }, () => new THREE.Vector4()), 'vec4');
  private readonly gB = uniformArray(Array.from({ length: MAX_GROUPS }, () => new THREE.Vector4()), 'vec4');
  private readonly u = { t: uniform(0) as U, appear: uniform(0) as U, explode: uniform(0) as U, hl: uniform(0) as U, px: uniform(1 / 200) as U };
  private scene: BuiltScene | null = null;
  private appear = new Spring(0, 2.2);
  private explode = new Spring(0, 4);
  private yaw = new Spring(0, 3.5); private pitch = new Spring(0.18, 3.5); private zoom = new Spring(1, 4);
  private panX = new Spring(0, 4); private panY = new Spring(0, 4);
  private autoYaw = 0; private autoOn = true;
  private until = 0; private lastNow: number | null = null;
  private hlId: string | null = null;
  private readonly overlay: HTMLDivElement;
  private labelEls: HTMLDivElement[] = [];
  private readonly titleEl: HTMLDivElement;
  private readonly quizEl: HTMLDivElement;
  private readonly tmp = new THREE.Vector3();

  constructor() {
    const seeds = new Float32Array(CAP * 4);
    let a = 1234567;
    const r = () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; };
    for (let i = 0; i < CAP; i++) {
      const z = r() * 2 - 1, th = r() * Math.PI * 2, s = Math.sqrt(1 - z * z);
      seeds.set([Math.cos(th) * s, z, Math.sin(th) * s, r()], i * 4);
    }
    this.tAttr = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4).fill(-1), 4).setUsage(THREE.DynamicDrawUsage);
    this.cAttr = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4).setUsage(THREE.DynamicDrawUsage);
    const T = instancedBufferAttribute(this.tAttr, 'vec4') as unknown as N4;
    const C = instancedBufferAttribute(this.cAttr, 'vec4') as unknown as N4;
    const S = instancedBufferAttribute(new THREE.InstancedBufferAttribute(seeds, 4), 'vec4') as unknown as N4;
    const u = this.u;
    const gi = int(clamp(T.w, 0, MAX_GROUPS - 1));
    const A = this.gA.element(gi) as unknown as N4;
    const Bg = this.gB.element(gi) as unknown as N4;
    const rotY = (p: N3, ang: N1): N3 => vec3(p.x.mul(cos(ang)).sub(p.z.mul(sin(ang))), p.y, p.x.mul(sin(ang)).add(p.z.mul(cos(ang))));
    const center = A.xyz;
    const local = rotY(T.xyz.sub(center), u.t.mul(A.w));
    const c = rotY(center.mul(add(1, u.explode.mul(0.9))), u.t.mul(Bg.x));
    const placed = c.add(local);
    // Vuelo desde el núcleo: cada partícula sale con su retraso y hace una curva (no una línea recta).
    const k = smoothstep(0, 1, clamp(u.appear.mul(1.9).sub(S.w.mul(0.9)), 0, 1));
    const src = S.xyz.mul(0.26);
    const swirl = vec3(placed.z.negate(), float(0), placed.x).mul(sin(k.mul(Math.PI)).mul(0.55));
    const pos = mix(src, placed, k).add(swirl);
    const visible = step(0, T.w);

    const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending });
    m.positionNode = pos;
    const hlBoost = mix(float(1), mix(float(0.28), float(1.9), Bg.y), u.hl);
    m.scaleNode = C.w.mul(visible).mul(add(1, Bg.y.mul(u.hl).mul(0.35))).mul(u.px);
    m.colorNode = Fn(() => {
      const d = length(uv().sub(0.5)).mul(2);
      const disc = pow(clamp(sub(1, d), 0, 1), 1.7);
      const hot = pow(clamp(sub(1, d.mul(2.3)), 0, 1), 2).mul(0.7);
      // Líneas de barrido que suben + parpadeo de holograma.
      const scan = sin(placed.y.mul(70).sub(u.t.mul(9))).mul(0.12).add(0.9);
      const sweep = smoothstep(0.08, 0, placed.y.sub(sin(u.t.mul(0.7)).mul(1.1)).abs()).mul(0.8);
      const fade = smoothstep(0, 0.35, k).mul(clamp(u.appear.mul(1.4), 0, 1));
      // 0.55: con miles de puntos sumándose, más brillo quema los colores a blanco.
      return vec4(C.xyz.mul(add(scan, sweep)).mul(hlBoost).mul(fade).mul(add(disc, hot)).mul(0.55), 1);
    })();
    this.sprite = new THREE.Sprite(m);
    this.sprite.count = CAP;
    this.sprite.frustumCulled = false;
    this.spin.add(this.sprite);
    this.root.add(this.spin);
    this.root.visible = false;

    this.overlay = document.createElement('div');
    this.overlay.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:40;font-family:"Segoe UI",system-ui,sans-serif;';
    this.titleEl = document.createElement('div');
    this.titleEl.style.cssText = 'position:absolute;transform:translate(-50%,0);color:#CFF6FF;font-size:15px;letter-spacing:.38em;text-transform:uppercase;' +
      'text-shadow:0 0 12px rgba(95,232,255,.85);opacity:0;transition:opacity .5s;white-space:nowrap;font-weight:300;';
    this.quizEl = document.createElement('div');
    this.quizEl.style.cssText = 'position:absolute;width:340px;padding:18px 20px;border:1px solid rgba(95,232,255,.45);background:linear-gradient(160deg,rgba(8,30,48,.82),rgba(4,14,26,.72));' +
      'box-shadow:0 0 28px rgba(95,232,255,.18),inset 0 0 22px rgba(95,232,255,.08);color:#DDF7FF;opacity:0;transition:opacity .4s,transform .4s;transform:translateY(8px);' +
      'clip-path:polygon(0 0,calc(100% - 16px) 0,100% 16px,100% 100%,16px 100%,0 calc(100% - 16px));';
    this.overlay.append(this.titleEl, this.quizEl);
    document.body.appendChild(this.overlay);
  }

  private load(spec: HoloSceneSpec): void {
    const s = buildScene(spec, CAP);
    this.scene = s;
    (this.tAttr.array as Float32Array).set(s.target);
    (this.cAttr.array as Float32Array).set(s.color);
    this.tAttr.needsUpdate = true;
    this.cAttr.needsUpdate = true;
    for (let i = 0; i < MAX_GROUPS; i++) {
      const g = s.groups[i];
      (this.gA.array[i] as THREE.Vector4).set(g?.center[0] ?? 0, g?.center[1] ?? 0, g?.center[2] ?? 0, g?.spin ?? 0);
      (this.gB.array[i] as THREE.Vector4).set(g?.orbit ?? 0, 0, 0, 0);
    }
    for (const el of this.labelEls) el.remove();
    this.labelEls = s.labels.filter((l) => !l.main).slice(0, 28).map((l) => {
      const el = document.createElement('div');
      el.style.cssText = 'position:absolute;transform:translate(-50%,-100%);color:#BFEFFF;font-size:12px;letter-spacing:.12em;white-space:nowrap;' +
        'text-shadow:0 0 8px rgba(95,232,255,.8);padding-bottom:6px;border-bottom:1px solid rgba(95,232,255,.5);opacity:0;';
      el.textContent = l.text;
      this.overlay.appendChild(el);
      return el;
    });
    this.titleEl.textContent = s.title ?? '';
    this.appear.x = 0; this.appear.v = 0; this.appear.target = 1;
    this.explode.target = 0; this.zoom.target = 1; this.yaw.target = 0; this.pitch.target = s.pitch; this.panX.target = 0; this.panY.target = 0;
    this.autoYaw = 0; this.autoOn = s.autorotate > 0; this.setHighlight(null);
    this.root.visible = true;
    coreGesture.push({ op: 'holo', on: true });
  }

  private setHighlight(id: string | null): void {
    this.hlId = id;
    let any = 0;
    this.scene?.groups.forEach((g, i) => {
      const on = id !== null && (g.id.toLowerCase() === id.toLowerCase() || (g.label ?? '').toLowerCase().includes(id.toLowerCase())) ? 1 : 0;
      any = Math.max(any, on);
      (this.gB.array[i] as THREE.Vector4).y = on;
    });
    this.u.hl.value = any;
  }

  private apply(c: HoloCommand, now: number): void {
    switch (c.op) {
      case 'show': if (c.scene?.items?.length) { this.load(c.scene); this.until = c.ttl ? now + c.ttl : 0; } break;
      case 'clear': this.appear.target = 0; this.quiz(null); coreGesture.push({ op: 'holo', on: false }); break;
      case 'highlight': this.setHighlight(c.id ?? null); break;
      case 'camera':
        if (c.action === 'rotate') { this.autoOn = false; this.yaw.target += (c.dx ?? 0.8); this.pitch.target = clamp1(this.pitch.target + (c.dy ?? 0), -1.4, 1.4); }
        else if (c.action === 'zoom') this.zoom.target = clamp1(this.zoom.target * (c.factor ?? 1.4), 0.35, 3.2);
        else if (c.action === 'pan') { this.panX.target += c.dx ?? 0; this.panY.target += c.dy ?? 0; }
        else if (c.action === 'explode') this.explode.target = c.on === false ? 0 : 1;
        else if (c.action === 'spin') this.autoOn = c.on !== false;
        else if (c.action === 'view') {
          this.autoOn = false;
          const base = Math.round((this.yaw.target + this.autoYaw) / (Math.PI * 2)) * Math.PI * 2;
          this.yaw.target = base - this.autoYaw + ({ front: 0, side: Math.PI / 2, back: Math.PI } as Record<string, number>)[c.view ?? 'front']! || base - this.autoYaw;
          this.pitch.target = c.view === 'top' ? 1.35 : c.view === 'below' ? -1.2 : 0.05;
        } else if (c.action === 'reset') { this.yaw.target = 0; this.autoYaw = 0; this.pitch.target = 0.18; this.zoom.target = 1; this.panX.target = 0; this.panY.target = 0; this.explode.target = 0; this.autoOn = true; this.setHighlight(null); }
        break;
      case 'quiz': this.quiz(c); break;
      case 'quiz_end': this.quiz(null); break;
    }
  }

  private quiz(c: HoloCommand | null): void {
    if (!c) { this.quizEl.style.opacity = '0'; this.quizEl.style.transform = 'translateY(8px)'; return; }
    const L = 'ABCD';
    const opts = (c.options ?? []).slice(0, 4).map((o, i) => {
      const right = c.correct === i, wrong = c.chosen === i && c.correct !== null && c.correct !== undefined && c.correct !== i;
      const col = right ? '#5CFF9A' : wrong ? '#FF6A5A' : '#5FE8FF';
      const bg = right ? 'rgba(92,255,154,.14)' : wrong ? 'rgba(255,106,90,.14)' : 'rgba(95,232,255,.05)';
      return `<div style="display:flex;gap:12px;align-items:center;margin-top:8px;padding:8px 10px;border:1px solid ${col}66;background:${bg}">` +
        `<span style="color:${col};font-weight:600;letter-spacing:.1em;text-shadow:0 0 8px ${col}">${L[i]}</span><span style="font-size:14px">${esc(o)}</span></div>`;
    }).join('');
    this.quizEl.innerHTML = `<div style="display:flex;justify-content:space-between;font-size:11px;letter-spacing:.3em;color:#7FD8F0">` +
      `<span>QUIZ ${c.i ?? 1}/${c.n ?? 1}</span><span>${c.score ?? 0} ✓</span></div>` +
      `<div style="margin-top:10px;font-size:16px;line-height:1.35">${esc(c.q ?? '')}</div>${opts}` +
      (c.note ? `<div style="margin-top:10px;font-size:12.5px;color:#9FD9EA;line-height:1.35">${esc(c.note)}</div>` : '');
    this.quizEl.style.opacity = '1'; this.quizEl.style.transform = 'translateY(0)';
  }

  update(now: number, core: { x: number; y: number; diameter: number }, camera: THREE.Camera, canvas: HTMLCanvasElement | null): void {
    const dt = this.lastNow === null ? 0 : Math.min(0.1, (now - this.lastNow) / 1000);
    this.lastNow = now;
    for (const c of queue.splice(0)) this.apply(c, now);
    if (this.until && now > this.until) { this.until = 0; this.apply({ op: 'clear' }, now); }
    const ap = this.appear.step(dt);
    if (ap < 0.01 && this.appear.target === 0) { this.root.visible = false; this.titleEl.style.opacity = '0'; this.labelEls.forEach((e) => (e.style.opacity = '0')); }
    const R = core.diameter / 2;
    if (!this.root.visible) return;
    if (this.autoOn) this.autoYaw += dt * (this.scene?.autorotate ?? 0.18);
    this.u.t.value = now / 1000;
    this.u.appear.value = ap;
    this.u.explode.value = this.explode.step(dt);
    const z = this.zoom.step(dt);
    const scale = R * 0.82 * z;
    this.u.px.value = 1 / Math.max(1, scale) * Math.min(1.6, Math.max(0.7, scale / 260));
    this.root.position.set(core.x + this.panX.step(dt) * scale, core.y + this.panY.step(dt) * scale, 0);
    this.root.scale.setScalar(scale);
    this.spin.rotation.set(this.pitch.step(dt), this.yaw.step(dt) + this.autoYaw, 0, 'XYZ');
    this.root.updateMatrixWorld(true);

    // Rótulos: misma cuenta que el shader para saber dónde quedó cada pieza.
    const s = this.scene;
    if (!s || !canvas) return;
    const rect = canvas.getBoundingClientRect();
    const t = now / 1000;
    const project = (p: THREE.Vector3) => { p.applyMatrix4(this.sprite.matrixWorld).project(camera); return [rect.left + (p.x * 0.5 + 0.5) * rect.width, rect.top + (-p.y * 0.5 + 0.5) * rect.height, p.z] as const; };
    const labels = s.labels.filter((l) => !l.main);
    labels.slice(0, this.labelEls.length).forEach((l, i) => {
      const g = s.groups[l.group];
      const el = this.labelEls[i]!;
      let x = l.at[0], y = l.at[1], zz = l.at[2];
      if (g) {
        const ex = 1 + this.u.explode.value * 0.9;
        const [cx, cz] = rot(g.center[0] * ex, g.center[2] * ex, t * g.orbit);
        const [lx, lz] = rot(l.at[0] - g.center[0], l.at[2] - g.center[2], t * g.spin);
        x = cx + lx; y = g.center[1] * ex + (l.at[1] - g.center[1]); zz = cz + lz;
      }
      const [sx, sy] = project(this.tmp.set(x, y, zz));
      const depth = this.tmp.set(x, y, zz).applyMatrix4(this.spin.matrix).z; // >0 adelante
      const lit = this.hlId === null || (g && (this.gB.array[l.group] as THREE.Vector4).y > 0.5);
      el.style.left = `${sx}px`; el.style.top = `${sy}px`;
      el.style.opacity = String(Math.max(0, (ap - 0.75) * 4) * (depth < -0.2 ? 0.35 : 1) * (lit ? 1 : 0.3));
    });
    const toScreen = (x: number, y: number) => { const p = this.tmp.set(x, y, 0).applyMatrix4(this.root.matrixWorld).project(camera); return [rect.left + (p.x * 0.5 + 0.5) * rect.width, rect.top + (-p.y * 0.5 + 0.5) * rect.height] as const; };
    const [tx, ty] = toScreen(0, -1.32); // debajo del proyector: arriba choca con la barra del HUD
    const [qx, qy] = toScreen(1.25, 0.55);
    this.quizEl.style.left = `${Math.round(qx)}px`; this.quizEl.style.top = `${Math.round(qy)}px`;
    this.titleEl.style.left = `${tx}px`; this.titleEl.style.top = `${ty}px`;
    this.titleEl.style.opacity = String(Math.max(0, (ap - 0.6) * 2.5));
  }
}

function rot(x: number, z: number, a: number): [number, number] { const c = Math.cos(a), s = Math.sin(a); return [x * c - z * s, x * s + z * c]; }
const clamp1 = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
function esc(s: string): string { return s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!); }
