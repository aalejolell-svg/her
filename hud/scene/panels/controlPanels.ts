/**
 * Paneles del Centro de control: Comandos (biblioteca con buscador, categorías,
 * estado real y "Probar") y Ajustes (permisos por tipo de acción, cómo te habla,
 * monitor del núcleo, razonamiento, clima, apariencia y accesibilidad).
 *
 * Cada sección se reconstruye solo cuando cambian sus datos, así un campo de texto
 * no pierde el foco mientras ale escribe.
 */
import type { PolicyDecision, PolicyRule, ReasoningLevel, ToolInfo } from '@jarvis/contracts';
import {
  categories, DECISION_ES, matchTool, REASONING_ES, RISK_ES, STATUS_ES, THEMES,
  type Appearance, type ControlStore, type HerItem, type HerOption,
} from './control';

export interface ControlUi {
  appearance(): Appearance;
  setAppearance(a: Appearance): void;
  /** Monitores reales (para elegir dónde vive el núcleo). */
  displays(): { id: string; label: string }[];
  /** El panel necesita el teclado (campo de texto con foco) o lo suelta. */
  focus(on: boolean): void;
}

export const CONTROL_CSS = `
/* Colores con significado: no los cambia el tema (ver THEMES.keep). */
.jv-seg.policy button.on, .jv-tool .st, .jv-tool .why, .jv-tool .res, .jv-cc-sum span, .jv-swatches, .jv-row .note, .jv-cc-err,
.jv-mod i, .jv-mod small, .jv-temp .bar i, .jv-desk .nt i, .jv-dash .nt i, .jv-dash .act .mods i { filter: var(--jv-keep, none); }
.jv-cc-search { display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-radius: 12px; background: rgba(0,207,255,.05); box-shadow: inset 0 0 0 1px rgba(0,207,255,.18); margin-bottom: 12px; }
.jv-cc-search:focus-within { box-shadow: inset 0 0 0 1px rgba(0,207,255,.55), 0 0 18px rgba(0,207,255,.12); }
.jv-cc-search svg { width: 16px; height: 16px; stroke: #6FD8FF; fill: none; stroke-width: 1.5; flex: none; }
.jv-cc-search input, .jv-cc-field input { all: unset; flex: 1; font: calc(14px * var(--jv-scale, 1))/1.2 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; color: #F0FBFF; }
.jv-cc-search input::placeholder, .jv-cc-field input::placeholder { color: rgba(189,239,255,.38); }
.jv-cc-search small { font-size: 11px; color: rgba(189,239,255,.45); white-space: nowrap; }
.jv-cc-cats { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
.jv-cc-cats button, .jv-seg button, .jv-cc-btn { all: unset; cursor: pointer; font: 11.5px/1 "Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif; letter-spacing: .04em; color: rgba(207,239,255,.72);
  padding: 7px 11px; border-radius: 999px; box-shadow: inset 0 0 0 1px rgba(0,207,255,.18); transition: background .15s, color .15s, box-shadow .15s; }
.jv-cc-cats button:hover, .jv-seg button:hover, .jv-cc-btn:hover { color: #F0FBFF; box-shadow: inset 0 0 0 1px rgba(0,207,255,.5); }
.jv-cc-cats button.on, .jv-seg button.on { color: #04121D; background: #00CFFF; box-shadow: 0 0 14px rgba(0,207,255,.45); font-weight: 600; }
.jv-cc-cats button small { opacity: .6; margin-left: 5px; }
.jv-cc-cats button:focus-visible, .jv-seg button:focus-visible, .jv-cc-btn:focus-visible, .jv-tool .try:focus-visible { outline: 1px solid #00CFFF; outline-offset: 2px; }
.jv-cc-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }
.jv-tool { position: relative; display: grid; gap: 6px; padding: 13px 14px 12px; border-radius: 14px; background: linear-gradient(160deg, rgba(0,207,255,.06), rgba(0,207,255,.01) 70%);
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.12); transition: box-shadow .2s, transform .2s; }
.jv-tool:hover { box-shadow: inset 0 0 0 1px rgba(0,207,255,.35), 0 0 22px rgba(0,207,255,.08); }
.jv-tool .top { display: flex; align-items: center; gap: 8px; }
.jv-tool .nm { flex: 1; font-size: calc(14px * var(--jv-scale, 1)); color: #F0FBFF; }
.jv-tool .st { display: inline-flex; align-items: center; gap: 6px; font-size: 10px; letter-spacing: .12em; text-transform: uppercase; color: var(--c); }
.jv-tool .st i { width: 6px; height: 6px; border-radius: 50%; background: var(--c); box-shadow: 0 0 8px var(--c); }
.jv-tool .ds { font-size: calc(12.5px * var(--jv-scale, 1)); line-height: 1.45; color: rgba(207,239,255,.68); }
.jv-tool .ex { font: calc(11.5px * var(--jv-scale, 1))/1.4 "Cascadia Mono", "Consolas", ui-monospace, monospace; color: #9FE6FF; opacity: .85; }
.jv-tool .ex::before { content: "› "; color: rgba(0,207,255,.6); }
.jv-tool .why { font-size: 11.5px; color: rgba(255,181,71,.85); }
.jv-tool .bt { display: flex; align-items: center; gap: 10px; margin-top: 2px; }
.jv-tool .rk { font-size: 10.5px; color: rgba(189,239,255,.45); flex: 1; }
.jv-tool .try { all: unset; cursor: pointer; font: 600 11px/1 "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #9FE6FF; padding: 7px 12px; border-radius: 999px;
  box-shadow: inset 0 0 0 1px rgba(0,207,255,.4); transition: background .15s, color .15s; }
.jv-tool .try:hover { background: rgba(0,207,255,.16); color: #F0FBFF; }
.jv-tool .try[disabled] { opacity: .35; cursor: default; }
.jv-tool .res { font-size: 12px; padding: 8px 10px; border-radius: 9px; background: rgba(0,0,0,.25); border-left: 2px solid var(--c); color: rgba(230,248,255,.9); }
.jv-tool .res.running { --c: #00CFFF; }
.jv-tool .res.ok { --c: #4FE3B0; }
.jv-tool .res.error { --c: #FF6B6B; }
.jv-cc-sum { display: flex; gap: 16px; flex-wrap: wrap; margin: -4px 0 12px; font-size: 11.5px; color: rgba(189,239,255,.55); }
.jv-cc-sum b { color: var(--c); font-weight: 600; margin-right: 4px; }
.jv-set { display: grid; gap: 10px; }
.jv-row { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 4px 16px; padding: 10px 0; border-bottom: 1px solid rgba(0,207,255,.07); }
.jv-row:last-child { border-bottom: 0; }
.jv-row .l { font-size: calc(13.5px * var(--jv-scale, 1)); color: #E6F8FF; }
.jv-row .l small { display: block; font-size: 11.5px; color: rgba(189,239,255,.5); margin-top: 2px; }
.jv-row .note { grid-column: 1 / -1; font-size: 11px; color: #4FE3B0; }
.jv-row .note.bad { color: #FF8A8A; }
.jv-row .lock { font-size: 11px; color: rgba(189,239,255,.5); display: flex; align-items: center; gap: 6px; }
.jv-row .lock svg { width: 12px; height: 12px; stroke: currentColor; fill: none; stroke-width: 1.5; }
.jv-seg { display: inline-flex; gap: 4px; padding: 3px; border-radius: 999px; background: rgba(0,0,0,.22); box-shadow: inset 0 0 0 1px rgba(0,207,255,.12); }
.jv-seg button { box-shadow: none; padding: 6px 11px; }
.jv-seg.policy button.on[data-v="deny"] { background: #FF6B6B; box-shadow: 0 0 14px rgba(255,107,107,.4); }
.jv-seg.policy button.on[data-v="ask"] { background: #FFB547; box-shadow: 0 0 14px rgba(255,181,71,.4); }
.jv-seg.policy button.on[data-v="allow"] { background: #4FE3B0; box-shadow: 0 0 14px rgba(79,227,176,.4); }
.jv-seg.busy { opacity: .55; pointer-events: none; }
.jv-devs { grid-column: 1 / -1; display: grid; gap: 6px; margin-top: 4px; }
.jv-dev { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 4px 10px; padding: 7px 10px; border-radius: 10px; background: rgba(0,0,0,.18); box-shadow: inset 0 0 0 1px rgba(0,207,255,.08); }
.jv-dev.on { background: rgba(0,207,255,.12); box-shadow: inset 0 0 0 1px rgba(0,207,255,.55), 0 0 14px rgba(0,207,255,.12); }
.jv-dev .pick { all: unset; cursor: pointer; font-size: calc(13px * var(--jv-scale, 1)); color: #E6F8FF; display: flex; align-items: center; gap: 9px; }
.jv-dev .pick::before { content: ""; width: 9px; height: 9px; border-radius: 50%; box-shadow: inset 0 0 0 1.5px rgba(0,207,255,.6); flex: none; }
.jv-dev.on .pick::before { background: #00CFFF; box-shadow: 0 0 8px #00CFFF; }
.jv-dev .pick small { font-size: 11px; color: rgba(189,239,255,.45); }
.jv-dev.missing .pick { color: rgba(255,181,71,.9); }
.jv-dev .try { all: unset; cursor: pointer; font: 600 10.5px/1 "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #9FE8FF; padding: 6px 10px; border-radius: 8px; box-shadow: inset 0 0 0 1px rgba(0,207,255,.35); }
.jv-dev .try:hover { background: rgba(0,207,255,.16); color: #F0FBFF; }
.jv-dev .try[disabled] { opacity: .35; cursor: default; }
.jv-dev .res { grid-column: 1 / -1; font-size: 11.5px; padding: 6px 9px; border-radius: 8px; background: rgba(0,0,0,.25); border-left: 2px solid var(--c); color: rgba(230,248,255,.9); filter: var(--jv-keep, none); }
.jv-dev .res.running { --c: #00CFFF; } .jv-dev .res.ok { --c: #4FE3B0; } .jv-dev .res.error { --c: #FF6B6B; }
.jv-row .val { font-size: 11px; color: rgba(189,239,255,.6); margin-left: 8px; }
.jv-rng { display: flex; align-items: center; gap: 8px; }
.jv-cc-field { display: flex; align-items: center; gap: 8px; min-width: 260px; padding: 7px 8px 7px 12px; border-radius: 10px; background: rgba(0,207,255,.05); box-shadow: inset 0 0 0 1px rgba(0,207,255,.18); }
.jv-cc-field:focus-within { box-shadow: inset 0 0 0 1px rgba(0,207,255,.55); }
.jv-cc-btn { padding: 6px 12px; }
.jv-cc-btn[hidden] { display: none; }
.jv-cc-btn.primary { color: #04121D; background: #00CFFF; box-shadow: none; font-weight: 600; }
.jv-swatches { display: flex; gap: 8px; }
.jv-swatches button { all: unset; cursor: pointer; width: 26px; height: 26px; border-radius: 50%; background: radial-gradient(circle at 35% 35%, #fff 0, var(--s) 45%, rgba(0,0,0,.4) 100%);
  box-shadow: 0 0 0 1px rgba(255,255,255,.12); transition: box-shadow .2s, transform .2s; }
.jv-swatches button:hover { transform: scale(1.08); }
.jv-swatches button.on { box-shadow: 0 0 0 2px #04121D, 0 0 0 3px var(--s), 0 0 16px var(--s); }
.jv-range { -webkit-appearance: none; appearance: none; width: 180px; height: 2px; background: linear-gradient(90deg, #00CFFF var(--p), rgba(0,207,255,.18) var(--p)); border-radius: 2px; outline: none; }
.jv-range::-webkit-slider-thumb { -webkit-appearance: none; width: 14px; height: 14px; border-radius: 50%; background: #E6F8FF; box-shadow: 0 0 0 3px rgba(0,207,255,.35), 0 0 12px #00CFFF; cursor: pointer; }
.jv-tog { all: unset; cursor: pointer; width: 38px; height: 22px; border-radius: 999px; position: relative; background: rgba(0,207,255,.12); box-shadow: inset 0 0 0 1px rgba(0,207,255,.25); transition: background .2s; }
.jv-tog::after { content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: rgba(207,239,255,.7); transition: transform .2s, background .2s; }
.jv-tog.on { background: rgba(0,207,255,.55); }
.jv-tog.on::after { transform: translateX(16px); background: #fff; box-shadow: 0 0 10px #00CFFF; }
.jv-tog:focus-visible { outline: 1px solid #00CFFF; outline-offset: 2px; }
.jv-cc-wait { display: flex; align-items: center; gap: 10px; color: rgba(189,239,255,.55); font-size: 13px; padding: 6px 0; }
.jv-cc-wait i { width: 14px; height: 14px; border-radius: 50%; border: 1.5px solid rgba(0,207,255,.2); border-top-color: #00CFFF; animation: jv-spin .9s linear infinite; }
@keyframes jv-spin { to { transform: rotate(360deg); } }
.jv-cc-err { display: flex; align-items: center; gap: 12px; font-size: 13px; color: #FFB4B4; padding: 6px 0; }
.jv-calm .jv-cc-wait i { animation: none; }
`;

