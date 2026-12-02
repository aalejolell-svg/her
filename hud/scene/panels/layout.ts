/**
 * Distribución del monitor de presencia cuando hay paneles abiertos.
 *
 * Sin paneles, el núcleo es gigante y centrado. Al abrirse uno, el núcleo se
 * corre con un resorte (misma posición exacta en todas las ventanas) a la franja
 * izquierda y se achica; los paneles ocupan el resto. Con dos, se dividen lado a
 * lado; con tres, uno alto y dos apilados. Todo en píxeles del escritorio.
 */
import type { Rect } from '../contracts/events';

export type PanelKind = 'conversation' | 'tasks' | 'system' | 'commands' | 'settings' | 'scene';

export interface PanelSlot {
  id: string;
  rect: Rect;
}

export interface PresenceLayout {
  core: { x: number; y: number; diameter: number };
  panels: PanelSlot[];
}

export interface LayoutOptions {
  margin: number;
  gap: number;
  /** Reserva inferior para la barra de tareas de Windows. */
  taskbar: number;
  /** Fracción del ancho para la franja del núcleo cuando hay paneles. */
  coreBand: number;
}

export const DEFAULT_LAYOUT: LayoutOptions = { margin: 56, gap: 20, taskbar: 56, coreBand: 0.36 };

/** Diámetro del núcleo sin paneles (gigante) y con paneles (corrido), relativo al alto del monitor. */
const GIANT = 0.76;
const ASIDE = 0.36;

export function presenceLayout(display: Rect, panelIds: readonly string[], o: LayoutOptions = DEFAULT_LAYOUT): PresenceLayout {
  const usableH = display.height - o.taskbar;
  if (panelIds.length === 0) {
    return { core: { x: display.x + display.width / 2, y: display.y + usableH / 2, diameter: Math.round(display.height * GIANT) }, panels: [] };
  }
  const band = Math.round(display.width * o.coreBand);
  const coreD = Math.round(Math.min(display.height * ASIDE, band - o.margin));
  const core = { x: display.x + band / 2 + o.margin / 2, y: display.y + usableH / 2, diameter: coreD };

  const area: Rect = { x: display.x + band, y: display.y + o.margin, width: display.width - band - o.margin, height: usableH - o.margin * 2 };
  const ids = panelIds.slice(0, 3); // más de tres no entra con calidad; el resto queda en cola
  const half = (area.width - o.gap) / 2;
  const rects: Rect[] =
    ids.length === 1
      ? [{ ...area, width: Math.min(area.width, 900) }] // uno solo no necesita toda la pantalla
      : ids.length === 2
        ? [
            { x: area.x, y: area.y, width: half, height: area.height },
            { x: area.x + half + o.gap, y: area.y, width: half, height: area.height },
          ]
        : [
            { x: area.x, y: area.y, width: half, height: area.height },
            { x: area.x + half + o.gap, y: area.y, width: half, height: (area.height - o.gap) / 2 },
            { x: area.x + half + o.gap, y: area.y + (area.height + o.gap) / 2, width: half, height: (area.height - o.gap) / 2 },
          ];
  return { core, panels: ids.map((id, i) => ({ id, rect: roundRect(rects[i]!) })) };
}

function roundRect(r: Rect): Rect {
  return { x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height) };
}
