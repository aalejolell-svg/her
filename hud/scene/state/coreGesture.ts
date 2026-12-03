/**
 * MOTOR 1 · Formas del núcleo: el "lenguaje corporal" del núcleo.
 *
 * Recibe órdenes de Her (mensaje `core` por /events) y las convierte, cuadro a cuadro y con resortes, en
 * números que la GPU usa: pesos de forma (esfera/anillo/columna/rueda/pulso), la cara de partículas
 * (ojos y boca según el ánimo, con parpadeo), destello, mirada, sueño, alerta roja, armado desde pedazos y baile.
 * La CPU solo mueve ~25 números por cuadro: el costo no depende de cuántas partículas haya.
 */
import type { CoreActivity } from './coreState';

export type CoreShape = 'sphere' | 'ring' | 'column' | 'wheel' | 'pulse';
export const CORE_SHAPES: readonly CoreShape[] = ['sphere', 'ring', 'column', 'wheel', 'pulse'];
export type CoreMood = 'neutral' | 'happy' | 'curious' | 'calm' | 'worried' | 'sad' | 'playful' | 'tired' | 'surprised' | 'tender' | 'proud';

/** Forma por defecto según lo que está haciendo (la puede pisar una orden por un rato). */
const SHAPE_BY_ACTIVITY: Partial<Record<CoreActivity, CoreShape>> = {
  idle: 'sphere', attention: 'sphere', listening: 'ring', processing: 'wheel', planning: 'wheel', analyzing: 'wheel',
  speaking: 'pulse', executing: 'column', waiting: 'ring', completing: 'sphere', error: 'sphere',
};

/** Rasgos de la cara por ánimo: ojos (apertura, sonrisa de ojos, tristeza, tamaño), boca (curva, apertura, ancho), inclinación. */
interface Face { open: number; smile: number; sad: number; size: number; curve: number; mouthOpen: number; width: number; tilt: number }
const FACES: Record<CoreMood, Face> = {
  neutral:   { open: 0.85, smile: 0.0, sad: 0.0, size: 1.0, curve: 0.15, mouthOpen: 0.0, width: 0.8, tilt: 0 },
  happy:     { open: 0.75, smile: 0.9, sad: 0.0, size: 1.0, curve: 0.9, mouthOpen: 0.25, width: 1.0, tilt: 0 },
  curious:   { open: 1.0, smile: 0.0, sad: 0.0, size: 1.15, curve: 0.05, mouthOpen: 0.18, width: 0.45, tilt: 0.12 },
  calm:      { open: 0.45, smile: 0.35, sad: 0.0, size: 0.95, curve: 0.35, mouthOpen: 0.0, width: 0.75, tilt: 0 },
  worried:   { open: 0.95, smile: 0.0, sad: 0.65, size: 1.05, curve: -0.35, mouthOpen: 0.05, width: 0.7, tilt: 0 },
  sad:       { open: 0.55, smile: 0.0, sad: 1.0, size: 0.95, curve: -0.7, mouthOpen: 0.0, width: 0.7, tilt: -0.05 },
  playful:   { open: 0.8, smile: 0.6, sad: 0.0, size: 1.0, curve: 0.75, mouthOpen: 0.35, width: 0.95, tilt: 0.16 },
  tired:     { open: 0.25, smile: 0.0, sad: 0.25, size: 0.95, curve: -0.05, mouthOpen: 0.0, width: 0.6, tilt: -0.04 },
  surprised: { open: 1.15, smile: 0.0, sad: 0.0, size: 1.25, curve: 0.0, mouthOpen: 0.75, width: 0.45, tilt: 0 },
  tender:    { open: 0.6, smile: 0.55, sad: 0.35, size: 1.0, curve: 0.45, mouthOpen: 0.0, width: 0.7, tilt: 0.08 },
  proud:     { open: 0.6, smile: 0.7, sad: 0.0, size: 1.0, curve: 0.8, mouthOpen: 0.1, width: 1.0, tilt: -0.06 },
};

/** Resorte críticamente amortiguado: llega al objetivo sin rebotar (o con un poquito, si `bounce`). */
class Spring {
  x: number; v = 0;
  constructor(public target: number, private k = 9, private bounce = 0) { this.x = target; }
  step(dt: number): number {
    const w = this.k, z = 1 - this.bounce;
    const a = w * w * (this.target - this.x) - 2 * z * w * this.v;
    this.v += a * dt; this.x += this.v * dt;
    return this.x;
  }
}

export interface GestureFrame {
  /** Pesos de forma (la esfera es 1 - la suma). */
  ring: number; column: number; wheel: number; pulse: number;
  face: Face & { on: number; blink: number; lookX: number; lookY: number };
  /** 0..1 destello (chiste/idea/ok) y su color (0 dorado, 1 cian, 2 verde). */
  spark: number; sparkHue: number;
  look: { x: number; y: number };
  sleep: number;
  red: number;
  /** null = no hay armado en curso; si no, 0..1 cuánto está armado (y `pieces` lo hace llegar en pedazos). */
  build: number | null;
  pieces: number;
  /** 0..1 cuánto baila con la música; `kick` = golpe de graves (0..1, decae). */
  dance: number; kick: number;
  /** 16 bandas suavizadas (sube rápido, baja lento). */
  bands: number[];
  /** 0..1 el núcleo se hace chico y tenue porque sus partículas se fueron al holograma. */
  holo: number;
}

