/**
 * Una ventana del HUD de Her = una ventana del Jarvis viejo, con su mismo código (@jarvis/hud-scene):
 * monitor izquierdo → presencia (núcleo, paneles, subtítulos, paleta); monitor principal → escritorio (WorkDesk).
 * Copia de apps/desktop/src/renderer/main.ts. Lo único distinto es el puente: en vez de Electron, los mensajes
 * llegan de ui.py por EventSource (/events) y se traducen a los eventos del contrato del viejo.
 * Y el reloj arranca en 0 como en su simulador (dev/main.ts): con Date.now() la GPU pierde precisión.
 */
import { coreGesture, type CoreCommand, DEFAULT_DIRECTOR_OPTIONS, HudDirector, hudEvent, parseHudEvent, HudEventError, type AnyHudEvent, type HudEventPayloads, type HudEventType } from '@jarvis/hud-scene';
import { HudRenderer, pushHolo, type HoloCommand, Palette, PresenceScreen, WorkDesk, setDisplayEpoch } from '@jarvis/hud-scene/render';

const params = new URLSearchParams(location.search);
const DISPLAY_ID = params.get('display') ?? 'm2';
const ROLE: 'presence' | 'work' = params.get('role') === 'work' ? 'work' : 'presence';
const DISPLAYS = JSON.parse(params.get('displays') ?? 'null') ?? [
  { id: 'm1', bounds: { x: 0, y: 0, width: 1920, height: 1080 }, scale_factor: 1, refresh_hz: 165, primary: true },
  { id: 'm2', bounds: { x: -1920, y: 0, width: 1920, height: 1080 }, scale_factor: 1, refresh_hz: 60, primary: false },
];
document.title = ROLE === 'work' ? 'Her — escritorio' : 'Her — núcleo';

const t0 = performance.now();
const clock = () => performance.now() - t0;
setDisplayEpoch(Date.now() - clock());

// --- Puente: lo mismo que el preload de Electron del viejo (window.jarvis), hecho con /events y fetch ---
type Listener = (raw: unknown) => void;
const listeners: Listener[] = [];
const paletteListeners: (() => void)[] = [];
const bridge = {
  displayId: DISPLAY_ID,
  role: ROLE,
  onEvent(fn: Listener) { listeners.push(fn); return () => {}; },
  async command(text: string) {
    const r = await fetch('/command', { method: 'POST', body: JSON.stringify({ text }) }).catch(() => null);
    if (r && r.ok) return { ok: true as const, conversationId: 'her', messageId: '' };
    return { ok: false as const, code: r?.status === 501 ? 'not_implemented' : 'not_connected', message: r ? 'Her todavía no recibe pedidos escritos' : 'Her no está corriendo' };
  },
  rendererReady(_backend: string) {},
  setInteractive(_on: boolean) {},   // ventana común: el mouse siempre es suyo
  onPalette(fn: () => void) { paletteListeners.push(fn); return () => {}; },
  setFocus(_on: boolean) {},
  async request(type: string, payload: unknown) {   // TRAER 43: Comandos y Ajustes (tool.*, policy.*, prefs.*)
    const r = await fetch('/request', { method: 'POST', body: JSON.stringify({ type, payload: payload ?? {} }) }).catch(() => null);
    if (!r || !r.ok) return { ok: false as const, code: 'not_connected', message: 'Her no está corriendo' };
    return (await r.json()) as { ok: true; result: unknown } | { ok: false; code: string; message: string };
  },
  dismiss(id: string) { void fetch('/dismiss', { method: 'POST', body: JSON.stringify({ id }) }).catch(() => {}); },
};

function emit<T extends HudEventType>(type: T, payload: HudEventPayloads[T], source: 'kernel' | 'voice' | 'hud' | 'bridge' | 'core' = 'kernel') {
  const ev = hudEvent(type, payload, source as never, clock());
  for (const fn of listeners) fn(ev);
}

// --- Traducción de los mensajes de Her (ui_bus.py) al contrato del viejo ---
let state = 'idle';
let reply = 0;
let replyText = '';
let speaking = false;
let userN = 0;