const NS = 'http://www.w3.org/2000/svg';
const STATUS_PLURAL: Record<keyof typeof STATUS_ES, string> = { available: 'disponibles', partial: 'parciales', in_development: 'en desarrollo', unavailable: 'no disponibles' };

// ── Comandos ──────────────────────────────────────────────────────────────

export function fillCommands(body: HTMLElement, store: ControlStore, ui: ControlUi): void {
  const doc = body.ownerDocument;
  let skel = body.querySelector<HTMLElement>(':scope > .jv-cc');
  if (!skel) {
    skel = el(doc, 'div', 'jv-cc');
    const search = el(doc, 'label', 'jv-cc-search');
    search.append(icon(doc, 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4'));
    const input = doc.createElement('input');
    input.type = 'search';
    input.placeholder = 'Buscar capacidad: "abrir", "clima", "ventana"…';
    input.setAttribute('aria-label', 'Buscar capacidades');
    input.value = store.query;
    input.addEventListener('input', () => {
      store.query = input.value;
      store.bump();
    });
    input.addEventListener('focus', () => ui.focus(true));
    input.addEventListener('blur', () => ui.focus(false));
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        input.value = '';
        store.query = '';
        store.bump();
        input.blur();
      }
    });
    const count = el(doc, 'small', 'n');
    search.append(input, count);
    skel.append(search, el(doc, 'div', 'jv-cc-sum'), el(doc, 'div', 'jv-cc-cats'), el(doc, 'div', 'jv-cc-list-host'));
    body.replaceChildren(skel);
  }
  const t = store.tools;
  const sum = skel.querySelector<HTMLElement>('.jv-cc-sum')!;
  const cats = skel.querySelector<HTMLElement>('.jv-cc-cats')!;
  const host = skel.querySelector<HTMLElement>('.jv-cc-list-host')!;
  const count = skel.querySelector<HTMLElement>('.jv-cc-search .n')!;
  if (!store.connected) return void host.replaceChildren(err(doc, 'El núcleo de JARVIS no está corriendo: sin él no hay lista de comandos.'));
  if (!t.data) {
    sum.replaceChildren();
    cats.replaceChildren();
    count.textContent = '';
    host.replaceChildren(t.error ? err(doc, t.error, () => store.ensure('commands', true)) : wait(doc, 'Pidiendo la lista al núcleo…'));
    return;
  }
  const all = t.data;
  // Resumen por estado (real, del registro del núcleo).
  sum.replaceChildren(
    ...(Object.keys(STATUS_ES) as (keyof typeof STATUS_ES)[])
      .map((s) => [s, all.filter((x) => x.status === s).length] as const)
      .filter(([, n]) => n > 0)
      .map(([s, n]) => {
        const span = el(doc, 'span', '');
        span.style.setProperty('--c', STATUS_ES[s][1]);
        span.append(el(doc, 'b', '', String(n)), doc.createTextNode(n === 1 ? STATUS_ES[s][0].toLowerCase() : STATUS_PLURAL[s]));
        return span;
      }),
  );
  const cs = categories(all);
  if (store.category && !cs.some(([c]) => c === store.category)) store.category = '';
  cats.replaceChildren(
    ...[['', all.length] as [string, number], ...cs].map(([c, n]) => {
      const b = doc.createElement('button');
      b.type = 'button';
      b.className = store.category === c ? 'on' : '';
      b.append(doc.createTextNode(c || 'Todas'), el(doc, 'small', '', String(n)));
      b.addEventListener('click', () => {
        store.category = c;
        store.bump();
      });
      return b;
    }),
  );
  const shown = all.filter((x) => (!store.category || x.category === store.category) && matchTool(x, store.query));
  count.textContent = shown.length === all.length ? `${all.length}` : `${shown.length} de ${all.length}`;
  if (!shown.length) return void host.replaceChildren(el(doc, 'div', 'jv-empty', store.query ? `Nada coincide con "${store.query}".` : 'Sin comandos en esta categoría.'));
  const list = el(doc, 'div', 'jv-cc-list');
  list.append(...shown.map((x) => toolCard(doc, x, store)));
  host.replaceChildren(list);
}

