/**
 * Eventos que consume el HUD: contrato v1 oficial (`@jarvis/contracts`, dueño:
 * hilo de arquitectura) más tres señales locales del propio HUD.
 *
 * Este módulo es el único punto de adaptación entre el bus y la escena:
 *  - valida el sobre y que el emisor esté autorizado para ese tipo
 *    (`EVENT_EMITTERS`): el HUD nunca muestra actividad que no venga de su
 *    fuente real;
 *  - traduce los monitores del contrato (snake_case) al tipo interno del layout.
 *
 * Los payloads se validan en profundidad en el núcleo (pydantic) antes de salir
 * al bus; acá se revisan los campos que la escena usa para dibujar, y nunca se
 * "reparan" datos.
 */
import {
  CONTRACT_VERSION,
  EVENT_EMITTERS,
  type Display,
  type EventPayloads,
  type SourceName,
} from '@jarvis/contracts';

export type { Task, TaskOutcome, TaskState, ModuleState, Risk } from '@jarvis/contracts';

/** Señales que nacen dentro del HUD (proceso principal o ventanas), nunca del bus. */
export interface LocalHudPayloads {
  /** Estado de la conexión del proceso principal con el gateway local. */
  'hud.connection': { connected: boolean };
  /** El usuario se acercó al núcleo (puntero). Señal, no inferencia emocional. */
  'hud.pointer': { displayId: string; x: number; y: number };
  /**
   * Monitores según el propio sistema de ventanas (Electron `screen`). Es un hecho
   * local y real: permite dibujar aunque el puente .NET todavía no esté corriendo,
   * sin hacerse pasar por él (el puente sigue siendo la fuente de bridge.displays).
   */
  'hud.displays': { displays: DisplayInfo[] };
  /** El usuario descartó el error visible. Cancelar tareas es un pedido al kernel (task.cancel). */
  'hud.cancel': Record<string, never>;
}

export type HudEventPayloads = EventPayloads & LocalHudPayloads;
export type HudEventType = keyof HudEventPayloads;
export type LocalHudEventType = keyof LocalHudPayloads;

export interface HudEvent<T extends HudEventType = HudEventType> {
  v: typeof CONTRACT_VERSION;
  id: string;
  kind: 'event';
  type: T;
  ts: number;
  source: SourceName;
  corr?: string | null;
  task_id?: string | null;
  payload: HudEventPayloads[T];
}

export type AnyHudEvent = { [K in HudEventType]: HudEvent<K> }[HudEventType];

/** Monitor en el formato interno del layout (píxeles físicos del escritorio virtual). */
export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface DisplayInfo {
  id: string;
  bounds: Rect;
  /** Factor de escala de Windows (1 = 100 %). */
  scaleFactor: number;
  /** Frecuencia real del monitor; cada ventana dibuja a la suya. */
  refreshHz: number;
  primary: boolean;
}

export function toDisplayInfo(d: Display): DisplayInfo {
  return { id: d.id, bounds: { ...d.bounds }, scaleFactor: d.scale_factor, refreshHz: d.refresh_hz, primary: d.primary };
}

const LOCAL_TYPES: readonly LocalHudEventType[] = ['hud.connection', 'hud.pointer', 'hud.displays', 'hud.cancel'];
const SOURCES: readonly SourceName[] = ['core', 'kernel', 'voice', 'bridge', 'hud', 'agent'];

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const isStr = (v: unknown): v is string => typeof v === 'string';
const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const isBool = (v: unknown): v is boolean => typeof v === 'boolean';
const optStr = (v: unknown) => v === undefined || v === null || isStr(v);

