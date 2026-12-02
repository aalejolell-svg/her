/**
 * Lenguaje visual de cada estado del núcleo (tabla 5.1 del documento visual).
 *
 * Traduce actividad + hechos reales a parámetros objetivo. El render solo
 * persigue estos objetivos con resortes; nunca decide por su cuenta.
 */
import type { CoreActivity, CoreFacts } from './coreState';
import { activeSegments } from './coreState';

export type Intensity = 'minimal' | 'everyday' | 'full';

export interface CoreVisualParams {
  /** Brillo del corazón 0..1.5. */
  heartGlow: number;
  /** Frecuencia de la respiración del corazón (Hz). 0 = sin respiración. */
  breathHz: number;
  /** Amplitud de la respiración 0..1. */
  breathDepth: number;
  /** Turbulencia de la superficie del corazón 0..1 (procesamiento). */
  turbulence: number;
  /** Cuánto sigue la voz (micrófono o TTS) el corazón 0..1. */
  voiceCoupling: number;
  /** Velocidad angular de cada anillo (rad/s). Signos opuestos = contrarrotación. */
  ringSpeeds: [number, number, number];
  /** 0 = anillos en sus ejes inclinados de reposo, 1 = alineados hacia el usuario. */
  ringAlign: number;
  /** Apertura de la cáscara 0 (cerrada) .. 1 (placas separadas). */
  shellOpen: number;
  /** Partículas emitidas por segundo (relativo, 0..1). */
  particleRate: number;
  /** Segmentos encendidos en el anillo exterior: uno por tarea/agente real. */
  segments: number;
  /** Mezcla hacia el acento violeta (solo espera de confirmación). */
  violet: number;
  /** Mezcla hacia el tinte de alerta (solo error real). */
  alert: number;
  /** Destello de finalización 0..1. */
  flash: number;
}

const BASE: CoreVisualParams = {
  heartGlow: 0.55,
  breathHz: 0.12,
  breathDepth: 0.25,
  turbulence: 0.05,
  voiceCoupling: 0,
  ringSpeeds: [0.04, -0.03, 0.02],
  ringAlign: 0,
  shellOpen: 0,
  particleRate: 0.08,
  segments: 0,
  violet: 0,
  alert: 0,
  flash: 0,
};

const BY_ACTIVITY: Record<CoreActivity, Partial<CoreVisualParams>> = {
  booting: { heartGlow: 0.2, breathDepth: 0.1, particleRate: 0.3, ringSpeeds: [0.12, -0.1, 0.08] },
  idle: {},
  attention: { heartGlow: 0.7, ringAlign: 0.25, breathDepth: 0.2 },
  listening: { heartGlow: 0.85, voiceCoupling: 1, ringAlign: 1, shellOpen: 0.25, breathDepth: 0.05, ringSpeeds: [0.02, -0.02, 0.02] },
  offline: { heartGlow: 0.18, breathHz: 0.05, breathDepth: 0.1, ringSpeeds: [0, 0, 0], particleRate: 0, shellOpen: 0 },
  planning: { heartGlow: 0.9, turbulence: 0.3, shellOpen: 0.5, ringSpeeds: [0.2, -0.45, 0.3], particleRate: 0.2 },
  processing: { heartGlow: 0.9, turbulence: 0.6, shellOpen: 0.35, ringSpeeds: [0.9, -0.7, 0.5], particleRate: 0.25 },
  analyzing: { heartGlow: 0.95, turbulence: 0.25, shellOpen: 0.7, ringSpeeds: [0.35, -0.25, 0.2], particleRate: 0.45 },
  speaking: { heartGlow: 0.9, voiceCoupling: 1, ringSpeeds: [0.12, -0.1, 0.08], breathDepth: 0.05 },
  executing: { heartGlow: 1.15, turbulence: 0.15, shellOpen: 0.85, ringSpeeds: [0, 0, 0], ringAlign: 0.6, particleRate: 0.4 },
  waiting: { heartGlow: 0.7, breathHz: 0, breathDepth: 0, ringSpeeds: [0, 0, 0], shellOpen: 0.3, violet: 1 },
  error: { heartGlow: 0.5, turbulence: 0.1, ringSpeeds: [0.01, 0, -0.01], alert: 1, breathHz: 0.4, breathDepth: 0.15 },
  completing: { heartGlow: 0.8, flash: 1, shellOpen: 0, ringAlign: 0 },
};

/** Escala por intensidad: lo cotidiano es discreto, lo completo es cinematográfico. */
const INTENSITY_SCALE: Record<Intensity, { glow: number; particles: number; motion: number }> = {
  minimal: { glow: 0.55, particles: 0, motion: 0.4 },
  everyday: { glow: 0.85, particles: 0.6, motion: 0.8 },
  full: { glow: 1, particles: 1, motion: 1 },
};

export function coreParamsFor(activity: CoreActivity, facts: CoreFacts, intensity: Intensity = 'everyday'): CoreVisualParams {
  const p: CoreVisualParams = { ...BASE, ...BY_ACTIVITY[activity] };
  const k = INTENSITY_SCALE[intensity];
  p.segments = activeSegments(facts).length;
  p.heartGlow *= k.glow;
  p.particleRate *= k.particles;
  p.ringSpeeds = p.ringSpeeds.map((s) => s * k.motion) as [number, number, number];
  // Un resultado fallido no se celebra: la finalización sin destello.
  if (activity === 'completing' && (facts.lastOutcome === 'failed' || facts.lastOutcome === 'cancelled')) p.flash = 0;
  return p;
}

export const CORE_PARAM_KEYS = Object.keys(BASE) as (keyof CoreVisualParams)[];
