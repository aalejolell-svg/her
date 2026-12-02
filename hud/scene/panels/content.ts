/**
 * Contenido de cada panel a partir de datos reales. Todo con `textContent`.
 * Si no hay dato, se dice; nunca se muestra un valor inventado.
 */
import type { ControlStore } from './control';
import { CONTROL_CSS, fillCommands, fillSettings, type ControlUi } from './controlPanels';
import type { CoreFacts } from '../state/coreState';
import type { ConversationStore, MetricsStore, TaskBoard, TaskCardData } from './stores';
import type { PanelChrome } from './PanelHost';
import type { PanelKind } from './layout';

export const CONTENT_CSS = `
.jv-tone { position: absolute; inset: 0; pointer-events: none; z-index: 1;
  background:
    radial-gradient(120% 70% at 50% 115%, rgba(255,150,80,calc(var(--w, 0) * .11)), transparent 65%),
    radial-gradient(90% 90% at 50% 40%, transparent 40%, rgba(12,8,48,calc(var(--n, 0) * .35)) 100%),
    linear-gradient(rgba(18,12,64,calc(var(--n, 0) * .10)), rgba(18,12,64,calc(var(--n, 0) * .10))); }
.jv-sec { font-size: 10px; letter-spacing: .24em; text-transform: uppercase; color: rgba(159,230,255,.55); margin: 18px 0 10px; display: flex; align-items: center; gap: 10px; }
.jv-sec:first-child { margin-top: 2px; }
.jv-sec::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.25), transparent); }
.jv-sec b { font-weight: 500; color: rgba(207,239,255,.75); letter-spacing: .08em; }
.jv-empty { color: rgba(189,239,255,.45); font-size: 13px; letter-spacing: .04em; }

.jv-chat { display: flex; flex-direction: column; gap: 16px; }
.jv-chat .m { max-width: 88%; display: grid; gap: 4px; }
.jv-chat .m .who { font-size: 10px; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.45); font-variant-numeric: tabular-nums; }
.jv-chat .m .tx { font-size: 15px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; }
.jv-chat .m.user { align-self: flex-end; text-align: right; }
.jv-chat .m.user .tx { color: rgba(207,239,255,.78); padding: 9px 14px; border-radius: 12px 12px 3px 12px; background: rgba(0,207,255,.06); box-shadow: inset 0 0 0 1px rgba(0,207,255,.12); }
.jv-chat .m.assistant { align-self: flex-start; }
.jv-chat .m.assistant .tx { padding-left: 14px; border-left: 2px solid rgba(0,207,255,.7); color: #E6F8FF; }
.jv-chat .m.system { align-self: center; text-align: center; }
.jv-chat .m.system .tx { font-size: 12px; color: rgba(189,239,255,.5); letter-spacing: .06em; }
.jv-chat .m.assistant.streaming .tx::after { content: ""; display: inline-block; width: 7px; height: 15px; margin-left: 3px; vertical-align: -2px;
  background: #00CFFF; box-shadow: 0 0 8px #00CFFF; animation: jv-caret 1s steps(2) infinite; }
.jv-chat .day { align-self: center; font-size: 10px; letter-spacing: .22em; text-transform: uppercase; color: rgba(159,230,255,.4); }
@keyframes jv-caret { 50% { opacity: 0; } }

.jv-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.jv-stat { padding: 10px 12px; border-radius: 10px; background: rgba(0,207,255,.035); box-shadow: inset 0 0 0 1px rgba(0,207,255,.09); }
.jv-stat .n { font-size: 26px; font-weight: 250; color: #E6F8FF; font-variant-numeric: tabular-nums; line-height: 1.1; }
.jv-stat .n.warn { color: #C9B4FF; }
.jv-stat .l { font-size: 10px; letter-spacing: .18em; text-transform: uppercase; color: rgba(159,230,255,.55); margin-top: 2px; }

.jv-tasks { display: grid; gap: 12px; }
.jv-task { display: grid; gap: 9px; padding: 13px 15px 12px; border-radius: 11px; position: relative; overflow: hidden;
  background: linear-gradient(180deg, rgba(0,207,255,.05), rgba(0,207,255,.02)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.11); }
.jv-task::before { content: ""; position: absolute; left: 0; top: 12px; bottom: 12px; width: 2px; border-radius: 2px; background: var(--c, #00CFFF); box-shadow: 0 0 8px var(--c, #00CFFF); }
.jv-task .row { display: flex; align-items: baseline; gap: 10px; }
.jv-task .lbl { flex: 1; font-size: 14.5px; color: #E6F8FF; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jv-task .st { font-size: 10.5px; letter-spacing: .16em; text-transform: uppercase; color: var(--c, #00CFFF); white-space: nowrap; }
.jv-task .ph { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; }
.jv-task .ph span { display: grid; gap: 5px; font-size: 9.5px; letter-spacing: .14em; text-transform: uppercase; color: rgba(159,230,255,.32); }
.jv-task .ph span::before { content: ""; height: 2px; border-radius: 2px; background: rgba(0,207,255,.12); }
.jv-task .ph span.done { color: rgba(159,230,255,.55); }
.jv-task .ph span.done::before { background: rgba(0,207,255,.55); }
.jv-task .ph span.now { color: var(--c, #00CFFF); }
.jv-task .ph span.now::before { background: var(--c, #00CFFF); box-shadow: 0 0 8px var(--c, #00CFFF); animation: jv-ph 1.6s ease-in-out infinite; }
@keyframes jv-ph { 50% { opacity: .45; } }
.jv-task .bar { height: 3px; border-radius: 2px; background: rgba(0,207,255,.12); overflow: hidden; }
.jv-task .bar i { display: block; height: 100%; background: linear-gradient(90deg, #087BFF, #00CFFF); box-shadow: 0 0 8px #00CFFF; transition: width .4s ease; }
.jv-task .pt { font-size: 12.5px; color: rgba(207,239,255,.75); }
.jv-task .meta { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 11px; color: rgba(189,239,255,.45); font-variant-numeric: tabular-nums; }
.jv-task .meta b { font-weight: 500; color: rgba(207,239,255,.7); }
.jv-task .log { display: grid; gap: 3px; padding: 7px 10px; border-radius: 7px; background: rgba(2,6,12,.45);
  font: 11px/1.45 "Cascadia Mono", "Consolas", ui-monospace, monospace; color: rgba(189,239,255,.6); }
.jv-task .log div { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-task .log .warning { color: #FFD08A; }
.jv-task .log .error { color: #FF8A8A; }
.jv-task .risk { font-size: 10px; letter-spacing: .14em; padding: 2px 7px; border-radius: 999px; color: #C9B4FF; background: rgba(138,92,255,.14); }
.jv-done { display: grid; gap: 2px; }
.jv-done .d { display: grid; grid-template-columns: 18px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 7px 4px; font-size: 13px; color: rgba(207,239,255,.72);
  border-bottom: 1px solid rgba(0,207,255,.06); }
.jv-done .d .o { font-size: 13px; text-align: center; }
.jv-done .d .o.completed { color: #00CFFF; }
.jv-done .d .o.failed { color: #FF6B6B; }
.jv-done .d .o.cancelled { color: #6B7C90; }
.jv-done .d .x { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jv-done .d .x small { display: block; font-size: 11px; color: rgba(255,138,138,.75); }
.jv-done .d .w { font-size: 11px; color: rgba(189,239,255,.4); font-variant-numeric: tabular-nums; }

.jv-sys { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.jv-gauge { display: grid; grid-template-columns: 74px minmax(0, 1fr); gap: 4px 14px; align-items: center; padding: 12px 14px; border-radius: 11px;
  background: linear-gradient(180deg, rgba(0,207,255,.05), rgba(0,207,255,.02)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.10); }
.jv-gauge .ring { grid-row: span 3; position: relative; width: 74px; height: 74px; }
.jv-gauge .ring svg { width: 74px; height: 74px; transform: rotate(135deg); }
.jv-gauge .ring .v { position: absolute; inset: 0; display: grid; place-items: center; font-size: 21px; font-weight: 250; color: #E6F8FF; font-variant-numeric: tabular-nums; }
.jv-gauge .ring .v small { font-size: 10px; color: rgba(189,239,255,.5); }
.jv-gauge .k { font-size: 11px; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.75); }
.jv-gauge .mm { font-size: 11px; color: rgba(189,239,255,.45); font-variant-numeric: tabular-nums; }
.jv-gauge .na { font-size: 13px; color: rgba(189,239,255,.4); }
.jv-gauge svg.sp { width: 100%; height: 30px; display: block; }
.jv-mem { display: grid; gap: 7px; padding: 12px 14px; border-radius: 11px; background: rgba(0,207,255,.03); box-shadow: inset 0 0 0 1px rgba(0,207,255,.09); }
.jv-mem .top { display: flex; align-items: baseline; gap: 8px; }
.jv-mem .k { font-size: 11px; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.75); flex: 1; }
.jv-mem .v { font-size: 18px; font-weight: 300; color: #E6F8FF; font-variant-numeric: tabular-nums; }
.jv-mem .v small { font-size: 11px; color: rgba(189,239,255,.5); margin-left: 3px; }
.jv-mem .bar { height: 6px; border-radius: 3px; background: rgba(0,207,255,.10); overflow: hidden; position: relative; }
.jv-mem .bar i { position: absolute; inset: 0 auto 0 0; background: linear-gradient(90deg, #087BFF, var(--c, #00CFFF)); box-shadow: 0 0 10px var(--c, #00CFFF); }
.jv-mem .bar::after { content: ""; position: absolute; inset: 0; background: repeating-linear-gradient(90deg, transparent 0 9px, rgba(5,10,18,.6) 9px 10px); }
.jv-mem .na { font-size: 12px; color: rgba(189,239,255,.4); }
.jv-temps { display: grid; gap: 8px; }
.jv-temp { display: grid; grid-template-columns: 110px minmax(0, 1fr) 54px; gap: 12px; align-items: center; font-size: 12px; color: rgba(207,239,255,.7); }
.jv-temp .bar { height: 4px; border-radius: 2px; background: rgba(0,207,255,.10); overflow: hidden; }
.jv-temp .bar i { display: block; height: 100%; background: var(--c, #00CFFF); box-shadow: 0 0 8px var(--c, #00CFFF); }
.jv-temp .v { text-align: right; font-variant-numeric: tabular-nums; color: #E6F8FF; }
.jv-mods { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.jv-mod { display: flex; align-items: center; gap: 9px; padding: 8px 11px; border-radius: 9px; background: rgba(0,207,255,.03); box-shadow: inset 0 0 0 1px rgba(0,207,255,.08); font-size: 12.5px; color: rgba(207,239,255,.78); }
.jv-mod i { width: 7px; height: 7px; border-radius: 50%; flex: none; background: var(--c); box-shadow: 0 0 8px var(--c); }
.jv-mod span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jv-mod small { font-size: 10px; letter-spacing: .12em; text-transform: uppercase; color: var(--c); }
` + CONTROL_CSS;

