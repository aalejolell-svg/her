/**
 * Ambiente del HUD según la hora real (CO-03, PE-01 tono nocturno) y vida en reposo
 * (CO-01, D-72 microescenas).
 *
 * Todo sale de funciones puras del reloj: las dos ventanas calculan lo mismo sin
 * hablarse. Nada de esto inventa estado: el núcleo solo "vive" cuando está en reposo.
 */

export interface DayTone {
  phase: 'amanecer' | 'día' | 'atardecer' | 'noche';
  /** 0..1 tono cálido (atardecer, un poco al amanecer). */
  warm: number;
  /** 0..1 noche: tono índigo y menos brillo. */
  night: number;
}

const smooth = (x: number) => {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
};
/** Campana suave centrada en `c` con medio ancho `w` (horas). */
const bell = (h: number, c: number, w: number) => {
  const d = Math.abs(h - c);
  return d >= w ? 0 : smooth(1 - d / w);
};

/** @param hour hora local con decimales (0–24). */
export function dayTone(hour: number): DayTone {
  const h = ((hour % 24) + 24) % 24;
  // Noche plena de 22 a 5; entra entre 20 y 22, sale entre 5 y 7.
  const night = h >= 22 || h < 5 ? 1 : h >= 20 ? smooth((h - 20) / 2) : h < 7 ? 1 - smooth((h - 5) / 2) : 0;
  const warm = Math.max(bell(h, 19, 2), bell(h, 6.5, 1.5) * 0.5);
  const phase = night > 0.5 ? 'noche' : h >= 17.5 && h < 21 ? 'atardecer' : h >= 5 && h < 8.5 ? 'amanecer' : 'día';
  return { phase, warm, night };
}

export function hourOf(ms: number): number {
  const d = new Date(ms);
  return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600;
}

export interface IdleLife {
  /** Desplazamiento del núcleo en fracción del diámetro (x, y). */
  dx: number;
  dy: number;
  /** 0..1 microescena en curso (onda que recorre el núcleo). */
  scene: number;
}

export const IDLE_AFTER_MS = 90_000;
const GLANCE_EVERY_MS = 4 * 60_000;
const GLANCE_MS = 5_000;
const SCENE_EVERY_MS = 9 * 60_000;
const SCENE_MS = 3_200;

/**
 * Vida en reposo: después de 90 s quieto, el núcleo deriva apenas (respira en el espacio),
 * cada tanto "mira" hacia el otro monitor y vuelve, y muy de vez en cuando hace una microescena.
 * @param idleMs cuánto lleva en reposo (0 si no está en reposo)
 * @param otherSide -1 si el otro monitor está a la izquierda, 1 a la derecha, 0 si no hay
 */
export function idleLife(now: number, idleMs: number, otherSide: -1 | 0 | 1): IdleLife {
  if (idleMs < IDLE_AFTER_MS) return { dx: 0, dy: 0, scene: 0 };
  const ramp = smooth((idleMs - IDLE_AFTER_MS) / 20_000);
  const t = now / 1000;
  // Lissajous lento: períodos de ~70 s y ~53 s, menos de 2,5 % del diámetro.
  let dx = (Math.sin(t * 0.09) * 0.018 + Math.sin(t * 0.031 + 1.3) * 0.007) * ramp;
  const dy = (Math.sin(t * 0.118 + 0.7) * 0.012) * ramp;
  // Mirada al otro monitor: sale suave, se queda un momento y vuelve.
  if (otherSide !== 0) {
    const k = (now % GLANCE_EVERY_MS) / GLANCE_MS;
    if (k < 1) dx += otherSide * 0.06 * Math.sin(Math.PI * k) * ramp;
  }
  const s = (now % SCENE_EVERY_MS) / SCENE_MS;
  const scene = idleMs > IDLE_AFTER_MS + 60_000 && s < 1 ? Math.sin(Math.PI * s) : 0;
  return { dx, dy, scene };
}
