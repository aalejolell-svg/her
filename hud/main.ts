/**
 * Pantalla de presencia de Her: el HUD del Jarvis viejo tal cual (@jarvis/hud-scene: núcleo de
 * partículas, paneles, subtítulos, fuentes, apertura), alimentado con los eventos de Her.
 * Copia de apps/desktop/src/renderer/main.ts sin el puente de Electron: los mensajes llegan de
 * ui.py por EventSource (/events) y se traducen a los eventos del contrato del viejo.
 */
import { DEFAULT_DIRECTOR_OPTIONS, HudDirector, hudEvent, type AnyHudEvent, type HudEventPayloads, type HudEventType } from '@jarvis/hud-scene';
import { HudRenderer, PresenceScreen, setDisplayEpoch } from '@jarvis/hud-scene/render';

const DISPLAY_ID = 'm2';
const DISPLAYS = [
  { id: 'm1', bounds: { x: 0, y: 0, width: 1920, height: 1080 }, scale_factor: 1, refresh_hz: 165, primary: true },
  { id: 'm2', bounds: { x: -1920, y: 0, width: 1920, height: 1080 }, scale_factor: 1, refresh_hz: 60, primary: false },
];

const params = new URLSearchParams(location.search);
// Reloj que arranca en 0, como el simulador del viejo (dev/main.ts): el núcleo pasa el tiempo en
// segundos a la GPU y con Date.now() (1.7e9) la precisión de float se pierde y el corazón se apaga.
const t0 = performance.now();
const clock = () => performance.now() - t0;
setDisplayEpoch(Date.now() - clock());
const stage = document.getElementById('stage')!;
const veil = document.getElementById('veil')!;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const bootMode = (params.get('boot') ?? 'full') as 'full' | 'brief' | 'skip';

const director = new HudDirector({ ...DEFAULT_DIRECTOR_OPTIONS, bootMode, reducedMotion }, clock());
director.start(clock());
const screen = new PresenceScreen(stage, director, DISPLAY_ID);

function emit<T extends HudEventType>(type: T, payload: HudEventPayloads[T], source: 'kernel' | 'voice' | 'hud' | 'bridge' = 'kernel') {
  const ev = hudEvent(type, payload, source as never, clock()) as AnyHudEvent;
  director.handle(ev);
  screen.handle(ev);
}

// --- Traducción de los mensajes de Her (ui_bus.py) al contrato del viejo ---
let state = 'idle';
let reply = 0;          // número de respuesta de Her en curso
let replyText = '';
let speaking = false;
let userN = 0;

function setState(next: string) {
  if (next === state) return;
  if (state === 'listening') emit('voice.listen.end', { reason: 'silence' } as never, 'voice');
  if (state === 'thinking') emit('llm.request.end', { request_id: 'her', ok: true } as never);
  state = next;
  if (next === 'listening') emit('voice.listen.start', {} as never, 'voice');
  if (next === 'thinking') emit('llm.request.start', { request_id: 'her', provider: 'her', model: '-', purpose: 'chat', local: false } as never);
}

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
    case 'subtitles': screen.setCaptions(!!m.on); break;
    case 'quit': window.close(); break;
  }
}

emit('hud.connection', { connected: true }, 'hud');
emit('bridge.displays', { displays: DISPLAYS } as never, 'bridge');
emit('kernel.ready', { version: 'her', modules: [{ module: 'voice', status: 'ready' }, { module: 'llm', status: 'ready' }, { module: 'memory', status: 'ready' }] } as never);
if (!params.has('offline')) {
  new EventSource('/events').onmessage = (e) => {
    try { handle(JSON.parse(e.data)); } catch (err) { console.warn('[her] mensaje descartado', err); }
  };
}
(window as any).__her = { handle, emit, director, screen };   // para pruebas

async function main(): Promise<void> {
  const canvas = document.createElement('canvas');
  stage.appendChild(canvas);
  const renderer = await HudRenderer.create({ canvas, displayId: DISPLAY_ID, cssSize: { width: innerWidth, height: innerHeight }, pixelRatio: devicePixelRatio });
  emit('hud.ready', { displays: [DISPLAY_ID], renderer: renderer.backend } as never, 'hud');
  let laidOut: unknown = null;
  let frames = 0;
  // Cada 2 s le cuenta a ui.py cuántos cuadros dibujó y cuánto tarda el núcleo (para medir).
  setInterval(() => {
    fetch('/stats', { method: 'POST', body: JSON.stringify({ fps: frames / 2, ms: renderer.stats.avgMs, backend: renderer.backend }) }).catch(() => {});
    frames = 0;
  }, 2000);
  const loop = () => {
    const now = clock();
    const f = director.frame(now);
    if (f.layout && f.layout !== laidOut) {
      try { renderer.setLayout(f.layout); laidOut = f.layout; } catch (e) { console.error('[hud] layout:', e); }
    }
    screen.update(f);
    if (laidOut) renderer.render(f);
    veil.style.opacity = String(f.veil * 0.94);
    frames += 1;
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  addEventListener('keydown', (e) => { if (e.key === 'Escape') director.skipBoot(clock()); });
}

main().catch((e) => console.error('[hud] no se pudo iniciar:', e));
