/**
 * Lecturas alrededor del núcleo gigante: datos reales de la PC en cuatro
 * "satélites" (CPU, GPU, RAM, temperatura más alta) unidos al núcleo por una
 * guía fina, y arriba la sugerencia más útil del momento como botón.
 *
 * Una lectura sin dato no se dibuja (nunca un valor inventado). Clic en una
 * lectura abre el panel de sistema; clic en la sugerencia la ejecuta.
 */
import type { Rect } from '../contracts/events';

const CSS = `
.jv-ro { position: absolute; inset: 0; pointer-events: none; z-index: 2;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; transition: opacity .5s ease; }
.jv-ro.off { opacity: 0; }
.jv-ro button { border: 0; margin: 0; font: inherit; color: inherit; text-align: left; outline: none; }
.jv-ro button:focus-visible { outline: 1px solid #00CFFF; outline-offset: 2px; }
.jv-ro .sat { position: absolute; pointer-events: auto; cursor: pointer; display: grid; gap: 4px; width: 176px; padding: 11px 14px 12px;
  border-radius: 10px; background: linear-gradient(180deg, rgba(10,24,42,.55), rgba(5,10,18,.45)); backdrop-filter: blur(8px);
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.16); transition: box-shadow .2s, opacity .4s; }
.jv-ro .sat:hover { box-shadow: inset 0 0 0 1px rgba(0,207,255,.5), 0 0 24px rgba(0,207,255,.15); }
.jv-ro .sat .k { font-size: 10px; letter-spacing: .24em; text-transform: uppercase; color: rgba(159,230,255,.6); }
.jv-ro .sat .v { font-size: 22px; font-weight: 250; color: #E6F8FF; font-variant-numeric: tabular-nums; line-height: 1.1; }
.jv-ro .sat .v small { font-size: 11px; color: rgba(189,239,255,.5); margin-left: 3px; }
.jv-ro .sat .b { height: 2px; border-radius: 2px; background: rgba(0,207,255,.12); overflow: hidden; }
.jv-ro .sat .b i { display: block; height: 100%; background: var(--c, #00CFFF); box-shadow: 0 0 6px var(--c, #00CFFF); transition: width .6s ease; }
.jv-ro .sat .n { font-size: 10.5px; color: rgba(189,239,255,.42); font-variant-numeric: tabular-nums; }
.jv-ro .sat svg.sp { width: 100%; height: 26px; display: block; margin-top: 2px; }
.jv-ro .sat .hd { white-space: nowrap; display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.jv-ro .rail { position: absolute; left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 22px; padding: 9px 20px;
  border-radius: 999px; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: rgba(189,239,255,.55);
  background: linear-gradient(180deg, rgba(10,24,42,.45), rgba(5,10,18,.35)); box-shadow: inset 0 0 0 1px rgba(0,207,255,.12); backdrop-filter: blur(8px); white-space: nowrap; }
.jv-ro .rail b { font-weight: 500; color: #CFEFFF; letter-spacing: .08em; margin-left: 6px; }
.jv-ro .rail .m { display: inline-flex; gap: 4px; margin-left: 8px; vertical-align: 1px; }
.jv-ro .rail .m i { width: 6px; height: 6px; border-radius: 50%; background: var(--c); box-shadow: 0 0 6px var(--c); }
.jv-ro .rail .sep { width: 1px; height: 12px; background: rgba(0,207,255,.2); }
.jv-ro svg.lead { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
.jv-ro svg.lead path { fill: none; stroke: rgba(0,207,255,.35); stroke-width: 1; }
.jv-ro svg.lead circle { fill: #00CFFF; filter: drop-shadow(0 0 4px #00CFFF); }
.jv-ro .sug { position: absolute; pointer-events: auto; cursor: pointer; transform: translate(-50%, -100%); display: flex; align-items: center; gap: 12px;
  padding: 10px 18px 10px 14px; border-radius: 999px; max-width: 560px; color: #E6F8FF; font-size: 14px;
  background: linear-gradient(180deg, rgba(12,28,48,.78), rgba(6,12,22,.7)); backdrop-filter: blur(12px);
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.28), 0 10px 30px rgba(0,0,0,.35), 0 0 30px rgba(8,123,255,.14); transition: box-shadow .2s, opacity .4s; }
.jv-ro .sug:hover { box-shadow: inset 0 0 0 1px rgba(0,207,255,.6), 0 10px 30px rgba(0,0,0,.35), 0 0 36px rgba(0,207,255,.25); }
.jv-ro .sug.attention { box-shadow: inset 0 0 0 1px rgba(255,181,71,.45), 0 10px 30px rgba(0,0,0,.35), 0 0 30px rgba(255,181,71,.12); }
.jv-ro .sug i { width: 8px; height: 8px; border-radius: 50%; flex: none; background: #00CFFF; box-shadow: 0 0 10px #00CFFF; animation: jv-ro-p 1.8s ease-in-out infinite; }
.jv-ro .sug.attention i { background: #FFB547; box-shadow: 0 0 10px #FFB547; }
.jv-ro .sug .l { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.jv-ro .sug .r { font-size: 11.5px; color: rgba(189,239,255,.5); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 240px; }
.jv-ro .sug kbd { font: 10px/1 "Segoe UI", system-ui, sans-serif; color: rgba(189,239,255,.45); border: 1px solid rgba(0,207,255,.25); border-radius: 5px; padding: 3px 6px; }
@keyframes jv-ro-p { 50% { opacity: .35; } }
@media (prefers-reduced-motion: reduce) { .jv-ro .sug i { animation: none; } }
`;