export interface CoreCommand {
  op: 'shape' | 'mood' | 'flash' | 'look' | 'sleep' | 'alert' | 'assemble' | 'face' | 'dance' | 'holo';
  shape?: CoreShape; ms?: number; mood?: CoreMood; intensity?: number; kind?: 'joke' | 'idea' | 'ok';
  x?: number; y?: number; on?: boolean;
}

class CoreGesture {
  private w = { ring: new Spring(0, 5.5), column: new Spring(0, 5.5), wheel: new Spring(0, 5.5), pulse: new Spring(0, 5.5) };
  private shapeOverride: { shape: CoreShape; until: number } | null = null;
  private mood: CoreMood = 'neutral';
  private moodUntil = 0;
  private faceKeys = Object.fromEntries(Object.entries(FACES.neutral).map(([k, v]) => [k, new Spring(v, 7, 0.25)])) as Record<keyof Face, Spring>;
  private faceOn = new Spring(0, 3);
  private faceForced: boolean | null = null;
  private spark = 0; private sparkHue = 0;
  private lookX = new Spring(0, 4, 0.15); private lookY = new Spring(0, 4, 0.15); private lookUntil = 0;
  private sleep = new Spring(0, 1.6);
  private red = new Spring(0, 6); private redUntil = 0;
  private buildT: number | null = null;
  private nextBlink = 3000; private blinkT = -1;
  private dance = new Spring(0, 2.5); private kick = 0; private lastBass = 0;
  private speakingSince = 0;
  private musicUntil = 0;
  private holo = new Spring(0, 3);
  /** true mientras hay algo animándose (el render saca el tope de 30 fps del reposo). */
  busy = false;
  private danceCmd: boolean | null = null;
  private bandsNow = new Array(16).fill(0);
  private bandsTarget = new Array(16).fill(0);
  /** main.ts le pasa el espectro real (media.spectrum). */
  private lastSpectrum = 0;
  spectrum(b: readonly number[]): void {
    for (let i = 0; i < 16; i++) this.bandsTarget[i] = b[i] ?? 0;
    this.lastSpectrum = b.reduce((a, x) => a + x, 0) > 0.4 ? -1 : this.lastSpectrum; // marca: hay música (se fecha en update)
  }

  private queue: CoreCommand[] = [];
  /** Las órdenes se aplican en el próximo cuadro, con el reloj del director. */
  push(c: CoreCommand): void { this.queue.push(c); }

  private apply(c: CoreCommand, now: number): void {
    switch (c.op) {
      case 'shape':
        this.shapeOverride = c.shape && c.shape !== 'sphere' || c.ms ? { shape: c.shape ?? 'sphere', until: now + (c.ms ?? 15000) } : null;
        break;
      case 'mood':
        this.mood = c.mood && c.mood in FACES ? c.mood : 'neutral';
        this.moodUntil = now + (c.ms ?? 25000);
        break;
      case 'flash':
        this.spark = 1; this.sparkHue = c.kind === 'idea' ? 1 : c.kind === 'ok' ? 2 : 0;
        if (c.kind === 'joke' && this.mood === 'neutral') { this.mood = 'playful'; this.moodUntil = now + 6000; }
        break;
      case 'look':
        this.lookX.target = clamp(c.x ?? 0, -1, 1); this.lookY.target = clamp(c.y ?? 0, -1, 1); this.lookUntil = now + (c.ms ?? 2600);
        break;
      case 'sleep': this.sleep.target = c.on ? 1 : 0; break;
      case 'alert': this.red.target = c.on === false ? 0 : 1; this.redUntil = c.on === false ? 0 : now + (c.ms ?? 8000); break;
      case 'assemble': this.buildT = now; break;
      case 'face': this.faceForced = c.on === undefined ? null : c.on; break;
      case 'holo': this.holo.target = c.on === false ? 0 : 1; break;
      case 'dance': this.danceCmd = c.on === false ? false : true; break;
    }
  }

