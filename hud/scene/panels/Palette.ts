/**
 * Paleta rápida (atajo global): un buscador elegante sobre el monitor de presencia.
 *
 * Mezcla acciones locales del HUD (abrir paneles), herramientas del registro del
 * núcleo (cuando el contrato exista) y, siempre, "pedírselo a JARVIS" con el texto
 * escrito. Navegable por teclado; el resultado de un pedido se informa tal cual
 * (incluido "todavía no implementado").
 */

export interface PaletteItem {
  id: string;
  group: string;
  label: string;
  hint?: string;
  /** Segunda línea: por qué aparece o qué contiene. */
  detail?: string;
  /** Qué pasa al ejecutarlo (vista previa). */
  effect?: string;
  /** Sugerencias: tono del acento. */
  tone?: 'attention' | 'info' | 'calm';
  /** Palabras extra para la búsqueda. */
  keywords?: string;
  glyph: Glyph;
  /** Estado real (herramientas): se muestra como etiqueta. */
  status?: { text: string; tone: 'ok' | 'partial' | 'dev' | 'off' };
  run(): void | Promise<string | void>;
}

/** Una pastilla del estado real en la cabecera de la paleta. */
export interface PaletteStatus {
  label: string;
  value: string;
  tone: 'ok' | 'warn' | 'off' | 'live';
}

export type Glyph = 'panel' | 'chat' | 'tasks' | 'system' | 'spark' | 'gear' | 'grid' | 'tool';

const ICON: Record<Glyph, string> = {
  panel: 'M3 4h7v16H3zM13 4h8v7h-8zM13 13h8v7h-8z',
  chat: 'M4 5h16v10H9l-5 4z',
  tasks: 'M4 6h3M4 12h3M4 18h3M10 6h10M10 12h10M10 18h10',
  system: 'M3 13h4l3-8 4 14 3-6h4',
  spark: 'M12 2v6M12 16v6M2 12h6M16 12h6M5 5l4 4M15 15l4 4M19 5l-4 4M9 15l-4 4',
  gear: 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  grid: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z',
  tool: 'M14 6l4 4-8 8H6v-4zM16 4l4 4',
};

