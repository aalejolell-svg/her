/**
 * Hora fija en el monitor de presencia (pedido de ale): una línea fina arriba a
 * la derecha, por encima de los paneles y la paleta, sin tomar el mouse. Cabe en
 * el margen superior que deja la distribución (los paneles empiezan a 56 px).
 */
const CSS = `
.jv-pclock { position: absolute; top: 14px; right: 58px; z-index: 11; display: flex; align-items: baseline; gap: 10px;
  font-family: "Segoe UI Variable Display", "Segoe UI", "Inter", system-ui, sans-serif; pointer-events: none; user-select: none;
  color: #E6F8FF; text-shadow: 0 0 14px rgba(0,207,255,.3); }
.jv-pclock .t { font-size: 24px; font-weight: 250; letter-spacing: .01em; font-variant-numeric: tabular-nums; line-height: 1; }
.jv-pclock .s { font-size: 12px; font-weight: 300; color: rgba(0,207,255,.75); width: 2ch; font-variant-numeric: tabular-nums; }
.jv-pclock .d { font-size: 10.5px; letter-spacing: .2em; text-transform: uppercase; color: rgba(189,239,255,.55); padding-left: 12px; position: relative; }
.jv-pclock .d::before { content: ""; position: absolute; left: 0; top: 50%; width: 4px; height: 4px; margin-top: -2px; border-radius: 50%; background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
`;

export class PresenceClock {
  private readonly t: HTMLSpanElement;
  private readonly s: HTMLSpanElement;
  private readonly d: HTMLSpanElement;
  private last = '';

  constructor(host: HTMLElement, private readonly now: () => Date = () => new Date()) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-pclock-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-pclock-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    const el = doc.createElement('div');
    el.className = 'jv-pclock';
    el.setAttribute('role', 'timer');
    el.setAttribute('aria-label', 'Hora');
    this.t = doc.createElement('span');
    this.t.className = 't';
    this.s = doc.createElement('span');
    this.s.className = 's';
    this.d = doc.createElement('span');
    this.d.className = 'd';
    el.append(this.t, this.s, this.d);
    host.append(el);
    this.update();
  }

  /** Llamar cada cuadro: solo toca el DOM cuando cambia el segundo. */
  update(): void {
    const n = this.now();
    const p = (x: number) => String(x).padStart(2, '0');
    const key = `${n.getHours()}:${n.getMinutes()}:${n.getSeconds()}`;
    if (key === this.last) return;
    this.last = key;
    this.t.textContent = `${p(n.getHours())}:${p(n.getMinutes())}`;
    this.s.textContent = p(n.getSeconds());
    this.d.textContent = n.toLocaleDateString('es-AR', { weekday: 'short', day: 'numeric', month: 'short' }).replace(/\./g, '').replace(',', '');
  }
}
