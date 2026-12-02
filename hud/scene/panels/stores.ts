/**
 * Datos reales que muestran los paneles. Cada store solo guarda lo que llegó por
 * el bus: si no hay dato, el panel lo dice ("sin datos"), nunca rellena.
 */
import type { AnyHudEvent } from '../contracts/events';
import type { SystemMetrics, Task, TaskOutcome } from '@jarvis/contracts';
import type { PanelKind } from './layout';

export interface ChatLine {
  id: string;
  role: 'user' | 'assistant' | 'system';
  text: string;
  final: boolean;
  at: number;
}

const MAX_LINES = 60;

export class ConversationStore {
  lines: ChatLine[] = [];
  /** -Infinity = nunca hubo mensajes. */
  lastAt = -Infinity;
  version = 0;

  apply(ev: AnyHudEvent): boolean {
    if (ev.type === 'conversation.message') {
      const p = ev.payload;
      this.upsert({ id: p.message_id, role: p.role, text: p.text, final: p.final ?? true, at: ev.ts });
      return true;
    }
    if (ev.type === 'conversation.delta') {
      const p = ev.payload;
      const cur = this.lines.find((l) => l.id === p.message_id);
      this.upsert({ id: p.message_id, role: 'assistant', text: (cur?.text ?? '') + p.text, final: false, at: ev.ts });
      return true;
    }
    return false;
  }

  private upsert(l: ChatLine): void {
    const i = this.lines.findIndex((x) => x.id === l.id);
    if (i >= 0) this.lines[i] = l;
    else this.lines.push(l);
    if (this.lines.length > MAX_LINES) this.lines.splice(0, this.lines.length - MAX_LINES);
    this.lastAt = l.at;
    this.version++;
  }
}

export class MetricsStore {
  latest: SystemMetrics | null = null;
  at = 0;
  /** Historial corto de CPU y GPU para las curvas (solo valores recibidos). */
  cpu: number[] = [];
  gpu: number[] = [];
  version = 0;

  apply(ev: AnyHudEvent): boolean {
    if (ev.type !== 'system.metrics') return false;
    this.latest = ev.payload;
    this.at = ev.ts;
    if (typeof ev.payload.cpu_pct === 'number') push(this.cpu, ev.payload.cpu_pct);
    if (typeof ev.payload.gpu_pct === 'number') push(this.gpu, ev.payload.gpu_pct);
    this.version++;
    return true;
  }
}

export interface TaskLogLine {
  level: 'debug' | 'info' | 'warning' | 'error';
  message: string;
  at: number;
}

export interface TaskCardData {
  task: Task;
  /** Primer evento visto (ts del bus). */
  seenAt: number;
  updatedAt: number;
  /** Últimas líneas de bitácora del kernel (sin debug). */
  logs: TaskLogLine[];
  outcome?: TaskOutcome;
  endedAt?: number;
}

const MAX_LOGS = 4;
const MAX_DONE = 6;

/**
 * Tablero de tareas con el detalle completo del contrato (progress_text, dueño,
 * cancelable, error, bitácora) y las últimas terminadas con su resultado.
 */
export class TaskBoard {
  active = new Map<string, TaskCardData>();
  done: TaskCardData[] = [];
  version = 0;
  /** Logs que llegaron antes que su task.start (se adjuntan al aparecer). */
  private orphanLogs = new Map<string, TaskLogLine[]>();

  apply(ev: AnyHudEvent): boolean {
    if (ev.type === 'task.start' || ev.type === 'task.progress') {
      const t = ev.payload.task;
      const cur = this.active.get(t.id);
      const logs = cur?.logs ?? this.orphanLogs.get(t.id) ?? [];
      this.orphanLogs.delete(t.id);
      this.active.set(t.id, { task: t, seenAt: cur?.seenAt ?? ev.ts, updatedAt: ev.ts, logs });
      this.version++;
      return true;
    }
    if (ev.type === 'task.end') {
      const t = ev.payload.task;
      const cur = this.active.get(t.id);
      this.active.delete(t.id);
      this.done.unshift({ task: t, seenAt: cur?.seenAt ?? ev.ts, updatedAt: ev.ts, logs: cur?.logs ?? [], outcome: ev.payload.outcome, endedAt: ev.ts });
      if (this.done.length > MAX_DONE) this.done.length = MAX_DONE;
      this.version++;
      return true;
    }
    if (ev.type === 'task.log') {
      const p = ev.payload;
      if (p.level === 'debug') return false;
      const line: TaskLogLine = { level: p.level, message: p.message, at: ev.ts };
      const cur = this.active.get(p.task_id);
      const list = cur ? cur.logs : (this.orphanLogs.get(p.task_id) ?? []);
      list.push(line);
      if (list.length > MAX_LOGS) list.splice(0, list.length - MAX_LOGS);
      if (!cur) {
        this.orphanLogs.set(p.task_id, list);
        if (this.orphanLogs.size > 32) this.orphanLogs.delete(this.orphanLogs.keys().next().value!);
      }
      this.version++;
      return true;
    }
    return false;
  }
}

