/**
 * Vistazo del monitor de trabajo (principal): pocos elementos, muy cuidados.
 *
 * El monitor principal queda para trabajar. Solo muestra la hora, la fecha y un
 * testigo mínimo del estado REAL del núcleo (el mismo que deriva el director),
 * para saber qué hace JARVIS sin mirar el otro monitor. Es DOM, no 3D: el texto
 * nítido a cualquier escala y sin costo de GPU.
 */
import { ACTIVITY_LABEL_ES, type CoreActivity } from '../state/coreState';
import type { HudFrame } from '../director/HudDirector';

const CSS = `
.jv-glance { position: absolute; right: 56px; top: 44px; display: grid; justify-items: end; gap: 6px;
  font-family: "Segoe UI Variable Display", "Segoe UI", "Inter", system-ui, sans-serif; color: #BDEFFF;
  pointer-events: none; user-select: none; z-index: 2; text-shadow: 0 0 18px rgba(0,207,255,.25); }
.jv-glance .time { display: flex; align-items: baseline; gap: 10px; font-weight: 200; font-size: 64px; line-height: 1;
  letter-spacing: -0.02em; font-variant-numeric: tabular-nums; color: #E6F8FF; }
.jv-glance .time .sec { font-size: 18px; font-weight: 300; color: rgba(0,207,255,.7); width: 2ch; }
.jv-glance .date { font-size: 13px; font-weight: 400; letter-spacing: .18em; text-transform: uppercase; color: rgba(189,239,255,.6); }
.jv-glance .rule { width: 220px; height: 1px; margin: 6px 0 2px;
  background: linear-gradient(90deg, transparent, rgba(0,207,255,.55) 70%, rgba(0,207,255,.9)); position: relative; overflow: visible; }
.jv-glance .rule::after { content: ""; position: absolute; right: 0; top: -2px; width: 5px; height: 5px; border-radius: 50%;
  background: #00CFFF; box-shadow: 0 0 10px #00CFFF; }
.jv-glance .rule .sweep { position: absolute; top: 0; height: 1px; width: 36px; left: 0;
  background: linear-gradient(90deg, transparent, #E6F8FF, transparent); opacity: .8; }
.jv-glance .state { display: flex; align-items: center; gap: 8px; font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
  color: rgba(189,239,255,.75); }
.jv-glance .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--c); box-shadow: 0 0 0 3px color-mix(in srgb, var(--c) 18%, transparent), 0 0 12px var(--c); }
.jv-glance .state[data-busy="1"] .dot { animation: jv-pulse 1.4s ease-in-out infinite; }
@keyframes jv-pulse { 50% { transform: scale(.6); opacity: .6; } }
.jv-deck { position: absolute; right: 56px; top: 210px; width: 300px; display: grid; gap: 18px; pointer-events: none; user-select: none; z-index: 2;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; color: #CFEFFF; }
.jv-deck .sec { display: grid; gap: 8px; }
.jv-deck .h { display: flex; align-items: center; gap: 10px; font-size: 10px; letter-spacing: .26em; text-transform: uppercase; color: rgba(159,230,255,.55); }
.jv-deck .h::before { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, transparent, rgba(0,207,255,.3)); order: -1; }
.jv-deck .row { display: grid; grid-template-columns: 64px minmax(0, 1fr) 62px; gap: 10px; align-items: center; font-size: 11.5px; color: rgba(189,239,255,.6); }
.jv-deck .row .k { letter-spacing: .14em; text-transform: uppercase; text-align: right; }
.jv-deck .row .bar { height: 3px; border-radius: 2px; background: rgba(0,207,255,.10); overflow: hidden; }
.jv-deck .row .bar i { display: block; height: 100%; background: linear-gradient(90deg, rgba(8,123,255,.8), var(--c, #00CFFF)); box-shadow: 0 0 6px var(--c, #00CFFF); transition: width .6s ease; }
.jv-deck .row .v { text-align: right; color: #E6F8FF; font-variant-numeric: tabular-nums; }
.jv-deck .task { display: grid; gap: 5px; justify-items: end; text-align: right; }
.jv-deck .task .l { font-size: 13px; color: #E6F8FF; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jv-deck .task .s { font-size: 10.5px; letter-spacing: .14em; text-transform: uppercase; color: var(--c, #00CFFF); font-variant-numeric: tabular-nums; }
.jv-deck .task .bar { width: 100%; height: 2px; background: rgba(0,207,255,.10); border-radius: 2px; overflow: hidden; }
.jv-deck .task .bar i { display: block; height: 100%; background: #00CFFF; box-shadow: 0 0 6px #00CFFF; }
.jv-deck .sug { text-align: right; font-size: 13px; color: #E6F8FF; line-height: 1.4; }
.jv-deck .sug small { display: block; font-size: 11px; color: rgba(189,239,255,.5); }
.jv-deck .sug kbd { font: 10px/1 "Segoe UI", system-ui, sans-serif; color: rgba(189,239,255,.5); border: 1px solid rgba(0,207,255,.25); border-radius: 5px; padding: 2px 6px; margin-left: 6px; }
.jv-frame { position: absolute; inset: 18px; pointer-events: none; z-index: 1; }
.jv-frame i { position: absolute; width: 26px; height: 26px; border: 1px solid rgba(0,207,255,.35); }
.jv-frame i:nth-child(1) { left: 0; top: 0; border-right: 0; border-bottom: 0; }
.jv-frame i:nth-child(2) { right: 0; top: 0; border-left: 0; border-bottom: 0; }
.jv-frame i:nth-child(3) { left: 0; bottom: 38px; border-right: 0; border-top: 0; }
.jv-frame i:nth-child(4) { right: 0; bottom: 38px; border-left: 0; border-top: 0; }
.jv-frame .ruler { position: absolute; right: -6px; top: 30%; height: 40%; width: 6px; opacity: .4;
  background: repeating-linear-gradient(180deg, rgba(0,207,255,.8) 0 1px, transparent 1px 12px); }
.jv-frame .link { position: absolute; left: 40px; bottom: 44px; display: flex; align-items: center; gap: 10px; font: 10px/1 "Cascadia Mono", "Consolas", ui-monospace, monospace;
  letter-spacing: .16em; text-transform: uppercase; color: rgba(159,230,255,.42); }
.jv-frame .link b { width: 40px; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.7), transparent); }
@media (prefers-reduced-motion: reduce) { .jv-glance .state .dot { animation: none !important; } .jv-glance .rule .sweep { display: none; } }
`;

