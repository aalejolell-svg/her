/**
 * Director del HUD: une hechos reales, apertura, presencia y suavizado.
 *
 * Es determinista dado (eventos con su ts, reloj común): cada ventana de
 * monitor corre su propio director alimentado por el mismo flujo de eventos
 * que reparte el proceso principal, y obtiene el mismo estado. Lo único que
 * depende del cuadro es el suavizado de parámetros visuales (brillo, apertura),
 * que no afecta la continuidad entre pantallas; la posición del núcleo usa un
 * resorte analítico y coincide exactamente en ambos monitores.
 */
import { toDisplayInfo, type AnyHudEvent, type DisplayInfo } from '../contracts/events';
import { applyEvent, deriveActivity, initialFacts, tick, type CoreActivity, type CoreFacts } from '../state/coreState';
import { MusicEnvelope, type MusicLevels } from './music';
import { dayTone, hourOf, idleLife, type DayTone } from './ambience';
import { coreParamsFor, CORE_PARAM_KEYS, type CoreVisualParams, type Intensity } from '../state/coreParams';
import { anchorPoint, defaultRoles, effectiveIntensity, POSTURE_DIAMETER, type CoreAnchor, type HardwareProfile, type Posture } from '../state/presence';
import { buildWorldLayout, desktopToWorld, displayById, type WorldLayout } from '../world/layout';
import { AnalyticVecSpring } from '../motion/analytic';
import { Spring, SPRING_PRESETS } from '../motion/spring';
import { createBootSequence, BOOT_BEATS, type BootBeatId } from '../boot/bootSequence';
import type { GatedSequence, SequenceMode, SequenceSnapshot } from '../motion/sequence';

export interface DirectorOptions {
  profile: HardwareProfile;
  bootMode: SequenceMode;
  reducedMotion: boolean;
  presenceDisplayId?: string;
  workDisplayId?: string;
  anchor: CoreAnchor;
  posture: Posture;
  /** El núcleo late con la música que suena (espectro real del puente). */
  musicReactive?: boolean;
}

export const DEFAULT_DIRECTOR_OPTIONS: DirectorOptions = {
  profile: 'medium',
  bootMode: 'brief',
  reducedMotion: false,
  anchor: 'center',
  posture: 'giant',
};

export interface HudFrame {
  now: number;
  activity: CoreActivity;
  /** Parámetros suavizados listos para el render. */
  params: CoreVisualParams;
  /** Nivel de voz suavizado (micrófono al escuchar, salida TTS al hablar). */
  voiceLevel: number;
  /** Graves, medios y agudos de la música real que suena (0 si no hay o está desactivado). */
  music: MusicLevels;
  /** Tono según la hora real (día/noche). */
  tone: DayTone;
  /** 0..1 microescena en reposo (onda que recorre el núcleo). */
  scene: number;
  intensity: Intensity;
  /** Centro del núcleo en coordenadas del mundo y su diámetro en px. */
  core: { x: number; y: number; diameter: number };
  boot: SequenceSnapshot;
  /** 0..1 cuánto del núcleo está construido según la apertura (1 = completo). */
  coreBuild: number;
  /** 0..1 velo oscuro de la apertura (solo en modo completo). */
  veil: number;
  /** 0..1 líneas de conexión entre monitores (fase de conexión). */
  link: number;
  facts: CoreFacts;
  layout: WorldLayout | null;
}

const PARAM_SCALARS = CORE_PARAM_KEYS.filter((k) => k !== 'ringSpeeds') as Exclude<keyof CoreVisualParams, 'ringSpeeds'>[];

export class HudDirector {
  private facts: CoreFacts;
  private layout: WorldLayout | null = null;
  private boot: GatedSequence;
  private readonly smooth = new Map<string, Spring>();
  private readonly ringSmooth = [0, 1, 2].map(() => new Spring(0, SPRING_PRESETS.param));
  private readonly position = new AnalyticVecSpring([0, 0, POSTURE_DIAMETER.normal], 3.2);
  private voice = 0;
  private readonly music = new MusicEnvelope();
  private idleSince = 0;
  private toneHour: number | null = null;
  private ttsLevel = 0;
  private fullscreenDisplays = new Set<string>();
  private lastFrameAt: number | null = null;
  private requestedIntensity: Intensity = 'everyday';
  private override: { x: number; y: number; diameter: number } | null = null;

  constructor(
    private opts: DirectorOptions = DEFAULT_DIRECTOR_OPTIONS,
    startedAt = 0,
  ) {
    this.facts = initialFacts(startedAt);
    this.boot = createBootSequence(opts.bootMode);
    for (const k of PARAM_SCALARS) this.smooth.set(k, new Spring(0, SPRING_PRESETS.param));
  }

  get options(): Readonly<DirectorOptions> {
    return this.opts;
  }

