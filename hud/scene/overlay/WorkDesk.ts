/**
 * Monitor principal (referencia de ale, lado derecho): sin núcleo, el área de
 * trabajo queda libre. Marco angular, barra de herramientas arriba a la derecha,
 * columna con accesos rápidos, próximos eventos, pendientes, lo que está en curso
 * y avisos. El haz horizontal sale del núcleo del otro monitor y sigue acá.
 *
 * No repite lo del monitor del núcleo (hora, clima, sistema, red). Abrir una app
 * es un pedido al núcleo ("Abrí …"), que decide y pide permiso si corresponde;
 * el resultado real se muestra en una línea.
 */
import { frameSvg, type DashEvent, type DashNotice, type DashTodo } from '../panels/Dashboard';

export interface WorkDeskData {
  ts: number;
  events: DashEvent[] | null;
  todos: DashTodo[] | null;
  notices: DashNotice[];
  tasks: { label: string; state: string; fraction?: number | undefined }[];
  connected: boolean | null;
}

const CSS = `
.jv-desk { position: absolute; inset: 0; pointer-events: none; z-index: 2; color: #CFEFFF;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; }
.jv-desk::before { content: ""; position: absolute; inset: 22px; pointer-events: none;
  background:
    linear-gradient(rgba(0,207,255,.075) 1px, transparent 1px) 0 0 / 120px 120px,
    linear-gradient(90deg, rgba(0,207,255,.075) 1px, transparent 1px) 0 0 / 120px 120px,
    linear-gradient(rgba(0,207,255,.032) 1px, transparent 1px) 0 0 / 24px 24px,
    linear-gradient(90deg, rgba(0,207,255,.032) 1px, transparent 1px) 0 0 / 24px 24px;
  -webkit-mask-image: radial-gradient(ellipse 75% 70% at 45% 50%, #000 30%, rgba(0,0,0,.35) 70%, transparent 100%);
  mask-image: radial-gradient(ellipse 75% 70% at 45% 50%, #000 30%, rgba(0,0,0,.35) 70%, transparent 100%); }
.jv-desk svg.bg { position: absolute; inset: 0; width: 100%; height: 100%; }
.jv-desk .bg .frame { fill: none; stroke: rgba(0,207,255,.55); stroke-width: 1.2; filter: drop-shadow(0 0 4px rgba(0,207,255,.6)); }
.jv-desk .bg .frame.dim { stroke: rgba(0,207,255,.18); filter: none; }
.jv-desk .bg .corner { fill: #00CFFF; filter: drop-shadow(0 0 6px #00CFFF); }
.jv-desk .bg .beam { stroke: url(#jv-beam2); stroke-width: 1.6; }
.jv-desk .bg .tick { stroke: rgba(0,207,255,.3); }
.jv-desk .tools { position: absolute; top: 30px; right: 52px; display: flex; pointer-events: auto; padding: 8px 10px 10px 34px;
  clip-path: polygon(0 0, 100% 0, 100% 100%, 26px 100%); background: linear-gradient(180deg, rgba(0,207,255,.07), rgba(0,207,255,.015)); }
.jv-desk .tools::after { content: ""; position: absolute; left: 26px; right: 0; bottom: 0; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.6), rgba(0,207,255,.15)); }
.jv-desk .tools button { border: 0; background: none; cursor: pointer; display: grid; justify-items: center; gap: 6px; padding: 6px 16px; position: relative;
  font: 600 9.5px/1 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.6); }
.jv-desk .tools button + button::before { content: ""; position: absolute; left: 0; top: 8px; bottom: 8px; width: 1px; background: rgba(0,207,255,.18); }
.jv-desk .tools svg { width: 22px; height: 22px; stroke: #9FE6FF; fill: none; stroke-width: 1.3; stroke-linecap: round; stroke-linejoin: round; transition: filter .2s; }
.jv-desk .tools button:hover { color: #F0FBFF; }
.jv-desk .tools button:hover svg { filter: drop-shadow(0 0 6px #00CFFF); stroke: #E6F8FF; }
.jv-desk .col { position: absolute; right: 52px; top: 120px; bottom: 96px; width: min(330px, 19vw); display: flex; flex-direction: column; gap: 14px; }
.jv-desk .card { position: relative; padding: 14px 16px 14px; pointer-events: auto;
  background: linear-gradient(200deg, rgba(12,30,52,.62), rgba(5,11,20,.55) 60%);
  clip-path: polygon(16px 0, 100% 0, 100% calc(100% - 16px), calc(100% - 16px) 100%, 0 100%, 0 16px); backdrop-filter: blur(10px) saturate(1.15); }
.jv-desk .card::before { content: ""; position: absolute; inset: 0; pointer-events: none;
  background:
    linear-gradient(270deg, rgba(0,207,255,.55), rgba(0,207,255,.05) 45%) top right / 100% 1px no-repeat,
    linear-gradient(180deg, rgba(0,207,255,.45), rgba(0,207,255,.04) 50%) top right / 1px 100% no-repeat,
    linear-gradient(90deg, rgba(0,207,255,.3), transparent 35%) bottom left / 100% 1px no-repeat,
    linear-gradient(0deg, rgba(0,207,255,.3), transparent 40%) bottom left / 1px 100% no-repeat; }
.jv-desk .card::after { content: ""; position: absolute; left: 0; top: 16px; width: 23px; height: 1px; background: rgba(0,207,255,.7); transform-origin: 0 0; transform: rotate(-45deg); box-shadow: 0 0 6px #00CFFF; }
.jv-desk .hd { display: flex; align-items: center; gap: 8px; font-size: 11px; font-weight: 600; letter-spacing: .24em; text-transform: uppercase; color: #9FE6FF; margin-bottom: 10px; }
.jv-desk .hd .sp { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.3), transparent); }
.jv-desk .hd .ix { font: 9px/1 "Cascadia Mono", "Consolas", ui-monospace, monospace; letter-spacing: .1em; color: rgba(0,207,255,.55); font-weight: 400; }
.jv-desk .qa { display: grid; gap: 1px; }
.jv-desk .qa button { border: 0; background: none; cursor: pointer; display: flex; align-items: center; gap: 12px; padding: 6px 8px; border-radius: 6px; text-align: left;
  font: 13px/1.2 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; color: #DDF5FF; transition: background .15s; }
.jv-desk .qa button:hover { background: linear-gradient(90deg, rgba(0,207,255,.16), rgba(0,207,255,.02)); color: #fff; }
.jv-desk .qa button.search { color: rgba(189,239,255,.5); border-bottom: 1px solid rgba(0,207,255,.12); border-radius: 0; margin-bottom: 4px; padding-bottom: 9px; }
.jv-desk .qa button.search kbd { margin-left: auto; font: 10px/1 "Segoe UI", system-ui, sans-serif; color: rgba(189,239,255,.45); border: 1px solid rgba(0,207,255,.25); border-radius: 5px; padding: 3px 6px; }
.jv-desk .qa svg { width: 17px; height: 17px; flex: none; stroke: #6FD8FF; fill: none; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.jv-desk .ev { display: grid; grid-template-columns: 14px 1fr; gap: 1px 10px; padding: 6px 0; }
.jv-desk .ev i { grid-row: span 2; width: 10px; height: 10px; margin-top: 3px; border-radius: 50%; border: 1px solid #00CFFF; box-shadow: 0 0 6px rgba(0,207,255,.6); }
.jv-desk .ev.soon i { background: #00CFFF; }
.jv-desk .ev .ti { font-size: 13px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-desk .ev .wh { font-size: 11px; color: rgba(189,239,255,.5); font-variant-numeric: tabular-nums; }
.jv-desk .ev.soon .wh { color: #00CFFF; }
.jv-desk .td { display: flex; align-items: center; gap: 10px; padding: 4px 0; font-size: 12.5px; color: #E6F8FF; }
.jv-desk .td i { width: 9px; height: 9px; flex: none; border: 1px solid rgba(0,207,255,.6); transform: rotate(45deg); }
.jv-desk .td.done { color: rgba(189,239,255,.38); text-decoration: line-through; text-decoration-color: rgba(0,207,255,.4); }
.jv-desk .td.done i { background: #00CFFF; box-shadow: 0 0 6px #00CFFF; }
.jv-desk .tk { display: grid; gap: 4px; padding: 4px 0; }
.jv-desk .tk .l { display: flex; gap: 8px; font-size: 12.5px; color: #E6F8FF; }
.jv-desk .tk .l span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jv-desk .tk .l small { font-size: 10px; letter-spacing: .14em; text-transform: uppercase; color: #00CFFF; }
.jv-desk .tk .bar { height: 2px; background: rgba(0,207,255,.12); border-radius: 2px; overflow: hidden; }
.jv-desk .tk .bar i { display: block; height: 100%; background: #00CFFF; box-shadow: 0 0 6px #00CFFF; }
.jv-desk .nt { display: grid; grid-template-columns: 3px 1fr auto; gap: 0 10px; padding: 5px 0; }
.jv-desk .nt .x { grid-column: 3; grid-row: 1 / span 2; align-self: center; width: 22px; height: 22px; border: 0; border-radius: 50%; background: none; cursor: pointer; display: grid; place-items: center; opacity: 0; transition: opacity .2s, background .2s; }
.jv-desk .nt:hover .x, .jv-desk .nt .x:focus-visible { opacity: 1; }
.jv-desk .nt .x:hover { background: rgba(0,207,255,.14); }
.jv-desk .nt .x svg { width: 10px; height: 10px; stroke: #9FE6FF; stroke-width: 1.6; stroke-linecap: round; }
.jv-desk .td.act { cursor: pointer; border-radius: 6px; margin: 0 -6px; padding-left: 6px; padding-right: 6px; transition: background .15s; }
.jv-desk .td.act:hover { background: linear-gradient(90deg, rgba(0,207,255,.12), rgba(0,207,255,0)); }
.jv-desk .td.act:hover i { background: rgba(0,207,255,.35); }
.jv-desk .td.busy { opacity: .55; }
.jv-desk .nt i { grid-row: span 2; border-radius: 2px; background: var(--c); box-shadow: 0 0 6px var(--c); }
.jv-desk .nt .ti, .jv-desk .nt .w { grid-column: 2; }
.jv-desk .nt .ti { font-size: 12.5px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-desk .nt .w { font-size: 10.5px; color: rgba(189,239,255,.45); }
.jv-desk .na { font-size: 12px; color: rgba(189,239,255,.42); display: flex; gap: 10px; align-items: center; }
.jv-desk .na::before { content: ""; width: 12px; height: 12px; border-radius: 50%; border: 1px dashed rgba(0,207,255,.35); flex: none; }
.jv-desk .say { position: absolute; right: 52px; bottom: 70px; max-width: 330px; font-size: 12px; color: #CFEFFF; text-align: right; opacity: 0; transition: opacity .3s; }
.jv-desk .say.on { opacity: 1; }
.jv-desk .say.warn { color: #FFD08A; }
.jv-desk .sig { position: absolute; left: 44px; bottom: 74px; font: 10px/1 "Cascadia Mono", "Consolas", ui-monospace, monospace; letter-spacing: .16em; text-transform: uppercase; color: rgba(159,230,255,.42); }
`;

