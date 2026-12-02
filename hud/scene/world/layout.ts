/**
 * Espacio mundial compartido entre monitores.
 *
 * Unidades: 1 unidad del mundo = 1 píxel físico del escritorio virtual de Windows,
 * medido sobre el plano z = 0 (el "vidrio" de las pantallas). El origen está en el
 * centro del rectángulo que envuelve a todos los monitores; y crece hacia arriba.
 *
 * Una sola cámara virtual mira todo el escritorio. Cada ventana (una por monitor)
 * dibuja solo su porción con `PerspectiveCamera.setViewOffset`, así que las dos
 * imágenes encajan como una sola aunque tengan frecuencias de refresco distintas.
 *
 * No supone monitores idénticos: tamaños, alturas, escalas y frecuencias pueden
 * diferir. Las zonas del rectángulo envolvente que no pertenecen a ningún monitor
 * son "zonas muertas": nada se ubica ahí.
 */
import type { DisplayInfo, Rect } from '../contracts/events';

export interface Vec2 {
  x: number;
  y: number;
}

export interface DisplayView {
  info: DisplayInfo;
  /** Porción del rectángulo envolvente que ve este monitor (px físicos, origen arriba-izquierda del envolvente). */
  viewOffset: Rect;
  /** Tamaño de la ventana en píxeles independientes del dispositivo (lo que pide Electron). */
  dipSize: { width: number; height: number };
  /** Intervalo ideal entre cuadros para este monitor. */
  frameIntervalMs: number;
}

export interface WorldLayout {
  /** Monitores ordenados de izquierda a derecha y de arriba a abajo. */
  displays: DisplayView[];
  /** Rectángulo envolvente en coordenadas del escritorio. */
  bounds: Rect;
  /** Centro del envolvente en coordenadas del escritorio (origen del mundo). */
  center: Vec2;
  /** true si la unión de monitores es exactamente el rectángulo envolvente (sin zonas muertas). */
  rectangular: boolean;
}

export class LayoutError extends Error {
  override name = 'LayoutError';
}

