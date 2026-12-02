/**
 * Paneles del monitor de presencia: vidrio oscuro con contorno de precisión.
 *
 * Nacen del núcleo (salen desde su posición y se despliegan), se reacomodan con
 * transición cuando se divide la pantalla y vuelven al núcleo al cerrarse. Son
 * DOM: texto nítido, accesible y sin costo de GPU. El contenido se escribe con
 * `textContent`; nunca se inserta HTML que venga de datos.
 */
import type { Rect } from '../contracts/events';
import type { PanelSlot } from './layout';

const CSS = `
.jv-panels { position: absolute; inset: 0; pointer-events: none; z-index: 3;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; color: #CFEFFF; }
.jv-panel { position: absolute; pointer-events: auto; box-sizing: border-box; display: flex; flex-direction: column;
  border-radius: 14px; overflow: hidden;
  background:
    radial-gradient(120% 80% at 0% 0%, rgba(0,207,255,.07), transparent 60%),
    linear-gradient(180deg, rgba(10,24,42,var(--jv-glass, .78)), rgba(5,10,18,calc(var(--jv-glass, .78) - .08)));
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.16), inset 0 1px 0 rgba(189,239,255,.10), 0 24px 60px rgba(0,0,0,.45), 0 0 40px rgba(8,123,255,.10);
  backdrop-filter: blur(14px) saturate(1.2);
  transition: left .55s cubic-bezier(.2,.8,.2,1), top .55s cubic-bezier(.2,.8,.2,1), width .55s cubic-bezier(.2,.8,.2,1), height .55s cubic-bezier(.2,.8,.2,1); }
.jv-panel::before, .jv-panel::after { content: ""; position: absolute; width: 18px; height: 18px; pointer-events: none;
  border: 1.5px solid rgba(0,207,255,.85); filter: drop-shadow(0 0 4px rgba(0,207,255,.8)); }
.jv-panel::before { left: 8px; top: 8px; border-right: 0; border-bottom: 0; border-top-left-radius: 6px; }
.jv-panel::after { right: 8px; bottom: 8px; border-left: 0; border-top: 0; border-bottom-right-radius: 6px; }
.jv-contrast .jv-panel { box-shadow: inset 0 0 0 1px rgba(0,207,255,.45), inset 0 1px 0 rgba(189,239,255,.2), 0 24px 60px rgba(0,0,0,.6); }
.jv-contrast .jv-panel .jv-empty, .jv-contrast .jv-row .l small, .jv-contrast .jv-tool .ds { color: rgba(230,248,255,.85); }
.jv-calm .jv-panel { transition: none; }
.jv-panel > header { display: flex; align-items: center; gap: 10px; padding: 16px 20px 12px 26px; flex: none; }
.jv-panel > header .t { font-size: 12px; font-weight: 600; letter-spacing: .22em; text-transform: uppercase; color: #9FE6FF; }
.jv-panel > header .sub { font-size: 12px; color: rgba(189,239,255,.5); letter-spacing: .04em; }
.jv-panel > header .live { width: 6px; height: 6px; border-radius: 50%; background: #00CFFF; box-shadow: 0 0 10px #00CFFF; }
.jv-panel > header .sp { flex: 1; }
.jv-panel > header button { all: unset; cursor: pointer; width: 26px; height: 26px; border-radius: 8px; display: grid; place-items: center;
  color: rgba(189,239,255,.55); font-size: 16px; line-height: 1; }
.jv-panel > header button:hover { background: rgba(0,207,255,.12); color: #E6F8FF; }
.jv-panel > header button:focus-visible { outline: 1px solid #00CFFF; }
.jv-panel .rule { height: 1px; margin: 0 20px; background: linear-gradient(90deg, rgba(0,207,255,.6), rgba(0,207,255,.08) 60%, transparent); flex: none; }
.jv-panel .body { flex: 1; min-height: 0; overflow: auto; padding: 14px 22px 22px 26px; scrollbar-width: thin; scrollbar-color: rgba(0,207,255,.3) transparent; }
.jv-panel > header .ticks { width: 64px; height: 8px; opacity: .55;
  background: repeating-linear-gradient(90deg, rgba(0,207,255,.7) 0 1px, transparent 1px 6px); -webkit-mask: linear-gradient(90deg, transparent, #000 40%, #000); mask: linear-gradient(90deg, transparent, #000 40%, #000); }
.jv-panel .body { background-image: radial-gradient(rgba(0,207,255,.06) 1px, transparent 1.2px); background-size: 22px 22px; background-position: 11px 11px; }
.jv-panel > footer { flex: none; display: flex; align-items: center; gap: 10px; padding: 8px 40px 12px 26px; position: relative;
  font: 10px/1.2 "Cascadia Mono", "Consolas", ui-monospace, monospace; letter-spacing: .12em; text-transform: uppercase; color: rgba(159,230,255,.42); }
.jv-panel > footer::before { content: ""; position: absolute; left: 20px; right: 20px; top: 0; height: 1px; background: linear-gradient(90deg, transparent, rgba(0,207,255,.18) 30%, rgba(0,207,255,.18) 70%, transparent); }
.jv-panel > footer .sp { flex: 1; }
.jv-panel > footer .code { color: rgba(0,207,255,.55); }
.jv-panel .scan { position: absolute; left: 0; right: 0; height: 80px; top: -80px; pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(0,207,255,.10), transparent); }
.jv-beam { position: absolute; height: 1px; transform-origin: 0 50%; pointer-events: none; z-index: 2;
  background: linear-gradient(90deg, rgba(230,248,255,.0), rgba(0,207,255,.9), rgba(230,248,255,.0)); filter: drop-shadow(0 0 6px #00CFFF); }

.jv-dock { position: absolute; left: 50%; transform: translateX(-50%); display: flex; gap: 10px; pointer-events: none; z-index: 4; }
.jv-chip { pointer-events: auto; all: unset; cursor: pointer; display: flex; align-items: center; gap: 9px; padding: 9px 16px 9px 14px; border-radius: 999px;
  font: 600 11px/1 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; letter-spacing: .2em; text-transform: uppercase; color: #9FE6FF;
  background: linear-gradient(180deg, rgba(12,28,48,.82), rgba(6,12,22,.78)); backdrop-filter: blur(12px);
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.22), 0 10px 30px rgba(0,0,0,.4), 0 0 24px rgba(8,123,255,.12); transition: box-shadow .2s, color .2s; }
.jv-chip:hover { color: #E6F8FF; box-shadow: inset 0 0 0 1px rgba(0,207,255,.55), 0 10px 30px rgba(0,0,0,.4), 0 0 30px rgba(0,207,255,.25); }
.jv-chip:focus-visible { outline: 1px solid #00CFFF; outline-offset: 2px; }
.jv-chip .d { width: 6px; height: 6px; border-radius: 50%; background: rgba(0,207,255,.45); }
.jv-chip .d.live { background: #00CFFF; box-shadow: 0 0 10px #00CFFF; animation: jv-chip 1.6s ease-in-out infinite; }
@keyframes jv-chip { 50% { opacity: .35; } }
@media (prefers-reduced-motion: reduce) { .jv-panel { transition: none; } .jv-panel .scan, .jv-beam { display: none; } }
`;

