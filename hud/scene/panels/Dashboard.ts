/**
 * Tablero vivo del monitor del núcleo (pedido de ale, referencia "dos monitores").
 *
 * Con el núcleo gigante y sin paneles abiertos, el monitor de presencia muestra a
 * los costados del núcleo: reloj, clima, sistema, red (izquierda); próximos
 * eventos, pendientes, notificaciones y música (derecha); abajo, el indicador de
 * actividad de JARVIS. Detrás, un fondo de precisión (horizonte, grilla, arcos y
 * guías que conectan las tarjetas con el núcleo).
 *
 * Reglas: todo dato sale de un evento real; un widget sin fuente lo dice
 * ("sin fuente") con el mismo cuidado visual, nunca con valores inventados.
 * Todo el texto va por `textContent`.
 */
import type { CoreActivity } from '../state/coreState';
import { ACTIVITY_LABEL_ES } from '../state/coreState';

export interface DashWeather {
  place: string;
  tempC: number;
  condition: 'clear' | 'clouds' | 'rain' | 'storm' | 'snow' | 'fog';
  highC?: number | undefined;
  lowC?: number | undefined;
  /** Hora de la medición (updated_at del proveedor). */
  at: number;
  source?: string | undefined;
}
export interface DashEvent {
  id: string;
  title: string;
  start: number;
  end?: number | undefined;
  location?: string | undefined;
}
export interface DashTodo {
  id: string;
  text: string;
  due?: number | undefined;
  done: boolean;
}
export interface DashNotice {
  id: string;
  title: string;
  body?: string | undefined;
  source: string;
  tone: 'info' | 'attention' | 'ok' | 'error';
  at: number;
  /** Aviso del núcleo (notify.post): ale lo puede cerrar y se avisa con notify.dismiss. */
  dismissable?: boolean;
}
export interface DashMedia {
  app: string;
  title?: string | undefined;
  artist?: string | undefined;
  playing: boolean;
  positionS?: number | undefined;
  durationS?: number | undefined;
  bands: number[];
}

import { PIECE_COLOR, type PieceStatus } from './pieces';

export interface DashboardData {
  now: Date;
  /** Para "hace X" (misma base que los ts de eventos). */
  ts: number;
  activity: CoreActivity;
  voiceLevel: number;
  connected: boolean | null;
  modules: { ready: number; total: number; colors: string[] };
  /** Ventana, núcleo y puente: verde/ámbar/rojo con qué falta. */
  pieces?: PieceStatus[];
  tasks: number;
  weather: DashWeather | null;
  system: {
    cpu?: number | null | undefined;
    gpu?: number | null | undefined;
    ramGb?: number | null | undefined;
    ramTotalGb?: number | null | undefined;
    vramGb?: number | null | undefined;
    vramTotalGb?: number | null | undefined;
    temps: [string, number][];
    cpuSeries: number[];
    gpuSeries: number[];
  } | null;
  network: { downBps: number | null; upBps: number | null; pingMs?: number | undefined; downSeries: number[] } | null;
  /** Por qué no hay clima (module.status de weather), si el núcleo lo informó. */
  weatherNote?: string | undefined;
  events: DashEvent[] | null;
  todos: DashTodo[] | null;
  notices: DashNotice[];
  media: DashMedia | null;
  /** Vistas abiertas (para marcar la pestaña). */
  open?: string[];
  captions?: boolean;
}

/** Tarjetas que se pueden poner en la columna izquierda (ale elige cuáles y en qué orden). */
export const DASH_WIDGETS: readonly { id: DashWidget; title: string; hint: string }[] = [
  { id: 'clock', title: 'Hora', hint: 'Reloj, fecha y segundos' },
  { id: 'wx', title: 'Clima', hint: 'Temperatura, máxima y mínima' },
  { id: 'sys', title: 'Sistema', hint: 'CPU, GPU, RAM y temperatura' },
  { id: 'net', title: 'Red', hint: 'Bajada y subida en vivo' },
  { id: 'mu', title: 'Música', hint: 'Lo que suena, con visualizador' },
  { id: 'ag', title: 'Agenda', hint: 'Próximos eventos' },
  { id: 'td', title: 'Pendientes', hint: 'Tu lista de cosas por hacer' },
  { id: 'nt', title: 'Avisos', hint: 'Lo último que te avisó JARVIS' },
];
export type DashWidget = 'clock' | 'wx' | 'sys' | 'net' | 'mu' | 'ag' | 'td' | 'nt';
export const DASH_DEFAULT: readonly DashWidget[] = ['clock', 'wx', 'sys', 'net'];
const DASH_MAX = 5;
const LAYOUT_KEY = 'jv.dash.left';

/** Limpia un orden guardado: solo ids conocidos, sin repetir, máximo DASH_MAX. */
export function cleanLayout(ids: unknown): DashWidget[] | null {
  if (!Array.isArray(ids)) return null;
  const known = new Set(DASH_WIDGETS.map((w) => w.id));
  const out: DashWidget[] = [];
  for (const id of ids) if (typeof id === 'string' && known.has(id as DashWidget) && !out.includes(id as DashWidget)) out.push(id as DashWidget);
  return out.slice(0, DASH_MAX);
}