export function buildWorldLayout(displays: readonly DisplayInfo[]): WorldLayout {
  if (displays.length === 0) throw new LayoutError('no hay monitores');
  const ids = new Set<string>();
  for (const d of displays) {
    if (ids.has(d.id)) throw new LayoutError(`id de monitor repetido: ${d.id}`);
    ids.add(d.id);
    if (d.bounds.width <= 0 || d.bounds.height <= 0) throw new LayoutError(`monitor ${d.id} sin área`);
  }
  for (let i = 0; i < displays.length; i++) {
    for (let j = i + 1; j < displays.length; j++) {
      const a = displays[i]!;
      const b = displays[j]!;
      if (intersectionArea(a.bounds, b.bounds) > 0) {
        throw new LayoutError(`monitores superpuestos: ${a.id} y ${b.id} (modo espejo no soportado)`);
      }
    }
  }

  const minX = Math.min(...displays.map((d) => d.bounds.x));
  const minY = Math.min(...displays.map((d) => d.bounds.y));
  const maxX = Math.max(...displays.map((d) => d.bounds.x + d.bounds.width));
  const maxY = Math.max(...displays.map((d) => d.bounds.y + d.bounds.height));
  const bounds: Rect = { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
  const area = displays.reduce((s, d) => s + d.bounds.width * d.bounds.height, 0);

  const views: DisplayView[] = [...displays]
    .sort((a, b) => a.bounds.x - b.bounds.x || a.bounds.y - b.bounds.y)
    .map((info) => ({
      info,
      viewOffset: {
        x: info.bounds.x - minX,
        y: info.bounds.y - minY,
        width: info.bounds.width,
        height: info.bounds.height,
      },
      dipSize: {
        width: Math.round(info.bounds.width / info.scaleFactor),
        height: Math.round(info.bounds.height / info.scaleFactor),
      },
      frameIntervalMs: 1000 / info.refreshHz,
    }));

  return {
    displays: views,
    bounds,
    center: { x: minX + bounds.width / 2, y: minY + bounds.height / 2 },
    rectangular: area === bounds.width * bounds.height,
  };
}

/** Escritorio (px, y hacia abajo) → mundo (unidades, y hacia arriba, origen al centro). */
export function desktopToWorld(layout: WorldLayout, p: Vec2): Vec2 {
  return { x: p.x - layout.center.x, y: -(p.y - layout.center.y) };
}

/** Mundo → escritorio. */
export function worldToDesktop(layout: WorldLayout, p: Vec2): Vec2 {
  return { x: p.x + layout.center.x, y: layout.center.y - p.y };
}

export function displayAt(layout: WorldLayout, desktopPoint: Vec2): DisplayView | undefined {
  return layout.displays.find((d) => contains(d.info.bounds, desktopPoint));
}

export function displayById(layout: WorldLayout, id: string): DisplayView | undefined {
  return layout.displays.find((d) => d.info.id === id);
}

export function primaryDisplay(layout: WorldLayout): DisplayView {
  return layout.displays.find((d) => d.info.primary) ?? layout.displays[0]!;
}

/** Punto más cercano que cae dentro de algún monitor (evita zonas muertas). */
export function clampToDesktop(layout: WorldLayout, p: Vec2): Vec2 {
  if (displayAt(layout, p)) return { ...p };
  let best: Vec2 = p;
  let bestDist = Infinity;
  for (const d of layout.displays) {
    const b = d.info.bounds;
    const q = {
      x: Math.min(Math.max(p.x, b.x), b.x + b.width - 1),
      y: Math.min(Math.max(p.y, b.y), b.y + b.height - 1),
    };
    const dist = (q.x - p.x) ** 2 + (q.y - p.y) ** 2;
    if (dist < bestDist) {
      bestDist = dist;
      best = q;
    }
  }
  return best;
}

/** true si el rectángulo entero queda cubierto por monitores (no pisa zonas muertas). */
export function isRectOnDesktop(layout: WorldLayout, r: Rect): boolean {
  const covered = layout.displays.reduce((s, d) => s + intersectionArea(d.info.bounds, r), 0);
  return Math.abs(covered - r.width * r.height) < 1e-6;
}

/**
 * Trayectoria entre dos puntos del escritorio que nunca atraviesa zonas muertas.
 * Si el segmento recto es válido devuelve [desde, hasta]; si no, pasa por el
 * punto medio del borde compartido entre los monitores de origen y destino.
 */
export function crossingPath(layout: WorldLayout, from: Vec2, to: Vec2): Vec2[] {
  if (segmentOnDesktop(layout, from, to)) return [from, to];
  const a = displayAt(layout, from);
  const b = displayAt(layout, to);
  if (a && b && a !== b) {
    const edge = sharedEdge(a.info.bounds, b.info.bounds);
    if (edge) {
      const mid = { x: (edge.from.x + edge.to.x) / 2, y: (edge.from.y + edge.to.y) / 2 };
      return [from, mid, to];
    }
  }
  // Sin borde compartido directo: recurrir al punto más cercano dentro del escritorio.
  return [from, clampToDesktop(layout, { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 }), to];
}

export interface Edge {
  from: Vec2;
  to: Vec2;
  axis: 'vertical' | 'horizontal';
}

/** Borde común entre dos monitores adyacentes, o undefined si no se tocan. */
export function sharedEdge(a: Rect, b: Rect): Edge | undefined {
  const aR = a.x + a.width;
  const bR = b.x + b.width;
  const aB = a.y + a.height;
  const bB = b.y + b.height;
  if (aR === b.x || bR === a.x) {
    const x = aR === b.x ? aR : bR;
    const y0 = Math.max(a.y, b.y);
    const y1 = Math.min(aB, bB);
    if (y1 > y0) return { from: { x, y: y0 }, to: { x, y: y1 }, axis: 'vertical' };
  }
  if (aB === b.y || bB === a.y) {
    const y = aB === b.y ? aB : bB;
    const x0 = Math.max(a.x, b.x);
    const x1 = Math.min(aR, bR);
    if (x1 > x0) return { from: { x: x0, y }, to: { x: x1, y }, axis: 'horizontal' };
  }
  return undefined;
}

/**
 * Distancia de la cámara al plano z = 0 para que el alto completo del envolvente
 * ocupe exactamente el campo vertical `fovDeg`. Con esto 1 unidad = 1 px en z = 0.
 */
export function cameraDistance(layout: WorldLayout, fovDeg: number): number {
  return layout.bounds.height / 2 / Math.tan(((fovDeg / 2) * Math.PI) / 180);
}

function contains(r: Rect, p: Vec2): boolean {
  return p.x >= r.x && p.x < r.x + r.width && p.y >= r.y && p.y < r.y + r.height;
}

function intersectionArea(a: Rect, b: Rect): number {
  const w = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
  const h = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}

function segmentOnDesktop(layout: WorldLayout, a: Vec2, b: Vec2): boolean {
  const steps = Math.max(8, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 16));
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const p = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
    // Tolerancia de borde: un punto sobre el borde exterior derecho/inferior cuenta como dentro.
    const q = { x: Math.min(p.x, p.x - 1e-9), y: Math.min(p.y, p.y - 1e-9) };
    if (!displayAt(layout, q) && !displayAt(layout, { x: p.x - 1, y: p.y - 1 })) return false;
  }
  return true;
}