const ICONS: Record<string, string> = {
  apps: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z',
  tools: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 8v4l3 2',
  files: 'M3 6h6l2 2h10v11H3z',
  media: 'M4 5h16v14H4zM10 9l5 3-5 3z',
  settings: 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  search: 'M10.5 4a6.5 6.5 0 104.6 11.1L20 20M15.1 15.1',
  calc: 'M6 3h12v18H6zM9 7h6M9 12h1M12 12h1M15 12h0M9 16h1M12 16h1M15 16h0',
  note: 'M6 3h9l3 3v15H6zM9 9h6M9 13h6M9 17h4',
  term: 'M3 5h18v14H3zM7 10l3 2-3 2M12 15h5',
  web: 'M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
  music: 'M9 18V6l11-2v12M9 18a3 3 0 11-3-3 3 3 0 013 3zM20 16a3 3 0 11-3-3 3 3 0 013 3z',
  chat: 'M4 5h16v10H9l-5 4z',
  game: 'M6 9h12a4 4 0 014 4v1a3 3 0 01-5 2l-2-2H9l-2 2a3 3 0 01-5-2v-1a4 4 0 014-4zM8 11v4M6 13h4M16 12h0M18 14h0',
  code: 'M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16',
};

const TOOLS: [string, string, string][] = [
  ['apps', 'Apps', 'Mostrame mis aplicaciones'],
  ['tools', 'Herramientas', 'Mostrame tus herramientas'],
  ['files', 'Archivos', 'Abrí el explorador de archivos'],
  ['media', 'Música', 'Abrí Spotify'],
  ['settings', 'Ajustes', 'Abrí la configuración de Windows'],
];

