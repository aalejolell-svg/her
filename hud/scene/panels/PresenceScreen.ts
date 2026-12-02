/**
 * Orquesta el monitor de presencia: núcleo + paneles.
 *
 * Recibe los mismos eventos que el director, decide qué paneles están abiertos
 * (política + decisiones del usuario), calcula la distribución, corre el núcleo
 * a un costado con el resorte del director y sincroniza el DOM de los paneles.
 */
import { pieces } from './pieces';
import type { AnyHudEvent, Rect } from '../contracts/events';
import type { HudDirector, HudFrame } from '../director/HudDirector';
import { DEFAULT_LAYOUT, presenceLayout, type PanelKind } from './layout';
import { PanelHost } from './PanelHost';
import { Captions } from './Captions';
import type { PaletteItem, PaletteStatus } from './Palette';
import { ago, suggest, type Suggestion } from './suggest';
import { ACTIVITY_LABEL_ES } from '../state/coreState';
import { Dashboard, type DashboardData } from './Dashboard';
import type { WorkDeskData } from '../overlay/WorkDesk';
import type { GlanceData } from '../overlay/GlanceOverlay';
import { AmbientStore, ConversationStore, MetricsStore, PanelPolicy, TaskBoard } from './stores';
import { chromeFor, CONTENT_CSS, fillPanel, type PanelData } from './content';
import { applyAppearance, ControlStore, loadAppearance, saveAppearance, type Appearance, type Requester } from './control';
import type { ControlUi } from './controlPanels';

export class PresenceScreen {
  readonly chat = new ConversationStore();
  readonly metrics = new MetricsStore();
  readonly policy = new PanelPolicy();
  readonly board = new TaskBoard();
  readonly ambient = new AmbientStore();
  private readonly host: PanelHost;
  private openKey = '';
  private tasksLastAt = -Infinity;
  private lastFrame: HudFrame | null = null;
  private readonly captions: Captions;
  private readonly dash: Dashboard;
  private coreY: number | null = null;
  private ask: ((text: string) => Promise<{ ok: boolean; text: string }>) | null = null;
  /** Centro de control: comandos, permisos y preferencias del núcleo. */
  readonly control = new ControlStore();
  private look: Appearance = loadAppearance();
  private focusFn: (on: boolean) => void = () => {};
  private readonly toneEl: HTMLDivElement;
  private toneSig = '';
  private readonly ui: ControlUi = {
    appearance: () => this.look,
    setAppearance: (a) => this.setAppearance(a),
    displays: () =>
      (this.lastFrame?.layout?.displays ?? []).map((d, i, all) => ({
        id: d.info.id,
        label: all.length === 2 ? (d.info.bounds.x < (all[1 - i]!.info.bounds.x) ? 'Izquierdo' : 'Derecho') : `Monitor ${i + 1}${d.info.primary ? ' (principal)' : ''}`,
      })),
    focus: (on) => {
      this.focusFn(on);
      if (!on) this.control.bump(); // lo que llegó mientras escribía se dibuja ahora
    },
  };

