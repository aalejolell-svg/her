/**
 * Resortes físicos para movimiento espacial.
 *
 * - Interrumpibles: cambiar el destino a mitad de camino conserva posición y
 *   velocidad, sin saltos (clave para "la animación debe poder interrumpirse").
 * - Independientes de la frecuencia de refresco: el monitor de 60 Hz y el de
 *   165 Hz llegan al mismo lugar en el mismo tiempo, porque se integra con
 *   subpasos de tamaño fijo y no por cuadro.
 * - Con "masa": cada tipo de objeto usa un preset (notificación liviana, panel,
 *   núcleo pesado) en lugar de duraciones sueltas.
 */

export interface SpringConfig {
  /** Rigidez (1/s²). */
  stiffness: number;
  /** Amortiguamiento (1/s). Crítico = 2·sqrt(stiffness). */
  damping: number;
  /** Umbral para considerar el resorte en reposo. */
  restDelta: number;
}

/** Presets por masa visual. Los valores finos se calibran con prototipos en pantalla real. */
export const SPRING_PRESETS = {
  /** Tarjetas y notificaciones: rápidas, casi sin rebote. */
  light: { stiffness: 420, damping: 2 * Math.sqrt(420) * 0.95, restDelta: 0.01 },
  /** Paneles: aceleran y frenan con más cuerpo. */
  panel: { stiffness: 170, damping: 2 * Math.sqrt(170) * 0.9, restDelta: 0.01 },
  /** Núcleo: el objeto más pesado; trayectorias largas y suaves. */
  core: { stiffness: 60, damping: 2 * Math.sqrt(60) * 1.0, restDelta: 0.01 },
  /** Parámetros visuales (brillo, apertura): sin rebote. */
  param: { stiffness: 90, damping: 2 * Math.sqrt(90), restDelta: 0.0005 },
} as const satisfies Record<string, SpringConfig>;

const STEP = 1 / 240; // s; subpaso fijo de integración
const MAX_DT = 0.25; // s; tras una pausa larga no se "teletransporta" con un paso enorme

export class Spring {
  value: number;
  velocity = 0;
  target: number;

  constructor(
    initial: number,
    public config: SpringConfig = SPRING_PRESETS.param,
  ) {
    this.value = initial;
    this.target = initial;
  }

  /** Cambia el destino conservando posición y velocidad. */
  setTarget(target: number): void {
    this.target = target;
  }

  /** Salta al valor sin animar (omisión de secuencia o movimiento reducido). */
  snap(value: number = this.target): void {
    this.value = value;
    this.target = value;
    this.velocity = 0;
  }

  get atRest(): boolean {
    return Math.abs(this.target - this.value) < this.config.restDelta && Math.abs(this.velocity) < this.config.restDelta;
  }

  /** Avanza `dtSeconds` de tiempo real. Devuelve el valor nuevo. */
  step(dtSeconds: number): number {
    let remaining = Math.min(Math.max(dtSeconds, 0), MAX_DT);
    const { stiffness, damping } = this.config;
    while (remaining > 1e-9) {
      const h = Math.min(STEP, remaining);
      // Euler semi-implícito: estable para estos rangos de rigidez.
      const accel = stiffness * (this.target - this.value) - damping * this.velocity;
      this.velocity += accel * h;
      this.value += this.velocity * h;
      remaining -= h;
    }
    if (this.atRest) {
      this.value = this.target;
      this.velocity = 0;
    }
    return this.value;
  }
}

/** Resorte para vectores de N componentes (posición 2D/3D, escala, color). */
export class VecSpring {
  readonly springs: Spring[];

  constructor(initial: readonly number[], config: SpringConfig = SPRING_PRESETS.param) {
    this.springs = initial.map((v) => new Spring(v, config));
  }

  get value(): number[] {
    return this.springs.map((s) => s.value);
  }

  get atRest(): boolean {
    return this.springs.every((s) => s.atRest);
  }

  setTarget(target: readonly number[]): void {
    if (target.length !== this.springs.length) throw new RangeError('dimensión distinta');
    target.forEach((t, i) => this.springs[i]!.setTarget(t));
  }

  snap(value?: readonly number[]): void {
    this.springs.forEach((s, i) => s.snap(value?.[i]));
  }

  step(dtSeconds: number): number[] {
    return this.springs.map((s) => s.step(dtSeconds));
  }
}
