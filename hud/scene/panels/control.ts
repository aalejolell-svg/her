/**
 * Centro de control: biblioteca de comandos (tool.list / tool.try) y Ajustes
 * (policy.list / policy.set, prefs.get / prefs.set, apariencia y accesibilidad).
 *
 * Los datos vienen del núcleo por pedidos con nombre (lista blanca del proceso
 * principal). Nada se inventa: sin núcleo, el panel lo dice; cada error se muestra
 * tal cual lo devolvió el núcleo.
 */
import type { PolicyDecision, PolicyRule, Prefs, ReasoningLevel, Risk, ToolInfo, ToolStatus } from '@jarvis/contracts';

export type RequestResult = { ok: true; result: unknown } | { ok: false; code: string; message: string };
export type Requester = (type: string, payload?: unknown) => Promise<RequestResult>;

export const STATUS_ES: Record<ToolStatus, [string, string]> = {
  available: ['Disponible', '#4FE3B0'],
  partial: ['Parcial', '#FFB547'],
  in_development: ['En desarrollo', '#8A9BFF'],
  unavailable: ['No disponible', '#5B6B80'],
};
export const RISK_ES: Record<Risk, string> = { R0: 'sin riesgo', R1: 'riesgo bajo', R2: 'riesgo medio', R3: 'riesgo alto' };
export const DECISION_ES: Record<PolicyDecision, string> = { allow: 'Permitir', ask: 'Preguntar', deny: 'Prohibir' };
export const REASONING_ES: Record<ReasoningLevel, string> = { low: 'Rápido', medium: 'Equilibrado', high: 'Profundo' };

const ERR_ES: Record<string, string> = {
  not_connected: 'El núcleo de JARVIS no está corriendo.',
  forbidden: 'El HUD no tiene permiso para ese pedido.',
  bad_payload: 'Pedido mal formado.',
  not_implemented: 'El núcleo todavía no implementa esto.',
};
export const errText = (r: { code: string; message: string }) => ERR_ES[r.code] ?? r.message;

/** Busca sin acentos ni mayúsculas en nombre, descripción, categoría y ejemplo. */
export function matchTool(t: ToolInfo, q: string): boolean {
  const n = norm(q);
  if (!n) return true;
  const hay = norm([t.label, t.description, t.category, t.example ?? '', t.id].join(' '));
  return n.split(/\s+/).every((w) => hay.includes(w));
}
export function norm(s: string): string {
  return s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
}

/** Categorías en orden de aparición, con cuántas herramientas tiene cada una. */
export function categories(tools: readonly ToolInfo[]): [string, number][] {
  const m = new Map<string, number>();
  for (const t of tools) m.set(t.category, (m.get(t.category) ?? 0) + 1);
  return [...m.entries()];
}

type Slot<T> = { data: T | null; error: string | null; loading: boolean; at: number };
const slot = <T>(): Slot<T> => ({ data: null, error: null, loading: false, at: -Infinity });
const STALE_MS = 30_000;

export interface TryState {
  state: 'running' | 'ok' | 'error';
  text: string;
  at: number;
}

export interface HerOption { id: string; label: string; full?: string; missing?: boolean }
export interface HerItem {
  key: string; kind: 'device' | 'seg' | 'range' | 'toggle'; label: string; hint?: string;
  value: unknown; options?: HerOption[] | [string, string][]; gone?: boolean; min?: number; max?: number; step?: number; unit?: string;
}
export interface HerSettings { sections: { title: string; items: HerItem[] }[] }

export class ControlStore {
  readonly tools = slot<ToolInfo[]>();
  readonly rules = slot<PolicyRule[]>();
  readonly prefs = slot<Prefs>();
  /** Ajustes propios de Her (audio, voz, personalidad…): secciones que arma her.py. */
  readonly her = slot<HerSettings>();
  readonly tries = new Map<string, TryState>();
  /** Pedido de escritura en curso (regla o preferencia), para no duplicar clics. */
  readonly saving = new Set<string>();
  /** Último resultado de una escritura, para mostrarlo al lado del control. */
  readonly notes = new Map<string, { ok: boolean; text: string }>();
  query = '';
  category = '';
  version = 0;
  private req: Requester | null = null;

  constructor(private readonly now: () => number = Date.now) {}

  setRequester(fn: Requester | null): void {
    this.req = fn;
    this.bump();
  }

  get connected(): boolean {
    return this.req !== null;
  }

  bump(): void {
    this.version++;
  }