export interface Readout {
  id: string;
  label: string;
  value: string;
  unit: string;
  /** 0..1 para la barra; null = sin barra. */
  frac: number | null;
  note?: string;
  tone: 'ok' | 'warm' | 'hot';
  /** Historial real (0..100) para la curva; sin historial no hay curva. */
  series?: number[];
}

/** Barra de estado bajo el núcleo: solo hechos (conexión, módulos, tareas, charla). */
export interface RailItem {
  label: string;
  value: string;
  /** Colores de puntos (módulos). */
  dots?: string[];
}

export interface ReadoutSuggestion {
  label: string;
  reason: string;
  tone: 'attention' | 'info' | 'calm';
  run(): void;
}

const TONE: Record<Readout['tone'], string> = { ok: '#00CFFF', warm: '#FFB547', hot: '#FF6B6B' };
/** Ángulos (grados, 0 = derecha, sentido horario) de las cuatro posiciones. */
const SLOTS = [-148, -32, 148, 32];

export class CoreReadouts {
  private readonly el: HTMLDivElement;
  private readonly svg: SVGSVGElement;
  private readonly sats = new Map<string, HTMLElement>();
  private readonly sug: HTMLButtonElement;
  private sugRun: (() => void) | null = null;
  private sigSug = '';
  private readonly rail: HTMLDivElement;
  private sigRail = '';

