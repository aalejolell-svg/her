/**
 * Estado del núcleo derivado de hechos reales.
 *
 * En lugar de una tabla de transiciones que podría desincronizarse del sistema,
 * el núcleo guarda HECHOS (qué pedidos al modelo están abiertos, qué tareas y
 * agentes corren, si hay una confirmación pendiente, si la voz está sonando...)
 * y la ACTIVIDAD visible se deriva de ellos con una prioridad fija. Así es
 * imposible mostrar "analizando" si no hay ninguna tarea de análisis abierta.
 *
 * Los únicos intervalos con duración propia son visuales y posteriores a un
 * evento real: el asentamiento de "finalización" tras terminar el trabajo, la
 * atención tras un movimiento del puntero y la visibilidad de un error recuperable.
 */
import type { AnyHudEvent, ModuleState, Task, TaskOutcome, TaskState } from '../contracts/events';

/** Clase visual de una tarea según su tipo (el contrato deja `kind` abierto: research, execute, system.selftest...). */
export type TaskClass = 'analysis' | 'plan' | 'execute';

export function classifyTask(kind: string): TaskClass {
  const k = kind.toLowerCase();
  if (/^(execute|exec|action|tool|app|system|window|file)/.test(k)) return 'execute';
  if (/^(plan)/.test(k)) return 'plan';
  return 'analysis';
}

export type CoreActivity =
  | 'booting' // Arranque
  | 'idle' // Reposo
  | 'attention' // Atención
  | 'listening' // Escucha
  | 'offline' // Sin conexión con el runtime local
  | 'processing' // Procesamiento (pedido al modelo abierto)
  | 'planning' // Planificación (tarea de plan abierta)
  | 'analyzing' // Análisis (tareas de investigación/análisis o agentes)
  | 'speaking' // Conversación (voz de JARVIS sonando)
  | 'executing' // Ejecución (herramienta o acción)
  | 'waiting' // Espera de confirmación del usuario
  | 'error' // Error
  | 'completing'; // Finalización

export const ACTIVITY_LABEL_ES: Record<CoreActivity, string> = {
  booting: 'Arranque',
  idle: 'Reposo',
  attention: 'Atención',
  listening: 'Escucha',
  offline: 'Sin conexión',
  processing: 'Procesamiento',
  planning: 'Planificación',
  analyzing: 'Análisis',
  speaking: 'Conversación',
  executing: 'Ejecución',
  waiting: 'Espera',
  error: 'Error',
  completing: 'Finalización',
};

export interface CoreTiming {
  /** Cuánto dura el asentamiento visual tras terminar trabajo real. */
  completingMs: number;
  /** Cuánto dura la atención tras una señal del puntero. */
  attentionMs: number;
  /** Cuánto se muestra un error recuperable. */
  recoverableErrorMs: number;
}

export const DEFAULT_TIMING: CoreTiming = {
  completingMs: 900,
  attentionMs: 2500,
  recoverableErrorMs: 4000,
};

export interface ActiveTask {
  taskId: string;
  kind: string;
  cls: TaskClass;
  label: string;
  state: TaskState;
  startedAt: number;
  /** Solo si el kernel lo informó; el HUD nunca lo estima. */
  fraction?: number;
}

const TERMINAL: readonly TaskState[] = ['completed', 'failed', 'cancelled'];

function toActive(t: Task, now: number, prev?: ActiveTask): ActiveTask {
  const a: ActiveTask = { taskId: t.id, kind: t.kind, cls: classifyTask(t.kind), label: t.label, state: t.state, startedAt: prev?.startedAt ?? now };
  if (typeof t.progress === 'number') a.fraction = t.progress;
  return a;
}

export interface ActiveAgent {
  agentId: string;
  label: string;
  startedAt: number;
}

export interface CoreError {
  code: string;
  message: string;
  module?: string;
  recoverable: boolean;
  at: number;
}