const TASK_STATE_ES: Record<string, [string, string]> = {
  received: ['Recibida', '#00CFFF'],
  interpreting: ['Interpretando', '#00CFFF'],
  planning: ['Planificando', '#087BFF'],
  awaiting_approval: ['Espera tu OK', '#8A5CFF'],
  running: ['En curso', '#00CFFF'],
  waiting_input: ['Espera datos', '#8A5CFF'],
  paused: ['En pausa', '#5B6B80'],
  cancelling: ['Cancelando', '#FFB547'],
};

/** Fases visibles de una tarea (de qué etapa a cuál va). */
const PHASES = ['Recibida', 'Plan', 'Ejecución', 'Resultado'] as const;
function phaseOf(state: string): number {
  if (state === 'received' || state === 'interpreting') return 0;
  if (state === 'planning') return 1;
  return 2;
}

const MODULE_ES: Record<string, [string, string]> = {
  starting: ['Iniciando', '#FFB547'],
  ready: ['Listo', '#00CFFF'],
  degraded: ['Degradado', '#FFB547'],
  failed: ['Falló', '#FF6B6B'],
  disabled: ['Apagado', '#5B6B80'],
};

export const PANEL_TITLE: Record<PanelKind, string> = {
  conversation: 'Conversación',
  tasks: 'Tareas',
  system: 'Sistema',
  commands: 'Comandos',
  settings: 'Configuración',
  scene: 'Escena',
};