  constructor(private readonly root: HTMLElement, private readonly director: HudDirector, private readonly displayId: string) {
    const doc = root.ownerDocument;
    applyAppearance(root, this.look);
    director.setMotion({ reducedMotion: this.look.reduceMotion, musicReactive: this.look.music });
    // La apariencia se elige en un monitor y se aplica también en el otro (misma app, otra ventana).
    doc.defaultView?.addEventListener('storage', (e) => {
      if (e.key !== 'jv.appearance') return;
      this.look = loadAppearance();
      applyAppearance(root, this.look);
      director.setMotion({ reducedMotion: this.look.reduceMotion, musicReactive: this.look.music });
      this.control.bump();
    });
    if (!doc.getElementById('jv-content-css')) {
      const st = doc.createElement('style');
      st.id = 'jv-content-css';
      st.textContent = CONTENT_CSS;
      doc.head.appendChild(st);
    }
    // Tono de la hora (CO-03): un velo muy sutil sobre el fondo, debajo de paneles y tablero.
    this.toneEl = doc.createElement('div');
    this.toneEl.className = 'jv-tone';
    this.toneEl.setAttribute('aria-hidden', 'true');
    root.append(this.toneEl);
    this.captions = new Captions(root);
    this.dash = new Dashboard(root, (k) => (k === 'captions' ? this.setCaptions(!this.policy.captions) : this.toggle(k as PanelKind)));
    this.host = new PanelHost(
      root,
      (r) => this.toCss(r),
      (id) => this.policy.dismiss(id as PanelKind, this.lastFrame?.now ?? Date.now()),
      (id) => this.policy.minimize(id as PanelKind),
      (id) => this.policy.restore(id as PanelKind),
    );
  }

  handle(ev: AnyHudEvent): void {
    this.chat.apply(ev);
    this.metrics.apply(ev);
    this.board.apply(ev);
    this.ambient.apply(ev);
    if (ev.type === 'prefs.changed') {
      this.control.prefs.data = { ...(this.control.prefs.data ?? {}), ...ev.payload.prefs };
      this.control.bump();
    }
    if (ev.type === 'policy.changed' && this.control.rules.data) {
      const r = ev.payload.rule;
      this.control.rules.data = this.control.rules.data.some((x) => x.action_type === r.action_type)
        ? this.control.rules.data.map((x) => (x.action_type === r.action_type ? r : x))
        : [...this.control.rules.data, r];
      this.control.bump();
    }
    if (ev.type === 'tool.changed' && this.control.tools.data) {
      const t = ev.payload.tool;
      this.control.tools.data = this.control.tools.data.some((x) => x.id === t.id) ? this.control.tools.data.map((x) => (x.id === t.id ? t : x)) : [...this.control.tools.data, t];
      this.control.bump();
    }
    if (ev.type.startsWith('task.')) this.tasksLastAt = ev.ts;
  }

  /** El usuario abre o cierra un panel (paleta, voz, atajo). */
  toggle(kind: PanelKind): void {
    this.policy.toggle(kind, this.lastFrame?.now ?? Date.now(), this.openKey ? (this.openKey.split(',') as PanelKind[]) : []);
  }

  /** Sugerencias según la actividad real (para la paleta). */
  suggestions(hour = new Date().getHours()): Suggestion[] {
    const f = this.lastFrame?.facts;
    if (!f) return [];
    const now = this.lastFrame!.now;
    const m = this.metrics.latest;
    const temps = Object.entries(m?.temps_c ?? {}).filter((e): e is [string, number] => typeof e[1] === 'number');
    const hottest = temps.length ? temps.reduce((a, b) => (b[1] > a[1] ? b : a)) : null;
    const lastUser = [...this.chat.lines].reverse().find((l) => l.role === 'user');
    return suggest({
      facts: f,
      now,
      hour,
      openPanels: this.openKey ? (this.openKey.split(',') as PanelKind[]) : [],
      captions: this.policy.captions,
      chat: { lastAt: this.chat.lastAt, lastUserText: lastUser?.text ?? null, streaming: this.chat.lines.some((l) => !l.final) },
      metrics: {
        at: m ? this.metrics.at : -Infinity,
        cpu: m?.cpu_pct,
        gpu: m?.gpu_pct,
        ramPct: m?.ram_used_mb != null && m.ram_total_mb ? (m.ram_used_mb / m.ram_total_mb) * 100 : null,
        hottest: hottest ? { name: hottest[0], c: hottest[1] } : null,
      },
      recentFailures: this.board.done
        .filter((d) => d.outcome === 'failed' && now - (d.endedAt ?? 0) < 30 * 60_000)
        .map((d) => ({ label: d.task.label, message: d.task.error?.message })),
    });
  }