const CSS = `
.jv-pal-wrap { position: absolute; inset: 0; z-index: 10; display: grid; place-items: start center; padding-top: 18vh;
  background: radial-gradient(60% 50% at 50% 35%, rgba(5,8,13,.55), rgba(5,8,13,.15) 70%, transparent); pointer-events: auto; }
.jv-pal { border-radius: 18px; overflow: hidden; color: #CFEFFF;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif;
  background: linear-gradient(180deg, rgba(12,28,48,.86), rgba(6,12,22,.82));
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.22), 0 0 0 1px rgba(0,0,0,.4), 0 40px 90px rgba(0,0,0,.55), 0 0 70px rgba(8,123,255,.18);
  backdrop-filter: blur(18px) saturate(1.25); }
.jv-pal .in { display: flex; align-items: center; gap: 14px; padding: 20px 22px; position: relative; }
.jv-pal .in::after { content: ""; position: absolute; left: 22px; right: 22px; bottom: 0; height: 1px;
  background: linear-gradient(90deg, rgba(0,207,255,.85), rgba(0,207,255,.15) 70%, transparent); }
.jv-pal .orb { width: 14px; height: 14px; border-radius: 50%; flex: none;
  background: radial-gradient(circle at 40% 35%, #fff, #00CFFF 45%, #087BFF 75%); box-shadow: 0 0 14px #00CFFF, 0 0 30px rgba(0,207,255,.5); }
.jv-pal input { all: unset; flex: 1; font-size: 22px; font-weight: 300; color: #F0FBFF; caret-color: #00CFFF; letter-spacing: .01em; }
.jv-pal input::placeholder { color: rgba(189,239,255,.35); }
.jv-pal .kbd { font-size: 11px; color: rgba(189,239,255,.45); border: 1px solid rgba(0,207,255,.25); border-radius: 6px; padding: 2px 7px; }
.jv-pal .list { max-height: 46vh; overflow: auto; padding: 8px; scrollbar-width: thin; scrollbar-color: rgba(0,207,255,.3) transparent; }
.jv-pal .grp { font-size: 11px; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.55); padding: 12px 14px 6px; }
.jv-pal .it { display: flex; align-items: center; gap: 14px; padding: 10px 14px; border-radius: 11px; cursor: pointer; position: relative; }
.jv-pal .it svg { width: 20px; height: 20px; flex: none; stroke: #6FD8FF; fill: none; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.jv-pal .it .l { flex: 1; font-size: 15px; color: #E6F8FF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-pal .it .l mark { background: none; color: #00CFFF; text-shadow: 0 0 10px rgba(0,207,255,.6); }
.jv-pal .it .h { font-size: 12px; color: rgba(189,239,255,.45); }
.jv-pal .it .s { font-size: 10px; letter-spacing: .14em; text-transform: uppercase; padding: 3px 8px; border-radius: 999px; }
.jv-pal .it .s.ok { color: #00CFFF; background: rgba(0,207,255,.10); }
.jv-pal .it .s.partial { color: #FFB547; background: rgba(255,181,71,.10); }
.jv-pal .it .s.dev { color: #8A5CFF; background: rgba(138,92,255,.12); }
.jv-pal .it .s.off { color: #6B7C90; background: rgba(107,124,144,.12); }
.jv-pal .it.sel { background: linear-gradient(90deg, rgba(0,207,255,.16), rgba(0,207,255,.04)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.25); }
.jv-pal .it.sel::before { content: ""; position: absolute; left: 0; top: 10px; bottom: 10px; width: 2px; border-radius: 2px; background: #00CFFF; box-shadow: 0 0 10px #00CFFF; }
.jv-pal { width: min(1040px, 92vw); }
.jv-pal .ctx { display: flex; flex-wrap: wrap; gap: 8px; padding: 12px 22px 2px; }
.jv-pal .ctx span { display: inline-flex; align-items: center; gap: 7px; font-size: 11px; letter-spacing: .06em; color: rgba(189,239,255,.55);
  padding: 4px 10px 4px 8px; border-radius: 999px; background: rgba(0,207,255,.05); box-shadow: inset 0 0 0 1px rgba(0,207,255,.10); font-variant-numeric: tabular-nums; }
.jv-pal .ctx b { font-weight: 500; color: #CFEFFF; }
.jv-pal .ctx i { width: 6px; height: 6px; border-radius: 50%; background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
.jv-pal .ctx .warn i { background: #FFB547; box-shadow: 0 0 8px #FFB547; }
.jv-pal .ctx .off i { background: #5B6B80; box-shadow: none; }
.jv-pal .ctx .live i { animation: jv-pal-pulse 1.4s ease-in-out infinite; }
@keyframes jv-pal-pulse { 50% { opacity: .3; } }
.jv-pal .main { display: grid; grid-template-columns: minmax(0, 1fr) 300px; min-height: 0; }
.jv-pal .it .tx { flex: 1; min-width: 0; display: grid; gap: 2px; }
.jv-pal .it .d { font-size: 12px; color: rgba(189,239,255,.45); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-pal .it.attention svg { stroke: #FFB547; }
.jv-pal .it.attention.sel::before { background: #FFB547; box-shadow: 0 0 10px #FFB547; }
.jv-pal .grp.sug { color: #9FE6FF; display: flex; align-items: center; gap: 8px; }
.jv-pal .grp.sug::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(0,207,255,.35), transparent); }
.jv-pal .pv { border-left: 1px solid rgba(0,207,255,.10); padding: 22px 22px 18px; display: flex; flex-direction: column; gap: 12px;
  background: radial-gradient(90% 60% at 80% 0%, rgba(0,207,255,.07), transparent 70%); }
.jv-pal .pv .k { font-size: 10px; letter-spacing: .22em; text-transform: uppercase; color: rgba(159,230,255,.55); }
.jv-pal .pv .g { width: 54px; height: 54px; border-radius: 14px; display: grid; place-items: center;
  background: radial-gradient(circle at 35% 30%, rgba(0,207,255,.22), rgba(8,123,255,.06)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.25), 0 0 30px rgba(0,207,255,.12); }
.jv-pal .pv .g svg { width: 28px; height: 28px; stroke: #9FE6FF; fill: none; stroke-width: 1.3; stroke-linecap: round; stroke-linejoin: round; }
.jv-pal .pv .g.attention { background: radial-gradient(circle at 35% 30%, rgba(255,181,71,.22), rgba(255,181,71,.04)); box-shadow: inset 0 0 0 1px rgba(255,181,71,.35); }
.jv-pal .pv .g.attention svg { stroke: #FFD08A; }
.jv-pal .pv .ti { font-size: 17px; color: #F0FBFF; line-height: 1.35; }
.jv-pal .pv .de { font-size: 13px; color: rgba(207,239,255,.7); line-height: 1.5; }
.jv-pal .pv .ef { margin-top: auto; font-size: 12px; color: rgba(189,239,255,.5); line-height: 1.5; padding-top: 12px; border-top: 1px dashed rgba(0,207,255,.14); }
.jv-pal .pv .ef b { display: block; font-size: 10px; letter-spacing: .2em; text-transform: uppercase; color: rgba(159,230,255,.55); font-weight: 500; margin-bottom: 4px; }
@media (max-width: 900px) { .jv-pal .main { grid-template-columns: 1fr; } .jv-pal .pv { display: none; } }
.jv-pal .foot { display: flex; gap: 16px; padding: 10px 22px 14px; font-size: 11px; color: rgba(189,239,255,.4); border-top: 1px solid rgba(0,207,255,.08); }
.jv-pal .msg { padding: 14px 22px; font-size: 13px; color: #CFEFFF; border-top: 1px solid rgba(0,207,255,.12); }
.jv-pal .msg.warn { color: #FFD08A; }
`;