const PANEL_CODE: Record<PanelKind, string> = {
  conversation: 'JV·01 / CONV',
  tasks: 'JV·02 / TASK',
  system: 'JV·03 / SYS',
  commands: 'JV·04 / CMD',
  settings: 'JV·05 / CFG',
  scene: 'JV·06 / SCN',
};

export interface PanelData {
  facts: CoreFacts;
  chat: ConversationStore;
  metrics: MetricsStore;
  board: TaskBoard;
  now: number;
  control: ControlStore;
  ui: ControlUi;
}

export function chromeFor(kind: PanelKind, d: PanelData): PanelChrome {
  const code = PANEL_CODE[kind];
  switch (kind) {
    case 'conversation': {
      const n = d.chat.lines.length;
      return {
        title: PANEL_TITLE.conversation,
        subtitle: n ? `${n} mensaje${n === 1 ? '' : 's'}` : '',
        live: d.chat.lines.some((l) => !l.final),
        foot: Number.isFinite(d.chat.lastAt) ? `Último mensaje ${clock(d.chat.lastAt)}` : 'Sin mensajes',
        code,
      };
    }
    case 'tasks': {
      const n = Object.keys(d.facts.tasks).length;
      return {
        title: PANEL_TITLE.tasks,
        subtitle: n ? `${n} activa${n === 1 ? '' : 's'}` : '',
        live: n > 0,
        foot: d.facts.connected === false ? 'Núcleo sin conexión · sin datos nuevos' : `Datos del núcleo · ${clock(d.now)}`,
        code,
      };
    }
    case 'system': {
      const has = d.metrics.latest !== null;
      return {
        title: PANEL_TITLE.system,
        subtitle: has ? `hace ${Math.max(0, Math.round((d.now - d.metrics.at) / 1000))} s` : 'sin datos',
        live: has && d.now - d.metrics.at < 5000,
        foot: has ? `Métricas del sistema · ${d.metrics.cpu.length} muestras · ${clock(d.metrics.at)}` : 'Esperando métricas del sistema',
        code,
      };
    }
    case 'commands': {
      const t = d.control.tools.data;
      const ok = t?.filter((x) => x.status === 'available').length ?? 0;
      return {
        title: PANEL_TITLE.commands,
        subtitle: t ? `${t.length} capacidades` : d.control.tools.loading ? 'cargando' : '',
        live: d.control.tools.loading,
        foot: t ? `${ok} disponibles · registro del núcleo` : d.control.connected ? 'Pidiendo el registro de herramientas' : 'Núcleo sin conexión',
        code,
      };
    }
    case 'settings': {
      const r = d.control.rules.data;
      return {
        title: PANEL_TITLE.settings,
        subtitle: r ? `${r.length} permisos` : '',
        live: d.control.saving.size > 0,
        foot: 'Los permisos y preferencias los guarda el núcleo · la apariencia, este equipo',
        code,
      };
    }
    default:
      return { title: PANEL_TITLE[kind], code };
  }
}