  /** Pastillas de estado real para la cabecera de la paleta. */
  paletteStatus(): PaletteStatus[] {
    const fr = this.lastFrame;
    if (!fr) return [];
    const f = fr.facts;
    const out: PaletteStatus[] = [];
    out.push(
      f.connected === false
        ? { label: 'Núcleo', value: 'sin conexión', tone: 'off' }
        : f.connected === null
          ? { label: 'Núcleo', value: 'buscando…', tone: 'warn' }
          : { label: 'Núcleo', value: f.kernelReady ? 'en línea' : 'iniciando', tone: f.kernelReady ? 'ok' : 'warn' },
    );
    out.push({ label: 'Ahora', value: ACTIVITY_LABEL_ES[fr.activity] ?? fr.activity, tone: fr.activity === 'idle' ? 'ok' : 'live' });
    const n = Object.keys(f.tasks).length;
    if (n) out.push({ label: 'Tareas', value: String(n), tone: 'live' });
    const w = Object.keys(f.confirmations).length;
    if (w) out.push({ label: 'Esperan tu OK', value: String(w), tone: 'warn' });
    if (f.error) out.push({ label: 'Error', value: f.error.module ?? f.error.code, tone: 'warn' });
    if (this.metrics.latest && fr.now - this.metrics.at < 10_000 && typeof this.metrics.latest.cpu_pct === 'number') {
      out.push({ label: 'CPU', value: `${Math.round(this.metrics.latest.cpu_pct)} %`, tone: 'ok' });
    }
    if (Number.isFinite(this.chat.lastAt)) out.push({ label: 'Última charla', value: `hace ${ago(fr.now - this.chat.lastAt)}`, tone: 'ok' });
    if (!this.policy.captions) out.push({ label: 'Modo', value: 'oculto', tone: 'off' });
    return out;
  }

  /** Ítems locales de la paleta (estado real del momento). `ask` envía un pedido al núcleo. */
  paletteItems(askArg?: (text: string) => Promise<{ ok: boolean; text: string }>): PaletteItem[] {
    const ask = askArg ?? this.ask ?? undefined;
    const now = this.lastFrame?.now ?? Date.now();
    const all = this.policy.open(now, { chatLastAt: this.chat.lastAt, activeTasks: Object.keys(this.lastFrame?.facts.tasks ?? {}).length, tasksLastAt: this.tasksLastAt });
    const sug: PaletteItem[] = this.suggestions().flatMap((x): PaletteItem[] => {
      const a = x.action;
      const run =
        a.kind === 'panel'
          ? () => { if (!all.includes(a.panel) || this.policy.isMinimized(a.panel)) this.policy.pin(a.panel); }
          : a.kind === 'conversation'
            ? () => this.openConversation()
            : a.kind === 'captions'
              ? () => this.setCaptions(a.on)
              : ask
                ? async () => (await ask(a.text)).text
                : null;
      if (!run) return [];
      const effect =
        a.kind === 'panel' ? `Abre ${PANEL_EFFECT[a.panel]}.` : a.kind === 'conversation' ? 'Abre la conversación completa junto al núcleo.' : a.kind === 'captions' ? (a.on ? 'Vuelven los subtítulos bajo el núcleo.' : 'Se ocultan los subtítulos; el núcleo sigue mostrando el estado real.') : `Le pide a JARVIS: “${a.text}”.`;
      return [{ id: x.id, group: 'Sugerencias', label: x.label, detail: x.reason, effect, tone: x.tone, glyph: x.glyph, keywords: 'sugerencia', run }];
    });
    const state = (k: PanelKind) => (this.policy.isMinimized(k) ? 'minimizado' : all.includes(k) ? 'abierto' : '');
    const panel = (k: PanelKind, label: string, glyph: PaletteItem['glyph'], keywords: string): PaletteItem => ({
      id: `panel.${k}`,
      group: 'Paneles',
      label: `${all.includes(k) && !this.policy.isMinimized(k) ? 'Cerrar' : 'Abrir'} ${label}`,
      hint: state(k),
      detail: PANEL_DETAIL[k],
      effect: all.includes(k) && !this.policy.isMinimized(k) ? 'Cierra el panel; vuelve al núcleo.' : `Abre ${PANEL_EFFECT[k]}.`,
      keywords,
      glyph,
      run: () => this.toggle(k),
    });
    return [
      ...sug,
      panel('tasks', 'tareas', 'tasks', 'trabajos progreso cola'),
      panel('system', 'sistema', 'system', 'cpu gpu ram temperatura rendimiento'),
      panel('conversation', 'conversación', 'chat', 'chat historial mensajes'),
      {
        id: 'captions',
        group: 'Vista',
        label: this.policy.captions ? 'Ocultar subtítulos' : 'Mostrar subtítulos',
        hint: this.policy.captions ? 'modo oculto' : '',
        detail: this.policy.captions ? 'Deja solo el núcleo, sin texto' : 'Lo último que se dijo, bajo el núcleo',
        effect: this.policy.captions ? 'Se ocultan los subtítulos; el núcleo sigue mostrando el estado real.' : 'Vuelven los subtítulos bajo el núcleo.',
        keywords: 'modo oculto silencio texto',
        glyph: 'panel',
        run: () => this.setCaptions(!this.policy.captions),
      },
    ];
  }

