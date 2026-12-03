/**
 * MOTOR 2 · Hologramas: arma, en la CPU y una sola vez por escena, dónde va cada partícula.
 *
 * Una escena es JSON chico y declarativo (lo arma holo.py: recetas locales o Claude) con piezas genéricas:
 *   sphere · ring · torus · box · cylinder · cone · helix · points · line · curve · surface · graph · bars
 * Cada pieza: id, label, pos [x,y,z] (unidades del holograma: 1 = radio), tamaño, color(es), spin (giro propio),
 * orbit (giro alrededor del centro), detail (cuánto de las partículas le toca). El render (Hologram.ts) solo mueve
 * uniformes por cuadro: girar, acercar, separar piezas o resaltar una no recalcula nada.
 */

export type Vec3 = [number, number, number];
export interface HoloItem {
  type: 'sphere' | 'ring' | 'torus' | 'box' | 'cylinder' | 'cone' | 'helix' | 'points' | 'line' | 'curve' | 'surface' | 'graph' | 'bars';
  id?: string; label?: string; pos?: Vec3; r?: number; size?: Vec3; h?: number; tube?: number; width?: number;
  tilt?: Vec3; color?: string; color2?: string; texture?: 'plain' | 'bands' | 'continents' | 'craters' | 'swirl';
  spin?: number; orbit?: number; detail?: number; glow?: number;
  from?: Vec3; to?: Vec3; points?: Vec3[]; arrow?: boolean; turns?: number;
  grid?: number[][]; values?: number[]; labels?: string[];
  nodes?: { id: string; label?: string; group?: number; size?: number }[]; edges?: [string, string][];
}
export interface HoloSceneSpec { title?: string; items: HoloItem[]; base?: boolean; autorotate?: number; /** inclinación inicial de la vista (rad). */ pitch?: number }

export interface HoloGroup { id: string; label?: string; center: Vec3; spin: number; orbit: number; anchor: Vec3 }
export interface HoloLabel { text: string; group: number; at: Vec3; main?: boolean }
export interface BuiltScene {
  count: number;
  /** xyz destino + grupo, por partícula. */
  target: Float32Array;
  /** rgb + tamaño px, por partícula. */
  color: Float32Array;
  groups: HoloGroup[];
  labels: HoloLabel[];
  title?: string;
  autorotate: number;
  pitch: number;
}

export const MAX_GROUPS = 32;

const NAMED: Record<string, string> = {
  cian: '#5FE8FF', cyan: '#5FE8FF', azul: '#3D8BFF', blue: '#3D8BFF', rojo: '#FF5A4A', red: '#FF5A4A', verde: '#5CFF9A', green: '#5CFF9A',
  amarillo: '#FFD95A', yellow: '#FFD95A', naranja: '#FF9A3D', orange: '#FF9A3D', violeta: '#A57CFF', purple: '#A57CFF', blanco: '#EAF6FF', white: '#EAF6FF',
  gris: '#9AA8B8', gray: '#9AA8B8', rosa: '#FF7CC8', pink: '#FF7CC8', dorado: '#FFC24A', gold: '#FFC24A', marron: '#C08A5A', brown: '#C08A5A',
};