const DOT: Record<CoreActivity, string> = {
  booting: '#087BFF',
  idle: '#00CFFF',
  attention: '#00CFFF',
  listening: '#E6F8FF',
  offline: '#5B6B80',
  processing: '#087BFF',
  planning: '#087BFF',
  analyzing: '#087BFF',
  speaking: '#E6F8FF',
  executing: '#087BFF',
  waiting: '#8A5CFF',
  error: '#FFB547',
  completing: '#00CFFF',
};

const BUSY = new Set<CoreActivity>(['processing', 'planning', 'analyzing', 'executing', 'listening', 'speaking', 'waiting']);

/** Datos reales para el mazo del monitor de trabajo (lo que no llegó, no se muestra). */
export interface GlanceData {
  metrics: { cpu?: number | null; gpu?: number | null; ramPct?: number | null; ramText?: string; hottest?: { name: string; c: number } | null } | null;
  tasks: { label: string; state: string; fraction?: number | undefined }[];
  suggestion: { label: string; reason: string } | null;
  /** Texto del pie: enlace con el monitor de presencia. */
  link: string;
}

export class GlanceOverlay {
  readonly el: HTMLDivElement;
  private readonly hhmm: HTMLSpanElement;
  private readonly sec: HTMLSpanElement;
  private readonly date: HTMLDivElement;
  private readonly state: HTMLDivElement;
  private readonly label: HTMLSpanElement;
  private readonly sweep: HTMLDivElement;
  private lastText = '';
  private readonly deck: HTMLDivElement;
  private readonly frame: HTMLDivElement;
  private deckSig = '';
  private readonly fmtDate = new Intl.DateTimeFormat('es-AR', { weekday: 'long', day: 'numeric', month: 'long' });

