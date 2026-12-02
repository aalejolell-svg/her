/**
 * Apertura cinematográfica coordinada entre monitores.
 *
 * Nueve pasos (documento de experiencia visual, demostración A). Los pasos que
 * representan algo del sistema tienen compuerta con su evento real; los pasos
 * puramente decorativos (oscuridad, señales) solo tienen duración mínima.
 *
 * Modos:
 *  - full: primer inicio o a pedido. Puede durar más que la inicialización real
 *    (decisión confirmada por ale), pero ningún indicador se adelanta a su evento.
 *  - brief: inicio habitual; mismas compuertas, decorativo mínimo.
 *  - skip: salta al estado estable; el estado real del sistema se sigue mostrando.
 */
import type { AnyHudEvent, ModuleState } from '../contracts/events';
import { GatedSequence, type BeatSpec, type GateResult, type SequenceMode } from '../motion/sequence';

export type BootBeatId =
  | 'darkness'
  | 'signals'
  | 'initialization'
  | 'connection'
  | 'core'
  | 'activation'
  | 'deployment'
  | 'welcome'
  | 'stabilization';

/** Estado del módulo de voz si el evento lo informa (module.status o la lista de kernel.ready). */
const voiceStatus = (ev: AnyHudEvent): ModuleState | null => {
  if (ev.type === 'module.status') return ev.payload.module === 'voice' ? ev.payload.status : null;
  if (ev.type === 'kernel.ready') return ev.payload.modules.find((m) => m.module === 'voice')?.status ?? null;
  return null;
};

const isVoiceSettled = (ev: AnyHudEvent): GateResult => {
  const s = voiceStatus(ev);
  if (s === 'ready') return 'open';
  if (s === 'failed') return 'failed';
  // degradado o desactivado: no bloquea la apertura, se muestra tal cual.
  if (s === 'degraded' || s === 'disabled') return 'open';
  return null;
};

/** El saludo existe solo si hay voz: termina con el fin real del audio o si la voz no está disponible. */
const welcomeDone = (ev: AnyHudEvent): GateResult => {
  if (ev.type === 'tts.end') return 'open';
  const s = voiceStatus(ev);
  return s !== null && s !== 'ready' && s !== 'starting' ? 'open' : null;
};

export const BOOT_BEATS: readonly (BeatSpec & { id: BootBeatId })[] = [
  // 1. Oscuridad: las ventanas existen y el renderizador respondió.
  { id: 'darkness', gate: (ev) => (ev.type === 'hud.ready' ? 'open' : null), minMs: { full: 900, brief: 120 } },
  // 2. Primeras señales: puramente decorativo.
  { id: 'signals', minMs: { full: 1400, brief: 200 } },
  // 3. Inicialización: marcas por servicio; el paso cierra cuando el kernel está listo.
  { id: 'initialization', gate: (ev) => (ev.type === 'kernel.ready' ? 'open' : null), minMs: { full: 1600, brief: 150 } },
  // 4. Conexión entre monitores: requiere la geometría real de monitores del puente.
  { id: 'connection', gate: (ev) => (ev.type === 'bridge.displays' || ev.type === 'hud.displays' ? 'open' : null), minMs: { full: 1200, brief: 150 } },
  // 5. Construcción del núcleo: decorativo, ya con kernel y monitores conocidos.
  { id: 'core', minMs: { full: 2200, brief: 500 } },
  // 6. Activación: la voz quedó lista, degradada, desactivada o falló (se muestra).
  { id: 'activation', gate: isVoiceSettled, minMs: { full: 900, brief: 150 } },
  // 7. Despliegue de paneles esenciales.
  { id: 'deployment', minMs: { full: 1000, brief: 250 } },
  // 8. Bienvenida: dura lo que dura el audio real del saludo.
  { id: 'welcome', gate: welcomeDone, minMs: { full: 400, brief: 0 } },
  // 9. Estabilización hacia la presencia cotidiana.
  { id: 'stabilization', minMs: { full: 1200, brief: 300 } },
];

export function createBootSequence(mode: SequenceMode = 'brief'): GatedSequence {
  return new GatedSequence(BOOT_BEATS, mode);
}

/** Marcas de telemetría de la fase de inicialización: una por módulo informado, con su estado real. */
export function initializationMarks(modules: Record<string, { status: string }>): { module: string; status: string }[] {
  return Object.entries(modules)
    .map(([module, m]) => ({ module, status: m.status }))
    .sort((a, b) => a.module.localeCompare(b.module));
}