  /** Cómo enviar un pedido libre al núcleo (sugerencias que piden algo a JARVIS). */
  /** Ale cerró un aviso: se saca ya (el núcleo recibe notify.dismiss aparte). */
  dismissNotice(id: string): void {
    this.ambient.dismiss(id);
  }

  /** Snapshot que devolvió agenda.get/add/done/remove: se aplica sin esperar el evento. */
  applyAgenda(snapshot: unknown): void {
    if (snapshot && typeof snapshot === 'object') this.ambient.agenda(snapshot as Record<string, unknown>);
  }

  /** Pedidos con nombre al núcleo (lista blanca del proceso principal). */
  setRequester(fn: Requester | null): void {
    this.control.setRequester(fn);
  }

  /** Avisa cuando un campo de un panel necesita el teclado. */
  setFocusHandler(fn: (on: boolean) => void): void {
    this.focusFn = fn;
  }

  get appearance(): Appearance {
    return this.look;
  }

  setAppearance(a: Appearance): void {
    this.look = a;
    saveAppearance(a);
    applyAppearance(this.root, a);
    this.director.setMotion({ reducedMotion: a.reduceMotion, musicReactive: a.music });
    this.control.bump();
  }

  setAsk(fn: (text: string) => Promise<{ ok: boolean; text: string }>): void {
    this.ask = fn;
  }

  /** Ale escribió un pedido: se abre la conversación completa. */
  openConversation(): void {
    this.policy.pin('conversation');
  }

  /** Modo oculto de subtítulos (on/off). */
  setCaptions(on: boolean): void {
    this.policy.captions = on;
  }

  /** ¿La ventana debe tomar el mouse en este punto (CSS px)? */
  hit(x: number, y: number): boolean {
    return this.host.hit(x, y) || this.dash.hit(x, y);
  }

