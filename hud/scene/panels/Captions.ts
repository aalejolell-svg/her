/**
 * Subtítulos bajo el núcleo: lo que JARVIS dice (y lo último que dijo ale), chicos y
 * discretos, en lugar de abrir un panel. Se desvanecen solos. Con el modo oculto no
 * se muestran. Texto siempre por `textContent`.
 */
import type { ChatLine } from './stores';

const CSS = `
.jv-cap { position: absolute; transform: translateX(-50%); width: min(780px, 80%); text-align: center; pointer-events: none; z-index: 3;
  font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; transition: opacity .6s ease, top .55s cubic-bezier(.2,.8,.2,1), left .55s cubic-bezier(.2,.8,.2,1); }
.jv-cap .u { font-size: 13px; color: rgba(189,239,255,.5); letter-spacing: .02em; margin-bottom: 6px; }
.jv-cap .a { font-size: 18px; line-height: 1.45; font-weight: 350; color: #EAF9FF;
  text-shadow: 0 0 18px rgba(0,207,255,.35), 0 1px 2px rgba(0,0,0,.8); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.jv-cap .a.streaming::after { content: ""; display: inline-block; width: 6px; height: 16px; margin-left: 4px; vertical-align: -2px; background: #00CFFF; box-shadow: 0 0 8px #00CFFF; animation: jv-capc 1s steps(2) infinite; }
@keyframes jv-capc { 50% { opacity: 0; } }
`;

/** Cuánto queda visible un subtítulo después del último cambio. */
export const CAPTION_HOLD_MS = 7000;

export class Captions {
  private readonly el: HTMLDivElement;
  private readonly u: HTMLDivElement;
  private readonly a: HTMLDivElement;
  private shownVersion = -1;

  constructor(host: HTMLElement) {
    const doc = host.ownerDocument;
    if (!doc.getElementById('jv-cap-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-cap-css';
      st.textContent = CSS;
      doc.head.appendChild(st);
    }
    this.el = doc.createElement('div');
    this.el.className = 'jv-cap';
    this.el.setAttribute('aria-live', 'polite');
    this.u = doc.createElement('div');
    this.u.className = 'u';
    this.a = doc.createElement('div');
    this.a.className = 'a';
    this.el.append(this.u, this.a);
    this.el.style.opacity = '0';
    host.appendChild(this.el);
  }

  /**
   * @param at       posición (CSS px) del borde superior centrado, bajo el núcleo
   * @param visible  false en modo oculto, con el panel de conversación abierto o en otro monitor
   */
  update(lines: ChatLine[], version: number, lastAt: number, now: number, at: { x: number; y: number }, visible: boolean): void {
    const lastA = [...lines].reverse().find((l) => l.role === 'assistant');
    const lastU = [...lines].reverse().find((l) => l.role === 'user');
    const live = lines.some((l) => !l.final);
    const fresh = Number.isFinite(lastAt) && (live || now - lastAt < CAPTION_HOLD_MS);
    this.el.style.opacity = visible && fresh && (lastA || lastU) ? '1' : '0';
    this.el.style.left = `${at.x}px`;
    // Her: que nunca quede encima de la barra de estado del tablero (en el viejo se pisaban).
    const bar = this.el.ownerDocument.querySelector<HTMLElement>('.jv-dash:not(.off) .act');
    const barTop = bar ? bar.getBoundingClientRect().top : Infinity;
    this.el.style.top = `${Math.min(at.y, barTop - this.el.offsetHeight - 18)}px`;
    if (version === this.shownVersion) return;
    this.shownVersion = version;
    // Lo de ale solo si es posterior a la última respuesta (la pregunta en curso).
    const showU = lastU && (!lastA || lastU.at >= lastA.at || lines.indexOf(lastU) > lines.indexOf(lastA));
    this.u.textContent = showU ? lastU.text : '';
    this.a.textContent = lastA && (!showU || lines.indexOf(lastA) > lines.indexOf(lastU!)) ? lastA.text : '';
    this.a.classList.toggle('streaming', !!lastA && !lastA.final);
  }

  dispose(): void {
    this.el.remove();
  }
}