  constructor(host: HTMLElement, private readonly onOpenSystem: () => void) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-ro-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-ro-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-ro off';
    this.svg = doc.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.svg.setAttribute('class', 'lead');
    this.svg.setAttribute('aria-hidden', 'true');
    this.sug = doc.createElement('button');
    this.sug.type = 'button';
    this.sug.className = 'sug';
    this.sug.hidden = true;
    this.sug.addEventListener('click', () => this.sugRun?.());
    this.rail = doc.createElement('div');
    this.rail.className = 'rail';
    this.el.append(this.svg, this.sug, this.rail);
    host.append(this.el);
  }

  /**
   * @param core centro y diámetro del núcleo en CSS px de esta ventana
   * @param visible solo con el núcleo gigante (sin paneles) en esta ventana
   */
  update(core: Rect & { d: number }, items: Readout[], suggestion: ReadoutSuggestion | null, visible: boolean, rail: RailItem[] = [], railBottom = 80): void {
    this.el.classList.toggle('off', !visible);
    if (!visible) {
      for (const s of this.sats.values()) s.style.pointerEvents = 'none';
      this.sug.style.pointerEvents = 'none';
      return;
    }
    this.sug.style.pointerEvents = '';
    const doc = this.el.ownerDocument;
    const R = core.d * 0.5;
    const want = new Set(items.map((i) => i.id));
    for (const [id, el] of this.sats) if (!want.has(id)) { el.remove(); this.sats.delete(id); }
    const paths: string[] = [];
    const dots: [number, number][] = [];
    items.slice(0, 4).forEach((it, i) => {
      let el = this.sats.get(it.id);
      if (!el) {
        el = doc.createElement('button');
        el.className = 'sat';
        (el as HTMLButtonElement).type = 'button';
        el.title = 'Abrir sistema';
        el.addEventListener('click', () => this.onOpenSystem());
        el.innerHTML = '<span class="hd"><span class="k"></span><span class="n"></span></span><span class="v"></span><span class="b"><i></i></span><span class="g"></span>';
        this.el.append(el);
        this.sats.set(it.id, el);
      }
      el.style.pointerEvents = '';
      el.style.setProperty('--c', TONE[it.tone]);
      el.querySelector('.k')!.textContent = it.label;
      const v = el.querySelector('.v')!;
      v.textContent = it.value;
      const u = doc.createElement('small');
      u.textContent = it.unit;
      v.append(u);
      const b = el.querySelector<HTMLElement>('.b')!;
      b.style.display = it.frac === null ? 'none' : '';
      (b.firstElementChild as HTMLElement).style.width = `${Math.round(Math.min(1, Math.max(0, it.frac ?? 0)) * 100)}%`;
      el.querySelector('.n')!.textContent = it.note ?? '';
      const g = el.querySelector<HTMLElement>('.g')!;
      const sk = it.series && it.series.length > 2 ? it.series.slice(-40).map((x) => Math.round(x)).join(',') : '';
      if (g.dataset.s !== sk) {
        g.dataset.s = sk;
        g.replaceChildren(...(sk ? [spark(doc, it.series!.slice(-40), TONE[it.tone])] : []));
      }
      // Posición: en el anillo exterior, a la izquierda o derecha según el ángulo.
      const a = (SLOTS[i]! * Math.PI) / 180;
      const ax = core.x + Math.cos(a) * R * 1.02;
      const ay = core.y + Math.sin(a) * R * 0.9;
      const right = Math.cos(a) > 0;
      const bx = ax + (right ? 110 : -110);
      el.style.left = `${right ? bx + 6 : bx - 6 - el.offsetWidth}px`;
      el.style.top = `${ay - el.offsetHeight / 2}px`;
      const ex = core.x + Math.cos(a) * R * 0.78;
      const ey = core.y + Math.sin(a) * R * 0.7;
      paths.push(`M${ex.toFixed(1)},${ey.toFixed(1)} L${ax.toFixed(1)},${ay.toFixed(1)} L${bx.toFixed(1)},${ay.toFixed(1)}`);
      dots.push([ex, ey]);
    });
    this.svg.innerHTML = paths.map((p) => `<path d="${p}"/>`).join('') + dots.map(([x, y]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2"/>`).join('');

    // Sugerencia del momento, arriba del núcleo.
    const sig = suggestion ? `${suggestion.label}|${suggestion.reason}|${suggestion.tone}` : '';
    this.sugRun = suggestion?.run ?? null;
    if (sig !== this.sigSug) {
      this.sigSug = sig;
      this.sug.hidden = !suggestion;
      if (suggestion) {
        this.sug.className = `sug ${suggestion.tone}`;
        const l = doc.createElement('span');
        l.className = 'l';
        l.textContent = suggestion.label;
        const r = doc.createElement('span');
        r.className = 'r';
        r.textContent = suggestion.reason;
        const k = doc.createElement('kbd');
        k.textContent = 'Alt+J más';
        this.sug.replaceChildren(doc.createElement('i'), l, r, k);
      }
    }
    const rs = rail.map((r) => `${r.label}:${r.value}:${(r.dots ?? []).join('')}`).join('|');
    if (rs !== this.sigRail) {
      this.sigRail = rs;
      const parts: Node[] = [];
      rail.forEach((r, i) => {
        if (i) {
          const sp = doc.createElement('span');
          sp.className = 'sep';
          parts.push(sp);
        }
        const it = doc.createElement('span');
        it.append(doc.createTextNode(r.label));
        const b = doc.createElement('b');
        b.textContent = r.value;
        it.append(b);
        if (r.dots?.length) {
          const m = doc.createElement('span');
          m.className = 'm';
          for (const c of r.dots) {
            const d = doc.createElement('i');
            d.style.setProperty('--c', c);
            m.append(d);
          }
          it.append(m);
        }
        parts.push(it);
      });
      this.rail.replaceChildren(...parts);
    }
    this.rail.hidden = rail.length === 0;
    this.rail.style.bottom = `${railBottom}px`;
    this.sug.style.left = `${core.x}px`;
    this.sug.style.top = `${core.y - R * 0.98 - 18}px`;
  }

  hit(x: number, y: number): boolean {
    if (this.el.classList.contains('off')) return false;
    const inside = (r: DOMRect) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    if (!this.sug.hidden && inside(this.sug.getBoundingClientRect())) return true;
    for (const s of this.sats.values()) if (inside(s.getBoundingClientRect())) return true;
    return false;
  }
}

function spark(doc: Document, s: number[], color: string): SVGSVGElement {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = doc.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'sp');
  svg.setAttribute('viewBox', '0 0 100 26');
  svg.setAttribute('preserveAspectRatio', 'none');
  const pts = s.map((v, i) => `${((i / (s.length - 1)) * 100).toFixed(1)},${(24 - (Math.min(100, Math.max(0, v)) / 100) * 22).toFixed(1)}`).join(' ');
  const area = doc.createElementNS(NS, 'polygon');
  area.setAttribute('points', `0,26 ${pts} 100,26`);
  area.setAttribute('fill', 'rgba(0,207,255,.08)');
  const line = doc.createElementNS(NS, 'polyline');
  line.setAttribute('points', pts);
  line.setAttribute('fill', 'none');
  line.setAttribute('stroke', color);
  line.setAttribute('stroke-width', '1.2');
  line.setAttribute('vector-effect', 'non-scaling-stroke');
  svg.append(area, line);
  return svg;
}

