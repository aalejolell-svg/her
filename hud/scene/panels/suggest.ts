/**
 * Sugerencias de la paleta según la actividad real del momento.
 *
 * Funciona sin red y sin modelo: lee los hechos del HUD (tareas, confirmaciones,
 * errores, métricas, conversación, hora) y propone los siguientes pasos más
 * útiles, cada uno con el motivo a la vista. Nunca sugiere algo basado en un
 * dato que no llegó, y una acción "pedirle a JARVIS" se envía tal cual al núcleo.
 */
import type { CoreFacts } from '../state/coreState';
import type { PanelKind } from './layout';
import type { Glyph } from './Palette';

export type SuggestionAction =
  | { kind: 'panel'; panel: PanelKind }
  | { kind: 'conversation' }
  | { kind: 'captions'; on: boolean }
  | { kind: 'ask'; text: string };

export interface Suggestion {
  id: string;
  label: string;
  /** Por qué aparece (se muestra debajo del título). */
  reason: string;
  glyph: Glyph;
  /** 0..100: más alto, más arriba. */
  weight: number;
  tone: 'attention' | 'info' | 'calm';
  action: SuggestionAction;
}

export interface SuggestContext {
  facts: CoreFacts;
  now: number;
  /** Hora local 0..23 (se pasa para que la función sea pura y testeable). */
  hour: number;
  openPanels: readonly PanelKind[];
  captions: boolean;
  chat: { lastAt: number; lastUserText: string | null; streaming: boolean };
  metrics: { at: number; cpu?: number | null | undefined; gpu?: number | null | undefined; ramPct?: number | null | undefined; hottest?: { name: string; c: number } | null };
  recentFailures: { label: string; message?: string | undefined }[];
}

const MIN = 60_000;
const MAX_SUGGESTIONS = 4;