function toolCard(doc: Document, t: ToolInfo, store: ControlStore): HTMLElement {
  const [label, c] = STATUS_ES[t.status];
  const card = el(doc, 'article', 'jv-tool');
  const top = el(doc, 'div', 'top');
  const st = el(doc, 'span', 'st');
  st.style.setProperty('--c', c);
  st.append(el(doc, 'i', ''), doc.createTextNode(label));
  top.append(el(doc, 'span', 'nm', t.label), st);
  card.append(top, el(doc, 'div', 'ds', t.description));
  if (t.example) card.append(el(doc, 'div', 'ex', t.example));
  if (t.reason && t.status !== 'available') card.append(el(doc, 'div', 'why', t.reason));
  const bt = el(doc, 'div', 'bt');
  bt.append(el(doc, 'span', 'rk', `${t.category} · ${RISK_ES[t.risk]}`));
  const run = store.tries.get(t.id);
  const tryable = t.status === 'available' || t.status === 'partial';
  const b = doc.createElement('button');
  b.type = 'button';
  b.className = 'try';
  b.textContent = run?.state === 'running' ? 'Probando' : 'Probar';
  b.disabled = !tryable || run?.state === 'running';
  b.title = tryable ? (t.risk === 'R2' || t.risk === 'R3' ? 'Puede pedirte confirmación antes de actuar' : 'Ejecuta el ejemplo') : 'Todavía no se puede probar';
  b.addEventListener('click', () => void store.tryTool(t.id));
  bt.append(b);
  card.append(bt);
  if (run) card.append(el(doc, 'div', `res ${run.state}`, run.text));
  return card;
}