/** Arma las lecturas desde las métricas (solo las que llegaron y están frescas). */
export function readoutsFrom(m: { cpu_pct?: number | null; gpu_pct?: number | null; ram_used_mb?: number | null; ram_total_mb?: number | null; temps_c?: Record<string, number | null | undefined> | null } | null, fresh: boolean, cpuSeries: number[] = [], gpuSeries: number[] = []): Readout[] {
  if (!m || !fresh) return [];
  const out: Readout[] = [];
  const pct = (v: number): Readout['tone'] => (v >= 90 ? 'hot' : v >= 75 ? 'warm' : 'ok');
  if (typeof m.cpu_pct === 'number') {
    const avg = cpuSeries.length > 3 ? cpuSeries.reduce((a, b) => a + b, 0) / cpuSeries.length : null;
    out.push({ id: 'cpu', label: 'CPU', value: String(Math.round(m.cpu_pct)), unit: '%', frac: m.cpu_pct / 100, note: avg !== null ? `prom ${Math.round(avg)} %` : '', tone: pct(m.cpu_pct), series: cpuSeries });
  }
  if (typeof m.gpu_pct === 'number') out.push({ id: 'gpu', label: 'GPU', value: String(Math.round(m.gpu_pct)), unit: '%', frac: m.gpu_pct / 100, tone: pct(m.gpu_pct), series: gpuSeries });
  if (typeof m.ram_used_mb === 'number') {
    const total = typeof m.ram_total_mb === 'number' && m.ram_total_mb > 0 ? m.ram_total_mb : null;
    const p = total ? (m.ram_used_mb / total) * 100 : null;
    out.push({ id: 'ram', label: 'RAM', value: (m.ram_used_mb / 1024).toFixed(1), unit: total ? `/ ${(total / 1024).toFixed(0)} GB` : 'GB', frac: p !== null ? p / 100 : null, note: p !== null ? `${Math.round(p)} % en uso` : '', tone: p !== null ? pct(p) : 'ok' });
  }
  const temps = Object.entries(m.temps_c ?? {}).filter((e): e is [string, number] => typeof e[1] === 'number');
  if (temps.length) {
    const [name, c] = temps.reduce((a, b) => (b[1] > a[1] ? b : a));
    out.push({ id: 'temp', label: `Temp ${name}`, value: c.toFixed(0), unit: '°C', frac: c / 100, note: temps.length > 1 ? `máx de ${temps.length}` : '', tone: c >= 85 ? 'hot' : c >= 70 ? 'warm' : 'ok' });
  }
  return out;
}