function isRect(v: unknown): boolean {
  return isObj(v) && isNum(v.x) && isNum(v.y) && isNum(v.width) && isNum(v.height) && v.width >= 0 && v.height >= 0;
}
function isDisplay(v: unknown): boolean {
  return isObj(v) && isStr(v.id) && isRect(v.bounds) && isNum(v.scale_factor) && v.scale_factor > 0 && isNum(v.refresh_hz) && v.refresh_hz > 0 && isBool(v.primary);
}
function isLocalDisplay(v: unknown): boolean {
  return isObj(v) && isStr(v.id) && isRect(v.bounds) && isNum(v.scaleFactor) && v.scaleFactor > 0 && isNum(v.refreshHz) && v.refreshHz > 0 && isBool(v.primary);
}
function isTask(v: unknown): boolean {
  return (
    isObj(v) && isStr(v.id) && isStr(v.kind) && isStr(v.label) && isStr(v.state) && isNum(v.created_at) &&
    (v.progress === undefined || v.progress === null || (isNum(v.progress) && v.progress >= 0 && v.progress <= 1))
  );
}
const level = (p: Record<string, unknown>) => isNum(p.rms) && p.rms >= 0 && p.rms <= 1;
const scene = (p: Record<string, unknown>) => isStr(p.scene_id) && optStr(p.layer_id) && optStr(p.renderer_id);

type Validator = (p: Record<string, unknown>) => boolean;
const optNum = (v: unknown) => v === undefined || v === null || isNum(v);
const optStrN = (v: unknown) => v === undefined || v === null || isStr(v);
const WX = ['clear', 'clouds', 'rain', 'storm', 'snow', 'fog'];
/** Validación de los campos que la escena usa. Los tipos que el HUD no dibuja pasan con el sobre validado. */
const VALIDATORS: Partial<Record<HudEventType, Validator>> = {
  'module.status': (p) => isStr(p.module) && isStr(p.status),
  'kernel.ready': (p) => Array.isArray(p.modules),
  'voice.input.level': level,
  'tts.level': level,
  'llm.request.start': (p) => isStr(p.request_id),
  'llm.request.end': (p) => isStr(p.request_id) && isBool(p.ok),
  'task.start': (p) => isTask(p.task),
  'task.progress': (p) => isTask(p.task),
  'task.end': (p) => isTask(p.task) && (p.outcome === 'completed' || p.outcome === 'failed' || p.outcome === 'cancelled'),
  'system.network': (p) => optNum(p.down_bps) && optNum(p.up_bps) && optNum(p.ping_ms),
  'media.now_playing': (p) => isStr(p.app) && isBool(p.playing) && optStrN(p.title) && optStrN(p.artist) && optNum(p.position_s) && optNum(p.duration_s),
  'media.spectrum': (p) => Array.isArray(p.bands) && p.bands.length === 16 && p.bands.every((b) => isNum(b) && b >= 0 && b <= 1),
  'ambient.weather': (p) => isStr(p.place) && isNum(p.temp_c) && WX.includes(p.condition as string) && optNum(p.high_c) && optNum(p.low_c) && isNum(p.updated_at) && isStr(p.source),
  'agenda.snapshot': (p) => Array.isArray(p.events) && Array.isArray(p.todos) &&
    p.events.every((e) => isObj(e) && isStr(e.id) && isStr(e.title) && isNum(e.start) && optNum(e.end) && optStrN(e.location)) &&
    p.todos.every((t) => isObj(t) && isStr(t.id) && isStr(t.text) && optNum(t.due) && (t.done === undefined || isBool(t.done))),
  'notify.post': (p) => isStr(p.id) && isStr(p.title) && optStrN(p.body) && isStr(p.source) && isNum(p.at) && (p.priority === undefined || p.priority === 'low' || p.priority === 'normal' || p.priority === 'high'),
  'notify.dismiss': (p) => isStr(p.id),
  'task.log': (p) => isStr(p.task_id) && isStr(p.message) && (p.level === 'debug' || p.level === 'info' || p.level === 'warning' || p.level === 'error'),
  'agent.start': (p) => isStr(p.agent_id) && isStr(p.label),
  'agent.end': (p) => isStr(p.agent_id) && isStr(p.outcome),
  'confirm.request': (p) => isStr(p.request_id) && isStr(p.action) && isStr(p.risk),
  'confirm.resolve': (p) => isStr(p.request_id) && isStr(p.decision),
  'tts.start': (p) => isStr(p.utterance_id),
  'tts.end': (p) => isStr(p.utterance_id),
  error: (p) => isStr(p.code) && isStr(p.message),
  'bridge.displays': (p) => Array.isArray(p.displays) && p.displays.length > 0 && p.displays.every(isDisplay),
  'bridge.fullscreen': (p) => isBool(p.active) && optStr(p.display_id),
  'hud.ready': (p) => Array.isArray(p.displays) && (p.renderer === 'webgpu' || p.renderer === 'webgl2'),
  'scene.started': scene,
  'layer.loading': scene,
  'layer.ready': scene,
  'focus.changed': scene,
  'scene.ready': scene,
  'scene.cancelled': scene,
  'hud.connection': (p) => isBool(p.connected),
  'hud.pointer': (p) => isStr(p.displayId) && isNum(p.x) && isNum(p.y),
  'hud.displays': (p) => Array.isArray(p.displays) && p.displays.length > 0 && p.displays.every(isLocalDisplay),
};