const APPS: [string, string][] = [
  ['calc', 'Calculadora'], ['note', 'Bloc de notas'], ['term', 'Terminal'], ['web', 'Navegador'], ['music', 'Spotify'],
  ['chat', 'Discord'], ['game', 'Steam'], ['code', 'Visual Studio Code'],
];

const NS = 'http://www.w3.org/2000/svg';

export class WorkDesk {
  private readonly el: HTMLDivElement;
  private readonly bg: SVGSVGElement;
  private readonly ev: HTMLElement;
  private readonly td: HTMLElement;
  private readonly tk: HTMLElement;
  private readonly nt: HTMLElement;
  private readonly tkCard: HTMLElement;
  private readonly say: HTMLElement;
  private readonly sig: HTMLElement;
  private bgSig = '';
  private sigs = { ev: '', td: '', tk: '', nt: '' };
  private sayTimer: ReturnType<typeof setTimeout> | null = null;

  /**
   * @param ask   pedido al núcleo; devuelve el texto real a mostrar
   * @param search abre la búsqueda (paleta)
   */
  constructor(
    host: HTMLElement,
    private readonly ask: (text: string) => Promise<{ ok: boolean; text: string }>,
    private readonly search: () => void = () => {},
    /** Acciones reales del núcleo: marcar un pendiente (agenda.done) y cerrar un aviso (notify.dismiss). */
    private readonly actions: { done?: (id: string) => Promise<{ ok: boolean; text?: string }>; dismiss?: (id: string) => void } = {},
  ) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-desk-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-desk-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-desk';
    this.bg = doc.createElementNS(NS, 'svg');
    this.bg.setAttribute('class', 'bg');
    this.bg.setAttribute('aria-hidden', 'true');
    const tools = doc.createElement('nav');
    tools.className = 'tools';
    tools.setAttribute('aria-label', 'Herramientas');
    for (const [ic, label, cmd] of TOOLS) {
      const b = button(doc, ic, label);
      b.addEventListener('click', () => void this.run(cmd));
      tools.append(b);
    }
    const col = doc.createElement('div');
    col.className = 'col';
    const qa = this.card(col, 'Acceso rápido', '01');
    const list = doc.createElement('div');
    list.className = 'qa';
    const s = button(doc, 'search', 'Buscar…');
    s.className = 'search';
    const k = doc.createElement('kbd');
    k.textContent = 'Alt+J';
    s.append(k);
    s.addEventListener('click', () => this.search());
    list.append(s);
    for (const [ic, name] of APPS) {
      const b = button(doc, ic, name);
      b.addEventListener('click', () => void this.run(`Abrí ${name}`));
      list.append(b);
    }
    qa.append(list);
    this.ev = this.card(col, 'Próximos eventos', '02');
    this.td = this.card(col, 'Pendientes', '03');
    this.tk = this.card(col, 'En curso', '04');
    this.tkCard = this.tk.parentElement!;
    this.nt = this.card(col, 'Avisos', '05');
    this.say = doc.createElement('div');
    this.say.className = 'say';
    this.say.setAttribute('role', 'status');
    this.sig = doc.createElement('div');
    this.sig.className = 'sig';
    this.el.append(this.bg, tools, col, this.say, this.sig);
    host.append(this.el);
  }

  private card(col: HTMLElement, title: string, ix: string): HTMLElement {
    const doc = col.ownerDocument;
    const c = doc.createElement('section');
    c.className = 'card';
    c.setAttribute('aria-label', title);
    const hd = doc.createElement('div');
    hd.className = 'hd';
    const i = doc.createElement('span');
    i.className = 'ix';
    i.textContent = ix;
    const t = doc.createElement('span');
    t.textContent = title;
    const sp = doc.createElement('span');
    sp.className = 'sp';
    hd.append(i, t, sp);
    const body = doc.createElement('div');
    c.append(hd, body);
    col.append(c);
    return body;
  }

  private async run(text: string): Promise<void> {
    const r = await this.ask(text);
    this.flash(r.text, r.ok);
  }

  /** Mensaje corto abajo a la derecha (resultado real de una acción). */
  private flash(text: string, ok = false): void {
    this.say.textContent = text;
    this.say.className = `say on${ok ? '' : ' warn'}`;
    if (this.sayTimer) clearTimeout(this.sayTimer);
    this.sayTimer = setTimeout(() => (this.say.className = 'say'), 5000);
  }

  hit(x: number, y: number): boolean {
    const inside = (r: DOMRect) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    for (const e of this.el.querySelectorAll<HTMLElement>('.tools, .card')) if (inside(e.getBoundingClientRect())) return true;
    return false;
  }

  /** @param beamY altura (CSS px de esta ventana) del haz que viene del núcleo; null si no hay. */
  update(d: WorkDeskData, size: { w: number; h: number }, beamY: number | null): void {
    const bs = `${size.w}|${size.h}|${beamY === null ? '-' : Math.round(beamY)}`;
    if (bs !== this.bgSig) {
      this.bgSig = bs;
      const { w, h } = size;
      this.bg.setAttribute('viewBox', `0 0 ${w} ${h}`);
      let out = frameSvg(w, h, beamY ?? -999);
      if (beamY !== null) {
        out += `<defs><linearGradient id="jv-beam2" x1="0" x2="1"><stop offset="0" stop-color="#9FE6FF" stop-opacity=".7"/><stop offset=".35" stop-color="#00CFFF" stop-opacity=".25"/><stop offset="1" stop-color="#00CFFF" stop-opacity="0"/></linearGradient></defs>`;
        out += `<line class="beam" x1="0" y1="${beamY}" x2="${w * 0.42}" y2="${beamY}"/>`;
        for (let i = 1; i < 12; i++) out += `<line class="tick" x1="${i * 36}" y1="${beamY - 3}" x2="${i * 36}" y2="${beamY + 3}" style="opacity:${(1 - i / 12).toFixed(2)}"/>`;
      }
      this.bg.innerHTML = out;
    }
    const doc = this.el.ownerDocument;
    const el = (tag: string, cls: string, t = '') => {
      const e = doc.createElement(tag);
      if (cls) e.className = cls;
      if (t) e.textContent = t;
      return e;
    };
    const na = (t: string) => el('div', 'na', t);
    const sigEv = d.events ? `${JSON.stringify(d.events.slice(0, 4))}|${Math.floor(d.ts / 60_000)}` : 'na';
    if (sigEv !== this.sigs.ev) {
      this.sigs.ev = sigEv;
      if (!d.events) this.ev.replaceChildren(na('Sin calendario conectado'));
      else if (!d.events.length) this.ev.replaceChildren(na('Nada en agenda'));
      else
        this.ev.replaceChildren(
          ...d.events.slice(0, 4).map((e) => {
            const soon = e.start >= Date.now() && e.start - Date.now() < 60 * 60_000;
            const r = el('div', `ev${soon ? ' soon' : ''}`);
            r.append(el('i', ''), el('div', 'ti', e.title), el('div', 'wh', when(e.start) + (e.location ? ` · ${e.location}` : '')));
            return r;
          }),
        );
    }
    const sigTd = d.todos ? JSON.stringify(d.todos.slice(0, 5)) : 'na';
    if (sigTd !== this.sigs.td) {
      this.sigs.td = sigTd;
      if (!d.todos) this.td.replaceChildren(na('Pedile a JARVIS que anote algo'));
      else if (!d.todos.length) this.td.replaceChildren(na('Todo hecho'));
      else
        this.td.replaceChildren(
          ...[...d.todos].sort((a, b) => Number(a.done) - Number(b.done)).slice(0, 5).map((t) => {
            const r = el('div', `td${t.done ? ' done' : ''}`);
            r.append(el('i', ''), el('span', '', t.text));
            const done = this.actions.done;
            if (done && !t.done) {
              r.classList.add('act');
              r.setAttribute('role', 'button');
              r.tabIndex = 0;
              r.title = 'Marcar como hecho';
              const go = () => {
                if (r.classList.contains('busy')) return;
                r.classList.add('busy');
                void done(t.id).then((res) => {
                  r.classList.remove('busy');
                  if (!res.ok) this.flash(res.text ?? 'No se pudo marcar');
                });
              };
              r.addEventListener('click', go);
              r.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') go(); });
            }
            return r;
          }),
        );
    }
    const sigTk = JSON.stringify(d.tasks.map((t) => [t.label, t.state, t.fraction && Math.round(t.fraction * 100)]));
    if (sigTk !== this.sigs.tk) {
      this.sigs.tk = sigTk;
      this.tkCard.hidden = d.tasks.length === 0;
      this.tk.replaceChildren(
        ...d.tasks.slice(0, 3).map((t) => {
          const r = el('div', 'tk');
          const l = el('div', 'l');
          l.append(el('span', '', t.label), el('small', '', typeof t.fraction === 'number' ? `${Math.round(t.fraction * 100)} %` : t.state));
          r.append(l);
          if (typeof t.fraction === 'number') {
            const b = el('div', 'bar');
            const i = el('i', '');
            i.style.width = `${Math.round(t.fraction * 100)}%`;
            b.append(i);
            r.append(b);
          }
          return r;
        }),
      );
    }
    const sigNt = `${d.notices.slice(0, 3).map((n) => n.id).join(',')}|${Math.floor(d.ts / 30_000)}`;
    if (sigNt !== this.sigs.nt) {
      this.sigs.nt = sigNt;
      const tone: Record<DashNotice['tone'], string> = { info: '#00CFFF', attention: '#FFB547', ok: '#4FE3B0', error: '#FF6B6B' };
      if (!d.notices.length) this.nt.replaceChildren(na('Sin novedades'));
      else
        this.nt.replaceChildren(
          ...d.notices.slice(0, 3).map((n) => {
            const r = el('div', 'nt');
            r.style.setProperty('--c', tone[n.tone]);
            r.append(el('i', ''), el('div', 'ti', n.title), el('div', 'w', `${n.source} · hace ${ago(d.ts - n.at)}`));
            const dismiss = this.actions.dismiss;
            if (dismiss && n.dismissable) {
              const x = this.el.ownerDocument.createElement('button');
              x.type = 'button';
              x.className = 'x';
              x.setAttribute('aria-label', `Cerrar aviso: ${n.title}`);
              x.innerHTML = '<svg viewBox="0 0 12 12"><path d="M3 3l6 6M9 3l-6 6"/></svg>';
              x.addEventListener('click', () => dismiss(n.id));
              r.append(x);
            }
            return r;
          }),
        );
    }
    const s = d.connected === false ? 'núcleo sin conexión' : 'enlazado · núcleo en el monitor izquierdo';
    if (this.sig.textContent !== s) this.sig.textContent = s;
  }
}

function button(doc: Document, icon: string, label: string): HTMLButtonElement {
  const b = doc.createElement('button');
  b.type = 'button';
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  const p = doc.createElementNS(NS, 'path');
  p.setAttribute('d', ICONS[icon] ?? '');
  svg.append(p);
  const t = doc.createElement('span');
  t.textContent = label;
  b.append(svg, t);
  return b;
}

function when(start: number): string {
  const d = new Date(start);
  const now = new Date();
  const day = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime() - new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()) / 86_400_000);
  const hm = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  const label = day === 0 ? 'Hoy' : day === 1 ? 'Mañana' : d.toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric' });
  return `${label} · ${hm}`;
}

function ago(ms: number): string {
  const m = Math.round(Math.max(0, ms) / 60_000);
  if (m < 1) return 'instantes';
  if (m < 60) return `${m} min`;
  return `${Math.floor(m / 60)} h`;
}