// ── Ajustes ───────────────────────────────────────────────────────────────

export function fillSettings(body: HTMLElement, store: ControlStore, ui: ControlUi): void {
  const doc = body.ownerDocument;
  let root = body.querySelector<HTMLElement>(':scope > .jv-cfg');
  if (!root) {
    root = el(doc, 'div', 'jv-cfg');
    for (const id of ['you', 'her', 'rules', 'look', 'access']) {
      const s = el(doc, 'section', 'jv-set');
      s.dataset.s = id;
      root.append(s);
    }
    body.replaceChildren(root);
  }
  const part = (id: string, sig: string, build: (s: HTMLElement) => void) => {
    const s = root!.querySelector<HTMLElement>(`[data-s="${id}"]`)!;
    if (s.dataset.sig === sig) return;
    // Si ale está escribiendo en esta sección, no se toca hasta que suelte el campo.
    if (s.contains(doc.activeElement) && doc.activeElement?.tagName === 'INPUT' && (doc.activeElement as HTMLInputElement).type === 'text') return;
    s.dataset.sig = sig;
    build(s);
  };
  const p = store.prefs;
  const notesSig = [...store.notes.entries()].map(([k, v]) => `${k}=${v.ok}${v.text}`).join('|') + [...store.saving].join(',');
  part('you', `${store.connected}|${JSON.stringify(p.data)}|${p.error}|${p.loading}|${notesSig}|${ui.displays().map((d) => d.id).join()}`, (s) => buildYou(s, store, ui));
  const h = store.her;
  const triesSig = [...store.tries.entries()].filter(([k]) => k.startsWith('dev:')).map(([k, v]) => `${k}=${v.state}${v.text}`).join('|');
  part('her', `${store.connected}|${JSON.stringify(h.data)}|${h.error}|${h.loading}|${notesSig}|${triesSig}`, (s) => buildHer(s, store));
  const a = ui.appearance();
  part('look', JSON.stringify([a.theme, a.glass]), (s) => buildLook(s, ui));
  part('access', JSON.stringify([a.contrast, a.scale, a.reduceMotion, a.music]), (s) => buildAccess(s, ui));
  const r = store.rules;
  part('rules', `${store.connected}|${JSON.stringify(r.data)}|${r.error}|${r.loading}|${notesSig}`, (s) => buildRules(s, store));
}