  /** Trae lo que el panel necesita si no está o es viejo. */
  ensure(kind: 'commands' | 'settings', force = false): void {
    if (kind === 'commands') void this.load(this.tools, 'tool.list', (r) => (r as { tools?: ToolInfo[] }).tools ?? [], force);
    else {
      void this.load(this.rules, 'policy.list', (r) => (r as { rules?: PolicyRule[] }).rules ?? [], force);
      void this.load(this.prefs, 'prefs.get', (r) => r as Prefs, force);
      void this.load(this.her, 'her.settings', (r) => r as HerSettings, force);
    }
  }

  private async load<T>(s: Slot<T>, type: string, pick: (r: unknown) => T, force: boolean): Promise<void> {
    if (!this.req || s.loading) return;
    if (!force && this.now() - s.at < STALE_MS) return;
    s.loading = true;
    s.at = this.now();
    this.bump();
    const r = await this.req(type, {});
    s.loading = false;
    if (r.ok) {
      s.data = pick(r.result);
      s.error = null;
    } else s.error = errText(r);
    this.bump();
  }

  /** "Probar": pide al núcleo que ejecute el ejemplo de la herramienta. El resultado es el real. */
  async tryTool(id: string): Promise<void> {
    if (!this.req || this.tries.get(id)?.state === 'running') return;
    this.tries.set(id, { state: 'running', text: 'Probando…', at: this.now() });
    this.bump();
    const r = await this.req('tool.try', { tool_id: id });
    if (!r.ok) this.tries.set(id, { state: 'error', text: errText(r), at: this.now() });
    else {
      const res = r.result as { ok?: boolean; summary?: string | null; error?: { message?: string } | null; task_id?: string | null };
      if (res.ok) this.tries.set(id, { state: 'ok', text: res.summary || (res.task_id ? 'En curso: mirá Tareas.' : 'Respondió bien.'), at: this.now() });
      else this.tries.set(id, { state: 'error', text: res.error?.message || res.summary || 'Falló sin detalle.', at: this.now() });
    }
    this.bump();
  }

  async setPolicy(action: string, decision: PolicyDecision): Promise<void> {
    const key = `rule:${action}`;
    if (!this.req || this.saving.has(key)) return;
    this.saving.add(key);
    this.notes.delete(key);
    this.bump();
    const r = await this.req('policy.set', { action_type: action, decision });
    this.saving.delete(key);
    if (r.ok) {
      const rule = r.result as PolicyRule;
      if (this.rules.data) this.rules.data = this.rules.data.map((x) => (x.action_type === action ? { ...x, ...rule } : x));
      this.notes.set(key, { ok: true, text: 'Guardado' });
    } else this.notes.set(key, { ok: false, text: errText(r) });
    this.bump();
  }

  /** Cambia un ajuste de Her; la respuesta trae todas las secciones al día. */
  async setHer(key: string, value: unknown): Promise<void> {
    const k = `her:${key}`;
    if (!this.req || this.saving.has(k)) return;
    this.saving.add(k);
    this.notes.delete(k);
    this.bump();
    const r = await this.req('her.set', { key, value });
    this.saving.delete(k);
    if (r.ok) {
      this.her.data = r.result as HerSettings;
      this.notes.set(k, { ok: true, text: 'Guardado' });
    } else this.notes.set(k, { ok: false, text: errText(r) });
    this.bump();
  }

  /** «Probar» una salida (dice una frase por ahí) o un micrófono (graba 2 s y dice el nivel). */
  async testDevice(kind: 'out' | 'in', id: string): Promise<void> {
    const k = `dev:${kind}:${id}`;
    if (!this.req || this.tries.get(k)?.state === 'running') return;
    this.tries.set(k, { state: 'running', text: kind === 'in' ? 'Escuchando 2 s… hablá' : 'Probando…', at: this.now() });
    this.bump();
    const r = await this.req('audio.test', { kind, id });
    if (!r.ok) this.tries.set(k, { state: 'error', text: errText(r), at: this.now() });
    else {
      const res = r.result as { ok?: boolean; summary?: string; error?: { message?: string } };
      this.tries.set(k, res.ok ? { state: 'ok', text: res.summary ?? 'Listo.', at: this.now() } : { state: 'error', text: res.error?.message ?? 'Falló.', at: this.now() });
    }
    this.bump();
  }