function hex(c: string | undefined, fallback: string): [number, number, number] {
  let s = (c && (NAMED[c.toLowerCase()] ?? c)) || fallback;
  if (!/^#?[0-9a-f]{6}$/i.test(s)) s = fallback;
  const n = parseInt(s.replace('#', ''), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

/** Aleatorio determinista: la misma escena se arma igual en las dos ventanas. */
function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Ruido de valor 3D suave (para texturas de planetas). */
function noise3(x: number, y: number, z: number): number {
  const h = (i: number, j: number, k: number) => {
    let n = (i * 374761393 + j * 668265263 + k * 1274126177) | 0;
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  };
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const xf = x - xi, yf = y - yi, zf = z - zi;
  const s = (t: number) => t * t * (3 - 2 * t);
  const u = s(xf), v = s(yf), w = s(zf);
  const l = (a: number, b: number, t: number) => a + (b - a) * t;
  return l(l(l(h(xi, yi, zi), h(xi + 1, yi, zi), u), l(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u), v),
    l(l(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u), l(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u), v), w);
}
const fbm = (x: number, y: number, z: number) => noise3(x, y, z) * 0.55 + noise3(x * 2.1, y * 2.1, z * 2.1) * 0.3 + noise3(x * 4.3, y * 4.3, z * 4.3) * 0.15;

/** Rotación por inclinación (Euler XYZ). */
function tiltFn(t?: Vec3): (p: Vec3) => Vec3 {
  if (!t) return (p) => p;
  const [ax, ay, az] = t;
  const cx = Math.cos(ax), sx = Math.sin(ax), cy = Math.cos(ay), sy = Math.sin(ay), cz = Math.cos(az), sz = Math.sin(az);
  return ([x, y, z]) => {
    let y1 = y * cx - z * sx, z1 = y * sx + z * cx;
    const x2 = x * cy + z1 * sy; z1 = -x * sy + z1 * cy;
    return [x2 * cz - y1 * sz, x2 * sz + y1 * cz, z1];
  };
}

interface Emit { (p: Vec3, c: [number, number, number], size: number): void }

/** Cuánto "pesa" cada pieza para repartir las partículas (área visible aproximada). */
function weight(it: HoloItem): number {
  const d = it.detail ?? 1;
  const r = it.r ?? 0.4;
  switch (it.type) {
    case 'sphere': return d * (0.4 + r * r * 4);
    case 'ring': case 'torus': return d * (0.3 + (it.r ?? 0.6) * 1.2);
    case 'box': case 'cylinder': case 'cone': return d * 1.1;
    case 'helix': return d * 1.4;
    case 'points': return d * 0.8;
    case 'line': return d * 0.12;
    case 'curve': return d * 0.25 * Math.max(1, (it.points?.length ?? 2) / 3);
    case 'surface': return d * 1.6;
    case 'graph': return d * (1 + (it.nodes?.length ?? 4) * 0.25);
    case 'bars': return d * (0.6 + (it.values?.length ?? 4) * 0.2);
  }
  return d;
}

/** Layout de fuerzas en 3D (para mapas conceptuales): pocos nodos, alcanza con 300 iteraciones en la CPU. */
export function forceLayout(ids: string[], edges: [string, string][], seed = 3): Map<string, Vec3> {
  const r = rng(seed);
  const pos = new Map<string, Vec3>(ids.map((id, i) => {
    const a = (i / Math.max(1, ids.length)) * Math.PI * 2;
    return [id, [Math.cos(a) * 0.6, (r() - 0.5) * 0.6, Math.sin(a) * 0.6]];
  }));
  const k = 0.55 / Math.sqrt(Math.max(1, ids.length) / 6);
  for (let it = 0; it < 300; it++) {
    const f = new Map<string, Vec3>(ids.map((id) => [id, [0, 0, 0]]));
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
      const a = pos.get(ids[i]!)!, b = pos.get(ids[j]!)!;
      const d: Vec3 = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
      const dist = Math.max(0.05, Math.hypot(...d));
      const rep = (k * k) / dist / dist;
      const fa = f.get(ids[i]!)!, fb = f.get(ids[j]!)!;
      for (let c = 0; c < 3; c++) { fa[c]! += (d[c]! / dist) * rep; fb[c]! -= (d[c]! / dist) * rep; }
    }
    for (const [x, y] of edges) {
      const a = pos.get(x), b = pos.get(y);
      if (!a || !b) continue;
      const d: Vec3 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      const dist = Math.max(0.05, Math.hypot(...d));
      const att = (dist * dist) / k;
      const fa = f.get(x)!, fb = f.get(y)!;
      for (let c = 0; c < 3; c++) { fa[c]! += (d[c]! / dist) * att * 0.5; fb[c]! -= (d[c]! / dist) * att * 0.5; }
    }
    const step = 0.04 * (1 - it / 300) + 0.004;
    for (const id of ids) {
      const p = pos.get(id)!, g = f.get(id)!;
      const m = Math.hypot(...g) || 1;
      for (let c = 0; c < 3; c++) p[c]! += (g[c]! / m) * Math.min(step, m * 0.02) - p[c]! * 0.004; // leve atracción al centro
    }
  }
  // Normaliza a radio ~0.9 (aplanado en z para que se lea de frente).
  let max = 0.01;
  for (const p of pos.values()) max = Math.max(max, Math.hypot(p[0], p[1], p[2] * 1.6));
  for (const p of pos.values()) { p[0] *= 0.9 / max; p[1] *= 0.9 / max; p[2] *= 0.5 / max; }
  return pos;
}

function sampleItem(it: HoloItem, n: number, emit: Emit, r: () => number, labels: HoloLabel[], g: number): Vec3 {
  const P = it.pos ?? [0, 0, 0];
  const tilt = tiltFn(it.tilt);
  const c1 = hex(it.color, '#5FE8FF');
  const c2 = hex(it.color2, it.color ?? '#EAF6FF');
  const glow = it.glow ?? 1;
  const put = (p: Vec3, c: [number, number, number], s = 2) => { const q = tilt(p); emit([q[0] + P[0], q[1] + P[1], q[2] + P[2]], [c[0] * glow, c[1] * glow, c[2] * glow], s); };
  const mixc = (t: number): [number, number, number] => [c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t, c1[2] + (c2[2] - c1[2]) * t];
  let anchorTop: Vec3 = [P[0], P[1] + (it.r ?? 0.3) + 0.08, P[2]];

  switch (it.type) {
    case 'sphere': {
      const R = it.r ?? 0.4;
      const tex = it.texture ?? 'plain';
      const atmo = Math.round(n * 0.12);
      for (let i = 0; i < n - atmo; i++) {
        // Fibonacci + jitter: superficie pareja.
        const k = (i + 0.5) / (n - atmo);
        const y = 1 - 2 * k, rad = Math.sqrt(1 - y * y), th = i * 2.399963 + r() * 0.02;
        const d: Vec3 = [Math.cos(th) * rad, y, Math.sin(th) * rad];
        let t = 0.5, size = 1.7 + r() * 1.2, rr = R;
        if (tex === 'bands') t = 0.5 + 0.5 * Math.sin(d[1] * 14 + fbm(d[0] * 3, d[1] * 3, d[2] * 3) * 4);
        else if (tex === 'continents') { const v = fbm(d[0] * 2.2 + 7, d[1] * 2.2, d[2] * 2.2); t = v > 0.52 ? 1 : 0; rr = R * (1 + (v > 0.52 ? 0.012 : 0)); size *= v > 0.52 ? 1.15 : 0.9; }
        else if (tex === 'craters') { const v = fbm(d[0] * 5, d[1] * 5, d[2] * 5); t = v; size *= 0.8 + v * 0.5; }
        else if (tex === 'swirl') t = 0.5 + 0.5 * Math.sin(Math.atan2(d[2], d[0]) * 3 + d[1] * 6 + fbm(d[0] * 2, d[1] * 2, d[2] * 2) * 6);
        else t = r() * 0.35;
        put([d[0] * rr, d[1] * rr, d[2] * rr], mixc(t), size);
      }
      for (let i = 0; i < atmo; i++) { // atmósfera: velo tenue apenas afuera
        const y = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - y * y), rr = R * (1.04 + r() * 0.06);
        put([Math.cos(a) * s * rr, y * rr, Math.sin(a) * s * rr], [c2[0] * 0.35, c2[1] * 0.45, c2[2] * 0.6], 1.4);
      }
      anchorTop = [P[0], P[1] + R + 0.06, P[2]];
      break;
    }
    case 'ring': {
      const R = it.r ?? 0.6, w = it.width ?? 0.12;
      for (let i = 0; i < n; i++) {
        const a = r() * Math.PI * 2, rr = R + (r() - 0.5) * w;
        const band = 0.5 + 0.5 * Math.sin((rr - R) / w * 18);
        put([Math.cos(a) * rr, (r() - 0.5) * 0.004, Math.sin(a) * rr], mixc(band), 1.3 + r() * 1.1);
      }
      anchorTop = [P[0] + R, P[1] + 0.05, P[2]];
      break;
    }
    case 'torus': {
      const R = it.r ?? 0.5, tb = it.tube ?? 0.12;
      for (let i = 0; i < n; i++) {
        const u = r() * Math.PI * 2, v = r() * Math.PI * 2;
        put([(R + tb * Math.cos(v)) * Math.cos(u), tb * Math.sin(v), (R + tb * Math.cos(v)) * Math.sin(u)], mixc(0.5 + 0.5 * Math.cos(v)), 1.6 + r());
      }
      break;
    }
    case 'box': {
      const [sx, sy, sz] = it.size ?? [0.6, 0.6, 0.6];
      const hx = sx / 2, hy = sy / 2, hz = sz / 2;
      const edgeN = Math.round(n * 0.55);
      const E: [Vec3, Vec3][] = [];
      for (const y of [-hy, hy]) for (const z of [-hz, hz]) E.push([[-hx, y, z], [hx, y, z]]);
      for (const x of [-hx, hx]) for (const z of [-hz, hz]) E.push([[x, -hy, z], [x, hy, z]]);
      for (const x of [-hx, hx]) for (const y of [-hy, hy]) E.push([[x, y, -hz], [x, y, hz]]);
      for (let i = 0; i < edgeN; i++) {
        const [a, b] = E[i % 12]!; const t = r();
        put([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t], c2, 2.2);
      }
      for (let i = edgeN; i < n; i++) { // caras: polvo tenue
        const f = Math.floor(r() * 6), u = r() - 0.5, v = r() - 0.5;
        const p: Vec3 = f < 2 ? [f ? hx : -hx, u * sy, v * sz] : f < 4 ? [u * sx, f === 3 ? hy : -hy, v * sz] : [u * sx, v * sy, f === 5 ? hz : -hz];
        put(p, [c1[0] * 0.6, c1[1] * 0.6, c1[2] * 0.6], 1.4);
      }
      anchorTop = [P[0], P[1] + hy + 0.08, P[2]];
      break;
    }
    case 'cylinder': case 'cone': {
      const R = it.r ?? 0.3, H = it.h ?? 0.8;
      for (let i = 0; i < n; i++) {
        const a = r() * Math.PI * 2, y = r(), cap = r() < 0.2;
        const rr = (it.type === 'cone' ? R * (1 - y) : R) * (cap ? Math.sqrt(r()) : 1);
        const yy = cap ? (it.type === 'cone' ? 0 : (r() < 0.5 ? 0 : 1)) : y;
        put([Math.cos(a) * rr, (yy - 0.5) * H, Math.sin(a) * rr], mixc(yy), cap ? 1.4 : 1.9);
      }
      anchorTop = [P[0], P[1] + H / 2 + 0.08, P[2]];
      break;
    }
    case 'helix': {
      const R = it.r ?? 0.25, H = it.h ?? 1.6, T = it.turns ?? 3;
      const rungs = Math.round(n * 0.25);
      for (let i = 0; i < n - rungs; i++) {
        const t = r(), s = i % 2, a = t * T * Math.PI * 2 + s * Math.PI;
        put([Math.cos(a) * R + (r() - 0.5) * 0.01, (t - 0.5) * H, Math.sin(a) * R], s ? c1 : c2, 2.1);
      }
      for (let i = 0; i < rungs; i++) { // peldaños entre las dos hebras
        const k = Math.floor(r() * T * 10) / (T * 10), a = k * T * Math.PI * 2, u = r() * 2 - 1;
        put([Math.cos(a) * R * u, (k - 0.5) * H, Math.sin(a) * R * u], u < 0 ? c1 : c2, 1.5);
      }
      anchorTop = [P[0], P[1] + H / 2 + 0.08, P[2]];
      break;
    }
    case 'points': {
      const R = it.r ?? 0.6;
      for (let i = 0; i < n; i++) {
        const y = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - y * y), rr = R * Math.cbrt(r());
        put([Math.cos(a) * s * rr, y * rr, Math.sin(a) * s * rr], mixc(r()), 1.3 + r() * 1.6);
      }
      break;
    }
    case 'line': case 'curve': {
      const pts: Vec3[] = it.type === 'line' ? [it.from ?? [0, 0, 0], it.to ?? [0.5, 0, 0]] : (it.points ?? []);
      if (pts.length < 2) break;
      const segs = pts.slice(1).map((b, i) => { const a = pts[i]!; return { a, b, len: Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) }; });
      const total = segs.reduce((s, x) => s + x.len, 0) || 1;
      for (let i = 0; i < n; i++) {
        let d = r() * total, s = segs[0]!;
        for (const x of segs) { if (d <= x.len) { s = x; break; } d -= x.len; }
        const t = s.len ? d / s.len : 0;
        // Sin tilt ni pos: los puntos ya vienen en coordenadas del holograma.
        emit([s.a[0] + (s.b[0] - s.a[0]) * t, s.a[1] + (s.b[1] - s.a[1]) * t, s.a[2] + (s.b[2] - s.a[2]) * t], mixc(t), 1.6);
      }
      if (it.arrow) { // punta de flecha: cono chico de partículas
        const a = pts[pts.length - 2]!, b = pts[pts.length - 1]!;
        const dir: Vec3 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; const L = Math.hypot(...dir) || 1;
        for (let i = 0; i < 60; i++) { const t = r() * 0.08, sp = (0.08 - t) * 0.5; emit([b[0] - dir[0] / L * t + (r() - 0.5) * sp, b[1] - dir[1] / L * t + (r() - 0.5) * sp, b[2] - dir[2] / L * t + (r() - 0.5) * sp], c2, 2.2); }
      }
      anchorTop = pts[Math.floor(pts.length / 2)]!;
      break;
    }
    case 'surface': {
      const G = it.grid && it.grid.length > 1 ? it.grid : [[0, 0], [0, 0]];
      const rows = G.length, cols = G[0]!.length;
      let lo = Infinity, hi = -Infinity;
      for (const row of G) for (const v of row) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
      const span = hi - lo || 1;
      const S = it.r ?? 0.9;
      for (let i = 0; i < n; i++) {
        const u = r() * (cols - 1), v = r() * (rows - 1);
        const x0 = Math.floor(u), y0 = Math.floor(v), fx = u - x0, fy = v - y0;
        const at = (y: number, x: number) => G[Math.min(rows - 1, y)]![Math.min(cols - 1, x)]!;
        const h = at(y0, x0) * (1 - fx) * (1 - fy) + at(y0, x0 + 1) * fx * (1 - fy) + at(y0 + 1, x0) * (1 - fx) * fy + at(y0 + 1, x0 + 1) * fx * fy;
        const t = (h - lo) / span;
        const onLine = (Math.abs(fx - 0.5) > 0.46 || Math.abs(fy - 0.5) > 0.46) ? 1.4 : 1;
        put([(u / (cols - 1) - 0.5) * 2 * S, (t - 0.5) * S * 0.7, (v / (rows - 1) - 0.5) * 2 * S], mixc(t), 1.4 * onLine);
      }
      break;
    }
    case 'bars': {
      const V = it.values?.length ? it.values : [1];
      const max = Math.max(...V.map(Math.abs), 1e-6);
      const W = 1.6 / V.length;
      V.forEach((val, j) => {
        const h = (Math.abs(val) / max) * 1.2, x = -0.8 + W * (j + 0.5);
        const m = Math.max(40, Math.round(n / V.length));
        for (let i = 0; i < m; i++) {
          const yy = r() * h, edge = r() < 0.5;
          const px = edge ? (r() < 0.5 ? -1 : 1) * W * 0.32 : (r() - 0.5) * W * 0.64;
          put([x + px, -0.6 + yy, (r() - 0.5) * W * 0.5], mixc(yy / 1.2), edge ? 2 : 1.4);
        }
        labels.push({ text: `${it.labels?.[j] ?? ''}${it.labels?.[j] ? ' · ' : ''}${val}`, group: g, at: [P[0] + x, P[1] - 0.6 + h + 0.06, P[2]] });
      });
      anchorTop = [P[0], P[1] + 0.75, P[2]];
      break;
    }
    case 'graph': break; // se arma aparte (necesita un grupo por nodo)
  }
  return anchorTop;
}