function push(a: number[], v: number, max = 90): void {
  a.push(v);
  if (a.length > max) a.shift();
}

/**
 * Qué paneles se abren solos. Regla: solo por actividad real y discretos; el usuario
 * puede fijar o cerrar cualquiera (`pin`/`dismiss`) y eso manda.
 */
export class PanelPolicy {
  private pinned = new Set<PanelKind>();
  private dismissedAt = new Map<PanelKind, number>();
  constructor(private readonly idleCloseMs = { tasks: 5_000 }) {}

  /** Modo oculto: sin subtítulos (el núcleo sigue mostrando el estado real). */
  captions = true;

  private minimizedSet = new Set<PanelKind>();

  pin(k: PanelKind): void {
    this.pinned.add(k);
    this.dismissedAt.delete(k);
    this.minimizedSet.delete(k);
  }

  /** Minimizar: el panel sigue "abierto" pero vive como pestaña en el dock. */
  minimize(k: PanelKind): void {
    this.minimizedSet.add(k);
  }

  restore(k: PanelKind): void {
    this.minimizedSet.delete(k);
  }

  isMinimized(k: PanelKind): boolean {
    return this.minimizedSet.has(k);
  }

  dismiss(k: PanelKind, now: number): void {
    this.pinned.delete(k);
    this.minimizedSet.delete(k);
    this.dismissedAt.set(k, now);
  }

  toggle(k: PanelKind, now: number, open: readonly PanelKind[]): void {
    if (this.minimizedSet.has(k)) this.restore(k);
    else if (open.includes(k)) this.dismiss(k, now);
    else this.pin(k);
  }

  /** Lista ordenada de paneles visibles. */
  open(now: number, s: { chatLastAt: number; activeTasks: number; tasksLastAt: number }): PanelKind[] {
    const out: PanelKind[] = [];
    const recent = (k: PanelKind, at: number, ms: number) => Number.isFinite(at) && at > (this.dismissedAt.get(k) ?? -Infinity) && now - at < ms;
    // La conversación va como subtítulos bajo el núcleo (pedido de ale); el panel
    // completo solo si ale lo pide o cuando escribe.
    if (this.pinned.has('conversation')) out.push('conversation');
    if (this.pinned.has('tasks') || (s.activeTasks > 0 && Number.isFinite(s.tasksLastAt) && s.tasksLastAt > (this.dismissedAt.get('tasks') ?? -Infinity)) || recent('tasks', s.tasksLastAt, this.idleCloseMs.tasks)) out.push('tasks');
    for (const k of ['system', 'commands', 'settings', 'scene'] as const) if (this.pinned.has(k)) out.push(k);
    return out;
  }
}

/**
 * Datos ambientales del tablero (clima, red, agenda, pendientes, música, avisos).
 *
 * Clima, red, agenda y música todavía no tienen evento en el contrato (pedidos a
 * hilo 1: ambient.weather, system.network, agenda.snapshot, media.*); se aceptan
 * por nombre cuando lleguen y, mientras tanto, cada widget dice "sin fuente".
 * Los avisos salen de eventos reales que ya existen.
 */
export class AmbientStore {
  weather: import('./Dashboard').DashWeather | null = null;
  network: { downBps: number | null; upBps: number | null; pingMs?: number | undefined; at: number } | null = null;
  downSeries: number[] = [];
  events: import('./Dashboard').DashEvent[] | null = null;
  todos: import('./Dashboard').DashTodo[] | null = null;
  media: (import('./Dashboard').DashMedia & { at: number }) | null = null;
  notices: import('./Dashboard').DashNotice[] = [];
  /** Avisos que ale cerró en el HUD (no vuelven si llegan repetidos). */
  private readonly dismissed = new Set<string>();
  version = 0;