function buildYou(s: HTMLElement, store: ControlStore, ui: ControlUi): void {
  const doc = s.ownerDocument;
  const out: HTMLElement[] = [sec(doc, 'Vos y JARVIS')];
  if (!store.connected) return void s.replaceChildren(...out, err(doc, 'El núcleo de JARVIS no está corriendo: estas preferencias viven en el núcleo.'));
  const p = store.prefs;
  if (!p.data) return void s.replaceChildren(...out, p.error ? err(doc, p.error, () => store.ensure('settings', true)) : wait(doc, 'Leyendo tus preferencias…'));
  const d = p.data;
  out.push(
    textRow(doc, store, ui, 'address_as', 'Cómo te llamo', 'Lo usa al saludarte y al hablarte', d.address_as ?? '', 'Por ejemplo: Ale', (v) => ({ address_as: v || null })),
  );
  out.push(
    segRow(doc, store, 'reasoning_level', 'Nivel de razonamiento', 'Más profundo piensa más antes de responder',
      (['low', 'medium', 'high'] as ReasoningLevel[]).map((k) => [k, REASONING_ES[k]]), d.reasoning_level ?? null, (v) => ({ reasoning_level: v as ReasoningLevel })),
  );
  const ds = ui.displays();
  if (ds.length > 1)
    out.push(segRow(doc, store, 'presence_display_id', 'Monitor del núcleo', 'Dónde vive el núcleo y abren los paneles', ds.map((x) => [x.id, x.label]), d.presence_display_id ?? null, (v) => ({ presence_display_id: v })));
  out.push(
    textRow(doc, store, ui, 'weather_city', 'Ciudad del clima', 'Vacío apaga el clima', d.weather_city ?? '', 'Ciudad', (v) => ({ weather_city: v })),
  );
  s.replaceChildren(...out);
}