export class HudEventError extends Error {
  constructor(message: string, readonly raw: unknown) {
    super(message);
    this.name = 'HudEventError';
  }
}

function allowedSources(type: string): readonly string[] | null {
  if ((LOCAL_TYPES as readonly string[]).includes(type)) return ['hud'];
  const e = (EVENT_EMITTERS as Record<string, readonly string[]>)[type];
  return e ?? null;
}

/**
 * Valida un evento del bus o del propio HUD. Lanza `HudEventError` si no cumple
 * el contrato (incluye un emisor no autorizado para el tipo).
 */
export function parseHudEvent(raw: unknown): AnyHudEvent {
  if (!isObj(raw)) throw new HudEventError('evento no es un objeto', raw);
  if (raw.v !== CONTRACT_VERSION) throw new HudEventError(`versión no soportada: ${String(raw.v)}`, raw);
  if (raw.kind !== 'event') throw new HudEventError(`kind no es event: ${String(raw.kind)}`, raw);
  if (!isStr(raw.type)) throw new HudEventError('type inválido', raw);
  const allowed = allowedSources(raw.type);
  if (!allowed) throw new HudEventError(`tipo desconocido: ${raw.type}`, raw);
  if (!isStr(raw.id) || raw.id.length === 0) throw new HudEventError('id inválido', raw);
  if (!isNum(raw.ts)) throw new HudEventError('ts inválido', raw);
  if (!isStr(raw.source) || !SOURCES.includes(raw.source as SourceName)) throw new HudEventError('source inválido', raw);
  if (!allowed.includes(raw.source)) throw new HudEventError(`${raw.source} no puede emitir ${raw.type}`, raw);
  if (!optStr(raw.corr) || !optStr(raw.task_id)) throw new HudEventError('corr/task_id inválido', raw);
  const payload = raw.payload ?? {};
  if (!isObj(payload)) throw new HudEventError('payload no es un objeto', raw);
  const validate = VALIDATORS[raw.type as HudEventType];
  if (validate && !validate(payload)) throw new HudEventError(`payload inválido para ${raw.type}`, raw);
  const out: Record<string, unknown> = { v: CONTRACT_VERSION, id: raw.id, kind: 'event', type: raw.type, ts: raw.ts, source: raw.source, payload };
  if (isStr(raw.corr)) out.corr = raw.corr;
  if (isStr(raw.task_id)) out.task_id = raw.task_id;
  return out as unknown as AnyHudEvent;
}

/** Construye un evento tipado (tests, simulador y señales locales del HUD). */
export function hudEvent<T extends HudEventType>(type: T, payload: HudEventPayloads[T], source: SourceName, ts: number = Date.now()): HudEvent<T> {
  return { v: CONTRACT_VERSION, id: newId(), kind: 'event', type, ts, source, payload };
}

let fallbackCounter = 0;
function newId(): string {
  const c = (globalThis as { crypto?: { randomUUID?: () => string } }).crypto;
  if (c?.randomUUID) return c.randomUUID();
  fallbackCounter += 1;
  return `hud-${Date.now().toString(36)}-${fallbackCounter}`;
}