/** Rellena el cuerpo si cambió la versión de sus datos (evita rehacer el DOM cada cuadro). */
export function fillPanel(kind: PanelKind, body: HTMLElement, d: PanelData): void {
  const version =
    kind === 'conversation'
      ? `c${d.chat.version}`
      : kind === 'tasks'
        ? // los tiempos transcurridos cambian cada segundo solo si hay algo vivo
          `t${taskSig(d.facts)}:${d.board.version}:${Object.keys(d.facts.confirmations).length}:${Object.keys(d.facts.tasks).length ? Math.floor(d.now / 1000) : Math.floor(d.now / 30_000)}`
        : kind === 'system'
          ? `s${d.metrics.version}:${moduleSig(d.facts)}`
          : kind === 'commands' || kind === 'settings'
            ? `k${d.control.version}:${JSON.stringify(d.ui.appearance())}:${d.ui.displays().length}`
            : 'x';
  if (body.dataset.v === version) return;
  body.dataset.v = version;
  const doc = body.ownerDocument;
  if (kind === 'conversation') return fillChat(body, d, doc);
  if (kind === 'tasks') return fillTasks(body, d, doc);
  if (kind === 'system') return fillSystem(body, d, doc);
  if (kind === 'commands') return fillCommands(body, d.control, d.ui);
  if (kind === 'settings') return fillSettings(body, d.control, d.ui);
  body.replaceChildren(text(doc, 'div', 'jv-empty', 'Todavía no disponible.'));
}