/** Puntaje de coincidencia difusa (subsecuencia, con bonus por inicio de palabra y contigüidad). */
export function fuzzyScore(query: string, text: string): { score: number; hits: number[] } | null {
  const q = normalize(query);
  const t = normalize(text);
  if (!q) return { score: 0, hits: [] };
  const hits: number[] = [];
  let score = 0;
  let ti = 0;
  let prev = -2;
  for (const ch of q) {
    const i = t.indexOf(ch, ti);
    if (i < 0) return null;
    hits.push(i);
    score += 1;
    if (i === prev + 1) score += 2;
    if (i === 0 || t[i - 1] === ' ') score += 3;
    prev = i;
    ti = i + 1;
  }
  score -= (t.length - q.length) * 0.02;
  return { score, hits };
}

function normalize(s: string): string {
  return s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

export class Palette {
  private wrap: HTMLDivElement | null = null;
  private input!: HTMLInputElement;
  private list!: HTMLDivElement;
  private msg!: HTMLDivElement;
  private shown: PaletteItem[] = [];
  private sel = 0;
  private ctx!: HTMLDivElement;
  private pv!: HTMLDivElement;

  /**
   * @param items fuente de ítems (se consulta al abrir: refleja el estado real del momento)
   * @param ask   pedido libre a JARVIS; devuelve el texto a mostrar
   */
  constructor(
    private readonly host: HTMLElement,
    private readonly items: () => PaletteItem[],
    private readonly ask: (text: string) => Promise<{ ok: boolean; text: string }>,
    private readonly onClosed: () => void,
    private readonly status: () => PaletteStatus[] = () => [],
  ) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-pal-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-pal-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
  }

  get isOpen(): boolean {
    return this.wrap !== null;
  }

  open(): void {
    if (this.wrap) return this.input.focus();
    const doc = this.host.ownerDocument;
    const wrap = doc.createElement('div');
    wrap.className = 'jv-pal-wrap';
    wrap.addEventListener('mousedown', (e) => {
      if (e.target === wrap) this.close();
    });
    const pal = doc.createElement('div');
    pal.className = 'jv-pal';
    pal.setAttribute('role', 'dialog');
    pal.setAttribute('aria-label', 'Paleta de JARVIS');
    const row = doc.createElement('div');
    row.className = 'in';
    const orb = doc.createElement('span');
    orb.className = 'orb';
    this.input = doc.createElement('input');
    this.input.placeholder = 'Buscá o pedile algo a JARVIS…';
    this.input.setAttribute('aria-label', 'Buscar');
    this.input.spellcheck = false;
    const kbd = doc.createElement('span');
    kbd.className = 'kbd';
    kbd.textContent = 'Esc';
    row.append(orb, this.input, kbd);
    this.ctx = doc.createElement('div');
    this.ctx.className = 'ctx';
    this.ctx.setAttribute('aria-label', 'Estado actual');
    this.list = doc.createElement('div');
    this.list.className = 'list';
    this.list.setAttribute('role', 'listbox');
    this.msg = doc.createElement('div');
    this.msg.className = 'msg';
    this.msg.hidden = true;
    const foot = doc.createElement('div');
    foot.className = 'foot';
    foot.textContent = '↑ ↓ elegir   ·   Enter ejecutar   ·   Esc cerrar';
    this.pv = doc.createElement('div');
    this.pv.className = 'pv';
    this.pv.setAttribute('aria-live', 'polite');
    const main = doc.createElement('div');
    main.className = 'main';
    main.append(this.list, this.pv);
    pal.append(row, this.ctx, main, this.msg, foot);
    this.renderStatus();
    wrap.append(pal);
    this.host.append(wrap);
    this.wrap = wrap;
    this.input.addEventListener('input', () => this.refresh());
    this.input.addEventListener('keydown', (e) => this.key(e));
    this.refresh();
    if (typeof pal.animate === 'function') {
      pal.animate([{ opacity: 0, transform: 'translateY(-10px) scale(.98)', filter: 'blur(4px)' }, { opacity: 1, transform: 'none', filter: 'none' }], { duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)' });
    }
    this.input.focus();
  }

  close(): void {
    if (!this.wrap) return;
    this.wrap.remove();
    this.wrap = null;
    this.onClosed();
  }

  private key(e: KeyboardEvent): void {
    if (e.key === 'Escape') return this.close();
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const n = this.shown.length;
      if (n) this.select((this.sel + (e.key === 'ArrowDown' ? 1 : -1) + n) % n);
      return;
    }
    if (e.key === 'Enter') {
      e.preventDefault();
      const it = this.shown[this.sel];
      if (it) void this.exec(it);
    }
  }

  private async exec(it: PaletteItem): Promise<void> {
    const r = await it.run();
    if (typeof r === 'string') this.say(r, false);
    else this.close();
  }

  private say(text: string, warn: boolean): void {
    this.msg.hidden = false;
    this.msg.className = `msg${warn ? ' warn' : ''}`;
    this.msg.textContent = text;
  }

  private refresh(): void {
    const q = this.input.value.trim();
    this.renderStatus();
    const all = this.items();
    const scored = all
      .map((it) => ({ it, m: fuzzyScore(q, `${it.label} ${it.keywords ?? ''}`) }))
      .filter((x) => x.m !== null && (!q || x.m.score >= q.length * 1.6)); // letras muy dispersas no cuentan
    // Agrupa por sección: las secciones con mejor coincidencia primero, y dentro de cada una por puntaje.
    const best = new Map<string, number>();
    for (const x of scored) best.set(x.it.group, Math.max(best.get(x.it.group) ?? -Infinity, x.m!.score));
    const order = [...new Set(all.map((it) => it.group))];
    scored.sort((a, b) =>
      a.it.group === b.it.group
        ? (q ? b.m!.score - a.m!.score : 0)
        : q
          ? best.get(b.it.group)! - best.get(a.it.group)!
          : order.indexOf(a.it.group) - order.indexOf(b.it.group),
    );
    this.shown = scored.map((x) => x.it);
    if (q) {
      // Siempre se puede pedírselo a JARVIS con lo escrito.
      this.shown.push({
        id: 'ask',
        group: 'JARVIS',
        label: `Pedirle a JARVIS: “${q}”`,
        detail: 'Se envía tal cual al núcleo',
        effect: 'JARVIS recibe el pedido y responde en los subtítulos. Si algo necesita tu permiso, te lo pregunta antes.',
        glyph: 'spark',
        run: async () => {
          const r = await this.ask(q);
          this.say(r.text, !r.ok);
          return r.text;
        },
      });
    }
    this.render(q, new Map(scored.map((x) => [x.it.id, x.m!.hits])));
    this.select(0);
  }

  private render(q: string, hits: Map<string, number[]>): void {
    const doc = this.list.ownerDocument;
    this.list.replaceChildren();
    let group = '';
    this.shown.forEach((it, i) => {
      if (it.group !== group) {
        group = it.group;
        const g = doc.createElement('div');
        g.className = group === 'Sugerencias' ? 'grp sug' : 'grp';
        g.textContent = group;
        this.list.append(g);
      }
      const row = doc.createElement('div');
      row.className = `it${it.tone ? ` ${it.tone}` : ''}`;
      row.setAttribute('role', 'option');
      row.dataset.i = String(i);
      row.append(icon(doc, it.glyph));
      const tx = doc.createElement('span');
      tx.className = 'tx';
      const l = doc.createElement('span');
      l.className = 'l';
      highlight(doc, l, it.label, q ? hits.get(it.id) ?? [] : []);
      tx.append(l);
      if (it.detail) {
        const d = doc.createElement('span');
        d.className = 'd';
        d.textContent = it.detail;
        tx.append(d);
      }
      row.append(tx);
      if (it.hint) {
        const h = doc.createElement('span');
        h.className = 'h';
        h.textContent = it.hint;
        row.append(h);
      }
      if (it.status) {
        const s = doc.createElement('span');
        s.className = `s ${it.status.tone}`;
        s.textContent = it.status.text;
        row.append(s);
      }
      row.addEventListener('mousemove', () => this.select(i));
      row.addEventListener('click', () => void this.exec(it));
      this.list.append(row);
    });
  }

  private select(i: number): void {
    this.sel = i;
    this.list.querySelectorAll<HTMLElement>('.it').forEach((el) => {
      const on = Number(el.dataset.i) === i;
      el.classList.toggle('sel', on);
      el.setAttribute('aria-selected', String(on));
      if (on) el.scrollIntoView({ block: 'nearest' });
    });
    this.renderPreview(this.shown[i]);
  }

  private renderStatus(): void {
    const doc = this.ctx.ownerDocument;
    const chips = this.status();
    this.ctx.hidden = chips.length === 0;
    this.ctx.replaceChildren(
      ...chips.map((c) => {
        const s = doc.createElement('span');
        s.className = c.tone;
        const dot = doc.createElement('i');
        const v = doc.createElement('b');
        v.textContent = c.value;
        s.append(dot, doc.createTextNode(`${c.label} `), v);
        return s;
      }),
    );
  }

  private renderPreview(it: PaletteItem | undefined): void {
    const doc = this.pv.ownerDocument;
    if (!it) {
      this.pv.replaceChildren(textEl(doc, 'div', 'de', 'Nada coincide. Escribí el pedido completo y JARVIS lo recibe tal cual.'));
      return;
    }
    const g = doc.createElement('div');
    g.className = `g${it.tone === 'attention' ? ' attention' : ''}`;
    g.append(icon(doc, it.glyph));
    const parts: HTMLElement[] = [textEl(doc, 'div', 'k', it.group), g, textEl(doc, 'div', 'ti', it.label)];
    if (it.detail) parts.push(textEl(doc, 'div', 'de', it.detail));
    if (it.status) parts.push(textEl(doc, 'div', 'de', `Estado: ${it.status.text}`));
    const ef = doc.createElement('div');
    ef.className = 'ef';
    const b = doc.createElement('b');
    b.textContent = 'Al ejecutar';
    ef.append(b, doc.createTextNode(it.effect ?? 'Enter o clic para ejecutar.'));
    parts.push(ef);
    this.pv.replaceChildren(...parts);
  }
}

function textEl(doc: Document, tag: string, cls: string, t: string): HTMLElement {
  const e = doc.createElement(tag);
  e.className = cls;
  e.textContent = t;
  return e;
}

function icon(doc: Document, g: Glyph): SVGSVGElement {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  const p = doc.createElementNS(NS, 'path');
  p.setAttribute('d', ICON[g]);
  svg.append(p);
  return svg;
}

/** Marca las letras coincidentes sin usar HTML (nodos de texto y <mark>). */
function highlight(doc: Document, el: HTMLElement, text: string, hits: number[]): void {
  const set = new Set(hits);
  let buf = '';
  const flush = () => {
    if (buf) el.append(doc.createTextNode(buf));
    buf = '';
  };
  [...text].forEach((ch, i) => {
    if (set.has(i)) {
      flush();
      const m = doc.createElement('mark');
      m.textContent = ch;
      el.append(m);
    } else buf += ch;
  });
  flush();
}