function setState(next: string) {
  if (next === state) return;
  if (state === 'listening') emit('voice.listen.end', { reason: 'silence' } as never, 'voice');
  if (state === 'thinking') emit('llm.request.end', { request_id: 'her', ok: true } as never);
  // MOTOR 1: después de «chau» el núcleo se duerme (chiquito, respirando) y al volver se despierta.
  if (next === 'sleep') coreGesture.push({ op: 'sleep', on: true });
  else if (state === 'sleep') coreGesture.push({ op: 'sleep', on: false });
  state = next;
  if (next === 'listening') emit('voice.listen.start', {} as never, 'voice');
  if (next === 'thinking') emit('llm.request.start', { request_id: 'her', provider: 'her', model: '-', purpose: 'chat', local: false } as never);
}

(window as unknown as { __coreGesture: unknown }).__coreGesture = coreGesture;   // para las pruebas visuales (tools_hudshot)

function handle(m: any) {
  switch (m.k) {
    case 'state': setState(m.state); break;
    case 'mic_level': emit('voice.input.level', { rms: m.v }, 'voice'); break;
    case 'her_level': if (speaking) emit('tts.level', { rms: m.v }, 'voice'); break;
    case 'chat':
      if (m.who === 'ale') emit('conversation.message', { conversation_id: 'her', message_id: `u${++userN}`, role: 'user', text: m.text, final: true });
      else if (reply) emit('conversation.message', { conversation_id: 'her', message_id: `a${reply}`, role: 'assistant', text: m.text, final: true });
      break;
    case 'say':
      if (!speaking) {
        speaking = true;
        reply += 1;
        replyText = '';
        emit('tts.start', { utterance_id: `a${reply}` } as never, 'voice');
      }
      replyText = replyText ? `${replyText} ${m.text}` : m.text;
      emit('conversation.message', { conversation_id: 'her', message_id: `a${reply}`, role: 'assistant', text: replyText, final: false });
      break;
    case 'say_end':
      if (speaking) {
        speaking = false;
        emit('conversation.message', { conversation_id: 'her', message_id: `a${reply}`, role: 'assistant', text: replyText, final: true });
        emit('tts.end', { utterance_id: `a${reply}` } as never, 'voice');
      }
      break;
    case 'reminders':   // lo pendiente de Her → agenda del viejo
      emit('agenda.snapshot', { events: (m.events ?? []).map((e: any) => ({ id: String(e.id), title: e.title, start: e.start })), todos: [] } as never, 'core');
      break;
    case 'notice':      // avisos de Her → avisos del viejo
      emit('notify.post', { id: `n${m.id ?? Date.now()}`, title: m.text, source: 'Her', priority: m.high ? 'high' : 'normal', at: Date.now() } as never, 'core');
      break;
    case 'metrics': { const { k: _k, ...rest } = m; emit('system.metrics', rest as never, 'bridge'); break; }
    case 'media': {     // TRAER 22: lo que está sonando
      const { k: _k, ...rest } = m; emit('media.now_playing', rest as never, 'bridge'); break;
    }
    case 'confirm':     // TRAER 26: las preguntas de Her ("¿Cierro Discord?") en pantalla
      emit('confirm.request', { request_id: m.id, action: m.text, detail: m.text, risk: 'R2', expires_at: m.expires }, 'kernel'); break;
    case 'task':        // TRAER 27: lo que Her hace de fondo
      if (m.phase === 'start') emit('task.start', { task: m.task }, 'kernel');
      else if (m.phase === 'progress') emit('task.progress', { task: m.task }, 'kernel');
      else emit('task.end', { task: m.task, outcome: m.outcome }, 'kernel');
      break;
    case 'confirm_end': emit('confirm.resolve', { request_id: m.id, decision: m.decision }, 'kernel'); break;
    case 'weather': {   // TRAER 25
      const { k: _k, ...rest } = m; emit('ambient.weather', rest as never, 'bridge'); break;
    }
    case 'spectrum': emit('media.spectrum', { bands: m.bands }, 'bridge'); coreGesture.spectrum(m.bands); break;   // TRAER 23
    case 'net': emit('system.network', { down_bps: m.down_bps, up_bps: m.up_bps }, 'bridge'); break;   // TRAER 24
    case 'palette': for (const fn of paletteListeners) fn(); break;
    case 'quit': window.close(); break;
    case 'core': coreGesture.push(m as unknown as CoreCommand); break;
    case 'holo': pushHolo(m as unknown as HoloCommand); break;   // MOTOR 2: hologramas   // MOTOR 1: lenguaje corporal del núcleo
  }
}