  update(frame: HudFrame): void {
    this.lastFrame = frame;
    const tsig = `${frame.tone.warm.toFixed(2)}|${frame.tone.night.toFixed(2)}`;
    if (tsig !== this.toneSig) {
      this.toneSig = tsig;
      this.toneEl.style.setProperty('--w', frame.tone.warm.toFixed(3));
      this.toneEl.style.setProperty('--n', frame.tone.night.toFixed(3));
      this.root.dataset.phase = frame.tone.phase;
    }
    const view = this.director.presenceView();
    if (!view || !frame.layout) return;
    const all = this.policy.open(frame.now, { chatLastAt: this.chat.lastAt, activeTasks: Object.keys(frame.facts.tasks).length, tasksLastAt: this.tasksLastAt });
    const open = all.filter((k) => !this.policy.isMinimized(k));
    const docked = all.filter((k) => this.policy.isMinimized(k));
    const key = open.join(',');
    const lay = presenceLayout(view.info.bounds, open);
    if (key !== this.openKey) {
      this.openKey = key;
      this.director.placeAt(frame.now, open.length ? lay.core : null);
    }
    if (open.includes('commands')) this.control.ensure('commands');
    if (open.includes('settings')) this.control.ensure('settings');
    const d: PanelData = { facts: frame.facts, chat: this.chat, metrics: this.metrics, board: this.board, now: frame.now, control: this.control, ui: this.ui };
    // Solo la ventana del monitor de presencia dibuja los paneles.
    const mine = view.info.id === this.displayId;
    // Subtítulos bajo el núcleo (no si el panel de conversación está a la vista o en modo oculto).
    const capAt = this.toCss({ x: lay.core.x, y: lay.core.y + lay.core.diameter / 2 + 28, width: 0, height: 0 });
    const capVisible = mine && this.policy.captions && !open.includes('conversation');
    this.captions.update(this.chat.lines, this.chat.version, this.chat.lastAt, frame.now, capAt, capVisible);
    // Tablero vivo alrededor del núcleo gigante (referencia de ale); con paneles se retira.
    this.coreY = lay.core.y;
    const giant = mine && open.length === 0 && frame.activity !== 'booting';
    const c = this.toCss({ x: lay.core.x, y: lay.core.y, width: 0, height: 0 });
    const sc = view.info.scaleFactor;
    this.dash.update(giant ? this.dashData(frame, all) : EMPTY_DASH, { x: c.x, y: c.y, d: lay.core.diameter / sc }, { w: view.info.bounds.width / sc, h: view.info.bounds.height / sc }, giant);
    // El dock de minimizados va justo arriba de la franja reservada a la barra de Windows.
    const s = view.info.scaleFactor;
    this.host.sync(mine ? lay.panels : [], lay.core, (id) => chromeFor(id as PanelKind, d), (id, body) => fillPanel(id as PanelKind, body, d), {
      ids: mine ? docked : [],
      bottomCss: (DEFAULT_LAYOUT.taskbar + 12) / s,
    });
  }

  /** Datos del mazo del monitor de trabajo (solo hechos). */
  glanceData(): GlanceData {
    const fr = this.lastFrame;
    const now = fr?.now ?? 0;
    const m = this.metrics.latest;
    const fresh = m !== null && now - this.metrics.at < 10_000;
    const temps = Object.entries(m?.temps_c ?? {}).filter((e): e is [string, number] => typeof e[1] === 'number');
    const hottest = temps.length ? temps.reduce((a, b) => (b[1] > a[1] ? b : a)) : null;
    const ramPct = m?.ram_used_mb != null && m.ram_total_mb ? (m.ram_used_mb / m.ram_total_mb) * 100 : null;
    const top = this.paletteItems().find((it) => it.group === 'Sugerencias');
    const STATE: Record<string, string> = { received: 'recibida', interpreting: 'interpretando', planning: 'planificando', awaiting_approval: 'espera tu OK', running: 'en curso', waiting_input: 'espera datos', paused: 'en pausa', cancelling: 'cancelando' };
    const f = fr?.facts;
    return {
      metrics: fresh && m ? { cpu: m.cpu_pct, gpu: m.gpu_pct, ramPct, ramText: ramPct !== null ? `${(m.ram_used_mb! / 1024).toFixed(1)} GB` : '', hottest: hottest ? { name: hottest[0], c: hottest[1] } : null } : null,
      tasks: Object.values(f?.tasks ?? {}).map((t) => ({ label: t.label, state: STATE[t.state] ?? t.state, fraction: t.fraction })),
      suggestion: top ? { label: top.label, reason: top.detail ?? '' } : null,
      link: f?.connected === false ? 'núcleo sin conexión' : 'enlazado · núcleo en el monitor izquierdo',
    };
  }