  start(now: number): void {
    this.boot.start(now, this.opts.reducedMotion && this.opts.bootMode === 'full' ? 'brief' : this.opts.bootMode);
  }

  skipBoot(now: number): void {
    this.boot.skip(now);
  }

  /** Nivel de la voz de JARVIS medido sobre el audio real (AnalyserNode) en la ventana que lo reproduce. */
  setTtsLevel(level: number): void {
    this.ttsLevel = Math.min(1, Math.max(0, level));
  }

  /** Fija la hora del tono (simulador y pruebas); null vuelve a la hora real. */
  setToneHour(h: number | null): void {
    this.toneHour = h;
  }

  /** Accesibilidad: reducir movimiento y si el núcleo late con la música (Ajustes). */
  setMotion(m: { reducedMotion?: boolean; musicReactive?: boolean }): void {
    this.opts = { ...this.opts, ...(m.reducedMotion !== undefined ? { reducedMotion: m.reducedMotion } : {}), ...(m.musicReactive !== undefined ? { musicReactive: m.musicReactive } : {}) };
  }

  setRequestedIntensity(i: Intensity): void {
    this.requestedIntensity = i;
  }

  /** Mueve el núcleo a un anclaje (orden de voz, solucionador de espacio o el usuario). */
  place(now: number, change: { displayId?: string; anchor?: CoreAnchor; posture?: Posture }): void {
    if (change.anchor) this.opts = { ...this.opts, anchor: change.anchor };
    if (change.posture) this.opts = { ...this.opts, posture: change.posture };
    if (change.displayId) this.opts = { ...this.opts, presenceDisplayId: change.displayId };
    this.retargetCore(now, false);
  }

  /**
   * Fija el núcleo en un punto del escritorio (lo usa la distribución de paneles para
   * correrlo a un costado). `null` vuelve al anclaje normal. Mismo resorte analítico:
   * la posición coincide en todas las ventanas.
   */
  /** Monitor de presencia actual (donde vive el núcleo y abren los paneles). */
  presenceView(): ReturnType<typeof defaultRoles>['presence'] | null {
    if (!this.layout) return null;
    const roles = defaultRoles(this.layout, this.opts.presenceDisplayId, this.opts.workDisplayId);
    return (this.opts.presenceDisplayId && displayById(this.layout, this.opts.presenceDisplayId)) || roles.presence;
  }

  placeAt(now: number, target: { x: number; y: number; diameter: number } | null): void {
    this.override = target;
    this.retargetCore(now, false);
  }

  handle(ev: AnyHudEvent): void {
    this.facts = applyEvent(this.facts, ev);
    this.boot.onEvent(ev, ev.ts);
    if (ev.type === 'bridge.displays') this.setDisplays(ev.payload.displays.map(toDisplayInfo), ev.ts);
    if (ev.type === 'hud.displays') this.setDisplays(ev.payload.displays, ev.ts);
    if (ev.type === 'bridge.fullscreen') {
      if (ev.payload.active && ev.payload.display_id) this.fullscreenDisplays.add(ev.payload.display_id);
      if (!ev.payload.active) {
        if (ev.payload.display_id) this.fullscreenDisplays.delete(ev.payload.display_id);
        else this.fullscreenDisplays.clear();
      }
    }
    if (ev.type === 'media.spectrum') this.music.spectrum(ev.payload.bands, ev.ts);
    if (ev.type === 'media.now_playing' && !ev.payload.playing) this.music.stop();
    if (ev.type === 'hud.skip') this.boot.skip(ev.ts);
    // Sin núcleo no hay apertura que esperar: se muestra el núcleo real, en estado
    // "sin conexión", en lugar de una pantalla oscura detenida.
    if (ev.type === 'hud.connection' && !ev.payload.connected) this.boot.skip(ev.ts);
  }

  /** Hacia dónde queda el otro monitor desde el de presencia (para "mirar"). */
  private otherSide(): -1 | 0 | 1 {
    const me = this.presenceView();
    if (!me || !this.layout || this.layout.displays.length < 2) return 0;
    const other = this.layout.displays.find((d) => d.info.id !== me.info.id);
    if (!other) return 0;
    return other.info.bounds.x < me.info.bounds.x ? -1 : 1;
  }

  private setDisplays(displays: DisplayInfo[], now: number): void {
    const first = this.layout === null;
    this.layout = buildWorldLayout(displays);
    this.retargetCore(now, first);
  }