export interface CoreFacts {
  kernelReady: boolean;
  /** Conexión con el gateway local; null = todavía no se intentó. */
  connected: boolean | null;
  modules: Record<string, { status: ModuleState; detail?: string; at: number }>;
  listening: boolean;
  /** Nivel del micrófono 0..1 (último valor real recibido). */
  inputLevel: number;
  /** Nivel de la voz de JARVIS 0..1 (tts.level del módulo de voz). */
  outputLevel: number;
  llmPending: Record<string, number>;
  tasks: Record<string, ActiveTask>;
  agents: Record<string, ActiveAgent>;
  confirmations: Record<string, { summary: string; risk: string; at: number }>;
  speaking: string | null;
  error: CoreError | null;
  completingUntil: number;
  attentionUntil: number;
  /** Último resultado de trabajo terminado (para el destello de finalización). */
  lastOutcome: TaskOutcome | null;
  /** Ts del último evento aplicado (monótono). */
  now: number;
}

export function initialFacts(now = 0): CoreFacts {
  return {
    kernelReady: false,
    connected: null,
    modules: {},
    listening: false,
    inputLevel: 0,
    outputLevel: 0,
    llmPending: {},
    tasks: {},
    agents: {},
    confirmations: {},
    speaking: null,
    error: null,
    completingUntil: 0,
    attentionUntil: 0,
    lastOutcome: null,
    now,
  };
}

function isBusy(f: CoreFacts): boolean {
  return (
    f.listening ||
    f.speaking !== null ||
    Object.keys(f.llmPending).length > 0 ||
    Object.keys(f.tasks).length > 0 ||
    Object.keys(f.agents).length > 0 ||
    Object.keys(f.confirmations).length > 0
  );
}

function without<T>(rec: Record<string, T>, key: string): Record<string, T> {
  if (!(key in rec)) return rec;
  const { [key]: _removed, ...rest } = rec;
  return rest;
}

/**
 * Aplica un evento a los hechos. Puro: no muta la entrada.
 * Los eventos con ts anterior al último aplicado se aceptan, pero el reloj
 * interno no retrocede.
 */
export function applyEvent(facts: CoreFacts, ev: AnyHudEvent, timing: CoreTiming = DEFAULT_TIMING): CoreFacts {
  const now = Math.max(facts.now, ev.ts);
  const wasBusy = isBusy(facts);
  let f: CoreFacts = { ...facts, now };

  switch (ev.type) {
    case 'kernel.ready':
      f.kernelReady = true;
      f.modules = { ...f.modules };
      for (const m of ev.payload.modules) {
        f.modules[m.module] = m.detail ? { status: m.status, detail: m.detail, at: now } : { status: m.status, at: now };
      }
      // Un kernel que vuelve a estar listo deja atrás un error no recuperable previo.
      if (f.error && !f.error.recoverable) f.error = null;
      break;
    case 'module.status': {
      const entry: { status: ModuleState; detail?: string; at: number } = { status: ev.payload.status, at: now };
      if (ev.payload.detail) entry.detail = ev.payload.detail;
      f.modules = { ...f.modules, [ev.payload.module]: entry };
      break;
    }
    case 'voice.wake':
    case 'voice.listen.start':
      f.listening = true;
      break;
    case 'voice.listen.end':
      f.listening = false;
      f.inputLevel = 0;
      break;
    case 'voice.input.level':
      f.inputLevel = ev.payload.rms;
      break;
    case 'tts.level':
      f.outputLevel = ev.payload.rms;
      break;
    case 'llm.request.start':
      f.llmPending = { ...f.llmPending, [ev.payload.request_id]: now };
      break;
    case 'llm.request.end':
      f.llmPending = without(f.llmPending, ev.payload.request_id);
      break;
    case 'task.start':
    case 'task.progress': {
      const t = ev.payload.task;
      if (TERMINAL.includes(t.state)) {
        f.tasks = without(f.tasks, t.id);
      } else {
        f.tasks = { ...f.tasks, [t.id]: toActive(t, now, f.tasks[t.id]) };
      }
      break;
    }
    case 'task.end':
      if (ev.payload.task.id in f.tasks) f.lastOutcome = ev.payload.outcome;
      f.tasks = without(f.tasks, ev.payload.task.id);
      break;
    case 'agent.start':
      f.agents = { ...f.agents, [ev.payload.agent_id]: { agentId: ev.payload.agent_id, label: ev.payload.label, startedAt: now } };
      break;
    case 'agent.end':
      f.agents = without(f.agents, ev.payload.agent_id);
      break;
    case 'confirm.request':
      f.confirmations = { ...f.confirmations, [ev.payload.request_id]: { summary: ev.payload.action, risk: ev.payload.risk, at: now } };
      break;
    case 'confirm.resolve':
      f.confirmations = without(f.confirmations, ev.payload.request_id);
      break;
    case 'tts.start':
      f.speaking = ev.payload.utterance_id;
      // Si JARVIS empieza a hablar, la escucha del turno anterior terminó.
      f.listening = false;
      break;
    case 'tts.end':
      if (f.speaking === ev.payload.utterance_id) {
        f.speaking = null;
        f.outputLevel = 0;
      }
      break;
    case 'error':
      // El contrato no marca recuperabilidad: un error se muestra un tiempo y el estado
      // persistente lo dan module.status (failed) y el panel de diagnóstico.
      f.error = { code: ev.payload.code, message: ev.payload.message, recoverable: true, at: now };
      if (ev.payload.module) f.error.module = ev.payload.module;
      break;
    case 'hud.connection':
      f.connected = ev.payload.connected;
      if (!ev.payload.connected) {
        // Sin conexión no se puede afirmar que algo siga en curso: se vacían los hechos
        // del runtime y el kernel deberá volver a informar su estado al reconectar.
        f.kernelReady = false;
        f.listening = false;
        f.llmPending = {};
        f.tasks = {};
        f.agents = {};
        f.confirmations = {};
        f.speaking = null;
      }
      break;
    case 'hud.pointer':
      f.attentionUntil = now + timing.attentionMs;
      break;
    case 'hud.cancel':
      // Cancelar es un pedido al kernel; el HUD no borra tareas por su cuenta.
      // Sí permite al usuario descartar un error ya mostrado.
      if (f.error) f.error = null;
      break;
    default:
      break;
  }

  if (wasBusy && !isBusy(f)) f.completingUntil = now + timing.completingMs;
  if (isBusy(f)) f.completingUntil = 0;
  return f;
}

