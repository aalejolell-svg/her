/**
 * Geometría procedural de las piezas (sin modelos externos ni assets en Git).
 * Torneado (LatheGeometry) para el cuerpo + detalles fusionados; el caballo usa
 * una silueta extruida con bisel. Unidad: 1 = lado de una casilla.
 */
import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

export type PieceType = 'p' | 'n' | 'b' | 'r' | 'q' | 'k';

type P = [number, number];
const SEG = 56;

function arc(cy: number, r: number, from: number, to: number, n = 10, cx = 0): P[] {
  const out: P[] = [];
  for (let i = 0; i <= n; i++) {
    const a = THREE.MathUtils.degToRad(from + ((to - from) * i) / n);
    out.push([Math.max(0, cx + r * Math.cos(a)), cy + r * Math.sin(a)]);
  }
  return out;
}

/** Pie común: disco escalonado con moldura. */
function base(r: number): P[] {
  return [
    [0, 0],
    [r, 0],
    [r, 0.045],
    [r - 0.02, 0.06],
    [r - 0.02, 0.085],
    [r - 0.05, 0.1],
    ...arc(0.125, 0.03, -90, 90, 5, r - 0.085),
    [r - 0.11, 0.16],
  ];
}

function lathe(points: P[]): THREE.BufferGeometry {
  const g = new THREE.LatheGeometry(points.map(([x, y]) => new THREE.Vector2(x, y)), SEG);
  return g;
}

function clean(g: THREE.BufferGeometry): THREE.BufferGeometry {
  const ng = g.index ? g.toNonIndexed() : g;
  for (const k of Object.keys(ng.attributes)) if (k !== 'position' && k !== 'normal') ng.deleteAttribute(k);
  return ng;
}

function merge(parts: THREE.BufferGeometry[]): THREE.BufferGeometry {
  const g = mergeGeometries(parts.map(clean), false)!;
  const m = mergeVertices(g, 1e-4);
  m.computeVertexNormals();
  m.computeBoundingBox();
  return m;
}

function pawn(): THREE.BufferGeometry {
  return merge([
    lathe([
      ...base(0.3),
      [0.17, 0.2],
      [0.12, 0.33],
      [0.095, 0.44],
      [0.17, 0.47],
      [0.18, 0.5],
      [0.1, 0.52],
      ...arc(0.64, 0.125, -70, 90, 14),
    ]),
  ]);
}

function rook(): THREE.BufferGeometry {
  const body = lathe([
    ...base(0.33),
    [0.21, 0.2],
    [0.18, 0.3],
    [0.175, 0.62],
    [0.22, 0.66],
    [0.24, 0.7],
    [0.24, 0.84],
    [0.18, 0.84],
    [0.18, 0.78],
    [0, 0.78],
  ]);
  const merlons: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const b = new THREE.BoxGeometry(0.09, 0.1, 0.07);
    b.translate(0, 0.89, 0.205);
    b.rotateY(a);
    merlons.push(b);
  }
  return merge([body, ...merlons]);
}

function bishop(): THREE.BufferGeometry {
  return merge([
    lathe([
      ...base(0.31),
      [0.17, 0.21],
      [0.11, 0.38],
      [0.085, 0.55],
      [0.18, 0.58],
      [0.18, 0.61],
      [0.09, 0.63],
      [0.13, 0.68],
      [0.16, 0.76],
      [0.15, 0.85],
      [0.1, 0.94],
      [0.04, 0.99],
      ...arc(1.03, 0.045, -60, 90, 6),
    ]),
  ]);
}

function queen(): THREE.BufferGeometry {
  const body = lathe([
    ...base(0.34),
    [0.19, 0.22],
    [0.12, 0.42],
    [0.095, 0.66],
    [0.2, 0.7],
    [0.2, 0.73],
    [0.11, 0.76],
    [0.15, 0.86],
    [0.22, 0.98],
    [0.2, 1.0],
    [0.1, 1.02],
    [0.07, 1.06],
    ...arc(1.12, 0.06, -50, 90, 8),
  ]);
  const jewels: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 8; i++) {
    const s = new THREE.SphereGeometry(0.035, 10, 8);
    s.translate(0, 1.005, 0.205);
    s.rotateY((i / 8) * Math.PI * 2);
    jewels.push(s);
  }
  return merge([body, ...jewels]);
}

function king(): THREE.BufferGeometry {
  const body = lathe([
    ...base(0.35),
    [0.2, 0.22],
    [0.13, 0.44],
    [0.1, 0.7],
    [0.21, 0.74],
    [0.21, 0.77],
    [0.12, 0.8],
    [0.16, 0.9],
    [0.21, 1.02],
    [0.19, 1.05],
    [0.06, 1.08],
    [0, 1.09],
  ]);
  const v = new THREE.BoxGeometry(0.06, 0.26, 0.06);
  v.translate(0, 1.2, 0);
  const h = new THREE.BoxGeometry(0.18, 0.06, 0.06);
  h.translate(0, 1.24, 0);
  return merge([body, v, h]);
}

function knight(): THREE.BufferGeometry {
  const foot = lathe([...base(0.32), [0.2, 0.2], [0.15, 0.24], [0, 0.24]]);
  const s = new THREE.Shape();
  s.moveTo(-0.2, 0.18);
  s.lineTo(0.2, 0.18);
  s.quadraticCurveTo(0.23, 0.32, 0.12, 0.42);
  s.quadraticCurveTo(0.08, 0.5, 0.22, 0.56);
  s.lineTo(0.35, 0.61);
  s.quadraticCurveTo(0.44, 0.65, 0.39, 0.73);
  s.quadraticCurveTo(0.33, 0.79, 0.21, 0.84);
  s.quadraticCurveTo(0.15, 0.9, 0.11, 1.0);
  s.lineTo(0.04, 0.92);
  s.quadraticCurveTo(-0.13, 0.93, -0.21, 0.78);
  s.quadraticCurveTo(-0.29, 0.56, -0.25, 0.36);
  s.lineTo(-0.2, 0.18);
  const head = new THREE.ExtrudeGeometry(s, { depth: 0.2, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.035, bevelSegments: 5, curveSegments: 12 });
  head.translate(-0.07, 0, -0.1);
  // La silueta mira a +x; la vista gira la pieza para que mire al rival en diagonal.
  // Ojo: pequeña esfera a cada lado.
  const eyes = [-1, 1].map((side) => {
    const e = new THREE.SphereGeometry(0.025, 8, 6);
    e.translate(0.16, 0.78, side * 0.15);
    return e;
  });
  return merge([foot, head, ...eyes]);
}

const BUILDERS: Record<PieceType, () => THREE.BufferGeometry> = { p: pawn, n: knight, b: bishop, r: rook, q: queen, k: king };
const cache = new Map<PieceType, THREE.BufferGeometry>();
const edgeCache = new Map<PieceType, THREE.BufferGeometry>();

export function pieceGeometry(type: PieceType): THREE.BufferGeometry {
  let g = cache.get(type);
  if (!g) {
    g = BUILDERS[type]();
    cache.set(type, g);
  }
  return g;
}

/** Aristas marcadas (siluetas y molduras) para el trazo holográfico. */
export function pieceEdges(type: PieceType): THREE.BufferGeometry {
  let g = edgeCache.get(type);
  if (!g) {
    g = new THREE.EdgesGeometry(pieceGeometry(type), 28);
    edgeCache.set(type, g);
  }
  return g;
}

export function disposePieceGeometries(): void {
  for (const g of [...cache.values(), ...edgeCache.values()]) g.dispose();
  cache.clear();
  edgeCache.clear();
}