  private retargetCore(now: number, snap: boolean): void {
    if (!this.layout) return;
    const roles = defaultRoles(this.layout, this.opts.presenceDisplayId, this.opts.workDisplayId);
    const presence = (this.opts.presenceDisplayId && displayById(this.layout, this.opts.presenceDisplayId)) || roles.presence;
    const o = this.override;
    const p = desktopToWorld(this.layout, o ?? anchorPoint(presence, this.opts.anchor, this.opts.posture));
    const target = [p.x, p.y, o ? o.diameter : POSTURE_DIAMETER[this.opts.posture]];
    if (snap || this.opts.reducedMotion) this.position.snap(target, now);
    else this.position.setTarget(target, now);
  }

  frame(now: number): HudFrame {
    this.facts = tick(this.facts, now);
    this.boot.update(now);
    const dt = this.lastFrameAt === null ? 0 : Math.min(0.25, Math.max(0, (now - this.lastFrameAt) / 1000));
    this.lastFrameAt = now;

    const activity = deriveActivity(this.facts);
    const presenceId = this.opts.presenceDisplayId ?? (this.layout ? defaultRoles(this.layout).presence.info.id : undefined);
    const intensity = effectiveIntensity({
      requested: this.requestedIntensity,
      profile: this.opts.profile,
      foreignFullscreen: presenceId !== undefined && this.fullscreenDisplays.has(presenceId),
      reducedMotion: this.opts.reducedMotion,
    });
    const target = coreParamsFor(activity, this.facts, intensity);

    const params = { ...target };
    for (const k of PARAM_SCALARS) {
      const s = this.smooth.get(k)!;
      s.setTarget(target[k]);
      if (this.opts.reducedMotion) s.snap();
      (params as Record<string, number | number[]>)[k] = s.step(dt);
    }
    // segmentos: valor entero real, sin suavizar (es un conteo, no una animación)
    params.segments = target.segments;
    params.ringSpeeds = target.ringSpeeds.map((v, i) => {
      const s = this.ringSmooth[i]!;
      s.setTarget(v);
      return s.step(dt);
    }) as [number, number, number];

    // Envolvente de voz: ataque rápido, caída lenta; fuente según quién habla.
    const raw = activity === 'speaking' ? Math.max(this.ttsLevel, this.facts.outputLevel) : activity === 'listening' ? this.facts.inputLevel : 0;
    const k = raw > this.voice ? 1 - Math.exp(-dt * 30) : 1 - Math.exp(-dt * 6);
    this.voice += (raw - this.voice) * k;

    // Música: plena en reposo, de fondo cuando JARVIS escucha/habla, nada en modo reducido.
    const calm = intensity === 'minimal' || this.opts.reducedMotion || this.opts.musicReactive === false;
    const musicGain = calm ? 0 : activity === 'speaking' || activity === 'listening' ? 0.25 : activity === 'offline' || activity === 'booting' ? 0 : 1;
    const music = this.music.step(now, dt, musicGain);

    let [x, y, diameter] = this.position.sample(now) as [number, number, number];
    // Vida en reposo: solo sin paneles, sin movimiento reducido y con el núcleo quieto.
    if (activity !== 'idle' || this.override) this.idleSince = now;
    const still = !this.opts.reducedMotion && intensity !== 'minimal' && !this.override;
    const life = still ? idleLife(now, now - this.idleSince, this.otherSide()) : { dx: 0, dy: 0, scene: 0 };
    x += life.dx * diameter;
    y += life.dy * diameter;
    const tone = dayTone(this.toneHour ?? hourOf(now));
    const boot = this.boot.snapshot();
    const { coreBuild, veil, link } = bootVisuals(boot);
    return { now, activity, params, voiceLevel: this.voice, music, tone, scene: life.scene, intensity, core: { x, y, diameter }, boot, coreBuild, veil, link, facts: this.facts, layout: this.layout };
  }
}

const ORDER: BootBeatId[] = BOOT_BEATS.map((b) => b.id);

/** Traduce el avance de la apertura a magnitudes visuales continuas. */
export function bootVisuals(s: SequenceSnapshot): { coreBuild: number; veil: number; link: number } {
  if (s.finished) return { coreBuild: 1, veil: 0, link: 0 };
  const cur = ORDER[s.index] ?? 'stabilization';
  const at = (id: BootBeatId) => ORDER.indexOf(id);
  const i = at(cur);
  const t = s.beatT;
  const coreBuild = i < at('core') ? 0 : i === at('core') ? easeInOut(t) : 1;
  const link = i < at('connection') ? 0 : i === at('connection') ? easeInOut(t) : i <= at('core') ? 1 : i === at('activation') ? 1 - t : 0;
  const fullVeil = s.mode === 'full' ? 1 : 0.35;
  const veil = i <= at('activation') ? fullVeil : i === at('deployment') ? fullVeil * (1 - easeInOut(t)) : 0;
  return { coreBuild, veil, link };
}

function easeInOut(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c < 0.5 ? 4 * c * c * c : 1 - (-2 * c + 2) ** 3 / 2;
}