function buildHer(s: HTMLElement, store: ControlStore): void {
  const doc = s.ownerDocument;
  if (!store.connected) return void s.replaceChildren(sec(doc, 'Her'), err(doc, 'Her no está corriendo: estos ajustes viven en Her.'));
  const h = store.her;
  if (!h.data) return void s.replaceChildren(sec(doc, 'Her'), h.error ? err(doc, h.error, () => store.ensure('settings', true)) : wait(doc, 'Leyendo los ajustes de Her…'));
  const out: HTMLElement[] = [];
  for (const section of h.data.sections) {
    out.push(sec(doc, section.title));
    for (const it of section.items) out.push(herRow(doc, store, it));
  }
  s.replaceChildren(...out);
}

function herRow(doc: Document, store: ControlStore, it: HerItem): HTMLElement {
  const k = `her:${it.key}`;
  const set = (v: unknown) => void store.setHer(it.key, v);
  let r: HTMLElement;
  if (it.kind === 'toggle') r = row(doc, it.label, it.hint ?? '', toggle(doc, Boolean(it.value), set));
  else if (it.kind === 'range') {
    const v = Number(it.value);
    const shown = (x: number) => (it.unit === '%' ? `${Math.round(x * 100)} %` : it.unit === 'x' ? `${x.toFixed(2)}x` : String(Math.round(x)));
    const w = el(doc, 'div', 'jv-rng');
    const label = el(doc, 'span', 'val', shown(v));
    const rg = range(doc, v, it.min ?? 0, it.max ?? 1, it.step ?? 0.05, set);
    rg.addEventListener('input', () => (label.textContent = shown(Number((rg as HTMLInputElement).value))));
    w.append(rg, label);
    r = row(doc, it.label, it.hint ?? '', w);
  } else if (it.kind === 'seg') {
    const seg = el(doc, 'div', `jv-seg${store.saving.has(k) ? ' busy' : ''}`);
    seg.setAttribute('role', 'radiogroup');
    for (const [v, t] of it.options as [string, string][]) {
      const b = doc.createElement('button');
      b.type = 'button';
      b.className = it.value === v ? 'on' : '';
      b.setAttribute('role', 'radio');
      b.setAttribute('aria-checked', String(it.value === v));
      b.textContent = t;
      b.addEventListener('click', () => it.value !== v && set(v));
      seg.append(b);
    }
    r = row(doc, it.label, it.hint ?? '', seg);
  } else {
    // device: lista real de Windows, con «Probar» para cada uno
    const kind = it.key === 'audio_in' ? 'in' : 'out';
    r = row(doc, it.label, it.gone ? `${it.hint ?? ''} · desconectado: usando el predeterminado` : it.hint ?? '', el(doc, 'span', ''));
    const list = el(doc, 'div', `jv-devs${store.saving.has(k) ? ' busy' : ''}`);
    for (const o of it.options as HerOption[]) {
      const d = el(doc, 'div', `jv-dev${it.value === o.id ? ' on' : ''}${o.missing ? ' missing' : ''}`);
      const pick = doc.createElement('button');
      pick.type = 'button';
      pick.className = 'pick';
      pick.setAttribute('role', 'radio');
      pick.setAttribute('aria-checked', String(it.value === o.id));
      pick.textContent = o.label;
      if (o.missing) pick.append(el(doc, 'small', '', '(no conectado)'));
      else if (o.full && o.full !== o.label) pick.append(el(doc, 'small', '', o.full));
      pick.addEventListener('click', () => it.value !== o.id && !o.missing && set(o.id));
      const t = store.tries.get(`dev:${kind}:${o.id}`);
      const tb = doc.createElement('button');
      tb.type = 'button';
      tb.className = 'try';
      tb.textContent = 'Probar';
      tb.disabled = Boolean(o.missing) || t?.state === 'running';
      tb.title = kind === 'in' ? 'Graba 2 s y te dice el nivel' : 'Dice una frase por ahí';
      tb.addEventListener('click', () => void store.testDevice(kind, o.id));
      d.append(pick, tb);
      if (t) d.append(el(doc, 'div', `res ${t.state}`, t.text));
      list.append(d);
    }
    r.append(list);
  }
  note(doc, r, store, k);
  return r;
}

