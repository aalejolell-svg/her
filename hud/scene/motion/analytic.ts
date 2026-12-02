/**
 * Movimiento determinista para objetos que cruzan monitores.
 *
 * Cada ventana (una por monitor) dibuja a su propia frecuencia. Si integraran
 * su propio resorte, el núcleo podría quedar en lugares levemente distintos en
 * cada pantalla justo al cruzar el borde. Este resorte críticamente amortiguado
 * tiene solución cerrada: la posición es una función del tiempo, así que ambas
 * ventanas calculan exactamente el mismo valor para el mismo instante del reloj
 * común, sin importar cuántos cuadros dibujó cada una.
 */
export interface AnalyticSegment {
  /** Instante de inicio (ms, reloj común). */
  t0: number;
  x0: number;
  v0: number; // unidades por segundo
  target: number;
  /** Frecuencia natural (rad/s). Mayor = más rápido. */
  omega: number;
}

export function sampleSegment(s: AnalyticSegment, tMs: number): { x: number; v: number } {
  const t = Math.max(0, (tMs - s.t0) / 1000);
  const d = s.x0 - s.target;
  const c = s.v0 + s.omega * d;
  const e = Math.exp(-s.omega * t);
  return { x: s.target + (d + c * t) * e, v: (c - s.omega * (d + c * t)) * e };
}

/** Resorte determinista de N componentes con retarget sin saltos. */
export class AnalyticVecSpring {
  private segs: AnalyticSegment[];

  constructor(initial: readonly number[], public omega = 6, t0 = 0) {
    this.segs = initial.map((x0) => ({ t0, x0, v0: 0, target: x0, omega }));
  }

  /** Nuevo destino a partir del instante `tMs`, conservando posición y velocidad en ese instante. */
  setTarget(target: readonly number[], tMs: number, omega = this.omega): void {
    if (target.length !== this.segs.length) throw new RangeError('dimensión distinta');
    this.segs = this.segs.map((s, i) => {
      const cur = sampleSegment(s, tMs);
      return { t0: tMs, x0: cur.x, v0: cur.v, target: target[i]!, omega };
    });
  }

  snap(value: readonly number[], tMs: number): void {
    this.segs = value.map((x0) => ({ t0: tMs, x0, v0: 0, target: x0, omega: this.omega }));
  }

  sample(tMs: number): number[] {
    return this.segs.map((s) => sampleSegment(s, tMs).x);
  }

  target(): number[] {
    return this.segs.map((s) => s.target);
  }

  /** Se considera llegado cuando todas las componentes están a menos de `eps`. */
  settled(tMs: number, eps = 0.5): boolean {
    return this.segs.every((s) => {
      const c = sampleSegment(s, tMs);
      return Math.abs(c.x - s.target) < eps && Math.abs(c.v) < eps;
    });
  }
}