  constructor(host: HTMLElement) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-glance-css')) {
      const style = doc.createElement('style');
      style.id = 'jv-glance-css';
      style.textContent = CSS;
      doc.head.appendChild(style);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-glance';
    this.el.innerHTML =
      '<div class="time"><span class="hm"></span><span class="sec"></span></div>' +
      '<div class="date"></div><div class="rule"><div class="sweep"></div></div>' +
      '<div class="state"><span class="dot"></span><span class="lbl"></span></div>';
    host.appendChild(this.el);
    this.deck = doc.createElement('div');
    this.deck.className = 'jv-deck';
    host.appendChild(this.deck);
    this.frame = doc.createElement('div');
    this.frame.className = 'jv-frame';
    this.frame.innerHTML = '<i></i><i></i><i></i><i></i><div class="ruler"></div><div class="link"><b></b><span></span></div>';
    host.appendChild(this.frame);
    this.hhmm = this.el.querySelector('.hm')!;
    this.sec = this.el.querySelector('.sec')!;
    this.date = this.el.querySelector('.date')!;
    this.state = this.el.querySelector('.state')!;
    this.label = this.el.querySelector('.lbl')!;
    this.sweep = this.el.querySelector('.sweep')!;
  }

  /** `wall` es la hora local real; el estado sale del cuadro del director. */
  update(frame: HudFrame, wall: Date): void {
    const hm = `${String(wall.getHours()).padStart(2, '0')}:${String(wall.getMinutes()).padStart(2, '0')}`;
    if (this.hhmm.textContent !== hm) this.hhmm.textContent = hm;
    const s = String(wall.getSeconds()).padStart(2, '0');
    if (this.sec.textContent !== s) this.sec.textContent = s;
    const d = this.fmtDate.format(wall);
    if (this.date.textContent !== d) this.date.textContent = d;
    // Un destello recorre la línea una vez por minuto, sincronizado con los segundos.
    const p = (wall.getSeconds() + wall.getMilliseconds() / 1000) / 60;
    this.sweep.style.transform = `translateX(${(p * 184).toFixed(1)}px)`;

    const a = frame.activity;
    const text = a === 'idle' ? 'JARVIS en reposo' : ACTIVITY_LABEL_ES[a];
    if (text !== this.lastText) {
      this.lastText = text;
      this.label.textContent = text;
      this.state.style.setProperty('--c', DOT[a]);
      this.state.dataset.busy = BUSY.has(a) ? '1' : '0';
    }
  }

  /** Mazo de la derecha: sistema, tareas y sugerencia, con datos reales. */
  updateDeck(d: GlanceData): void {
    const link = this.frame.querySelector('.link span')!;
    if (link.textContent !== d.link) link.textContent = d.link;
    const m = d.metrics;
    const sig = JSON.stringify([m && [m.cpu && Math.round(m.cpu), m.gpu && Math.round(m.gpu), m.ramPct && Math.round(m.ramPct), m.hottest && Math.round(m.hottest.c)], d.tasks.map((t) => [t.label, t.state, t.fraction && Math.round(t.fraction * 100)]), d.suggestion]);
    if (sig === this.deckSig) return;
    this.deckSig = sig;
    const doc = this.deck.ownerDocument;
    const el = (tag: string, cls: string, t = '') => {
      const e = doc.createElement(tag);
      if (cls) e.className = cls;
      if (t) e.textContent = t;
      return e;
    };
    const tone = (p: number) => (p >= 90 ? '#FF6B6B' : p >= 75 ? '#FFB547' : '#00CFFF');
    const out: HTMLElement[] = [];
    if (m) {
      const sec = el('div', 'sec');
      sec.append(el('div', 'h', 'Sistema'));
      const row = (k: string, frac: number | null, v: string, c: string) => {
        const r = el('div', 'row');
        const bar = el('div', 'bar');
        const i = el('i', '');
        i.style.width = `${Math.round(Math.min(1, Math.max(0, frac ?? 0)) * 100)}%`;
        r.style.setProperty('--c', c);
        bar.append(i);
        r.append(el('span', 'k', k), bar, el('span', 'v', v));
        sec.append(r);
      };
      if (typeof m.cpu === 'number') row('CPU', m.cpu / 100, `${Math.round(m.cpu)} %`, tone(m.cpu));
      if (typeof m.gpu === 'number') row('GPU', m.gpu / 100, `${Math.round(m.gpu)} %`, tone(m.gpu));
      if (typeof m.ramPct === 'number') row('RAM', m.ramPct / 100, m.ramText ?? `${Math.round(m.ramPct)} %`, tone(m.ramPct));
      if (m.hottest) row(`T° ${m.hottest.name}`, m.hottest.c / 100, `${Math.round(m.hottest.c)} °C`, m.hottest.c >= 85 ? '#FF6B6B' : m.hottest.c >= 70 ? '#FFB547' : '#00CFFF');
      if (sec.children.length > 1) out.push(sec);
    }
    if (d.tasks.length) {
      const sec = el('div', 'sec');
      sec.append(el('div', 'h', 'En curso'));
      for (const t of d.tasks.slice(0, 3)) {
        const w = el('div', 'task');
        w.append(el('div', 'l', t.label), el('div', 's', typeof t.fraction === 'number' ? `${Math.round(t.fraction * 100)} % · ${t.state}` : t.state));
        if (typeof t.fraction === 'number') {
          const bar = el('div', 'bar');
          const i = el('i', '');
          i.style.width = `${Math.round(t.fraction * 100)}%`;
          bar.append(i);
          w.append(bar);
        }
        sec.append(w);
      }
      out.push(sec);
    }
    if (d.suggestion) {
      const sec = el('div', 'sec');
      sec.append(el('div', 'h', 'Sugerencia'));
      const sg = el('div', 'sug', d.suggestion.label);
      sg.append(el('kbd', '', 'Alt+J'), el('small', '', d.suggestion.reason));
      sec.append(sg);
      out.push(sec);
    }
    this.deck.replaceChildren(...out);
  }

  dispose(): void {
    this.deck.remove();
    this.frame.remove();
    this.el.remove();
  }
}