function taskSig(f: CoreFacts): string {
  return Object.values(f.tasks).map((t) => `${t.taskId}:${t.state}:${t.fraction ?? ''}`).join('|');
}
function moduleSig(f: CoreFacts): string {
  return Object.entries(f.modules).map(([k, m]) => `${k}:${m.status}`).join('|') + (f.error ? `!${f.error.at}` : '');
}

function text(doc: Document, tag: string, cls: string, t: string): HTMLElement {
  const e = doc.createElement(tag);
  if (cls) e.className = cls;
  e.textContent = t;
  return e;
}

function section(doc: Document, title: string, extra?: string): HTMLElement {
  const s = text(doc, 'div', 'jv-sec', title);
  if (extra) s.append(text(doc, 'b', '', extra));
  return s;
}

/** Desfase para mostrar horas cuando los ts no son epoch (solo el simulador lo usa). */
let displayEpoch = 0;
export function setDisplayEpoch(ms: number): void {
  displayEpoch = ms;
}

/** HH:MM:SS local (24 h). */
export function clock(ts: number): string {
  const d = new Date(ts + displayEpoch);
  const p = (n: number) => String(n).padStart(2, '0');
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

function hm(ts: number): string {
  return clock(ts).slice(0, 5);
}

/** Duración corta: 42 s, 3 min 10 s, 1 h 05 min. */
export function dur(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} min ${String(s % 60).padStart(2, '0')} s`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} min`;
}

function fillChat(body: HTMLElement, d: PanelData, doc: Document): void {
  const wrap = doc.createElement('div');
  wrap.className = 'jv-chat';
  if (d.chat.lines.length === 0) wrap.append(text(doc, 'div', 'jv-empty', 'Sin mensajes todavía. Escribí con Alt+J o hablale.'));
  let day = '';
  for (const l of d.chat.lines) {
    const dd = new Date(l.at + displayEpoch).toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' });
    if (dd !== day) {
      day = dd;
      wrap.append(text(doc, 'div', 'day', dd));
    }
    const m = doc.createElement('div');
    m.className = `m ${l.role}${l.final ? '' : ' streaming'}`;
    const who = l.role === 'user' ? 'Vos' : l.role === 'assistant' ? 'JARVIS' : 'Sistema';
    m.append(text(doc, 'div', 'who', `${who} · ${hm(l.at)}${l.final ? '' : ' · escribiendo'}`), text(doc, 'div', 'tx', l.text));
    wrap.append(m);
  }
  const atBottom = body.scrollHeight - body.scrollTop - body.clientHeight < 40;
  body.replaceChildren(wrap);
  if (atBottom) body.scrollTop = body.scrollHeight;
}