/** Avanza el reloj sin eventos (para que expiren los intervalos visuales). */
export function tick(facts: CoreFacts, now: number): CoreFacts {
  return now > facts.now ? { ...facts, now } : facts;
}

/** Actividad visible derivada de los hechos, con prioridad fija. */
export function deriveActivity(f: CoreFacts, timing: CoreTiming = DEFAULT_TIMING): CoreActivity {
  if (f.error && (!f.error.recoverable || f.now < f.error.at + timing.recoverableErrorMs)) return 'error';
  if (f.connected === false) return 'offline';
  if (!f.kernelReady) return 'booting';
  const tasks = Object.values(f.tasks);
  if (Object.keys(f.confirmations).length > 0 || tasks.some((t) => t.state === 'awaiting_approval' || t.state === 'waiting_input')) return 'waiting';
  if (f.listening) return 'listening';
  if (f.speaking !== null) return 'speaking';
  const live = tasks.filter((t) => t.state !== 'paused');
  if (live.some((t) => t.state === 'planning' || t.cls === 'plan') && !live.some((t) => t.state === 'running')) return 'planning';
  if (live.some((t) => t.state === 'running' && t.cls === 'execute')) return 'executing';
  if (live.some((t) => t.cls === 'analysis' || t.cls === 'execute') || Object.keys(f.agents).length > 0) return 'analyzing';
  if (live.some((t) => t.state === 'received' || t.state === 'interpreting')) return 'processing';
  if (Object.keys(f.llmPending).length > 0) return 'processing';
  if (f.now < f.completingUntil) return 'completing';
  if (f.now < f.attentionUntil) return 'attention';
  return 'idle';
}

/** Cuántos segmentos activos muestra el anillo de actividad: uno por tarea o agente real. */
export function activeSegments(f: CoreFacts): { id: string; label: string; kind: TaskClass | 'agent'; paused: boolean }[] {
  return [
    ...Object.values(f.tasks).map((t) => ({ id: t.taskId, label: t.label, kind: t.cls, paused: t.state === 'paused' })),
    ...Object.values(f.agents).map((a) => ({ id: a.agentId, label: a.label, kind: 'agent' as const, paused: false })),
  ];
}