  async setPrefs(change: Prefs, key: keyof Prefs): Promise<void> {
    const k = `pref:${key}`;
    if (!this.req || this.saving.has(k)) return;
    this.saving.add(k);
    this.notes.delete(k);
    this.bump();
    const r = await this.req('prefs.set', change);
    this.saving.delete(k);
    if (r.ok) {
      this.prefs.data = { ...(this.prefs.data ?? {}), ...(r.result as Prefs) };
      this.notes.set(k, { ok: true, text: 'Guardado' });
    } else this.notes.set(k, { ok: false, text: errText(r) });
    this.bump();
  }
}

// ── Apariencia y accesibilidad (por equipo, se aplican al instante) ─────────────────────

export type ThemeId = 'cian' | 'azul' | 'violeta' | 'ambar' | 'hielo';
export interface Appearance {
  theme: ThemeId;
  /** 0..1 cuánto se ve el fondo a través de los paneles. */
  glass: number;
  contrast: boolean;
  /** Escala del texto de paneles (0.9–1.3). */
  scale: number;
  reduceMotion: boolean;
  /** El núcleo late con la música. */
  music: boolean;
}
/** `keep` deshace el corrimiento de color en lo que tiene significado (rojo = prohibido, ámbar = preguntar…). */
export const THEMES: { id: ThemeId; label: string; swatch: string; filter: string; keep: string }[] = [
  { id: 'cian', label: 'Cian', swatch: '#00CFFF', filter: '', keep: '' },
  { id: 'azul', label: 'Azul eléctrico', swatch: '#2F7BFF', filter: 'hue-rotate(22deg) saturate(1.1)', keep: 'saturate(.91) hue-rotate(-22deg)' },
  { id: 'violeta', label: 'Violeta', swatch: '#8A5CFF', filter: 'hue-rotate(68deg) saturate(1.05)', keep: 'saturate(.95) hue-rotate(-68deg)' },
  { id: 'ambar', label: 'Ámbar', swatch: '#FFB547', filter: 'hue-rotate(205deg) saturate(1.2)', keep: 'saturate(.83) hue-rotate(-205deg)' },
  { id: 'hielo', label: 'Hielo', swatch: '#CFEFFF', filter: 'saturate(.35) brightness(1.08)', keep: 'brightness(.93) saturate(2.85)' },
];
export const DEFAULT_APPEARANCE: Appearance = { theme: 'cian', glass: 0.5, contrast: false, scale: 1, reduceMotion: false, music: true };
const APPEARANCE_KEY = 'jv.appearance';

export function cleanAppearance(v: unknown): Appearance {
  const o = (v && typeof v === 'object' ? v : {}) as Partial<Record<keyof Appearance, unknown>>;
  const num = (x: unknown, lo: number, hi: number, d: number) => (typeof x === 'number' && Number.isFinite(x) ? Math.min(hi, Math.max(lo, x)) : d);
  return {
    theme: THEMES.some((t) => t.id === o.theme) ? (o.theme as ThemeId) : DEFAULT_APPEARANCE.theme,
    glass: num(o.glass, 0, 1, DEFAULT_APPEARANCE.glass),
    contrast: o.contrast === true,
    scale: num(o.scale, 0.9, 1.3, 1),
    reduceMotion: o.reduceMotion === true,
    music: o.music !== false,
  };
}
export function loadAppearance(): Appearance {
  try {
    const raw = globalThis.localStorage?.getItem(APPEARANCE_KEY);
    return cleanAppearance(raw ? JSON.parse(raw) : null);
  } catch {
    return { ...DEFAULT_APPEARANCE };
  }
}
export function saveAppearance(a: Appearance): void {
  try {
    globalThis.localStorage?.setItem(APPEARANCE_KEY, JSON.stringify(a));
  } catch {
    /* sin almacenamiento: vale para esta sesión */
  }
}

/** Aplica la apariencia al escenario (filtro de color, vidrio, contraste, escala). */
export function applyAppearance(root: HTMLElement, a: Appearance): void {
  const theme = THEMES.find((t) => t.id === a.theme)!;
  const f = [theme.filter, a.contrast ? 'contrast(1.18) brightness(1.06)' : ''].filter(Boolean).join(' ');
  root.style.filter = f;
  root.style.setProperty('--jv-keep', theme.keep || 'none');
  root.style.setProperty('--jv-glass', (0.95 - a.glass * 0.34).toFixed(3));
  root.style.setProperty('--jv-scale', String(a.scale));
  root.classList.toggle('jv-contrast', a.contrast);
  root.classList.toggle('jv-calm', a.reduceMotion);
}