function fillTasks(body: HTMLElement, d: PanelData, doc: Document): void {
  const tasks = Object.values(d.facts.tasks);
  const confirms = Object.entries(d.facts.confirmations);
  const waitingTasks = tasks.filter((t) => t.state === 'awaiting_approval' || t.state === 'waiting_input').length;
  const waiting = Math.max(waitingTasks, confirms.length);
  const out: HTMLElement[] = [];

  const stats = doc.createElement('div');
  stats.className = 'jv-stats';
  const stat = (n: number, l: string, warn = false) => {
    const s = doc.createElement('div');
    s.className = 'jv-stat';
    s.append(text(doc, 'div', `n${warn && n ? ' warn' : ''}`, String(n)), text(doc, 'div', 'l', l));
    return s;
  };
  const okDone = d.board.done.filter((x) => x.outcome === 'completed').length;
  stats.append(stat(tasks.length - waitingTasks, 'En curso'), stat(waiting, 'Esperan tu OK', true), stat(okDone, 'Terminadas'));
  out.push(stats);

  if (confirms.length) {
    out.push(section(doc, 'Esperan tu OK'));
    const list = doc.createElement('div');
    list.className = 'jv-tasks';
    for (const [, c] of confirms) {
      const card = doc.createElement('div');
      card.className = 'jv-task';
      card.style.setProperty('--c', '#8A5CFF');
      const row = doc.createElement('div');
      row.className = 'row';
      row.append(text(doc, 'span', 'lbl', c.summary), text(doc, 'span', 'risk', `Riesgo ${c.risk}`));
      card.append(row, text(doc, 'div', 'meta', `Pedido hace ${dur(d.now - c.at)} · respondé por voz o en la paleta`));
      list.append(card);
    }
    out.push(list);
  }

  out.push(section(doc, 'Activas', tasks.length ? String(tasks.length) : undefined));
  const wrap = doc.createElement('div');
  wrap.className = 'jv-tasks';
  if (tasks.length === 0) wrap.append(text(doc, 'div', 'jv-empty', d.facts.connected === false ? 'Sin conexión con el núcleo: no hay datos de tareas.' : 'Nada en curso.'));
  for (const t of tasks) {
    const full: TaskCardData | undefined = d.board.active.get(t.taskId);
    const card = doc.createElement('div');
    card.className = 'jv-task';
    const [label, c] = TASK_STATE_ES[t.state] ?? [t.state, '#00CFFF'];
    card.style.setProperty('--c', c);
    const row = doc.createElement('div');
    row.className = 'row';
    row.append(text(doc, 'span', 'lbl', t.label), text(doc, 'span', 'st', label));
    card.append(row);
    // Fases: dónde está la tarea.
    const ph = doc.createElement('div');
    ph.className = 'ph';
    const at = phaseOf(t.state);
    PHASES.forEach((p, i) => ph.append(text(doc, 'span', i < at ? 'done' : i === at ? 'now' : '', p)));
    card.append(ph);
    // La barra existe solo si el núcleo informó progreso real.
    if (typeof t.fraction === 'number') {
      const bar = doc.createElement('div');
      bar.className = 'bar';
      const fill = doc.createElement('i');
      fill.style.width = `${Math.round(t.fraction * 100)}%`;
      bar.append(fill);
      card.append(bar);
    }
    if (full?.task.progress_text) card.append(text(doc, 'div', 'pt', full.task.progress_text));
    const meta = doc.createElement('div');
    meta.className = 'meta';
    const m = (k: string, v: string) => {
      const s = doc.createElement('span');
      s.append(doc.createTextNode(`${k} `), text(doc, 'b', '', v));
      meta.append(s);
    };
    m('Progreso', typeof t.fraction === 'number' ? `${Math.round(t.fraction * 100)} %` : 'sin informar');
    m('Tipo', t.kind);
    if (full?.task.owner) m('Agente', full.task.owner);
    const started = full?.task.started_at ?? full?.task.created_at;
    m('Lleva', dur(d.now - (typeof started === 'number' && started > 0 && started <= d.now ? started : t.startedAt)));
    if (full?.task.cancellable) m('', 'cancelable');
    card.append(meta);
    if (full && full.logs.length) {
      const log = doc.createElement('div');
      log.className = 'log';
      for (const l of full.logs.slice(-2)) log.append(text(doc, 'div', l.level, `${hm(l.at)}  ${l.message}`));
      card.append(log);
    }
    wrap.append(card);
  }
  out.push(wrap);

  if (d.board.done.length) {
    out.push(section(doc, 'Recientes'));
    const done = doc.createElement('div');
    done.className = 'jv-done';
    for (const x of d.board.done) {
      const row = doc.createElement('div');
      row.className = 'd';
      const sym = x.outcome === 'completed' ? '✓' : x.outcome === 'failed' ? '✕' : '⊘';
      const lbl = text(doc, 'span', 'x', x.task.label);
      if (x.outcome === 'failed' && x.task.error?.message) lbl.append(text(doc, 'small', '', x.task.error.message));
      row.append(text(doc, 'span', `o ${x.outcome ?? ''}`, sym), lbl, text(doc, 'span', 'w', `${dur((x.endedAt ?? x.updatedAt) - x.seenAt)} · ${hm(x.endedAt ?? x.updatedAt)}`));
      done.append(row);
    }
    out.push(done);
  }
  body.replaceChildren(...out);
}