  /** ¿Esta ventana es la del monitor de trabajo (sin núcleo)? */
  get isWork(): boolean {
    const v = this.director.presenceView();
    return v !== null && v.info.id !== this.displayId;
  }

  /** Datos del monitor principal y la altura del haz que viene del núcleo (CSS px de esta ventana). */
  deskData(): { data: WorkDeskData; beamY: number | null; size: { w: number; h: number } } {
    const fr = this.lastFrame;
    const me = fr?.layout?.displays.find((d) => d.info.id === this.displayId)?.info;
    const STATE: Record<string, string> = { received: 'recibida', interpreting: 'interpretando', planning: 'planificando', awaiting_approval: 'espera tu OK', running: 'en curso', waiting_input: 'espera datos', paused: 'en pausa', cancelling: 'cancelando' };
    const size = me ? { w: me.bounds.width / me.scaleFactor, h: me.bounds.height / me.scaleFactor } : { w: 1920, h: 1080 };
    const beamY = me && this.coreY !== null && this.openKey === '' ? (this.coreY - me.bounds.y) / me.scaleFactor : null;
    return {
      data: {
        ts: fr?.now ?? 0,
        events: this.ambient.events,
        todos: this.ambient.todos,
        notices: this.ambient.notices,
        tasks: Object.values(fr?.facts.tasks ?? {}).map((t) => ({ label: t.label, state: STATE[t.state] ?? t.state, fraction: t.fraction })),
        connected: fr?.facts.connected ?? null,
      },
      beamY: beamY !== null && beamY > 0 && beamY < size.h ? beamY : null,
      size,
    };
  }

  /** Datos del tablero del monitor del núcleo (solo hechos). */
  private dashData(frame: HudFrame, open: readonly PanelKind[]): DashboardData {
    const f = frame.facts;
    const m = this.metrics.latest;
    const fresh = m !== null && frame.now - this.metrics.at < 10_000;
    const mods = Object.values(f.modules);
    const color = (st: string) => (st === 'ready' ? '#00CFFF' : st === 'failed' ? '#FF6B6B' : st === 'disabled' ? '#5B6B80' : '#FFB547');
    const gb = (mb: number | null | undefined) => (typeof mb === 'number' ? mb / 1024 : null);
    const a = this.ambient;
    return {
      now: new Date(),
      ts: frame.now,
      activity: frame.activity,
      voiceLevel: frame.voiceLevel,
      connected: f.connected,
      modules: { ready: mods.filter((x) => x.status === 'ready').length, total: mods.length, colors: mods.map((x) => color(x.status)) },
      pieces: pieces({ connected: f.connected, kernelReady: f.kernelReady, bridgeAgeMs: m ? frame.now - this.metrics.at : null }),
      tasks: Object.keys(f.tasks).length,
      weather: a.weather,
      system: fresh && m
        ? {
            cpu: m.cpu_pct, gpu: m.gpu_pct, ramGb: gb(m.ram_used_mb), ramTotalGb: gb(m.ram_total_mb), vramGb: gb(m.vram_used_mb), vramTotalGb: gb(m.vram_total_mb),
            temps: Object.entries(m.temps_c ?? {}).filter((e): e is [string, number] => typeof e[1] === 'number'),
            cpuSeries: this.metrics.cpu, gpuSeries: this.metrics.gpu,
          }
        : null,
      network: a.network && frame.now - a.network.at < 15_000 ? { ...a.network, downSeries: a.downSeries } : null,
      events: a.events,
      todos: a.todos,
      notices: a.notices,
      // Sonando: el puente repite cada 1 s; si se calla (pantalla completa, puente caído) deja de "sonar".
      // En pausa solo avisa al cambiar, así que se muestra hasta 10 min.
      media: a.media ? (a.media.playing ? (frame.now - a.media.at < 5_000 ? a.media : { ...a.media, playing: false }) : frame.now - a.media.at < 600_000 ? a.media : null) : null,
      weatherNote: a.weather ? undefined : weatherNote(f.modules['weather']),
      open: [...open],
      captions: this.policy.captions,
    };
  }