const TABS: [string, string][] = [['tasks', 'Tareas'], ['conversation', 'Conversación'], ['commands', 'Comandos'], ['scene', 'Visualización'], ['settings', 'Ajustes']];
const ACTIONS: [string, string, string][] = [
  ['tasks', 'Tareas', 'M4 6h3M4 12h3M4 18h3M10 6h10M10 12h10M10 18h10'],
  ['conversation', 'Conversación', 'M4 5h16v10H9l-5 4z'],
  ['captions', 'Modo oculto', 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6zM4 20L20 4'],
  ['commands', 'Comandos', 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z'],
  ['settings', 'Ajustes', 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2'],
];

const CSS = `
.jv-dash { position: absolute; inset: 0; pointer-events: none; z-index: 2; color: #CFEFFF;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; transition: opacity .7s ease, filter .7s ease; }
.jv-dash.off { opacity: 0; filter: blur(6px); }
.jv-dash .bg { position: absolute; inset: 0; width: 100%; height: 100%; }
.jv-dash .brand { position: absolute; left: 52px; top: 40px; pointer-events: none; }
.jv-dash .brand .n { font-family: "Segoe UI Variable Display", "Segoe UI", "Inter", system-ui, sans-serif; font-size: 26px; font-weight: 300; letter-spacing: .34em; color: #F0FBFF; text-shadow: 0 0 18px rgba(0,207,255,.45); }
.jv-dash .brand .s { font-size: 10px; letter-spacing: .38em; text-transform: uppercase; color: rgba(159,230,255,.55); margin-top: 4px; }
.jv-dash .tabs { position: absolute; top: 34px; left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 4px; padding: 10px 34px 12px; pointer-events: auto;
  clip-path: polygon(0 0, 100% 0, calc(100% - 26px) 100%, 26px 100%); background: linear-gradient(180deg, rgba(0,207,255,.07), rgba(0,207,255,.02)); }
.jv-dash .tabs::after { content: ""; position: absolute; left: 26px; right: 26px; bottom: 0; height: 1px; background: linear-gradient(90deg, transparent, rgba(0,207,255,.6), transparent); }
.jv-dash .tabs button { border: 0; background: none; font: 600 11px/1 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; letter-spacing: .22em; text-transform: uppercase;
  color: rgba(159,230,255,.55); padding: 8px 14px; cursor: pointer; position: relative; }
.jv-dash .tabs button + button::before { content: "/"; position: absolute; left: -4px; color: rgba(0,207,255,.25); font-weight: 400; }
.jv-dash .tabs button:hover, .jv-dash .tabs button.on { color: #F0FBFF; text-shadow: 0 0 12px rgba(0,207,255,.8); }
.jv-dash .tabs button.on::after { content: ""; position: absolute; left: 14px; right: 14px; bottom: -4px; height: 2px; background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
.jv-dash .acts { position: absolute; right: 60px; bottom: 84px; display: flex; gap: 12px; pointer-events: auto; }
.jv-dash .acts button { width: 40px; height: 40px; border-radius: 50%; border: 0; cursor: pointer; display: grid; place-items: center; position: relative;
  background: radial-gradient(circle at 50% 40%, rgba(0,207,255,.14), rgba(5,11,20,.6)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.4), 0 0 14px rgba(0,207,255,.12); transition: box-shadow .2s; }
.jv-dash .acts button::after { content: ""; position: absolute; inset: -5px; border-radius: 50%; border: 1px dashed rgba(0,207,255,.25); }
.jv-dash .acts button:hover { box-shadow: inset 0 0 0 1px rgba(0,207,255,.9), 0 0 22px rgba(0,207,255,.35); }
.jv-dash .acts button.on { box-shadow: inset 0 0 0 1px #00CFFF, 0 0 22px rgba(0,207,255,.45); }
.jv-dash .acts svg { width: 18px; height: 18px; stroke: #9FE6FF; fill: none; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.jv-dash .acts .tip { position: absolute; bottom: 52px; left: 50%; transform: translateX(-50%); font-size: 10px; letter-spacing: .16em; text-transform: uppercase; white-space: nowrap; color: #CFEFFF; opacity: 0; transition: opacity .2s; pointer-events: none; }
.jv-dash .acts button:hover .tip { opacity: 1; }
.jv-dash .bg .frame { fill: none; stroke: rgba(0,207,255,.55); stroke-width: 1.2; filter: drop-shadow(0 0 4px rgba(0,207,255,.6)); }
.jv-dash .bg .frame.dim { stroke: rgba(0,207,255,.18); filter: none; }
.jv-dash .bg .corner { fill: #00CFFF; filter: drop-shadow(0 0 6px #00CFFF); }
.jv-dash .bg .spoke { stroke: rgba(0,207,255,.14); stroke-width: 1; fill: none; }
.jv-dash .bg .beam { stroke: url(#jv-beam); stroke-width: 1.6; }
.jv-dash .col { position: absolute; top: 120px; bottom: 150px; width: min(320px, 18vw); display: flex; flex-direction: column; gap: 18px; }
.jv-dash .col.l { left: 52px; }
.jv-dash .col.r { right: 48px; }
.jv-dash .card { position: relative; padding: 14px 16px 15px; pointer-events: auto; border-radius: 16px;
  background: linear-gradient(160deg, rgba(12,30,52,.30), rgba(5,11,20,.14) 65%);
  backdrop-filter: blur(10px) saturate(1.15); }
.jv-dash .card::before { content: ""; position: absolute; inset: 0; pointer-events: none; border-radius: inherit; padding: 1px;
  background: linear-gradient(140deg, rgba(0,207,255,.34), rgba(0,207,255,.08) 38%, rgba(0,207,255,0) 70%, rgba(0,207,255,.06));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0); }
.jv-dash .card::after { content: none; }
.jv-dash .hd { display: flex; align-items: center; gap: 8px; font-size: 10px; letter-spacing: .26em; text-transform: uppercase; color: rgba(159,230,255,.62); margin-bottom: 9px; }
.jv-dash .hd .ix { display: none; }
.jv-dash .hd .ix-old { font: 9px/1 "Cascadia Mono", "Consolas", ui-monospace, monospace; letter-spacing: .1em; color: rgba(0,207,255,.55); }
.jv-dash .hd .sp { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.25), transparent); }
.jv-dash .hd .lv { width: 5px; height: 5px; border-radius: 50%; background: #00CFFF; box-shadow: 0 0 8px #00CFFF; animation: jv-dash-p 1.8s ease-in-out infinite; }
.jv-dash .na { display: flex; align-items: center; gap: 10px; font-size: 12px; color: rgba(189,239,255,.42); padding: 4px 0 2px; }
.jv-dash .na::before { content: ""; width: 14px; height: 14px; border-radius: 50%; border: 1px dashed rgba(0,207,255,.35); }
.jv-dash .na small { display: block; font-size: 10.5px; color: rgba(189,239,255,.3); }
@keyframes jv-dash-p { 50% { opacity: .3; } }

/* reloj */
.jv-dash .clock { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 4px 12px; }
.jv-dash .clock .brand { grid-column: 1 / -1; font-size: 11px; letter-spacing: .5em; color: #9FE6FF; font-weight: 600; }
.jv-dash .clock .brand small { font-weight: 400; letter-spacing: .24em; color: rgba(159,230,255,.45); margin-left: 6px; }
.jv-dash .clock .t { opacity: .95; font-family: "Segoe UI Variable Display", "Segoe UI", "Inter", system-ui, sans-serif; font-size: 54px; font-weight: 200; line-height: 1;
  letter-spacing: -.01em; color: #F0FBFF; font-variant-numeric: tabular-nums; text-shadow: 0 0 24px rgba(0,207,255,.35); }
.jv-dash .clock .d { grid-column: 1; font-size: 13px; letter-spacing: .12em; text-transform: none; color: rgba(189,239,255,.7); }
.jv-dash .clock svg { grid-row: 1 / span 2; grid-column: 2; width: 64px; height: 64px; }

/* clima */
.jv-dash .wx { display: grid; grid-template-columns: 54px 1fr auto; align-items: center; gap: 2px 14px; }
.jv-dash .wx svg { grid-row: span 2; width: 52px; height: 52px; stroke: #9FE6FF; fill: none; stroke-width: 1.3; stroke-linecap: round; stroke-linejoin: round; filter: drop-shadow(0 0 6px rgba(0,207,255,.5)); }
.jv-dash .wx .tc { font-size: 30px; font-weight: 250; color: #F0FBFF; line-height: 1; font-variant-numeric: tabular-nums; }
.jv-dash .wx .pl { font-size: 12px; color: rgba(189,239,255,.62); grid-column: 2; }
.jv-dash .wx .hl { grid-row: 1 / span 2; grid-column: 3; text-align: right; font-size: 11px; line-height: 1.6; color: rgba(189,239,255,.55); font-variant-numeric: tabular-nums; }

/* sistema */
.jv-dash .sys { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.jv-dash .sys .m { display: grid; gap: 1px; }
.jv-dash .sys .m .k { font-size: 9.5px; letter-spacing: .2em; color: rgba(159,230,255,.55); }
.jv-dash .sys .m .v { font-size: 17px; font-weight: 300; color: #E6F8FF; font-variant-numeric: tabular-nums; }
.jv-dash .sys .m .v small { font-size: 10px; color: rgba(189,239,255,.45); margin-left: 2px; }
.jv-dash .sys .m .b { height: 2px; background: rgba(0,207,255,.12); border-radius: 2px; overflow: hidden; }
.jv-dash .sys .m .b i { display: block; height: 100%; background: var(--c, #00CFFF); box-shadow: 0 0 6px var(--c, #00CFFF); transition: width .6s ease; }
.jv-dash .graph { width: 100%; height: 54px; display: block; margin-top: 10px; }
.jv-dash .temps { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 6px; font-size: 11px; color: rgba(189,239,255,.55); font-variant-numeric: tabular-nums; }
.jv-dash .temps b { font-weight: 500; color: #E6F8FF; margin-left: 4px; }
.jv-dash .legend { display: flex; gap: 12px; font-size: 10px; letter-spacing: .14em; color: rgba(189,239,255,.45); margin-top: 4px; }
.jv-dash .legend i { display: inline-block; width: 10px; height: 2px; margin-right: 5px; vertical-align: 3px; }

/* red */
.jv-dash .net { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 12px; }
.jv-dash .net .k { font-size: 9.5px; letter-spacing: .2em; color: rgba(159,230,255,.55); }
.jv-dash .net .v { font-size: 17px; font-weight: 300; color: #E6F8FF; font-variant-numeric: tabular-nums; }
.jv-dash .net .v small { font-size: 10px; color: rgba(189,239,255,.45); margin-left: 3px; }

/* agenda y pendientes */
.jv-dash .ev { display: grid; grid-template-columns: 52px 1fr; gap: 2px 12px; padding: 7px 0; border-bottom: 1px solid rgba(0,207,255,.07); }
.jv-dash .ev:last-child { border-bottom: 0; }
.jv-dash .ev .h { font-size: 15px; font-weight: 300; color: #9FE6FF; font-variant-numeric: tabular-nums; grid-row: span 2; }
.jv-dash .ev .h small { display: block; font-size: 9.5px; letter-spacing: .14em; text-transform: uppercase; color: rgba(159,230,255,.45); }
.jv-dash .ev .ti { font-size: 13px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .ev .lo { font-size: 11px; color: rgba(189,239,255,.45); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .ev.soon .h { color: #00CFFF; text-shadow: 0 0 10px rgba(0,207,255,.6); }
.jv-dash .td { display: flex; align-items: center; gap: 10px; padding: 5px 0; font-size: 13px; color: #E6F8FF; }
.jv-dash .td i { width: 12px; height: 12px; flex: none; border: 1px solid rgba(0,207,255,.55); transform: rotate(45deg) scale(.8); }
.jv-dash .td.done { color: rgba(189,239,255,.38); text-decoration: line-through; text-decoration-color: rgba(0,207,255,.4); }
.jv-dash .td.done i { background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
.jv-dash .td span { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .td small { font-size: 10.5px; color: rgba(189,239,255,.45); font-variant-numeric: tabular-nums; }

/* notificaciones */
.jv-dash .nt { display: grid; grid-template-columns: 3px 1fr auto; gap: 2px 10px; padding: 7px 0; }
.jv-dash .nt i { grid-row: span 2; border-radius: 2px; background: var(--c); box-shadow: 0 0 8px var(--c); }
.jv-dash .nt .ti { font-size: 12.5px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .nt .w { font-size: 10px; color: rgba(189,239,255,.4); font-variant-numeric: tabular-nums; }
.jv-dash .nt .bd { grid-column: 2 / -1; font-size: 11px; color: rgba(189,239,255,.5); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* música */
.jv-dash .mu { display: grid; gap: 8px; }
.jv-dash .mu .ti { font-size: 13.5px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .mu .ar { font-size: 11px; color: rgba(189,239,255,.5); }
.jv-dash .mu .pr { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 8px; font: 10px/1 "Cascadia Mono", "Consolas", ui-monospace, monospace; color: rgba(159,230,255,.5); }
.jv-dash .mu .pr .line { height: 2px; border-radius: 2px; background: rgba(0,207,255,.14); overflow: hidden; }
.jv-dash .mu .pr .line i { display: block; height: 100%; background: linear-gradient(90deg, rgba(0,207,255,.5), #9FE6FF); box-shadow: 0 0 6px #00CFFF; transition: width 1s linear; }
.jv-dash .mu .bars { display: flex; align-items: flex-end; gap: 3px; height: 40px; }
.jv-dash .mu .bars i { flex: 1; min-height: 2px; border-radius: 1px; background: linear-gradient(0deg, #087BFF, #00CFFF 70%, #E6F8FF); box-shadow: 0 0 6px rgba(0,207,255,.5); transition: height .09s linear; }
.jv-dash .mu.paused .bars i { opacity: .3; }

/* actividad (abajo, centrado) */
.jv-dash .act { position: absolute; left: 52px; bottom: 88px; display: flex; align-items: center; gap: 18px; padding: 10px 22px;
  pointer-events: auto; white-space: nowrap; font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: rgba(189,239,255,.55);
  background: linear-gradient(180deg, rgba(10,24,42,.55), rgba(5,10,18,.45)); backdrop-filter: blur(10px);
  clip-path: polygon(14px 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 14px 100%, 0 50%); }
.jv-dash .act::before { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, transparent, rgba(0,207,255,.5), transparent) top / 100% 1px no-repeat, linear-gradient(90deg, transparent, rgba(0,207,255,.3), transparent) bottom / 100% 1px no-repeat; }
.jv-dash .act b { font-weight: 500; color: #E6F8FF; letter-spacing: .12em; margin-left: 6px; }
.jv-dash .act .st { display: flex; align-items: center; gap: 8px; color: #E6F8FF; letter-spacing: .2em; }
.jv-dash .act .st i { width: 8px; height: 8px; border-radius: 50%; background: var(--c, #00CFFF); box-shadow: 0 0 10px var(--c, #00CFFF); }
.jv-dash .act .wave { display: flex; align-items: center; gap: 2px; height: 22px; }
.jv-dash .act .wave i { width: 2px; border-radius: 1px; background: #00CFFF; box-shadow: 0 0 4px #00CFFF; transition: height .08s linear; }
.jv-dash .act .mods { display: inline-flex; gap: 4px; margin-left: 8px; vertical-align: 1px; }
.jv-dash .act .mods i { width: 6px; height: 6px; border-radius: 50%; background: var(--c); box-shadow: 0 0 6px var(--c); }
.jv-dash .act .mus { display: inline-flex; align-items: center; gap: 14px; }
.jv-dash .act .mbars { display: inline-flex; align-items: flex-end; gap: 2px; height: 20px; }
.jv-dash .act .mbars i { width: 3px; min-height: 2px; background: linear-gradient(0deg, #087BFF, #00CFFF 70%, #E6F8FF); box-shadow: 0 0 4px rgba(0,207,255,.5); transition: height .09s linear; }
.jv-dash .act .mt { color: #E6F8FF; letter-spacing: .08em; text-transform: none; font-size: 12px; max-width: 260px; overflow: hidden; text-overflow: ellipsis; }
.jv-dash .act .mt small { color: rgba(189,239,255,.5); margin-left: 8px; font-size: 11px; }
.jv-dash .act .pcs { display: inline-flex; gap: 14px; }
.jv-dash .act .pc { display: inline-flex; align-items: center; gap: 6px; color: #E6F8FF; letter-spacing: .14em; }
.jv-dash .act .pc i { width: 7px; height: 7px; border-radius: 50%; background: var(--c); box-shadow: 0 0 9px var(--c); }
.jv-dash .act .pc.off i { animation: jv-pc-blink 1.2s ease-in-out infinite; }
.jv-dash .act .pc small { color: var(--c); letter-spacing: .06em; text-transform: none; font-size: 10.5px; }
@keyframes jv-pc-blink { 50% { opacity: .35; } }
.jv-dash .act .sep { width: 1px; height: 14px; background: rgba(0,207,255,.22); }

/* fondo */
.jv-dash .bg .grid line { stroke: rgba(0,207,255,.09); stroke-width: 1; }
.jv-dash .bg .arc { fill: none; stroke: rgba(0,207,255,.12); stroke-width: 1; }
.jv-dash .bg .arc.hi { stroke: rgba(0,207,255,.28); stroke-dasharray: 2 10; }
.jv-dash .bg .lead { fill: none; stroke: rgba(0,207,255,.3); stroke-width: 1; }
.jv-dash .bg .pulse { fill: none; stroke: #9FE6FF; stroke-width: 1.4; stroke-dasharray: 24 900; filter: drop-shadow(0 0 4px #00CFFF); animation: jv-dash-run 4.5s linear infinite; }
.jv-dash .bg .node { fill: #00CFFF; filter: drop-shadow(0 0 4px #00CFFF); }
.jv-dash .bg .tick { stroke: rgba(0,207,255,.35); stroke-width: 1; }
@keyframes jv-dash-run { from { stroke-dashoffset: 924; } to { stroke-dashoffset: 0; } }
.jv-dash .pick { margin-left: 2px; width: 20px; height: 20px; border: 0; border-radius: 50%; padding: 0; cursor: pointer; display: grid; place-items: center;
  background: none; opacity: 0; transition: opacity .2s, background .2s; }
.jv-dash .card:hover .pick, .jv-dash .pick.on { opacity: 1; }
.jv-dash .pick:hover, .jv-dash .pick.on { background: rgba(0,207,255,.14); }
.jv-dash .pick svg { width: 12px; height: 12px; stroke: #9FE6FF; fill: none; stroke-width: 1.6; stroke-linecap: round; }
.jv-dash .card.clock-card .pick { position: absolute; right: 10px; top: 10px; }
.jv-dash .add { pointer-events: auto; border: 0; cursor: pointer; border-radius: 14px; padding: 10px 14px; text-align: left; opacity: 0; transition: opacity .25s;
  font: 10px/1 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; letter-spacing: .26em; text-transform: uppercase; color: rgba(159,230,255,.6);
  background: none; box-shadow: inset 0 0 0 1px rgba(0,207,255,.12); }
.jv-dash .col.l:hover .add, .jv-dash .add.on { opacity: 1; }
.jv-dash .add:hover { color: #F0FBFF; box-shadow: inset 0 0 0 1px rgba(0,207,255,.4); }
.jv-dash .menu { position: absolute; z-index: 5; width: 248px; padding: 8px; border-radius: 14px; pointer-events: auto;
  background: linear-gradient(160deg, rgba(10,26,46,.94), rgba(5,11,20,.94)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.28), 0 18px 40px rgba(0,0,0,.5), 0 0 24px rgba(0,207,255,.1);
  backdrop-filter: blur(14px); animation: jv-dash-menu .18s ease-out; }
@keyframes jv-dash-menu { from { opacity: 0; transform: translateX(-6px); } }
.jv-dash .menu .mh { font-size: 9px; letter-spacing: .28em; text-transform: uppercase; color: rgba(159,230,255,.5); padding: 6px 10px 8px; }
.jv-dash .menu button { display: grid; grid-template-columns: 14px 1fr; column-gap: 10px; align-items: center; width: 100%; border: 0; background: none; cursor: pointer; text-align: left;
  padding: 7px 10px; border-radius: 9px; color: #DDF5FF; font: 13px/1.2 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; }
.jv-dash .menu button small { grid-column: 2; font-size: 11px; color: rgba(159,230,255,.5); margin-top: 2px; }
.jv-dash .menu button i { width: 7px; height: 7px; border-radius: 50%; box-shadow: inset 0 0 0 1px rgba(0,207,255,.5); }
.jv-dash .menu button.cur i { background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
.jv-dash .menu button.used { opacity: .45; }
.jv-dash .menu button:hover:not(:disabled) { background: linear-gradient(90deg, rgba(0,207,255,.16), rgba(0,207,255,.02)); }
.jv-dash .menu button:disabled { opacity: .3; cursor: default; }
.jv-dash .menu .row { display: flex; gap: 4px; border-top: 1px solid rgba(0,207,255,.12); margin-top: 6px; padding-top: 6px; }
.jv-dash .menu .row button { display: block; text-align: center; padding: 7px 4px; font-size: 11px; letter-spacing: .06em; color: rgba(207,239,255,.8); }
.jv-dash .menu .row button.rm:hover { color: #FFB4B4; background: rgba(255,107,107,.1); }
@media (prefers-reduced-motion: reduce) { .jv-dash .bg .pulse, .jv-dash .hd .lv { animation: none; } .jv-dash .bg .pulse { display: none; } }
`;

const ACT_COLOR: Partial<Record<CoreActivity, string>> = {
  listening: '#E6F8FF', speaking: '#E6F8FF', waiting: '#8A5CFF', error: '#FFB547', offline: '#5B6B80', processing: '#087BFF', planning: '#087BFF', analyzing: '#087BFF', executing: '#087BFF',
};

const WX_ICON: Record<DashWeather['condition'], string> = {
  clear: 'M26 14v-6M26 44v6M14 26H8M44 26h6M17.5 17.5l-4-4M34.5 34.5l4 4M34.5 17.5l4-4M17.5 34.5l-4 4M26 18a8 8 0 100 16 8 8 0 000-16z',
  clouds: 'M16 36h22a8 8 0 000-16 11 11 0 00-21-2 8 8 0 00-1 18z',
  rain: 'M16 30h22a8 8 0 000-16 11 11 0 00-21-2 8 8 0 00-1 18zM18 36l-2 6M26 36l-2 6M34 36l-2 6',
  storm: 'M16 30h22a8 8 0 000-16 11 11 0 00-21-2 8 8 0 00-1 18zM27 32l-4 7h6l-4 7',
  snow: 'M16 30h22a8 8 0 000-16 11 11 0 00-21-2 8 8 0 00-1 18zM19 38v4M17 40h4M27 38v4M25 40h4M35 38v4M33 40h4',
  fog: 'M10 22h32M14 28h28M10 34h30M16 40h22',
};
const WX_ES: Record<DashWeather['condition'], string> = { clear: 'despejado', clouds: 'nublado', rain: 'lluvia', storm: 'tormenta', snow: 'nieve', fog: 'niebla' };
const TONE: Record<DashNotice['tone'], string> = { info: '#00CFFF', attention: '#FFB547', ok: '#4FE3B0', error: '#FF6B6B' };

const NS = 'http://www.w3.org/2000/svg';

export class Dashboard {
  readonly el: HTMLDivElement;
  private readonly bg: SVGSVGElement;
  private readonly left: HTMLDivElement;
  private readonly right: HTMLDivElement;
  private readonly act: HTMLDivElement;
  private readonly cards = new Map<string, { el: HTMLElement; body: HTMLElement; sig: string }>();
  private readonly wave: HTMLElement[] = [];
  private bgSig = '';
  private actSig = '';
  private actMusic = '';
  private clockSig = '';
  private visible = false;
  private layout: DashWidget[];
  private menu: HTMLElement | null = null;
  private addBtn: HTMLButtonElement | null = null;
  private last: DashboardData | null = null;

  private readonly tabs: HTMLElement;
  private readonly acts: HTMLElement;

  /** @param onNav abre o cierra una vista (panel) o alterna una acción ('captions'). */
  constructor(
    host: HTMLElement,
    private readonly onNav: (k: string) => void = () => {},
    /** Avisa cuando ale cambia las tarjetas (para guardarlo también en el núcleo). */
    private readonly onLayout: (ids: DashWidget[]) => void = () => {},
    layout?: readonly DashWidget[],
  ) {
    this.layout = cleanLayout(layout) ?? loadLayout() ?? [...DASH_DEFAULT];
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-dash-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-dash-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-dash off';
    this.bg = doc.createElementNS(NS, 'svg');
    this.bg.setAttribute('class', 'bg');
    this.bg.setAttribute('aria-hidden', 'true');
    this.left = doc.createElement('div');
    this.left.className = 'col l';
    this.right = doc.createElement('div');
    this.right.className = 'col r';
    this.act = doc.createElement('div');
    this.act.className = 'act';
    this.act.setAttribute('role', 'status');
    const brand = doc.createElement('div');
    brand.className = 'brand';
    brand.innerHTML = '<div class="n">J.A.R.V.I.S.</div><div class="s">Asistente personal · 2.0</div>';
    this.tabs = doc.createElement('nav');
    this.tabs.className = 'tabs';
    this.tabs.setAttribute('aria-label', 'Vistas');
    for (const [k, label] of TABS) {
      const b = doc.createElement('button');
      b.type = 'button';
      b.dataset.k = k;
      b.textContent = label;
      b.addEventListener('click', () => this.onNav(k));
      this.tabs.append(b);
    }
    this.acts = doc.createElement('div');
    this.acts.className = 'acts';
    for (const [k, label, d] of ACTIONS) {
      const b = doc.createElement('button');
      b.type = 'button';
      b.dataset.k = k;
      b.setAttribute('aria-label', label);
      b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${d}"/></svg><span class="tip"></span>`;
      b.querySelector('.tip')!.textContent = label;
      b.addEventListener('click', () => this.onNav(k));
      this.acts.append(b);
    }
    this.el.append(this.bg, brand, this.tabs, this.left, this.right, this.act, this.acts);
    host.append(this.el);
    this.build();
    doc.addEventListener('pointerdown', (e) => {
      if (this.menu && !this.menu.contains(e.target as Node) && !(e.target as Element).closest?.('.pick, .add')) this.closeMenu();
    });
    doc.addEventListener('keydown', (e) => { if (e.key === 'Escape') this.closeMenu(); });
  }

  /** Tarjetas actuales de la columna izquierda, en orden. */
  get widgets(): readonly DashWidget[] {
    return this.layout;
  }

  /** Cambia las tarjetas de la columna (orden incluido). Guarda la elección. */
  setLayout(ids: readonly DashWidget[]): void {
    const next = cleanLayout(ids) ?? [];
    if (next.join() === this.layout.join()) return;
    this.layout = next;
    saveLayout(next);
    this.onLayout([...next]);
    this.build();
  }

  private build(): void {
    this.closeMenu();
    this.left.replaceChildren();
    this.cards.clear();
    this.clockSig = '';
    this.bgSig = '';
    for (const id of this.layout) this.card(this.left, id, DASH_WIDGETS.find((w) => w.id === id)!.title);
    const doc = this.left.ownerDocument;
    if (this.layout.length < DASH_MAX) {
      const add = doc.createElement('button');
      add.type = 'button';
      add.className = 'add';
      add.textContent = '+ Agregar tarjeta';
      add.addEventListener('click', () => this.openMenu(add, null));
      this.left.append(add);
      this.addBtn = add;
    } else this.addBtn = null;
    if (!this.visible) {
      for (const c of this.cards.values()) c.el.style.pointerEvents = 'none';
      if (this.addBtn) this.addBtn.style.pointerEvents = 'none';
    }
    if (this.last) this.render(this.last);
  }

  /** Menú para elegir qué va en una tarjeta (slot) o agregar una nueva (slot null). */
  private openMenu(anchor: HTMLElement, slot: number | null): void {
    const reopen = this.menu?.dataset.slot !== String(slot);
    this.closeMenu();
    if (!reopen) return;
    const doc = this.el.ownerDocument;
    const m = doc.createElement('div');
    m.className = 'menu';
    m.dataset.slot = String(slot);
    m.setAttribute('role', 'menu');
    m.append(el(doc, 'div', 'mh', slot === null ? 'Agregar tarjeta' : 'Mostrar acá'));
    const cur = slot === null ? null : this.layout[slot]!;
    for (const w of DASH_WIDGETS) {
      const b = doc.createElement('button');
      b.type = 'button';
      b.setAttribute('role', 'menuitem');
      const used = this.layout.includes(w.id) && w.id !== cur;
      b.className = w.id === cur ? 'cur' : used ? 'used' : '';
      b.append(el(doc, 'i', '', ''), el(doc, 'span', '', w.title), el(doc, 'small', '', used ? 'Ya está en la columna · la muevo acá' : w.hint));
      b.addEventListener('click', () => {
        const next = this.layout.filter((x) => x !== w.id);
        if (slot === null) next.push(w.id);
        else {
          const at = Math.min(slot, next.length);
          if (cur && cur !== w.id) next.splice(next.indexOf(cur), 1, w.id);
          else if (!cur || cur === w.id) next.splice(at, 0, w.id);
        }
        this.setLayout(next);
        this.closeMenu();
      });
      m.append(b);
    }
    if (slot !== null) {
      const row = el(doc, 'div', 'row', '');
      const mk = (label: string, cls: string, ok: boolean, fn: () => void) => {
        const b = doc.createElement('button');
        b.type = 'button';
        b.className = cls;
        b.textContent = label;
        b.disabled = !ok;
        b.addEventListener('click', () => { fn(); this.closeMenu(); });
        row.append(b);
      };
      const move = (dir: number) => {
        const next = [...this.layout];
        const [x] = next.splice(slot, 1);
        next.splice(slot + dir, 0, x!);
        this.setLayout(next);
      };
      mk('↑ Subir', '', slot > 0, () => move(-1));
      mk('↓ Bajar', '', slot < this.layout.length - 1, () => move(1));
      mk('Quitar', 'rm', this.layout.length > 1, () => this.setLayout(this.layout.filter((_, i) => i !== slot)));
      m.append(row);
    }
    const r = anchor.getBoundingClientRect();
    const host = this.el.getBoundingClientRect();
    const card = anchor.closest('.card, .add')!.getBoundingClientRect();
    m.style.left = `${card.right - host.left + 12}px`;
    m.style.top = `${Math.max(16, r.top - host.top - 8)}px`;
    this.el.append(m);
    const mh = m.getBoundingClientRect();
    if (mh.bottom > host.bottom - 16) m.style.top = `${Math.max(16, host.bottom - host.top - mh.height - 16)}px`;
    this.menu = m;
    anchor.classList.add('on');
  }

  private closeMenu(): void {
    this.menu?.remove();
    this.menu = null;
    for (const b of this.el.querySelectorAll('.pick.on, .add.on')) b.classList.remove('on');
  }

  get isVisible(): boolean {
    return this.visible;
  }

  private card(col: HTMLElement, id: string, title: string): void {
    const doc = col.ownerDocument;
    const el = doc.createElement('section');
    el.className = 'card';
    el.dataset.card = id;
    el.setAttribute('aria-label', title);
    const hd = doc.createElement('div');
    hd.className = 'hd';
    const ix = doc.createElement('span');
    ix.className = 'ix';
    ix.textContent = `0${this.cards.size + 1}`;
    const t = doc.createElement('span');
    t.textContent = title;
    const sp = doc.createElement('span');
    sp.className = 'sp';
    const lv = doc.createElement('span');
    lv.className = 'lv';
    lv.hidden = true;
    const pick = doc.createElement('button');
    pick.type = 'button';
    pick.className = 'pick';
    pick.setAttribute('aria-label', `Elegir qué mostrar en ${title}`);
    pick.title = 'Elegir qué mostrar acá';
    pick.innerHTML = '<svg viewBox="0 0 12 12"><path d="M2 4.5l4-3 4 3M2 7.5l4 3 4-3"/></svg>';
    pick.addEventListener('click', (e) => {
      e.stopPropagation();
      this.openMenu(pick, this.layout.indexOf(id as DashWidget));
    });
    hd.append(ix, t, sp, lv, pick);
    const body = doc.createElement('div');
    el.append(hd, body);
    if (id === 'clock') {
      hd.hidden = true;
      el.classList.add('clock-card');
      el.append(pick);
    }
    col.append(el);
    this.cards.set(id, { el, body, sig: '' });
  }

  /**
   * @param core centro y diámetro del núcleo (CSS px de la ventana)
   * @param size tamaño de la ventana (CSS px)
   */
  update(d: DashboardData, core: { x: number; y: number; d: number }, size: { w: number; h: number }, visible: boolean): void {
    if (visible !== this.visible) {
      this.visible = visible;
      this.el.classList.toggle('off', !visible);
      for (const c of this.cards.values()) c.el.style.pointerEvents = visible ? '' : 'none';
      this.act.style.pointerEvents = visible ? '' : 'none';
      this.tabs.style.pointerEvents = visible ? '' : 'none';
      this.acts.style.pointerEvents = visible ? '' : 'none';
      if (this.addBtn) this.addBtn.style.pointerEvents = visible ? '' : 'none';
      if (!visible) this.closeMenu();
    }
    if (!visible) return;
    this.background(core, size);
    this.last = d;
    this.render(d);
    this.activity(d);
    this.media(d.media);
    for (const b of this.tabs.querySelectorAll<HTMLElement>('button')) b.classList.toggle('on', (d.open ?? []).includes(b.dataset.k!));
    for (const b of this.acts.querySelectorAll<HTMLElement>('button')) b.classList.toggle('on', (d.open ?? []).includes(b.dataset.k!) || (b.dataset.k === 'captions' && d.captions === false));
  }

  private render(d: DashboardData): void {
    const has = (id: DashWidget) => this.cards.has(id);
    if (has('clock')) this.clock(d);
    if (has('mu')) this.mediaCard(d.media);
    if (has('ag')) this.fill('ag', d.events ? JSON.stringify(d.events.slice(0, 4)) + Math.floor(d.ts / 60_000) : 'na', (b) => this.agenda(b, d.events, d.ts));
    if (has('td')) this.fill('td', d.todos ? JSON.stringify(d.todos.slice(0, 6)) : 'na', (b) => this.todo(b, d.todos));
    if (has('nt')) this.fill('nt', d.notices.length ? d.notices.slice(0, 4).map((n) => n.id).join() + Math.floor(d.ts / 60_000) : 'na', (b) => this.notices(b, d.notices, d.ts));
    if (has('wx')) this.fill('wx', d.weather ? `${d.weather.tempC.toFixed(0)}|${d.weather.condition}|${d.weather.place}|${d.weather.highC}|${d.weather.lowC}` : `na|${d.weatherNote ?? ''}`, (b) => this.weather(b, d.weather, d.weatherNote));
    if (has('sys')) this.fill('sys', d.system ? JSON.stringify([d.system.cpu, d.system.gpu, d.system.ramGb, d.system.vramGb, d.system.temps, d.system.cpuSeries.length, d.system.cpuSeries.at(-1)]) : 'na', (b) => this.sys(b, d.system));
    if (has('net')) this.fill('net', d.network ? `${Math.round((d.network.downBps ?? -1) / 1e4)}|${Math.round((d.network.upBps ?? -1) / 1e4)}|${d.network.pingMs}|${d.network.downSeries.length}` : 'na', (b) => this.net(b, d.network));
  }

  hit(x: number, y: number): boolean {
    if (!this.visible) return false;
    const inside = (r: DOMRect) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    for (const c of this.cards.values()) if (inside(c.el.getBoundingClientRect())) return true;
    if (this.menu && inside(this.menu.getBoundingClientRect())) return true;
    if (this.addBtn && inside(this.addBtn.getBoundingClientRect())) return true;
    return inside(this.act.getBoundingClientRect()) || inside(this.tabs.getBoundingClientRect()) || inside(this.acts.getBoundingClientRect());
  }

  private fill(id: string, sig: string, fn: (body: HTMLElement) => void): void {
    const c = this.cards.get(id)!;
    if (c.sig === sig) return;
    c.sig = sig;
    fn(c.body);
    const live = c.el.querySelector<HTMLElement>('.hd .lv');
    if (live) live.hidden = sig.startsWith('na');
  }

  private na(body: HTMLElement, what: string, how: string): void {
    const doc = body.ownerDocument;
    const n = doc.createElement('div');
    n.className = 'na';
    const t = doc.createElement('div');
    t.textContent = what;
    const s = doc.createElement('small');
    s.textContent = how;
    t.append(s);
    n.append(t);
    body.replaceChildren(n);
  }

  private clock(d: DashboardData): void {
    const c = this.cards.get('clock')!;
    const p = (n: number) => String(n).padStart(2, '0');
    const now = d.now;
    const sig = `${now.getHours()}:${now.getMinutes()}:${now.getSeconds()}`;
    if (sig === this.clockSig) return;
    this.clockSig = sig;
    const doc = c.body.ownerDocument;
    if (!c.body.firstChild) {
      const w = doc.createElement('div');
      w.className = 'clock';
      w.innerHTML =
        '<div class="t"></div>' +
        `<svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="28" fill="none" stroke="rgba(0,207,255,.14)" stroke-width="2"/>` +
        `<circle class="s" cx="32" cy="32" r="28" fill="none" stroke="#00CFFF" stroke-width="2" stroke-linecap="round" transform="rotate(-90 32 32)" style="filter:drop-shadow(0 0 3px #00CFFF)"/>` +
        `<text x="32" y="36" text-anchor="middle" fill="#9FE6FF" font-size="12" font-family="Segoe UI, sans-serif"></text></svg><div class="d"></div>`;
      c.body.append(w);
    }
    c.body.querySelector('.t')!.textContent = `${p(now.getHours())}:${p(now.getMinutes())}`;
    c.body.querySelector('.d')!.textContent = now.toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' });
    const C = 2 * Math.PI * 28;
    c.body.querySelector('circle.s')!.setAttribute('stroke-dasharray', `${((now.getSeconds() / 60) * C).toFixed(1)} ${C.toFixed(1)}`);
    c.body.querySelector('text')!.textContent = p(now.getSeconds());
  }

  private weather(body: HTMLElement, w: DashWeather | null, note?: string): void {
    if (!w) return this.na(body, note ? 'Clima apagado' : 'Sin fuente de clima', note ?? 'El núcleo todavía no informa el clima');
    const doc = body.ownerDocument;
    const g = doc.createElement('div');
    g.className = 'wx';
    const svg = doc.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 52 52');
    const path = doc.createElementNS(NS, 'path');
    path.setAttribute('d', WX_ICON[w.condition]);
    svg.append(path);
    const tc = el(doc, 'div', 'tc', `${Math.round(w.tempC)}°`);
    const pl = el(doc, 'div', 'pl', `${w.place} · ${WX_ES[w.condition]}`);
    const hl = el(doc, 'div', 'hl', '');
    if (typeof w.highC === 'number') hl.append(el(doc, 'div', '', `máx ${Math.round(w.highC)}°`));
    if (typeof w.lowC === 'number') hl.append(el(doc, 'div', '', `mín ${Math.round(w.lowC)}°`));
    g.append(svg, tc, hl, pl);
    body.replaceChildren(g);
  }

  private sys(body: HTMLElement, s: DashboardData['system']): void {
    if (!s) return this.na(body, 'Sin métricas', 'Esperando al puente de Windows');
    const doc = body.ownerDocument;
    const grid = el(doc, 'div', 'sys', '');
    const m = (k: string, v: number | null | undefined, unit: string, frac: number | null) => {
      const w = el(doc, 'div', 'm', '');
      w.append(el(doc, 'span', 'k', k));
      const val = el(doc, 'span', 'v', typeof v === 'number' ? (unit === '%' ? String(Math.round(v)) : v.toFixed(1)) : '—');
      if (typeof v === 'number') val.append(el(doc, 'small', '', unit));
      const b = el(doc, 'span', 'b', '');
      const i = el(doc, 'i', '', '');
      const f = frac ?? 0;
      i.style.width = `${Math.round(Math.min(1, Math.max(0, f)) * 100)}%`;
      w.style.setProperty('--c', f >= 0.9 ? '#FF6B6B' : f >= 0.75 ? '#FFB547' : '#00CFFF');
      b.append(i);
      w.append(val, b);
      grid.append(w);
    };
    m('CPU', s.cpu, '%', typeof s.cpu === 'number' ? s.cpu / 100 : null);
    m('GPU', s.gpu, '%', typeof s.gpu === 'number' ? s.gpu / 100 : null);
    m('RAM', s.ramGb, 'GB', s.ramGb != null && s.ramTotalGb ? s.ramGb / s.ramTotalGb : null);
    const parts: Node[] = [grid];
    if (s.cpuSeries.length > 2 || s.gpuSeries.length > 2) {
      parts.push(graph(doc, [[s.cpuSeries, '#00CFFF'], [s.gpuSeries, '#8A5CFF']], 36));
      const lg = el(doc, 'div', 'legend', '');
      const li = (c: string, t: string) => {
        const s2 = el(doc, 'span', '', '');
        const i = el(doc, 'i', '', '');
        i.style.background = c;
        s2.append(i, doc.createTextNode(t));
        return s2;
      };
      lg.append(li('#00CFFF', 'CPU'), li('#8A5CFF', 'GPU'));
      void lg;
    }
    if (s.temps.length) {
      const t = el(doc, 'div', 'temps', '');
      const hot = s.temps.reduce((a, b) => (b[1] > a[1] ? b : a));
      for (const [n, c] of [hot]) {
        const sp = el(doc, 'span', '', `${n}`);
        sp.append(el(doc, 'b', '', `${Math.round(c)}°C`));
        t.append(sp);
      }
      parts.push(t);
    }
    body.replaceChildren(...parts);
  }

  private net(body: HTMLElement, n: DashboardData['network']): void {
    if (!n) return this.na(body, 'Sin datos de red', 'El puente todavía no mide la conexión');
    const doc = body.ownerDocument;
    const g = el(doc, 'div', 'net', '');
    const v = (k: string, bps: number | null) => {
      const w = el(doc, 'div', '', '');
      const val = el(doc, 'div', 'v', '—');
      if (bps !== null) {
        const [num, unit] = rate(bps);
        val.textContent = num;
        val.append(el(doc, 'small', '', unit));
      }
      w.append(el(doc, 'div', 'k', k), val);
      g.append(w);
    };
    v('↓ Bajada', n.downBps);
    v('↑ Subida', n.upBps);
    const parts: Node[] = [g];
    if (n.downSeries.length > 2) {
      const max = Math.max(...n.downSeries, 1);
      parts.push(graph(doc, [[n.downSeries.map((x) => (x / max) * 100), '#00CFFF']], 24));
    }

    body.replaceChildren(...parts);
  }

  private agenda(body: HTMLElement, evs: DashEvent[] | null, ts: number): void {
    if (!evs) return this.na(body, 'Sin calendario conectado', 'Cuando el núcleo lo conecte, aparecen acá');
    const doc = body.ownerDocument;
    if (!evs.length) return body.replaceChildren(el(doc, 'div', 'na', 'Nada en agenda'));
    const out: HTMLElement[] = [];
    for (const e of evs.slice(0, 4)) {
      const d = new Date(e.start);
      const row = el(doc, 'div', `ev${e.start - ts < 60 * 60_000 && e.start >= ts ? ' soon' : ''}`, '');
      const h = el(doc, 'div', 'h', `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`);
      h.append(el(doc, 'small', '', dayLabel(d, new Date(ts))));
      row.append(h, el(doc, 'div', 'ti', e.title), el(doc, 'div', 'lo', e.location ?? (e.start >= ts ? `en ${until(e.start - ts)}` : 'en curso')));
      out.push(row);
    }
    body.replaceChildren(...out);
  }

  private todo(body: HTMLElement, todos: DashTodo[] | null): void {
    if (!todos) return this.na(body, 'Sin lista de pendientes', 'Pedile a JARVIS que anote algo');
    const doc = body.ownerDocument;
    if (!todos.length) return body.replaceChildren(el(doc, 'div', 'na', 'Todo hecho'));
    const sorted = [...todos].sort((a, b) => Number(a.done) - Number(b.done));
    body.replaceChildren(
      ...sorted.slice(0, 5).map((t) => {
        const r = el(doc, 'div', `td${t.done ? ' done' : ''}`, '');
        r.append(el(doc, 'i', '', ''), el(doc, 'span', '', t.text));
        if (t.due) {
          const d = new Date(t.due);
          r.append(el(doc, 'small', '', d.toLocaleDateString('es-AR', { weekday: 'short', day: 'numeric' })));
        }
        return r;
      }),
    );
  }

  private notices(body: HTMLElement, ns: DashNotice[], ts: number): void {
    const doc = body.ownerDocument;
    if (!ns.length) return this.na(body, 'Sin novedades', 'Avisos de JARVIS, tareas y errores');
    body.replaceChildren(
      ...ns.slice(0, 4).map((n) => {
        const r = el(doc, 'div', 'nt', '');
        const i = el(doc, 'i', '', '');
        r.style.setProperty('--c', TONE[n.tone]);
        r.append(i, el(doc, 'div', 'ti', n.title), el(doc, 'div', 'w', `hace ${until(Math.max(0, ts - n.at))}`));
        if (n.body) r.append(el(doc, 'div', 'bd', n.body));
        return r;
      }),
    );
  }

  private media(m: DashMedia | null): void {
    let host = this.act.querySelector<HTMLElement>('.mus');
    if (!m) {
      host?.remove();
      this.actMusic = '';
      return;
    }
    const doc = this.act.ownerDocument;
    const sig = `${m.app}|${m.title}|${m.artist}|${m.playing}`;
    if (!host || this.actMusic !== sig) {
      this.actMusic = sig;
      host?.remove();
      host = el(doc, 'span', 'mus', '');
      const bars = el(doc, 'span', 'mbars', '');
      for (let i = 0; i < 16; i++) bars.append(el(doc, 'i', '', ''));
      const t = el(doc, 'span', 'mt', m.title ?? m.app);
      if (m.artist) t.append(el(doc, 'small', '', m.artist));
      host.append(el(doc, 'span', 'sep', ''), bars, t);
      this.act.append(host);
    }
    const bars = host.querySelectorAll<HTMLElement>('.mbars i');
    bars.forEach((b, i) => {
      const src = m.bands.length ? m.bands[Math.min(m.bands.length - 1, Math.floor((i / bars.length) * m.bands.length))]! : 0;
      b.style.height = `${Math.round(2 + (m.playing ? src : 0) * 18)}px`;
    });
  }

  private mediaCard(m: DashMedia | null): void {
    const c = this.cards.get('mu');
    if (!c) return;
    const sig = m ? `${m.app}|${m.title}|${m.artist}|${m.playing}` : 'na';
    if (c.sig !== sig) {
      c.sig = sig;
      const live = c.el.querySelector<HTMLElement>('.hd .lv');
      if (live) live.hidden = !m?.playing;
      if (!m) this.na(c.body, 'Nada sonando', 'El puente informa la música que suena');
      else {
        const doc = c.body.ownerDocument;
        const w = el(doc, 'div', `mu${m.playing ? '' : ' paused'}`, '');
        w.append(el(doc, 'div', 'ti', m.title ?? m.app), el(doc, 'div', 'ar', [m.artist, m.app].filter(Boolean).join(' · ')));
        const bars = el(doc, 'div', 'bars', '');
        for (let i = 0; i < 24; i++) bars.append(el(doc, 'i', '', ''));
        w.append(bars);
        const pr = el(doc, 'div', 'pr', '');
        pr.hidden = true;
        pr.append(el(doc, 'span', 'a', ''), el(doc, 'span', 'line', ''), el(doc, 'span', 'b', ''));
        pr.querySelector('.line')!.append(el(doc, 'i', '', ''));
        w.append(pr);
        c.body.replaceChildren(w);
      }
    }
    if (!m) return;
    // Avance del tema: solo si el puente informa posición y duración.
    const pr = c.body.querySelector<HTMLElement>('.pr');
    if (pr) {
      const ok = typeof m.positionS === 'number' && typeof m.durationS === 'number' && m.durationS > 0;
      pr.hidden = !ok;
      if (ok) {
        const mmss = (x: number) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, '0')}`;
        pr.querySelector('.a')!.textContent = mmss(m.positionS!);
        pr.querySelector('.b')!.textContent = mmss(m.durationS!);
        (pr.querySelector('.line i') as HTMLElement).style.width = `${Math.min(100, (m.positionS! / m.durationS!) * 100).toFixed(1)}%`;
      }
    }
    // Barras por cuadro (solo niveles reales; en pausa quedan bajas).
    const bars = c.body.querySelectorAll<HTMLElement>('.bars i');
    const n = bars.length;
    bars.forEach((b, i) => {
      const src = m.bands.length ? m.bands[Math.min(m.bands.length - 1, Math.floor((i / n) * m.bands.length))]! : 0;
      b.style.height = `${Math.round(2 + (m.playing ? src : 0) * 38)}px`;
    });
  }

  private activity(d: DashboardData): void {
    const doc = this.act.ownerDocument;
    const sig = `${(d.pieces ?? []).map((p) => p.tone + p.note).join(',')}|${d.activity}|${d.connected}|${d.modules.ready}/${d.modules.total}|${d.modules.colors.join('')}|${d.tasks}`;
    if (sig !== this.actSig) {
      this.actSig = sig;
      const st = el(doc, 'span', 'st', '');
      const dot = el(doc, 'i', '', '');
      st.style.setProperty('--c', ACT_COLOR[d.activity] ?? '#00CFFF');
      st.append(dot, doc.createTextNode(d.connected === false ? 'JARVIS · sin conexión' : `JARVIS · ${d.activity === 'idle' ? 'en reposo' : ACTIVITY_LABEL_ES[d.activity]}`));
      const sep = () => el(doc, 'span', 'sep', '');
      const wave = el(doc, 'span', 'wave', '');
      this.wave.length = 0;
      for (let i = 0; i < 28; i++) {
        const b = el(doc, 'i', '', '');
        wave.append(b);
        this.wave.push(b);
      }
      const parts: Node[] = [st, wave];
      if (d.pieces?.length) {
        const box = el(doc, 'span', 'pcs', '');
        for (const p of d.pieces) {
          const s = el(doc, 'span', 'pc ' + p.tone, '');
          s.style.setProperty('--c', PIECE_COLOR[p.tone]);
          s.title = `${p.label}: ${p.note}`;
          s.append(el(doc, 'i', '', ''), doc.createTextNode(p.label));
          if (p.tone !== 'ok') s.append(el(doc, 'small', '', p.note));
          box.append(s);
        }
        parts.push(sep(), box);
      }
      if (d.modules.total) {
        const m = el(doc, 'span', '', 'Módulos');
        m.append(el(doc, 'b', '', `${d.modules.ready}/${d.modules.total}`));
        const dots = el(doc, 'span', 'mods', '');
        for (const c of d.modules.colors) {
          const i = el(doc, 'i', '', '');
          i.style.setProperty('--c', c);
          dots.append(i);
        }
        m.append(dots);
        parts.push(sep(), m);
      }
      const t = el(doc, 'span', '', 'Tareas');
      t.append(el(doc, 'b', '', d.tasks ? String(d.tasks) : 'ninguna'));
      parts.push(sep(), t);
      this.act.replaceChildren(...parts);
      this.actMusic = '';
    }
    // Onda: la voz real (micrófono o TTS) modula; en reposo, una línea quieta.
    const n = this.wave.length;
    const t = d.ts / 1000;
    this.wave.forEach((b, i) => {
      const env = Math.sin((i / (n - 1)) * Math.PI);
      const h = 2 + env * (d.voiceLevel * 18 * (0.6 + 0.4 * Math.sin(t * 9 + i * 1.7)) + 1.5);
      b.style.height = `${h.toFixed(1)}px`;
    });
  }

  /** Fondo de precisión: grilla de piso, arcos, guías a las tarjetas con un pulso que viaja. */
  private background(core: { x: number; y: number; d: number }, size: { w: number; h: number }): void {
    const cards = [...this.cards.values()].map((c) => c.el.getBoundingClientRect());
    const host = this.el.getBoundingClientRect();
    const sig = `${Math.round(core.x)}|${Math.round(core.y)}|${Math.round(core.d)}|${size.w}|${size.h}|${cards.map((r) => `${Math.round(r.top)}:${Math.round(r.height)}`).join(',')}`;
    if (sig === this.bgSig) return;
    this.bgSig = sig;
    const { w, h } = size;
    this.bg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    const R = core.d / 2;
    const out: string[] = [];
    out.push(frameSvg(w, h, core.y));
    // Rayos de precisión desde el núcleo (como la referencia) y el haz horizontal que sigue en el otro monitor.
    for (const deg of [-150, -122, -58, -30, 30, 58, 122, 150]) {
      const r = (deg * Math.PI) / 180;
      const x1 = core.x + Math.cos(r) * R * 1.3;
      const y1 = core.y + Math.sin(r) * R * 1.3;
      const x2 = core.x + Math.cos(r) * R * 2.6;
      const y2 = core.y + Math.sin(r) * R * 2.6;
      out.push(`<line class="spoke" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"/>`);
    }
    out.push(`<defs><linearGradient id="jv-beam" x1="0" x2="1"><stop offset="0" stop-color="#00CFFF" stop-opacity="0"/><stop offset=".5" stop-color="#9FE6FF" stop-opacity=".9"/><stop offset="1" stop-color="#00CFFF" stop-opacity=".35"/></linearGradient></defs>`);
    out.push(`<line class="beam" x1="${(core.x + R * 1.27).toFixed(1)}" y1="${core.y}" x2="${w}" y2="${core.y}"/>`);
    out.push(`<line class="beam" x1="${(core.x - R * 1.27).toFixed(1)}" y1="${core.y}" x2="${(core.x - R * 1.6).toFixed(1)}" y2="${core.y}"/>`);
    // Anillos de precisión fuera del núcleo, con marcas.
    out.push(`<circle class="arc" cx="${core.x}" cy="${core.y}" r="${(R * 1.18).toFixed(1)}"/>`);
    out.push(`<circle class="arc hi" cx="${core.x}" cy="${core.y}" r="${(R * 1.26).toFixed(1)}"/>`);
    for (let a = 0; a < 360; a += 6) {
      const rad = (a * Math.PI) / 180;
      const r1 = R * 1.18;
      const r2 = R * (a % 30 === 0 ? 1.215 : 1.195);
      out.push(`<line class="tick" x1="${(core.x + Math.cos(rad) * r1).toFixed(1)}" y1="${(core.y + Math.sin(rad) * r1).toFixed(1)}" x2="${(core.x + Math.cos(rad) * r2).toFixed(1)}" y2="${(core.y + Math.sin(rad) * r2).toFixed(1)}"/>`);
    }
    // Guías: del anillo del núcleo a cada tarjeta (codo a 45°), con nodo y pulso.
    cards.forEach((r, i) => {
      if (!r.width) return;
      const left = r.left + r.width / 2 < core.x;
      const ty = r.top - host.top + Math.min(26, r.height / 2);
      const tx = left ? r.right - host.left : r.left - host.left;
      const ang = Math.atan2(ty - core.y, tx - core.x);
      const sx = core.x + Math.cos(ang) * R * 1.18;
      const sy = core.y + Math.sin(ang) * R * 1.18;
      const mx = left ? tx + 40 : tx - 40;
      // Curva suave (sin codos): sale tangente al anillo y entra horizontal a la tarjeta.
      const c1x = sx + Math.cos(ang) * 60;
      const c1y = sy + Math.sin(ang) * 60;
      const d = `M${sx.toFixed(1)},${sy.toFixed(1)} C${c1x.toFixed(1)},${c1y.toFixed(1)} ${mx.toFixed(1)},${ty.toFixed(1)} ${tx.toFixed(1)},${ty.toFixed(1)}`;
      out.push(`<path class="lead" d="${d}"/>`);
      out.push(`<path class="pulse" d="${d}" style="animation-delay:${(-i * 0.7).toFixed(1)}s"/>`);
      out.push(`<circle class="node" cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="2.2"/>`);
      out.push(`<circle class="node" cx="${tx.toFixed(1)}" cy="${ty.toFixed(1)}" r="1.8"/>`);
    });
    this.bg.innerHTML = out.join('');
  }
}

/** Marco angular del monitor (referencia): bordes con muescas arriba/abajo y esquinas encendidas. */
export function frameSvg(w: number, h: number, beamY: number): string {
  const m = 16;
  const b = h - 58; // deja libre la franja de la barra de tareas
  const tl = w * 0.27;
  const tr = w * 0.73;
  const top = `M${m},${m + 40} L${m},${m} L${tl},${m} L${tl + 22},${m + 18} L${tr - 22},${m + 18} L${tr},${m} L${w - m},${m} L${w - m},${m + 40}`;
  const bot = `M${m},${b - 40} L${m},${b} L${w * 0.2},${b} L${w * 0.2 + 18},${b - 12} L${w * 0.8 - 18},${b - 12} L${w * 0.8},${b} L${w - m},${b} L${w - m},${b - 40}`;
  const sideL = `M${m},${m + 40} L${m},${beamY - 60} M${m},${beamY + 60} L${m},${b - 40}`;
  const sideR = `M${w - m},${m + 40} L${w - m},${b - 40}`;
  const inner = `M${m + 14},${m + 70} L${m + 14},${b - 70}`;
  const c = (x: number, y: number, dx: number, dy: number) => `<path class="corner" d="M${x},${y} l${dx * 22},0 l0,${dy * 3} l${-dx * 19},0 l0,${dy * 19} l${-dx * 3},0 z"/>`;
  return (
    `<path class="frame" d="${top}"/><path class="frame" d="${bot}"/><path class="frame dim" d="${sideL}"/><path class="frame dim" d="${sideR}"/><path class="frame dim" d="${inner}"/>` +
    c(m, m, 1, 1) + c(w - m, m, -1, 1) + c(m, b, 1, -1) + c(w - m, b, -1, -1)
  );
}

function el(doc: Document, tag: string, cls: string, t: string): HTMLElement {
  const e = doc.createElement(tag);
  if (cls) e.className = cls;
  if (t) e.textContent = t;
  return e;
}

function graph(doc: Document, series: [number[], string][], height = 54): SVGSVGElement {
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'graph');
  svg.setAttribute('viewBox', `0 0 100 ${height}`);
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.style.height = `${height}px`;
  for (let g = 1; g < 4; g++) {
    const l = doc.createElementNS(NS, 'line');
    l.setAttribute('x1', '0');
    l.setAttribute('x2', '100');
    l.setAttribute('y1', String((height / 4) * g));
    l.setAttribute('y2', String((height / 4) * g));
    l.setAttribute('stroke', 'rgba(0,207,255,.08)');
    l.setAttribute('vector-effect', 'non-scaling-stroke');
    svg.append(l);
  }
  for (const [s, color] of series) {
    if (s.length < 2) continue;
    const pts = s.map((v, i) => `${((i / (s.length - 1)) * 100).toFixed(1)},${(height - 2 - (Math.min(100, Math.max(0, v)) / 100) * (height - 4)).toFixed(1)}`).join(' ');
    const area = doc.createElementNS(NS, 'polygon');
    area.setAttribute('points', `0,${height} ${pts} 100,${height}`);
    area.setAttribute('fill', color);
    area.setAttribute('fill-opacity', '0.07');
    const line = doc.createElementNS(NS, 'polyline');
    line.setAttribute('points', pts);
    line.setAttribute('fill', 'none');
    line.setAttribute('stroke', color);
    line.setAttribute('stroke-width', '1.3');
    line.setAttribute('vector-effect', 'non-scaling-stroke');
    svg.append(area, line);
  }
  return svg;
}

/** "12.5" + "Mb/s" a partir de bits por segundo. */
export function rate(bps: number): [string, string] {
  if (bps >= 1e9) return [(bps / 1e9).toFixed(2), 'Gb/s'];
  if (bps >= 1e6) return [(bps / 1e6).toFixed(bps >= 1e8 ? 0 : 1), 'Mb/s'];
  if (bps >= 1e3) return [(bps / 1e3).toFixed(0), 'kb/s'];
  return [String(Math.round(bps)), 'b/s'];
}

function until(ms: number): string {
  const m = Math.round(ms / 60_000);
  if (m < 1) return 'instantes';
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} h${m % 60 ? ` ${m % 60} min` : ''}`;
  return `${Math.floor(h / 24)} d`;
}

function dayLabel(d: Date, now: Date): string {
  const a = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const b = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const diff = Math.round((a - b) / 86_400_000);
  if (diff === 0) return 'hoy';
  if (diff === 1) return 'mañana';
  return d.toLocaleDateString('es-AR', { weekday: 'short' }).replace('.', '');
}

function loadLayout(): DashWidget[] | null {
  try {
    const raw = globalThis.localStorage?.getItem(LAYOUT_KEY);
    return raw ? cleanLayout(JSON.parse(raw)) : null;
  } catch {
    return null;
  }
}

function saveLayout(ids: DashWidget[]): void {
  try {
    globalThis.localStorage?.setItem(LAYOUT_KEY, JSON.stringify(ids));
  } catch {
    /* sin almacenamiento: queda solo en esta sesión */
  }
}