export function suggest(c: SuggestContext): Suggestion[] {
  const out: Suggestion[] = [];
  const f = c.facts;
  const isOpen = (k: PanelKind) => c.openPanels.includes(k);
  const tasks = Object.values(f.tasks);

  if (f.connected === false) {
    out.push({ id: 's.offline', label: 'Ver estado del sistema', reason: 'El núcleo no está corriendo: no hay datos en vivo', glyph: 'system', weight: 95, tone: 'attention', action: { kind: 'panel', panel: 'system' } });
  }

  const confirms = Object.values(f.confirmations);
  const waitingTasks = tasks.filter((t) => t.state === 'awaiting_approval' || t.state === 'waiting_input');
  if (confirms.length > 0 || waitingTasks.length > 0) {
    const n = confirms.length + waitingTasks.length;
    const first = confirms[0]?.summary ?? waitingTasks[0]?.label ?? '';
    out.push({
      id: 's.confirm',
      label: n === 1 ? 'Revisar lo que espera tu OK' : `Revisar ${n} pedidos que esperan tu OK`,
      reason: first ? `“${clip(first, 60)}”` : 'JARVIS no avanza hasta que respondas',
      glyph: 'tasks',
      weight: 100,
      tone: 'attention',
      action: { kind: 'panel', panel: 'tasks' },
    });
  }

  if (f.error) {
    out.push({
      id: 's.error',
      label: f.error.module ? `Ver el error de ${f.error.module}` : 'Ver el último error',
      reason: clip(f.error.message, 70),
      glyph: 'system',
      weight: 90,
      tone: 'attention',
      action: { kind: 'panel', panel: 'system' },
    });
  }

  const failed = c.recentFailures[0];
  if (failed) {
    out.push({
      id: 's.failed',
      label: `Reintentar “${clip(failed.label, 40)}”`,
      reason: failed.message ? `Falló: ${clip(failed.message, 60)}` : 'Terminó con error hace poco',
      glyph: 'spark',
      weight: 80,
      tone: 'attention',
      action: { kind: 'ask', text: `Reintentá la tarea “${failed.label}”` },
    });
  }

  const running = tasks.filter((t) => t.state !== 'awaiting_approval' && t.state !== 'waiting_input');
  if (running.length > 0 && !isOpen('tasks')) {
    const withProgress = running.find((t) => typeof t.fraction === 'number');
    out.push({
      id: 's.tasks',
      label: running.length === 1 ? `Seguir “${clip(running[0]!.label, 40)}”` : `Seguir ${running.length} tareas en curso`,
      reason: withProgress
        ? running.length === 1
          ? `${Math.round(withProgress.fraction! * 100)} % hecho · en curso`
          : `${Math.round(withProgress.fraction! * 100)} % en “${clip(withProgress.label, 40)}”`
        : 'En curso ahora',
      glyph: 'tasks',
      weight: 70,
      tone: 'info',
      action: { kind: 'panel', panel: 'tasks' },
    });
  }

  // Carga alta: solo con métricas frescas (menos de 10 s).
  const fresh = c.now - c.metrics.at < 10_000;
  if (fresh && !isOpen('system')) {
    const hot: string[] = [];
    if (typeof c.metrics.cpu === 'number' && c.metrics.cpu >= 85) hot.push(`CPU ${Math.round(c.metrics.cpu)} %`);
    if (typeof c.metrics.gpu === 'number' && c.metrics.gpu >= 90) hot.push(`GPU ${Math.round(c.metrics.gpu)} %`);
    if (typeof c.metrics.ramPct === 'number' && c.metrics.ramPct >= 88) hot.push(`RAM ${Math.round(c.metrics.ramPct)} %`);
    if (c.metrics.hottest && c.metrics.hottest.c >= 80) hot.push(`${c.metrics.hottest.name} ${Math.round(c.metrics.hottest.c)} °C`);
    if (hot.length) out.push({ id: 's.load', label: 'Ver qué está exigiendo la PC', reason: hot.join(' · '), glyph: 'system', weight: 65, tone: 'attention', action: { kind: 'panel', panel: 'system' } });
  }

  // Conversación reciente que no está a la vista.
  if (!isOpen('conversation') && Number.isFinite(c.chat.lastAt) && c.now - c.chat.lastAt < 20 * MIN) {
    out.push({
      id: 's.chat',
      label: c.chat.streaming ? 'Ver la respuesta completa' : 'Retomar la conversación',
      reason: c.chat.lastUserText ? `Último pedido: “${clip(c.chat.lastUserText, 50)}”` : `Hace ${ago(c.now - c.chat.lastAt)}`,
      glyph: 'chat',
      weight: c.chat.streaming ? 60 : 45,
      tone: 'info',
      action: { kind: 'conversation' },
    });
  }

  // Momento del día (solo cuando no hay nada urgente que mostrar).
  const urgent = out.some((s) => s.tone === 'attention');
  if (!urgent && f.connected !== false) {
    if (c.hour >= 6 && c.hour < 11) {
      out.push({ id: 's.morning', label: 'Pedir el resumen de hoy', reason: 'Buen momento para arrancar el día', glyph: 'spark', weight: 30, tone: 'calm', action: { kind: 'ask', text: '¿Qué tengo hoy?' } });
    } else if (c.hour >= 18 && c.hour < 23) {
      out.push({ id: 's.evening', label: 'Pedir el resumen del día', reason: 'Lo que se hizo y lo que quedó pendiente', glyph: 'spark', weight: 25, tone: 'calm', action: { kind: 'ask', text: 'Resumime lo que hicimos hoy y lo pendiente' } });
    }
    if ((c.hour >= 23 || c.hour < 6) && c.captions) {
      out.push({ id: 's.night', label: 'Pasar a modo oculto', reason: 'Es tarde: subtítulos apagados, el núcleo sigue igual', glyph: 'panel', weight: 28, tone: 'calm', action: { kind: 'captions', on: false } });
    }
  }

  if (!c.captions && urgent) {
    out.push({ id: 's.captions', label: 'Mostrar subtítulos', reason: 'Estás en modo oculto y hay algo que mirar', glyph: 'panel', weight: 20, tone: 'info', action: { kind: 'captions', on: true } });
  }

  out.sort((a, b) => b.weight - a.weight);
  return out.slice(0, MAX_SUGGESTIONS);
}

function clip(s: string, n: number): string {
  const t = s.replace(/\s+/g, ' ').trim();
  return t.length <= n ? t : `${t.slice(0, n - 1)}…`;
}

export function ago(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return `${s} s`;
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  return `${h} h ${m % 60} min`;
}