  apply(ev: AnyHudEvent): boolean {
    const e = ev as unknown as { type: string; ts: number; id: string; payload: Record<string, any> };
    const p = e.payload ?? {};
    const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
    switch (e.type) {
      case 'ambient.weather':
        if (typeof p.place === 'string' && num(p.temp_c) && ['clear', 'clouds', 'rain', 'storm', 'snow', 'fog'].includes(p.condition)) {
          this.weather = {
            place: p.place, tempC: p.temp_c, condition: p.condition, highC: num(p.high_c) ? p.high_c : undefined, lowC: num(p.low_c) ? p.low_c : undefined,
            at: num(p.updated_at) ? p.updated_at : e.ts, source: typeof p.source === 'string' ? p.source : undefined,
          };
          break;
        }
        return false;
      case 'system.network':
        // El puente puede no tener alguna de las dos medidas (null): se muestra lo que hay.
        if (num(p.down_bps) || num(p.up_bps)) {
          this.network = { downBps: num(p.down_bps) ? p.down_bps : null, upBps: num(p.up_bps) ? p.up_bps : null, pingMs: num(p.ping_ms) ? p.ping_ms : undefined, at: e.ts };
          if (num(p.down_bps)) push(this.downSeries, p.down_bps, 60);
          break;
        }
        return false;
      case 'agenda.snapshot':
        this.agenda(p);
        break;
      case 'notify.post':
        if (typeof p.id !== 'string' || this.dismissed.has(p.id)) return false;
        this.notices = this.notices.filter((n) => n.id !== p.id);
        this.notice({
          id: p.id, title: String(p.title ?? ''), body: typeof p.body === 'string' ? p.body : undefined, source: String(p.source ?? 'JARVIS'),
          tone: p.priority === 'high' ? 'attention' : 'info', at: num(p.at) ? p.at : e.ts, dismissable: true,
        });
        break;
      case 'notify.dismiss':
        if (!this.dismiss(String(p.id))) return false;
        break;
      case 'media.now_playing':
        if (typeof p.app === 'string') {
          const same = this.media && this.media.app === p.app && this.media.title === (p.title ?? undefined);
          this.media = {
            app: p.app, title: p.title ?? undefined, artist: p.artist ?? undefined, playing: p.playing === true,
            positionS: num(p.position_s) ? p.position_s : undefined, durationS: num(p.duration_s) ? p.duration_s : undefined,
            bands: same && p.playing === true ? (this.media?.bands ?? []) : [], at: e.ts,
          };
        }
        else this.media = null;
        break;
      case 'media.spectrum':
        if (this.media && Array.isArray(p.bands)) this.media.bands = p.bands.map((b: unknown) => (num(b) ? Math.min(1, Math.max(0, b)) : 0));
        return true; // no cambia la versión: se dibuja por cuadro
      case 'presence.proactive':
        this.notice({ id: e.id, title: String(p.text ?? ''), source: 'JARVIS', tone: num(p.urgency) && p.urgency >= 0.7 ? 'attention' : 'info', at: e.ts });
        break;
      case 'confirm.request':
        this.notice({ id: e.id, title: `Espera tu OK: ${p.action}`, body: `Riesgo ${p.risk}`, source: 'Permisos', tone: 'attention', at: e.ts });
        break;
      case 'error':
        this.notice({ id: e.id, title: String(p.message ?? 'Error'), body: p.module ? `Módulo ${p.module}` : undefined, source: 'Sistema', tone: 'error', at: e.ts });
        break;
      case 'task.end': {
        const t = p.task ?? {};
        const ok = p.outcome === 'completed';
        if (p.outcome === 'cancelled') return false;
        this.notice({ id: e.id, title: `${ok ? 'Terminó' : 'Falló'}: ${t.label ?? ''}`, body: ok ? undefined : t.error?.message, source: 'Tareas', tone: ok ? 'ok' : 'error', at: e.ts });
        break;
      }
      default:
        return false;
    }
    this.version++;
    return true;
  }

  /** Respuesta de agenda.* o evento agenda.snapshot (mismo formato). */
  agenda(p: Record<string, any>): void {
    const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
    if (Array.isArray(p.events))
      this.events = p.events
        .filter((x: any) => typeof x?.title === 'string' && num(x?.start))
        .map((x: any) => ({ id: String(x.id), title: x.title, start: x.start, end: num(x.end) ? x.end : undefined, location: typeof x.location === 'string' ? x.location : undefined }))
        .sort((a: { start: number }, b: { start: number }) => a.start - b.start);
    if (Array.isArray(p.todos)) this.todos = p.todos.filter((x: any) => typeof x?.text === 'string').map((x: any) => ({ id: String(x.id), text: x.text, due: num(x.due) ? x.due : undefined, done: x.done === true }));
    this.version++;
  }

  /** Saca un aviso (lo cerró ale o el núcleo avisó que ya no aplica). */
  dismiss(id: string): boolean {
    this.dismissed.add(id);
    if (this.dismissed.size > 200) this.dismissed.delete(this.dismissed.values().next().value!);
    const before = this.notices.length;
    this.notices = this.notices.filter((n) => n.id !== id);
    if (this.notices.length === before) return false;
    this.version++;
    return true;
  }

  private notice(n: import('./Dashboard').DashNotice): void {
    if (!n.title) return;
    this.notices.unshift(n);
    if (this.notices.length > 12) this.notices.length = 12;
  }
}