// --- Desde acá, apps/desktop/src/renderer/main.ts del viejo ---
const COMMAND_ERRORS: Record<string, string> = {
  not_connected: 'Her no está corriendo. Abrila y probá de nuevo.',
  not_implemented: 'Her todavía no atiende este pedido.',
  timeout: 'Her no respondió a tiempo.',
  empty: 'Escribí algo primero.',
};
const stage = document.getElementById('stage')!;
const veil = document.getElementById('veil')!;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const bootMode = (params.get('boot') ?? 'full') as 'full' | 'brief' | 'skip';

const director = new HudDirector({ ...DEFAULT_DIRECTOR_OPTIONS, bootMode, reducedMotion }, clock());
director.start(clock());
const screen = new PresenceScreen(stage, director, bridge.displayId);
bridge.onEvent((raw) => {
  try {
    const ev = parseHudEvent(raw) as AnyHudEvent;
    director.handle(ev);
    screen.handle(ev);
  } catch (e) {
    if (e instanceof HudEventError) console.warn('[hud] evento descartado:', e.message);
    else throw e;
  }
});

emit('hud.connection', { connected: true }, 'hud');
emit('bridge.displays', { displays: DISPLAYS } as never, 'bridge');
emit('kernel.ready', { version: 'her', modules: [{ module: 'voice', status: 'ready' }, { module: 'llm', status: 'ready' }, { module: 'memory', status: 'ready' }] } as never);
if (!params.has('offline')) {
  new EventSource('/events').onmessage = (e) => {
    try { handle(JSON.parse(e.data)); } catch (err) { console.warn('[her] mensaje descartado', err); }
  };
}
(window as any).__her = { handle, emit, director, screen };

async function main(): Promise<void> {
  const canvas = document.createElement('canvas');
  stage.appendChild(canvas);
  const renderer = await HudRenderer.create({ canvas, displayId: bridge.displayId, cssSize: { width: innerWidth, height: innerHeight }, pixelRatio: devicePixelRatio });
  emit('hud.ready', { displays: [bridge.displayId], renderer: renderer.backend } as never, 'hud');
  const askCore = async (text: string) => {
    const r = await bridge.command(text);
    if (r.ok) return { ok: true, text: 'Enviado a Her.' };
    return { ok: false, text: COMMAND_ERRORS[r.code] ?? `No se pudo: ${r.message}` };
  };
  const desk =
    bridge.role === 'work'
      ? new WorkDesk(stage, askCore, () => openPalette(), {
          done: async (id) => {
            const r = await bridge.request('agenda.done', { id });
            return r.ok ? { ok: true } : { ok: false, text: COMMAND_ERRORS[r.code] ?? `No se pudo: ${r.message}` };
          },
          dismiss: (id) => {
            screen.dismissNotice(id);
            bridge.dismiss(id);
          },
        })
      : null;
  let laidOut: unknown = null;
  bridge.rendererReady(renderer.backend);

  let frames = 0;
  setInterval(() => {   // para medir: cuadros y ms por cuadro, a ui.py
    fetch('/stats', { method: 'POST', body: JSON.stringify({ role: ROLE, fps: frames / 2, ms: renderer.stats.avgMs, backend: renderer.backend }) }).catch(() => {});
    frames = 0;
  }, 2000);

  const loop = () => {
    const now = clock();
    const f = director.frame(now);
    if (f.layout && f.layout !== laidOut) {
      try {
        renderer.setLayout(f.layout);
        laidOut = f.layout;
      } catch (e) {
        console.error('[hud] layout:', e);
      }
    }
    screen.update(f);
    if (laidOut) renderer.render(f);
    veil.style.opacity = String(f.veil * 0.94);
    if (desk) {
      const g = screen.deskData();
      desk.update(g.data, g.size, g.beamY);
    }
    frames += 1;
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !palette.isOpen) director.skipBoot(clock());
  });

  const ask = async (text: string) => {
    screen.openConversation();
    return askCore(text);
  };
  screen.setAsk(ask);
  screen.setRequester((type, payload) => bridge.request(type as never, payload));
  screen.setFocusHandler((on) => bridge.setFocus(on));
  const palette = new Palette(stage, () => screen.paletteItems(ask), ask, () => bridge.setFocus(false), () => screen.paletteStatus());
  function openPalette(): void {
    bridge.setFocus(true);
    palette.open();
  }
  bridge.onPalette(openPalette);
}

main().catch((e) => console.error('[hud] no se pudo iniciar:', e));