function fillSystem(body: HTMLElement, d: PanelData, doc: Document): void {
  const m = d.metrics.latest;
  const out: HTMLElement[] = [];
  out.push(section(doc, 'Carga', m ? `en vivo · ${clock(d.metrics.at)}` : undefined));
  const grid = doc.createElement('div');
  grid.className = 'jv-sys';
  grid.append(ringGauge(doc, 'CPU', m?.cpu_pct, d.metrics.cpu), ringGauge(doc, 'GPU', m?.gpu_pct, d.metrics.gpu));
  out.push(grid);

  out.push(section(doc, 'Memoria'));
  const mem = doc.createElement('div');
  mem.className = 'jv-sys';
  mem.append(memBar(doc, 'RAM', m?.ram_used_mb, m?.ram_total_mb), memBar(doc, 'VRAM', m?.vram_used_mb, m?.vram_total_mb));
  out.push(mem);

  const temps = Object.entries(m?.temps_c ?? {}).filter((e): e is [string, number] => typeof e[1] === 'number');
  out.push(section(doc, 'Temperaturas'));
  if (temps.length === 0) out.push(text(doc, 'div', 'jv-empty', 'Sin sensores de temperatura informados.'));
  else {
    const tw = doc.createElement('div');
    tw.className = 'jv-temps';
    for (const [name, c] of temps) {
      const row = doc.createElement('div');
      row.className = 'jv-temp';
      const bar = doc.createElement('div');
      bar.className = 'bar';
      const i = doc.createElement('i');
      i.style.width = `${Math.min(100, Math.max(0, c))}%`;
      row.style.setProperty('--c', c >= 85 ? '#FF6B6B' : c >= 70 ? '#FFB547' : '#00CFFF');
      bar.append(i);
      row.append(text(doc, 'span', '', name), bar, text(doc, 'span', 'v', `${c.toFixed(0)} °C`));
      tw.append(row);
    }
    out.push(tw);
  }

  const mods = Object.entries(d.facts.modules);
  out.push(section(doc, 'Módulos', mods.length ? String(mods.length) : undefined));
  if (mods.length === 0) out.push(text(doc, 'div', 'jv-empty', d.facts.connected === false ? 'Núcleo sin conexión.' : 'El núcleo todavía no informó módulos.'));
  else {
    const mw = doc.createElement('div');
    mw.className = 'jv-mods';
    for (const [name, st] of mods.sort((a, b) => a[0].localeCompare(b[0]))) {
      const [l, c] = MODULE_ES[st.status] ?? [st.status, '#00CFFF'];
      const el = doc.createElement('div');
      el.className = 'jv-mod';
      el.style.setProperty('--c', c);
      el.title = st.detail ?? '';
      el.append(doc.createElement('i'), text(doc, 'span', '', name), text(doc, 'small', '', l));
      mw.append(el);
    }
    out.push(mw);
  }
  if (d.facts.error) {
    out.push(section(doc, 'Último error', clock(d.facts.error.at)));
    out.push(text(doc, 'div', 'jv-empty', `${d.facts.error.module ? `${d.facts.error.module}: ` : ''}${d.facts.error.message}`));
  }
  body.replaceChildren(...out);
}