  /** Barra de estado bajo el núcleo: solo hechos que llegaron. */
  private railItems(frame: HudFrame): { label: string; value: string; dots?: string[] }[] {
    const f = frame.facts;
    const out: { label: string; value: string; dots?: string[] }[] = [];
    out.push({ label: 'Núcleo', value: f.connected === false ? 'sin conexión' : f.kernelReady ? 'en línea' : f.connected ? 'iniciando' : 'buscando' });
    const mods = Object.values(f.modules);
    if (mods.length) {
      const color = (st: string) => (st === 'ready' ? '#00CFFF' : st === 'failed' ? '#FF6B6B' : st === 'disabled' ? '#5B6B80' : '#FFB547');
      out.push({ label: 'Módulos', value: `${mods.filter((m) => m.status === 'ready').length}/${mods.length}`, dots: mods.map((m) => color(m.status)) });
    }
    out.push({ label: 'Ahora', value: ACTIVITY_LABEL_ES[frame.activity] ?? frame.activity });
    const n = Object.keys(f.tasks).length;
    out.push({ label: 'Tareas', value: n ? String(n) : 'ninguna' });
    const done = this.board.done.length;
    if (done) out.push({ label: 'Hechas', value: String(done) });
    if (Number.isFinite(this.chat.lastAt)) out.push({ label: 'Charla', value: `hace ${ago(frame.now - this.chat.lastAt)}` });
    if (!this.policy.captions) out.push({ label: 'Modo', value: 'oculto' });
    return out;
  }

  private toCss(r: Rect): Rect {
    const view = this.director.presenceView();
    const b = view?.info.bounds ?? { x: 0, y: 0 };
    const s = view?.info.scaleFactor ?? 1;
    return { x: (r.x - b.x) / s, y: (r.y - b.y) / s, width: r.width / s, height: r.height / s };
  }
}

const PANEL_DETAIL: Record<PanelKind, string> = {
  tasks: 'Progreso, bitácora y lo que espera tu OK',
  system: 'CPU, GPU, memoria y temperaturas en vivo',
  conversation: 'Historial completo con horarios',
  commands: 'Lo que JARVIS sabe hacer, con su estado',
  settings: 'Permisos, monitor y forma de hablarte',
  scene: 'Escenas 3D',
};

const PANEL_EFFECT: Record<PanelKind, string> = {
  tasks: 'el panel de tareas a la derecha del núcleo',
  system: 'el panel de sistema a la derecha del núcleo',
  conversation: 'la conversación completa junto al núcleo',
  commands: 'la biblioteca de comandos',
  settings: 'la configuración',
  scene: 'la escena',
};

const EMPTY_DASH: DashboardData = {
  now: new Date(0), ts: 0, activity: 'idle', voiceLevel: 0, connected: null, modules: { ready: 0, total: 0, colors: [] }, tasks: 0,
  weather: null, system: null, network: null, events: null, todos: null, notices: [], media: null,
};

/** Motivo legible cuando el módulo de clima está apagado o con problemas (module.status del núcleo). */
function weatherNote(m: { status: string; detail?: string | null } | undefined): string | undefined {
  if (!m || m.status === 'ready' || m.status === 'starting') return undefined;
  const why = m.detail?.trim();
  if (m.status === 'disabled') return why || 'Desactivado en Ajustes';
  return why ? `Con problemas: ${why}` : 'Con problemas para obtener el clima';
}
