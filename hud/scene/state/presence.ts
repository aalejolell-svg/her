/**
 * Presencia: dónde está el núcleo, qué tamaño tiene y con qué intensidad se dibuja.
 *
 * - Roles de monitor: "presencia" (núcleo, conversación, estado) y "trabajo"
 *   (mapas, fichas, modelos). Por defecto la presencia va en el monitor NO
 *   principal (Blueprint v1.1 §18.2: el núcleo puede quedar discreto en la
 *   segunda pantalla) y el trabajo en el principal. Es configurable.
 * - Intensidad efectiva = mínimo entre lo pedido, el tope del perfil de hardware
 *   y la cesión de recursos (pantalla completa ajena → mínima u oculto).
 */
import type { Intensity } from './coreParams';
import type { WorldLayout, DisplayView, Vec2 } from '../world/layout';
import { primaryDisplay } from '../world/layout';

export type HardwareProfile = 'basic' | 'medium' | 'high';
export type Posture = 'hidden' | 'compact' | 'normal' | 'expanded' | 'giant';
export type CoreAnchor = 'center' | 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';

const RANK: Record<Intensity, number> = { minimal: 0, everyday: 1, full: 2 };
const BY_RANK: Intensity[] = ['minimal', 'everyday', 'full'];

export const PROFILE_CAP: Record<HardwareProfile, Intensity> = {
  basic: 'minimal',
  medium: 'full', // el perfil medio permite lo completo de forma puntual; el planificador de GPU decide cuándo
  high: 'full',
};

/** Diámetro del núcleo en píxeles físicos por postura (calibrable). */
export const POSTURE_DIAMETER: Record<Posture, number> = {
  hidden: 0,
  compact: 140,
  normal: 360,
  expanded: 720,
  /** Presencia plena en el monitor secundario: el núcleo ocupa la pantalla (pedido de ale, 24/11). */
  giant: 820,
};

export interface DisplayRoles {
  presence: DisplayView;
  work: DisplayView;
}

export function defaultRoles(layout: WorldLayout, presenceId?: string, workId?: string): DisplayRoles {
  const primary = primaryDisplay(layout);
  const secondary = layout.displays.find((d) => d !== primary) ?? primary;
  const presence = layout.displays.find((d) => d.info.id === presenceId) ?? secondary;
  const work = layout.displays.find((d) => d.info.id === workId) ?? (presence === primary ? secondary : primary);
  return { presence, work };
}

export interface IntensityInputs {
  requested: Intensity;
  profile: HardwareProfile;
  /** Hay una aplicación ajena a pantalla completa (juego, video) en este monitor. */
  foreignFullscreen: boolean;
  /** Preferencia de accesibilidad: movimiento reducido. */
  reducedMotion: boolean;
}

export function effectiveIntensity(i: IntensityInputs): Intensity {
  if (i.foreignFullscreen) return 'minimal';
  let r = Math.min(RANK[i.requested], RANK[PROFILE_CAP[i.profile]]);
  if (i.reducedMotion) r = Math.min(r, RANK.everyday);
  return BY_RANK[r]!;
}

/**
 * Posición (centro, coordenadas del escritorio) del núcleo para un anclaje dentro de un monitor.
 * El margen evita bordes y la barra de tareas; el solucionador de espacio podrá moverlo después.
 */
export function anchorPoint(display: DisplayView, anchor: CoreAnchor, posture: Posture, margin = 48): Vec2 {
  const b = display.info.bounds;
  const r = POSTURE_DIAMETER[posture] / 2;
  const left = b.x + margin + r;
  const right = b.x + b.width - margin - r;
  const top = b.y + margin + r;
  const bottom = b.y + b.height - margin - r - 48; // espacio para la barra de tareas
  switch (anchor) {
    case 'center':
      return { x: b.x + b.width / 2, y: b.y + b.height / 2 };
    case 'top-left':
      return { x: left, y: top };
    case 'top-right':
      return { x: right, y: top };
    case 'bottom-left':
      return { x: left, y: bottom };
    case 'bottom-right':
      return { x: right, y: bottom };
  }
}