  update(dt: number, now: number, activity: CoreActivity, bass: number): GestureFrame {
    for (const c of this.queue.splice(0)) this.apply(c, now);
    // Forma: orden vigente > estado. Con alerta: columna; dormida: esfera.
    if (this.shapeOverride && now > this.shapeOverride.until) this.shapeOverride = null;
    let shape: CoreShape = this.shapeOverride?.shape ?? SHAPE_BY_ACTIVITY[activity] ?? 'sphere';
    if (this.red.target > 0.5) shape = 'pulse';
    if (this.sleep.target > 0.5) shape = 'sphere';
    for (const k of ['ring', 'column', 'wheel', 'pulse'] as const) this.w[k].target = shape === k ? 1 : 0;
    const ring = this.w.ring.step(dt), column = this.w.column.step(dt), wheel = this.w.wheel.step(dt), pulse = this.w.pulse.step(dt);

    // Cara: aparece con un ánimo vigente, al hablar, o si se pidió; se va despacio.
    if (now > this.moodUntil && this.mood !== 'neutral') this.mood = 'neutral';
    if (activity === 'speaking') { if (!this.speakingSince) this.speakingSince = now; } else this.speakingSince = 0;
    const wantFace = this.faceForced ?? (this.mood !== 'neutral' || activity === 'speaking' || activity === 'listening');
    this.faceOn.target = wantFace && this.sleep.target < 0.5 ? 1 : this.sleep.target > 0.5 ? 0.55 : 0;
    const f = FACES[this.sleep.target > 0.5 ? 'tired' : this.mood];
    const face = {} as Face;
    for (const k of Object.keys(f) as (keyof Face)[]) { this.faceKeys[k].target = f[k]; face[k] = this.faceKeys[k].step(dt); }
    if (this.sleep.target > 0.5) face.open = Math.min(face.open, 0.04);
    // Habla: la boca se mueve un poco (no es lip-sync, es vida).
    if (this.speakingSince) face.mouthOpen = Math.max(face.mouthOpen, 0.18 + 0.22 * Math.abs(Math.sin((now - this.speakingSince) / 95)));

    // Parpadeo natural (cada 2.5–6 s, a veces doble).
    if (this.blinkT < 0 && now > this.nextBlink) this.blinkT = now;
    let blink = 1;
    if (this.blinkT >= 0) {
      const k = (now - this.blinkT) / 150;
      blink = k < 1 ? 1 - Math.sin(k * Math.PI) : 1;
      if (k >= 1) { this.blinkT = -1; this.nextBlink = now + (Math.random() < 0.18 ? 220 : 2500 + Math.random() * 3500); }
    }

    // Mirada: hacia donde pasa algo, después vuelve al centro con calma.
    if (now > this.lookUntil) { this.lookX.target = 0; this.lookY.target = 0; }
    const lx = this.lookX.step(dt), ly = this.lookY.step(dt);

    this.spark = Math.max(0, this.spark - dt / 1.3);
    if (now > this.redUntil && this.redUntil) { this.red.target = 0; this.redUntil = 0; }
    const sleep = this.sleep.step(dt);
    const red = this.red.step(dt);

    // Armado: se parte (0.6 s) y se arma en pedazos (2.4 s).
    let build: number | null = null, pieces = 0;
    if (this.buildT !== null) {
      const s = (now - this.buildT) / 1000;
      if (s < 0.6) { build = 1 - easeIn(s / 0.6); pieces = 1; }
      else if (s < 3.0) { build = easeOut((s - 0.6) / 2.4); pieces = 1; }
      else this.buildT = null;
    }

    // Baile: golpe de graves = subida rápida del bajo respecto de su promedio.
    // Con música sonando baila sola (salvo que se le haya dicho que no).
    if (bass > 0.04 || this.lastSpectrum === -1) { this.musicUntil = now + 2500; this.lastSpectrum = 0; }
    // Graves crudos (bandas 0-3) para el golpe: no depende de que el director sepa qué suena.
    bass = Math.max(bass, (this.bandsNow[0] + this.bandsNow[1] + this.bandsNow[2] + this.bandsNow[3]) / 4);
    const auto = now < this.musicUntil && this.danceCmd !== false ? 1 : 0;
    this.dance.target = this.danceCmd === true ? 1 : auto;
    const dance = this.dance.step(dt);
    const holo = this.holo.step(dt);
    for (let i = 0; i < 16; i++) {
      const d = this.bandsTarget[i] - this.bandsNow[i];
      this.bandsNow[i] += d * Math.min(1, dt * (d > 0 ? 22 : 5));
    }
    if (now > this.musicUntil) this.bandsTarget.fill(0);
    if (bass - this.lastBass > 0.12 && bass > 0.35) this.kick = 1;
    this.kick = Math.max(0, this.kick - dt * 4);
    this.lastBass = this.lastBass + (bass - this.lastBass) * Math.min(1, dt * 6);

    this.busy = ring + column + wheel + pulse > 0.01 || this.faceOn.x > 0.01 || dance > 0.01 || this.red.x > 0.01 || holo > 0.01 || build !== null || this.spark > 0 || Math.abs(this.lookX.x) + Math.abs(this.lookY.x) > 0.01;
    return {
      ring, column, wheel, pulse,
      face: { ...face, on: this.faceOn.step(dt), blink, lookX: lx, lookY: ly },
      spark: this.spark * this.spark, sparkHue: this.sparkHue,
      look: { x: lx, y: ly }, sleep, red, build, pieces, dance, kick: this.kick, bands: this.bandsNow, holo,
    };
  }
}

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
const easeIn = (x: number) => x * x;
const easeOut = (x: number) => 1 - Math.pow(1 - Math.min(1, x), 3);

/** Uno solo para toda la página: main.ts le pasa las órdenes y CoreVisual lo lee cada cuadro. */
export const coreGesture = new CoreGesture();