/** Arma la escena entera en `capacity` partículas. Las que sobran quedan apagadas (grupo -1). */
export function buildScene(spec: HoloSceneSpec, capacity: number, seed = 11): BuiltScene {
  const target = new Float32Array(capacity * 4);
  const color = new Float32Array(capacity * 4);
  const groups: HoloGroup[] = [];
  const labels: HoloLabel[] = [];
  const r = rng(seed);
  let count = 0;
  const items: HoloItem[] = [];

  // Los grafos se expanden a piezas: un nodo = esfera chica (su propio grupo), una arista = línea.
  for (const it of spec.items.slice(0, 40)) {
    if (it.type !== 'graph') { items.push(it); continue; }
    const nodes = (it.nodes ?? []).slice(0, 24);
    const edges = (it.edges ?? []).filter(([a, b]) => nodes.some((n) => n.id === a) && nodes.some((n) => n.id === b)).slice(0, 48);
    const pos = forceLayout(nodes.map((n) => n.id), edges);
    const palette = ['#5FE8FF', '#A57CFF', '#FFC24A', '#5CFF9A', '#FF7CC8', '#3D8BFF'];
    for (const [a, b] of edges) items.push({ type: 'line', from: pos.get(a), to: pos.get(b), color: '#2E6FA8', color2: '#5FE8FF', detail: 0.5, glow: 0.8 });
    nodes.forEach((nd, i) => items.push({ type: 'sphere', id: nd.id, label: nd.label ?? nd.id, pos: pos.get(nd.id), r: (nd.size ?? (i === 0 ? 1.6 : 1)) * 0.07,
      color: palette[(nd.group ?? (i === 0 ? 0 : 1 + (i % 5))) % palette.length], color2: '#EAF6FF', texture: 'plain', detail: 0.6 }));
  }

  const total = items.reduce((s, it) => s + weight(it), 0) || 1;
  const baseShare = spec.base === false ? 0 : 0.07;
  const budget = Math.floor(capacity * (1 - baseShare));
  const emitTo = (gid: number): Emit => (p, c, size) => {
    if (count >= capacity) return;
    target.set([p[0], p[1], p[2], gid], count * 4);
    color.set([c[0], c[1], c[2], size], count * 4);
    count++;
  };
  // Las líneas comparten un grupo sin giro (si no, se separan de los nodos al girar).
  for (const it of items) {
    const gid = Math.min(groups.length, MAX_GROUPS - 1);
    const center: Vec3 = it.type === 'line' || it.type === 'curve' ? [0, 0, 0] : (it.pos ?? [0, 0, 0]);
    const n = Math.max(30, Math.floor((weight(it) / total) * budget));
    const anchor = sampleItem(it, n, emitTo(gid), r, labels, gid);
    if (groups.length < MAX_GROUPS) groups.push({ id: it.id ?? `${it.type}${groups.length}`, label: it.label, center, spin: it.spin ?? 0, orbit: it.orbit ?? 0, anchor });
    if (it.label) labels.push({ text: it.label, group: gid, at: anchor });
  }
  // Base de proyector: disco con anillos y un haz tenue que sube (le da el "holograma" de película).
  if (baseShare) {
    const gid = Math.min(groups.length, MAX_GROUPS - 1);
    if (groups.length < MAX_GROUPS) groups.push({ id: '_base', center: [0, -1.15, 0], spin: 0.25, orbit: 0, anchor: [0, -1.15, 0] });
    const e = emitTo(gid);
    const nb = Math.floor(capacity * baseShare);
    for (let i = 0; i < nb; i++) {
      const a = r() * Math.PI * 2;
      if (i % 3 === 0) { const y = r(); const rr = 0.55 * (1 - y * 0.35) + (r() - 0.5) * 0.5 * (1 - y); e([Math.cos(a) * rr, -1.15 + y * 2.1, Math.sin(a) * rr], [0.05, 0.18 * (1 - y), 0.28 * (1 - y)], 1.2); }
      else { const ring = [0.38, 0.5, 0.62][i % 3 === 1 ? 0 : (r() < 0.5 ? 1 : 2)]!; const rr = ring + (r() - 0.5) * 0.012; e([Math.cos(a) * rr, -1.15, Math.sin(a) * rr], [0.3, 0.8, 1], 1.6); }
    }
  }
  for (let i = count; i < capacity; i++) target[i * 4 + 3] = -1;
  if (spec.title) labels.push({ text: spec.title, group: -1, at: [0, 1.22, 0], main: true });
  return { count, target, color, groups, labels, title: spec.title, autorotate: spec.autorotate ?? 0.18, pitch: Math.max(-1.4, Math.min(1.4, spec.pitch ?? 0.22)) };
}