function ringGauge(doc: Document, k: string, v: number | null | undefined, series: number[]): HTMLElement {
  const g = doc.createElement('div');
  g.className = 'jv-gauge';
  const NS = 'http://www.w3.org/2000/svg';
  const ring = doc.createElement('div');
  ring.className = 'ring';
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 74 74');
  const R = 31;
  const C = 2 * Math.PI * R;
  const arc = 0.75; // 270°
  const mk = (stroke: string, frac: number, w: number) => {
    const c = doc.createElementNS(NS, 'circle');
    c.setAttribute('cx', '37');
    c.setAttribute('cy', '37');
    c.setAttribute('r', String(R));
    c.setAttribute('fill', 'none');
    c.setAttribute('stroke', stroke);
    c.setAttribute('stroke-width', String(w));
    c.setAttribute('stroke-linecap', 'round');
    c.setAttribute('stroke-dasharray', `${(C * arc * frac).toFixed(2)} ${C.toFixed(2)}`);
    return c;
  };
  svg.append(mk('rgba(0,207,255,.12)', 1, 3));
  const has = typeof v === 'number';
  if (has) {
    const frac = Math.min(1, Math.max(0, v / 100));
    const col = v >= 90 ? '#FF6B6B' : v >= 75 ? '#FFB547' : '#00CFFF';
    const fg = mk(col, frac, 3);
    fg.setAttribute('style', `filter: drop-shadow(0 0 4px ${col})`);
    svg.append(fg);
  }
  const val = doc.createElement('div');
  val.className = 'v';
  if (has) {
    val.textContent = String(Math.round(v));
    val.append(text(doc, 'small', '', '%'));
  } else val.textContent = '—';
  ring.append(svg, val);
  g.append(ring, text(doc, 'div', 'k', k));
  if (!has) {
    g.append(text(doc, 'div', 'na', 'Sin sensor'));
    return g;
  }
  if (series.length > 1) {
    const avg = series.reduce((a, b) => a + b, 0) / series.length;
    g.append(text(doc, 'div', 'mm', `prom ${Math.round(avg)} · mín ${Math.round(Math.min(...series))} · máx ${Math.round(Math.max(...series))}`), spark(doc, series));
  } else g.append(text(doc, 'div', 'mm', 'juntando muestras…'));
  return g;
}

function memBar(doc: Document, k: string, used: number | null | undefined, total: number | null | undefined): HTMLElement {
  const el = doc.createElement('div');
  el.className = 'jv-mem';
  const top = doc.createElement('div');
  top.className = 'top';
  top.append(text(doc, 'span', 'k', k));
  if (typeof used !== 'number') {
    el.append(top, text(doc, 'div', 'na', 'Sin sensor'));
    return el;
  }
  const v = text(doc, 'span', 'v', (used / 1024).toFixed(1));
  v.append(text(doc, 'small', '', typeof total === 'number' && total > 0 ? `/ ${(total / 1024).toFixed(0)} GB` : 'GB'));
  top.append(v);
  el.append(top);
  if (typeof total === 'number' && total > 0) {
    const pct = (used / total) * 100;
    const bar = doc.createElement('div');
    bar.className = 'bar';
    const i = doc.createElement('i');
    i.style.width = `${Math.min(100, pct).toFixed(1)}%`;
    el.style.setProperty('--c', pct >= 90 ? '#FF6B6B' : pct >= 75 ? '#FFB547' : '#00CFFF');
    bar.append(i);
    el.append(bar, text(doc, 'div', 'na', `${Math.round(pct)} % en uso · ${((total - used) / 1024).toFixed(1)} GB libres`));
  }
  return el;
}

function spark(doc: Document, s: number[]): SVGSVGElement {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'sp');
  svg.setAttribute('viewBox', '0 0 100 30');
  svg.setAttribute('preserveAspectRatio', 'none');
  const pts = s.map((v, i) => `${((i / (s.length - 1)) * 100).toFixed(1)},${(28 - (Math.min(100, Math.max(0, v)) / 100) * 26).toFixed(1)}`).join(' ');
  const area = doc.createElementNS(NS, 'polygon');
  area.setAttribute('points', `0,30 ${pts} 100,30`);
  area.setAttribute('fill', 'rgba(0,207,255,.10)');
  const line = doc.createElementNS(NS, 'polyline');
  line.setAttribute('points', pts);
  line.setAttribute('fill', 'none');
  line.setAttribute('stroke', '#00CFFF');
  line.setAttribute('stroke-width', '1.2');
  line.setAttribute('vector-effect', 'non-scaling-stroke');
  svg.append(area, line);
  return svg;
}