function buildLook(s: HTMLElement, ui: ControlUi): void {
  const doc = s.ownerDocument;
  const a = ui.appearance();
  const sw = el(doc, 'div', 'jv-swatches');
  for (const t of THEMES) {
    const b = doc.createElement('button');
    b.type = 'button';
    b.className = a.theme === t.id ? 'on' : '';
    b.style.setProperty('--s', t.swatch);
    b.title = t.label;
    b.setAttribute('aria-label', `Tema ${t.label}`);
    b.addEventListener('click', () => ui.setAppearance({ ...ui.appearance(), theme: t.id }));
    sw.append(b);
  }
  s.replaceChildren(
    sec(doc, 'Apariencia'),
    row(doc, 'Color', THEMES.find((t) => t.id === a.theme)!.label, sw),
    row(doc, 'Transparencia de paneles', a.glass < 0.34 ? 'Sólidos' : a.glass > 0.66 ? 'Muy transparentes' : 'Vidrio', range(doc, a.glass, 0, 1, 0.05, (v) => ui.setAppearance({ ...ui.appearance(), glass: v }))),
  );
}

function buildAccess(s: HTMLElement, ui: ControlUi): void {
  const doc = s.ownerDocument;
  const a = ui.appearance();
  const set = (k: keyof Appearance) => (v: boolean | number) => ui.setAppearance({ ...ui.appearance(), [k]: v });
  s.replaceChildren(
    sec(doc, 'Accesibilidad'),
    row(doc, 'Alto contraste', 'Bordes y textos más marcados', toggle(doc, a.contrast, set('contrast'))),
    row(doc, 'Tamaño del texto', `${Math.round(a.scale * 100)} %`, range(doc, a.scale, 0.9, 1.3, 0.05, set('scale'))),
    row(doc, 'Reducir movimiento', 'Sin animaciones grandes ni partículas que vuelan', toggle(doc, a.reduceMotion, set('reduceMotion'))),
    row(doc, 'El núcleo late con la música', 'Usa el espectro real del audio que suena', toggle(doc, a.music, set('music'))),
  );
}

function buildRules(s: HTMLElement, store: ControlStore): void {
  const doc = s.ownerDocument;
  const out: HTMLElement[] = [sec(doc, 'Permisos por tipo de acción', store.rules.data ? String(store.rules.data.length) : undefined)];
  if (!store.connected) return void s.replaceChildren(...out, err(doc, 'El núcleo de JARVIS no está corriendo: los permisos los aplica el núcleo.'));
  const r = store.rules;
  if (!r.data) return void s.replaceChildren(...out, r.error ? err(doc, r.error, () => store.ensure('settings', true)) : wait(doc, 'Leyendo los permisos…'));
  if (!r.data.length) return void s.replaceChildren(...out, el(doc, 'div', 'jv-empty', 'El núcleo no informó reglas.'));
  const sorted = [...r.data].sort((a, b) => b.risk.localeCompare(a.risk) || a.label.localeCompare(b.label));
  out.push(...sorted.map((x) => ruleRow(doc, x, store)));
  s.replaceChildren(...out);
}

function ruleRow(doc: Document, rule: PolicyRule, store: ControlStore): HTMLElement {
  const key = `rule:${rule.action_type}`;
  const r = el(doc, 'div', 'jv-row');
  const l = el(doc, 'div', 'l', rule.label);
  l.append(el(doc, 'small', '', `${rule.risk} · ${RISK_ES[rule.risk]}`));
  r.append(l);
  if (rule.locked) {
    const lk = el(doc, 'div', 'lock');
    lk.append(icon(doc, 'M7 11V8a5 5 0 0110 0v3M5 11h14v10H5z'), doc.createTextNode(`${DECISION_ES[rule.decision]} · ${rule.locked_reason ?? 'fijo por seguridad'}`));
    r.append(lk);
  } else {
    const seg = el(doc, 'div', `jv-seg policy${store.saving.has(key) ? ' busy' : ''}`);
    seg.setAttribute('role', 'radiogroup');
    seg.setAttribute('aria-label', rule.label);
    for (const v of ['allow', 'ask', 'deny'] as PolicyDecision[]) {
      const b = doc.createElement('button');
      b.type = 'button';
      b.dataset.v = v;
      b.className = rule.decision === v ? 'on' : '';
      b.setAttribute('role', 'radio');
      b.setAttribute('aria-checked', String(rule.decision === v));
      b.textContent = DECISION_ES[v];
      b.addEventListener('click', () => rule.decision !== v && void store.setPolicy(rule.action_type, v));
      seg.append(b);
    }
    r.append(seg);
  }
  note(doc, r, store, key);
  return r;
}

// ── Piezas ────────────────────────────────────────────────────────────────