export interface PanelChrome {
  title: string;
  subtitle?: string;
  live?: boolean;
  /** Pie: de dónde vienen los datos y cuándo se actualizaron. */
  foot?: string;
  /** Código corto del panel (esquina del pie). */
  code?: string;
}

interface Mounted {
  el: HTMLElement;
  title: HTMLElement;
  foot: HTMLElement;
  code: HTMLElement;
  sub: HTMLElement;
  live: HTMLElement;
  body: HTMLElement;
  closing: boolean;
}

export class PanelHost {
  readonly el: HTMLDivElement;
  private readonly mounted = new Map<string, Mounted>();
  private readonly reduced: boolean;

  /**
   * @param toCss convierte un rectángulo del escritorio a CSS px de esta ventana
   * @param onClose el usuario cerró un panel (se respeta: la política no lo reabre solo)
   */
  private readonly dock: HTMLDivElement;
  private readonly chips = new Map<string, HTMLButtonElement>();

  constructor(
    host: HTMLElement,
    private readonly toCss: (r: Rect) => Rect,
    private readonly onClose: (id: string) => void,
    private readonly onMinimize: (id: string) => void = () => {},
    private readonly onRestore: (id: string) => void = () => {},
  ) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-panels-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-panels-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-panels';
    host.appendChild(this.el);
    this.dock = doc.createElement('div');
    this.dock.className = 'jv-dock';
    this.dock.setAttribute('role', 'toolbar');
    this.dock.setAttribute('aria-label', 'Paneles minimizados');
    this.el.appendChild(this.dock);
    this.reduced = doc.defaultView?.matchMedia('(prefers-reduced-motion: reduce)').matches ?? false;
  }

  /**
   * Sincroniza paneles con la distribución. `core` es el centro del núcleo en el
   * escritorio: de ahí nacen y ahí vuelven.
   */
  sync(
    slots: PanelSlot[],
    core: { x: number; y: number },
    chrome: (id: string) => PanelChrome,
    fill: (id: string, body: HTMLElement) => void,
    docked: { ids: string[]; bottomCss: number } = { ids: [], bottomCss: 0 },
  ): void {
    const coreCss = this.toCss({ x: core.x, y: core.y, width: 0, height: 0 });
    this.syncDock(docked, chrome);
    const want = new Set(slots.map((s) => s.id));
    for (const [id, m] of this.mounted) {
      if (want.has(id) || m.closing) continue;
      // Minimizado: vuela a su pestaña del dock; cerrado: vuelve al núcleo.
      const chip = this.chips.get(id);
      const to = chip ? centerOf(chip.getBoundingClientRect()) : coreCss;
      this.close(id, m, to);
    }
    for (const s of slots) {
      const r = this.toCss(s.rect);
      let m = this.mounted.get(s.id);
      if (!m || m.closing) {
        m?.el.remove();
        m = this.create(s.id);
        this.place(m.el, r);
        this.open(m.el, r, coreCss);
      } else {
        this.place(m.el, r);
      }
      const c = chrome(s.id);
      if (m.title.textContent !== c.title) m.title.textContent = c.title;
      const sub = c.subtitle ?? '';
      if (m.sub.textContent !== sub) m.sub.textContent = sub;
      m.live.style.display = c.live ? '' : 'none';
      const foot = c.foot ?? '';
      if (m.foot.textContent !== foot) m.foot.textContent = foot;
      const code = c.code ?? '';
      if (m.code.textContent !== code) m.code.textContent = code;
      fill(s.id, m.body);
    }
  }

  private syncDock(docked: { ids: string[]; bottomCss: number }, chrome: (id: string) => PanelChrome): void {
    this.dock.style.bottom = `${docked.bottomCss}px`;
    const want = new Set(docked.ids);
    for (const [id, c] of this.chips) if (!want.has(id)) {
      c.remove();
      this.chips.delete(id);
    }
    for (const id of docked.ids) {
      let c = this.chips.get(id);
      const ch = chrome(id);
      if (!c) {
        const doc = this.el.ownerDocument;
        c = doc.createElement('button');
        c.type = 'button';
        c.className = 'jv-chip';
        c.title = 'Restaurar';
        const d = doc.createElement('span');
        d.className = 'd';
        const t = doc.createElement('span');
        c.append(d, t);
        c.addEventListener('click', () => this.onRestore(id));
        this.dock.appendChild(c);
        this.chips.set(id, c);
        if (!this.reduced && typeof c.animate === 'function') c.animate([{ opacity: 0, transform: 'translateY(12px) scale(.9)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay: 260, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' });
      }
      const label = ch.subtitle ? `${ch.title} · ${ch.subtitle}` : ch.title;
      const t = c.lastElementChild as HTMLElement;
      if (t.textContent !== label) t.textContent = label;
      c.firstElementChild!.classList.toggle('live', ch.live === true);
    }
  }

  /** ¿El punto (CSS px de la ventana) cae sobre un panel? Para decidir si la ventana toma el mouse. */
  hit(x: number, y: number): boolean {
    const inside = (b: DOMRect) => x >= b.left && x <= b.right && y >= b.top && y <= b.bottom;
    for (const m of this.mounted.values()) if (!m.closing && inside(m.el.getBoundingClientRect())) return true;
    for (const c of this.chips.values()) if (inside(c.getBoundingClientRect())) return true;
    return false;
  }

  private create(id: string): Mounted {
    const doc = this.el.ownerDocument;
    const el = doc.createElement('section');
    el.className = 'jv-panel';
    el.dataset.panel = id;
    el.setAttribute('role', 'region');
    const header = doc.createElement('header');
    const live = doc.createElement('span');
    live.className = 'live';
    const title = doc.createElement('span');
    title.className = 't';
    const sub = doc.createElement('span');
    sub.className = 'sub';
    const sp = doc.createElement('span');
    sp.className = 'sp';
    const close = doc.createElement('button');
    close.type = 'button';
    close.title = 'Cerrar';
    close.setAttribute('aria-label', 'Cerrar panel');
    close.textContent = '×';
    close.addEventListener('click', () => this.onClose(id));
    const min = doc.createElement('button');
    min.type = 'button';
    min.title = 'Minimizar';
    min.setAttribute('aria-label', 'Minimizar panel');
    min.textContent = '–';
    min.addEventListener('click', () => this.onMinimize(id));
    const ticks = doc.createElement('span');
    ticks.className = 'ticks';
    ticks.setAttribute('aria-hidden', 'true');
    header.append(live, title, sub, sp, ticks, min, close);
    const rule = doc.createElement('div');
    rule.className = 'rule';
    const body = doc.createElement('div');
    body.className = 'body';
    const scan = doc.createElement('div');
    scan.className = 'scan';
    const footer = doc.createElement('footer');
    const foot = doc.createElement('span');
    foot.className = 'f';
    const fsp = doc.createElement('span');
    fsp.className = 'sp';
    const code = doc.createElement('span');
    code.className = 'code';
    footer.append(foot, fsp, code);
    el.append(header, rule, body, footer, scan);
    this.el.appendChild(el);
    const m: Mounted = { el, title, sub, live, body, foot, code, closing: false };
    this.mounted.set(id, m);
    return m;
  }

  private place(el: HTMLElement, r: Rect): void {
    el.style.left = `${r.x}px`;
    el.style.top = `${r.y}px`;
    el.style.width = `${r.width}px`;
    el.style.height = `${r.height}px`;
  }

  private open(el: HTMLElement, r: Rect, core: Rect): void {
    if (this.reduced || typeof el.animate !== 'function') return;
    const dx = core.x - (r.x + r.width / 2);
    const dy = core.y - (r.y + r.height / 2);
    // Sale del núcleo: comprimido y desenfocado → se despliega con rebote mínimo.
    el.animate(
      [
        { opacity: 0, transform: `translate(${dx}px, ${dy}px) scale(.08)`, filter: 'blur(8px)', clipPath: 'inset(45% 45% 45% 45% round 50%)' },
        { opacity: 1, offset: 0.55, transform: 'translate(0,0) scale(1.012)', filter: 'blur(0px)', clipPath: 'inset(0% 49% 0% 49% round 14px)' },
        { opacity: 1, transform: 'none', filter: 'none', clipPath: 'inset(0% 0% 0% 0% round 14px)' },
      ],
      { duration: 780, easing: 'cubic-bezier(.2,.8,.2,1)' },
    );
    el.querySelector<HTMLElement>('.scan')?.animate([{ transform: 'translateY(0)' }, { transform: `translateY(${r.height + 160}px)` }], { duration: 1100, delay: 380, easing: 'ease-in-out' });
    this.beam(core, { x: r.x, y: r.y + r.height / 2 });
  }

  /** Haz de luz del núcleo al panel durante la apertura. */
  private beam(from: { x: number; y: number }, to: { x: number; y: number }): void {
    const doc = this.el.ownerDocument;
    const b = doc.createElement('div');
    b.className = 'jv-beam';
    const len = Math.hypot(to.x - from.x, to.y - from.y);
    b.style.left = `${from.x}px`;
    b.style.top = `${from.y}px`;
    b.style.width = `${len}px`;
    b.style.transform = `rotate(${Math.atan2(to.y - from.y, to.x - from.x)}rad)`;
    this.el.appendChild(b);
    const a = b.animate([{ opacity: 0, clipPath: 'inset(0 100% 0 0)' }, { opacity: 1, clipPath: 'inset(0 0 0 0)', offset: 0.5 }, { opacity: 0, clipPath: 'inset(0 0 0 100%)' }], { duration: 700, easing: 'ease-out' });
    a.onfinish = () => b.remove();
  }

  private close(id: string, m: Mounted, core: Rect): void {
    m.closing = true;
    if (this.reduced || typeof m.el.animate !== 'function') {
      m.el.remove();
      this.mounted.delete(id);
      return;
    }
    const b = m.el.getBoundingClientRect();
    const a = m.el.animate(
      [
        { opacity: 1, transform: 'none', filter: 'none' },
        { opacity: 0, transform: `translate(${core.x - (b.left + b.width / 2)}px, ${core.y - (b.top + b.height / 2)}px) scale(.06)`, filter: 'blur(6px)' },
      ],
      { duration: 520, easing: 'cubic-bezier(.5,0,.75,0)', fill: 'forwards' },
    );
    a.onfinish = () => {
      m.el.remove();
      if (this.mounted.get(id) === m) this.mounted.delete(id);
    };
  }

  dispose(): void {
    this.el.remove();
  }
}

function centerOf(b: DOMRect): Rect {
  return { x: b.left + b.width / 2, y: b.top + b.height / 2, width: 0, height: 0 };
}