function segRow(
  doc: Document, store: ControlStore, key: string, label: string, hint: string,
  opts: [string, string][], cur: string | null, change: (v: string) => object,
): HTMLElement {
  const k = `pref:${key}`;
  const seg = el(doc, 'div', `jv-seg${store.saving.has(k) ? ' busy' : ''}`);
  seg.setAttribute('role', 'radiogroup');
  seg.setAttribute('aria-label', label);
  for (const [v, t] of opts) {
    const b = doc.createElement('button');
    b.type = 'button';
    b.className = cur === v ? 'on' : '';
    b.setAttribute('role', 'radio');
    b.setAttribute('aria-checked', String(cur === v));
    b.textContent = t;
    b.addEventListener('click', () => cur !== v && void store.setPrefs(change(v), key as never));
    seg.append(b);
  }
  const r = row(doc, label, hint, seg);
  note(doc, r, store, k);
  return r;
}

function textRow(
  doc: Document, store: ControlStore, ui: ControlUi, key: string, label: string, hint: string,
  value: string, placeholder: string, change: (v: string) => object,
): HTMLElement {
  const k = `pref:${key}`;
  const f = el(doc, 'div', 'jv-cc-field');
  const input = doc.createElement('input');
  input.type = 'text';
  input.value = value;
  input.placeholder = placeholder;
  input.maxLength = 80;
  input.setAttribute('aria-label', label);
  const save = doc.createElement('button');
  save.type = 'button';
  save.className = 'jv-cc-btn primary';
  save.textContent = store.saving.has(k) ? 'Guardando' : 'Guardar';
  save.hidden = true;
  const commit = () => {
    const v = input.value.trim();
    if (v === value) return;
    void store.setPrefs(change(v), key as never);
    input.blur();
  };
  input.addEventListener('input', () => (save.hidden = input.value.trim() === value));
  input.addEventListener('focus', () => ui.focus(true));
  input.addEventListener('blur', () => ui.focus(false));
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') commit();
    if (e.key === 'Escape') {
      input.value = value;
      save.hidden = true;
      input.blur();
    }
  });
  save.addEventListener('mousedown', (e) => e.preventDefault()); // no pierde el foco antes del clic
  save.addEventListener('click', commit);
  f.append(input, save);
  const r = row(doc, label, hint, f);
  note(doc, r, store, k);
  return r;
}

function note(doc: Document, r: HTMLElement, store: ControlStore, key: string): void {
  const n = store.notes.get(key);
  if (n) r.append(el(doc, 'div', `note${n.ok ? '' : ' bad'}`, n.text));
}

function row(doc: Document, label: string, hint: string, ctl: HTMLElement): HTMLElement {
  const r = el(doc, 'div', 'jv-row');
  const l = el(doc, 'div', 'l', label);
  if (hint) l.append(el(doc, 'small', '', hint));
  r.append(l, ctl);
  return r;
}

function toggle(doc: Document, on: boolean, set: (v: boolean) => void): HTMLElement {
  const b = doc.createElement('button');
  b.type = 'button';
  b.className = `jv-tog${on ? ' on' : ''}`;
  b.setAttribute('role', 'switch');
  b.setAttribute('aria-checked', String(on));
  b.addEventListener('click', () => set(!on));
  return b;
}

function range(doc: Document, v: number, lo: number, hi: number, step: number, set: (v: number) => void): HTMLElement {
  const i = doc.createElement('input');
  i.type = 'range';
  i.className = 'jv-range';
  i.min = String(lo);
  i.max = String(hi);
  i.step = String(step);
  i.value = String(v);
  const pct = () => i.style.setProperty('--p', `${(((Number(i.value) - lo) / (hi - lo)) * 100).toFixed(0)}%`);
  pct();
  i.addEventListener('input', pct);
  i.addEventListener('change', () => set(Number(i.value)));
  return i;
}

function sec(doc: Document, title: string, extra?: string): HTMLElement {
  const s = el(doc, 'div', 'jv-sec', title);
  if (extra) s.append(el(doc, 'b', '', extra));
  return s;
}

function wait(doc: Document, t: string): HTMLElement {
  const w = el(doc, 'div', 'jv-cc-wait');
  w.append(el(doc, 'i', ''), doc.createTextNode(t));
  return w;
}

function err(doc: Document, t: string, retry?: () => void): HTMLElement {
  const e = el(doc, 'div', 'jv-cc-err', t);
  if (retry) {
    const b = doc.createElement('button');
    b.type = 'button';
    b.className = 'jv-cc-btn';
    b.textContent = 'Reintentar';
    b.addEventListener('click', retry);
    e.append(b);
  }
  return e;
}

function icon(doc: Document, d: string): SVGSVGElement {
  const s = doc.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('aria-hidden', 'true');
  const p = doc.createElementNS(NS, 'path');
  p.setAttribute('d', d);
  s.append(p);
  return s;
}

function el(doc: Document, tag: string, cls: string, text?: string): HTMLElement {
  const e = doc.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
