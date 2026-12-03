/**
 * Núcleo de partículas: el cuerpo principal del núcleo de JARVIS.
 *
 * Decenas de miles de puntos de luz organizados en capas, todos animados en la
 * GPU (TSL) a partir de semillas fijas: la CPU solo actualiza un puñado de
 * uniformes y rotaciones por cuadro, sin importar cuántas partículas haya.
 *
 *   corazón   esfera densa con piel de ruido que fluye (bandas de energía)
 *   manto     capa media más dispersa, deriva lenta en sentido contrario
 *   órbitas   cuatro bandas inclinadas cuyas partículas recorren la órbita
 *   polvo     campo exterior tenue que da profundidad y escala
 *
 * La voz real deforma el corazón con ondas; la turbulencia agita el manto; la
 * velocidad de las órbitas sigue la actividad. Durante la apertura las
 * partículas llegan desde afuera y se condensan en su lugar (`build`).
 *
 * Unidades locales: radio de referencia 1 (lo escala CoreVisual al diámetro).
 */
import * as THREE from 'three/webgpu';
import {
  abs, add, atan, clamp, int, uniformArray, color, cos, dot, float, floor, Fn, fract, instancedBufferAttribute, length, mix, mx_noise_float, normalize, pow, sin, smoothstep, sqrt, step, sub, uniform, uv, vec3, vec4,
} from 'three/tsl';

/** MOTOR 1: uniformes del lenguaje corporal (los escribe CoreVisual a partir de coreGesture). */
export interface GestureUniforms {
  wRing: U; wColumn: U; wWheel: U; wPulse: U; morph: U;
  red: U; sleep: U; pieces: U; kick: U; spark: U;
  faceOn: U; eyeOpen: U; eyeSmile: U; eyeSad: U; eyeSize: U; mouthCurve: U; mouthOpen: U; mouthWidth: U; faceTilt: U; lookX: U; lookY: U;
  sparkCol: THREE.UniformNode<'color', THREE.Color>;
  dance: U;
}
const TAU = Math.PI * 2;
import { PALETTE } from '../identity/palette';

type U = THREE.UniformNode<'float', number>;
type N3 = THREE.Node<'vec3'>;
type N1 = THREE.Node<'float'>;

/** Atributo por instancia de 4 componentes (semillas fijas generadas en CPU). */
const attr4 = (a: Float32Array) => instancedBufferAttribute(new THREE.InstancedBufferAttribute(a, 4), 'vec4') as unknown as THREE.Node<'vec4'>;

export interface ParticleUniforms {
  glow: U;
  turbulence: U;
  voice: U;
  breath: U;
  violet: U;
  alert: U;
  flash: U;
  build: U;
  /** Música real (0..1): graves laten el corazón, medios el manto, agudos chispean órbitas y polvo. */
  bass: U;
  mid: U;
  high: U;
  /** Hora del día: 0..1 cálido (atardecer) y 0..1 noche (índigo). */
  warm: U;
  night: U;
  /** 0..1 microescena en reposo. */
  scene: U;
}

export interface ParticleCoreOptions {
  /** Multiplicador de cantidad (perfil de hardware): 1 = medio (≈62 k puntos). */
  density?: number;
}

interface Layer {
  sprite: THREE.Sprite;
  spinAxis: THREE.Vector3;
  spinRate: number;
  angle: number;
  /** Fase propia de las partículas que recorren su órbita (se integra en CPU para que la velocidad siga la actividad sin saltos). */
  phase?: U;
  orbitRate?: number;
  baseQuat: THREE.Quaternion;
}

/** Generador determinista (mulberry32) para que todas las ventanas vean el mismo núcleo. */
function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sphereDir(r: () => number): [number, number, number] {
  const z = r() * 2 - 1;
  const a = r() * Math.PI * 2;
  const s = Math.sqrt(1 - z * z);
  return [Math.cos(a) * s, Math.sin(a) * s, z];
}

export class ParticleCore {
  readonly root = new THREE.Group();
  /** Escala de píxel a unidades locales (1 / radio en px); la fija CoreVisual. */
  readonly pxToLocal: U = uniform(1 / 180);
  /** Tiempo común (segundos del reloj del director, igual en ambas ventanas). */
  readonly t: U = uniform(0);
  /** Compensa la densidad: con el núcleo más chico, los mismos puntos ocupan menos área. */
  readonly density: U = uniform(1);
  private readonly layers: Layer[] = [];
  readonly g: GestureUniforms = {
    wRing: uniform(0), wColumn: uniform(0), wWheel: uniform(0), wPulse: uniform(0), morph: uniform(0),
    red: uniform(0), sleep: uniform(0), pieces: uniform(0), kick: uniform(0), spark: uniform(0),
    faceOn: uniform(0), eyeOpen: uniform(0.85), eyeSmile: uniform(0), eyeSad: uniform(0), eyeSize: uniform(1), mouthCurve: uniform(0.15),
    mouthOpen: uniform(0), mouthWidth: uniform(0.8), faceTilt: uniform(0), lookX: uniform(0), lookY: uniform(0),
    sparkCol: uniform(new THREE.Color('#FFC24A')),
    dance: uniform(0),
  };
  /** 16 bandas reales de la música (suavizadas): el manto se vuelve un espectro que estalla hacia afuera. */
  readonly bands = uniformArray(new Array(16).fill(0), 'float');
  private readonly identity = new THREE.Quaternion();

  constructor(private readonly u: ParticleUniforms, opts: ParticleCoreOptions = {}) {
    const k = opts.density ?? 1;
    this.addHeart(Math.round(26000 * k));
    this.addMantle(Math.round(22000 * k));
    this.addFace(Math.round(7000 * Math.max(0.6, k)));
    const orbits: [number, number, number, number, number][] = [
      // radio, ancho, inclinación x, inclinación z, velocidad
      [0.84, 0.03, 1.2, 0.2, 0.22],
      [0.94, 0.022, 0.32, -0.5, -0.16],
      [0.76, 0.016, 1.52, 1.1, 0.3],
      [1.04, 0.04, 0.9, -1.3, 0.11],
    ];
    orbits.forEach(([r, w, ix, iz, sp], i) => this.addOrbit(Math.round(6000 * k), r, w, ix, iz, sp, 101 + i));
    this.addDust(Math.round(6500 * k));
  }

  /** Material común: punto suave con núcleo brillante; el color y tamaño los da cada capa. */
  private material(
    position: N3,
    sizePx: N1,
    tint: N3,
  ): THREE.SpriteNodeMaterial {
    const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending });
    m.positionNode = position;
    m.scaleNode = sizePx.mul(this.pxToLocal);
    m.colorNode = Fn(() => {
      const d = length(uv().sub(0.5)).mul(2);
      const disc = pow(clamp(sub(1, d), 0, 1), 1.8); // borde suave
      const hot = pow(clamp(sub(1, d.mul(2.2)), 0, 1), 2).mul(0.8); // centro caliente
      // Alerta roja: todo pasa a rojo con su misma luminosidad y late rápido.
      const lum = dot(tint, vec3(0.3, 0.55, 0.15));
      const redT = color('#FF2A1C').mul(lum.mul(2.1)).mul(sin(this.t.mul(7.5)).mul(0.3).add(0.9));
      // Destello: tiñe con su color (dorado chiste, cian idea, verde listo) y suma brillo.
      const lit = mix(mix(tint, redT, this.g.red), this.g.sparkCol.mul(lum.mul(2.6).add(0.04)), this.g.spark.mul(0.75))
        .mul(sub(1, this.g.sleep.mul(0.5)));
      return vec4(lit.mul(add(disc, hot)).mul(this.density), 1);
    })();
    return m;
  }

  /**
   * MOTOR 1: la misma partícula sabe dónde estaría en cada forma y se mezcla con los pesos (todo en GPU).
   * `k` escala la forma (1 corazón, ~1.4 manto). Las formas se arman de frente a la cámara.
   */
  private shaped(sphere: N3, dir: N3, B: THREE.Node<'vec4'>, k: number): N3 {
    const g = this.g;
    const t = this.t;
    const a = atan(dir.y, dir.x);
    // Anillo: un aro de luz de frente que ondula (escucha).
    const rr = float(0.6 * k).add(B.x.sub(0.5).mul(0.08 * k)).add(sin(a.mul(5).add(t.mul(2.2))).mul(0.014 * k));
    const ring = vec3(cos(a).mul(rr), sin(a).mul(rr), dir.z.mul(0.05 * k));
    // Columna: energía que sube por un pilar (ejecuta).
    // Mitad de las partículas en una doble hélice que sube, mitad en el pilar tenue que la envuelve.
    const cy = fract(B.x.add(t.mul(0.22))).mul(2).sub(1).mul(0.74 * k);
    const helix = float(1); // todo en la doble hélice: con relleno se pierde el dibujo
    const hs = step(0.5, B.w).mul(Math.PI);
    const ca = mix(a.add(t.mul(0.9)), cy.mul(9 / k).add(hs).add(t.mul(2.2)), helix);
    const cr = mix(float(0.24 * k).mul(add(0.85, B.y.mul(0.15))), float(0.15 * k).add(B.y.sub(0.5).mul(0.012 * k)), helix);
    const taper = sub(1.15, abs(cy).mul(0.35 / k));
    const column = vec3(cos(ca).mul(cr).mul(taper), cy, sin(ca).mul(cr).mul(taper));
    // Rueda: aro + seis rayos que giran (piensa).
    const rot = t.mul(1.3);
    const spoke = step(0.56, B.z);
    const sa = floor(B.w.mul(6)).mul(TAU / 6).add(rot);
    const sr = B.x.mul(0.5 * k).add(0.06 * k);
    const rimA = a.add(rot);
    const rimR = float(0.58 * k).add(B.x.sub(0.5).mul(0.05 * k));
    const wheel = mix(vec3(cos(rimA).mul(rimR), sin(rimA).mul(rimR), dir.z.mul(0.03 * k)), vec3(cos(sa).mul(sr), sin(sa).mul(sr), B.y.sub(0.5).mul(0.02 * k)), spoke);
    // Pulso: ondas concéntricas que salen del centro (habla); la voz las agranda.
    // Cinco ondas nítidas (cada partícula pertenece a una) con un poco de grosor.
    const wave = fract(floor(B.x.mul(5)).div(5).add(t.mul(0.42)));
    const pr = wave.mul(0.7 * k).add(B.y.sub(0.5).mul(0.018 * k)).mul(add(1, this.u.voice.mul(0.45))).add(0.1 * k);
    const pulse = vec3(cos(a).mul(pr), sin(a).mul(pr), sin(a.mul(3).add(t.mul(2))).mul(0.02 * k));
    const rest = sub(1, g.wRing.add(g.wColumn).add(g.wWheel).add(g.wPulse));
    return sphere.mul(rest).add(ring.mul(g.wRing)).add(column.mul(g.wColumn)).add(wheel.mul(g.wWheel)).add(pulse.mul(g.wPulse));
  }

  /** Armado desde pedazos: las partículas de una misma celda viajan juntas como un fragmento. */
  private pieceScatter(scatter: N3, dir: N3): N3 {
    const cell = floor(dir.mul(2.6));
    const h = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))).mul(43758.5453));
    const cdir = normalize(cell.add(0.5));
    const frag = cdir.mul(add(1.7, h.mul(2.4))).add(dir.sub(cdir).mul(0.35));
    return mix(scatter, frag, this.g.pieces);
  }

  /** MOTOR 1 · cara (GERTY): ojos y boca hechos de partículas, de frente; aparecen con el ánimo o al hablar. */
  private addFace(n: number): void {
    const r = rng(77);
    const a = new Float32Array(n * 4);
    const b = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      const [x, y, z] = sphereDir(r);
      a.set([x, y, z, r()], i * 4);
      b.set([r(), r(), r(), r()], i * 4);
    }
    const A = attr4(a);
    const B = attr4(b);
    const g = this.g;
    const part = A.w; // <0.36 ojo izquierdo, <0.72 derecho, resto boca
    const side = step(0.36, part).mul(2).sub(1); // -1 izq, +1 der
    // Ojo: disco con borde más poblado; se cierra (parpadeo/sueño), sonríe (^ ^) o se entristece.
    const ang = B.x.mul(TAU);
    const rad = mix(sqrt(B.y), float(1), step(0.55, B.z)).mul(0.072).mul(g.eyeSize);
    const ex = cos(ang).mul(rad);
    const eyRaw = sin(ang).mul(rad).mul(g.eyeOpen);
    const eySmile = float(0.03).sub(abs(ex).mul(0.85)).add(eyRaw.mul(0.12));
    const ey = mix(eyRaw, eySmile, g.eyeSmile).add(g.eyeSad.mul(ex).mul(side.negate()).mul(0.55));
    const eye = vec3(ex.add(side.mul(0.165)), ey.add(0.07), 0);
    // Boca: arco con curva (sonrisa/tristeza) y apertura.
    const u = B.x.mul(2).sub(1);
    const mx = u.mul(0.13).mul(g.mouthWidth);
    const thick = B.y.sub(0.5).mul(2).mul(g.mouthOpen.mul(0.075).mul(sub(1, u.mul(u))).add(0.004));
    const my = float(-0.13).sub(g.mouthCurve.mul(0.018)).add(g.mouthCurve.mul(0.05).mul(u.mul(u))).add(thick);
    const mouth = vec3(mx, my, 0);
    const feat = mix(eye, mouth, step(0.72, part));
    // Inclinación de cabeza + mirada.
    const ct = cos(g.faceTilt);
    const st = sin(g.faceTilt);
    const jitter = vec3(mx_noise_float(A.xyz.mul(5).add(this.t.mul(0.6))), mx_noise_float(A.xyz.mul(5).sub(this.t.mul(0.5))), 0).mul(0.0035);
    const face = vec3(feat.x.mul(ct).sub(feat.y.mul(st)).add(g.lookX.mul(0.11)), feat.x.mul(st).add(feat.y.mul(ct)).add(g.lookY.mul(0.075)), 0).add(jitter);
    const start = A.xyz.mul(0.52);
    const k = smoothstep(0, 1, clamp(g.faceOn.mul(1.4).sub(B.w.mul(0.4)), 0, 1)); // llegan escalonadas
    const pos = mix(start, face, k);
    const tw = sin(this.t.mul(add(2, B.z.mul(3))).add(B.w.mul(40))).mul(0.15).add(0.85);
    const tint = mix(color(PALETTE.iceWhite), color(PALETTE.cyan), B.z.mul(0.35)).mul(tw).mul(k.mul(1.25)).mul(this.u.build);
    this.push(n, this.material(pos, add(2.1, B.z.mul(1.4)), tint), new THREE.Vector3(0, 1, 0), 0);
  }

  /** Microescena: un anillo de luz que sube por el manto y se apaga. */
  private sceneWave(dir: N3): N1 {
    const front = this.u.scene.mul(2.4).sub(1.2);
    return smoothstep(0.22, 0, dir.y.sub(front).abs());
  }

  private accent() {
    const withViolet = mix(color(PALETTE.electricBlue), color(PALETTE.violetAccent), this.u.violet);
    // Hora del día: un toque dorado al atardecer, índigo profundo de noche (sutil, no tapa estados).
    const daylit = mix(mix(withViolet, color('#FFB36B'), this.u.warm.mul(0.4)), color('#3E3BFF'), this.u.night.mul(0.32));
    return mix(daylit, color(PALETTE.alertAmber), this.u.alert.mul(0.85));
  }

  /** Llegada durante la apertura: cada partícula se condensa desde `scatter` con un retraso propio. */
  private arrive(target: N3, scatter: N3, delay: N1, dir?: N3) {
    let d = delay;
    let s = scatter;
    if (dir) {
      const cell = floor(dir.mul(2.6));
      const h = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))).mul(43758.5453));
      d = mix(delay, h, this.g.pieces); // en pedazos: cada fragmento llega en su momento
      s = this.pieceScatter(scatter, dir);
    }
    const k = smoothstep(0, 1, clamp(this.u.build.mul(1.6).sub(d.mul(0.6)), 0, 1));
    return mix(s, target, k);
  }

  private push(geoCount: number, mat: THREE.SpriteNodeMaterial, spinAxis: THREE.Vector3, spinRate: number, extra: Partial<Layer> = {}): void {
    const sprite = new THREE.Sprite(mat);
    sprite.count = geoCount;
    sprite.frustumCulled = false;
    this.root.add(sprite);
    const baseQuat = extra.baseQuat ?? new THREE.Quaternion();
    sprite.quaternion.copy(baseQuat);
    this.layers.push({ sprite, spinAxis: spinAxis.normalize(), spinRate, angle: 0, baseQuat, ...extra });
  }

  private addHeart(n: number): void {
    const r = rng(7);
    const a = new Float32Array(n * 4); // dirección + radio base
    const b = new Float32Array(n * 4); // semillas
    for (let i = 0; i < n; i++) {
      const [x, y, z] = sphereDir(r);
      // Mayoría en la piel (0.30–0.36), algunas hacia adentro para dar volumen.
      const rad = r() < 0.88 ? 0.335 + (r() + r() - 1) * 0.018 : 0.08 + Math.pow(r(), 0.5) * 0.24;
      a.set([x, y, z, rad], i * 4);
      b.set([r(), r(), r(), r()], i * 4);
    }
    const A = attr4(a);
    const B = attr4(b);
    const dir = A.xyz;
    // Piel de energía: ruido 3D que fluye sobre la esfera → bandas visibles.
    const flow = mx_noise_float(dir.mul(2.6).add(vec3(this.t.mul(0.21), this.t.mul(-0.17), this.t.mul(0.13)))).mul(0.5).add(0.5);
    const band = smoothstep(0.52, 0.62, flow);
    const wave = sin(dir.y.mul(9).sub(this.t.mul(7))).mul(0.55).add(sin(dir.x.mul(7).add(dir.z.mul(6)).add(this.t.mul(5))).mul(0.45));
    const radius = A.w.mul(add(1, this.u.breath.mul(0.05), band.mul(0.035), wave.mul(this.u.voice).mul(0.12), flow.sub(0.5).mul(this.u.turbulence).mul(0.18), this.u.bass.mul(add(0.05, skin0(A.w).mul(0.04))), this.g.kick.mul(0.1)));
    const target = this.shaped(dir.mul(radius), dir, B, 1);
    const scatter = dir.mul(add(2.2, B.x.mul(2.5)));
    const pos = this.arrive(target, scatter, B.y, dir);
    const twinkle = sin(this.t.mul(add(1.5, B.z.mul(3))).add(B.w.mul(40))).mul(0.25).add(0.75);
    const skin = smoothstep(0.26, 0.31, A.w); // la piel brilla más que el interior
    const tint = mix(color(PALETTE.cyan), color(PALETTE.iceWhite), add(band.mul(0.6), float(0.25)))
      .mul(add(0.22, skin.mul(0.45), band.mul(add(0.7, this.u.bass.mul(0.9))), this.u.voice.mul(0.6), this.u.flash.mul(0.8), this.u.bass.mul(0.35)))
      .mul(twinkle).mul(this.u.glow.mul(0.8).add(0.35)).mul(this.u.build);
    const size = add(1.5, B.z.mul(1.3), band.mul(0.8));
    this.push(n, this.material(pos, size, tint), new THREE.Vector3(0.15, 1, 0.05), 0.07);
  }

  private addMantle(n: number): void {
    const r = rng(19);
    const a = new Float32Array(n * 4);
    const b = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      const [x, y, z] = sphereDir(r);
      a.set([x, y, z, 0.5 + Math.pow(r(), 0.45) * 0.2], i * 4);
      b.set([r(), r(), r(), r()], i * 4);
    }
    const A = attr4(a);
    const B = attr4(b);
    const dir = A.xyz;
    const drift = mx_noise_float(dir.mul(1.7).add(vec3(0, this.t.mul(0.09), this.t.mul(0.05))));
    // Baile: cada latitud es una banda (graves abajo, agudos arriba). La mitad del manto se vuelve el perfil del
    // espectro: cada anillo de latitud se abre según el volumen de su banda (un ecualizador con forma de jarrón que late).
    const band = this.bands.element(int(dir.y.mul(0.5).add(0.5).mul(15.99))) as unknown as N1;
    const eq = this.g.dance.mul(step(B.z, 0.55));
    const radiusFree = A.w.mul(add(1, drift.mul(add(0.05, this.u.turbulence.mul(0.25), this.u.mid.mul(0.12))), this.u.breath.mul(0.03), this.u.voice.mul(0.05), this.u.bass.mul(0.025), this.g.kick.mul(B.x.mul(0.16)),
      this.g.dance.mul(band).mul(B.x).mul(0.12)));
    // Las del ecualizador van a un radio fijo por banda (perfil nítido), con un hilo de grosor.
    const radius = mix(radiusFree, float(0.4).add(band.mul(0.72)).add(B.x.sub(0.5).mul(0.025)), eq);
    const pos = this.arrive(this.shaped(dir.mul(radius), dir, B, 1.38), dir.mul(add(2.5, B.x.mul(3))), B.y, dir);
    const tw = sin(this.t.mul(add(0.8, B.z.mul(2))).add(B.w.mul(30))).mul(0.35).add(0.65);
    const tint = mix(this.accent(), color(PALETTE.iceWhite), 0.45)
      .mul(add(0.45, drift.mul(0.5).add(0.5).mul(0.5), this.u.mid.mul(0.45), this.sceneWave(dir).mul(this.u.scene).mul(1.4)))
      .mul(tw).mul(this.u.glow.mul(0.7).add(0.4)).mul(this.u.build);
    // Ecualizador: color por frecuencia (graves violeta → agudos cian hielo) y brillo con el volumen de su banda.
    const eqCol = mix(color('#8A5CFF'), color('#9FF6FF'), dir.y.mul(0.5).add(0.5)).mul(band.mul(3.2).add(0.25)).mul(this.u.build);
    const tintEq = mix(tint, eqCol, eq);
    this.push(n, this.material(pos, add(1.8, B.z.mul(1.6)).add(eq.mul(0.8)), tintEq), new THREE.Vector3(-0.2, 1, 0.3), -0.045);
  }

  private addOrbit(n: number, radius: number, width: number, tiltX: number, tiltZ: number, rate: number, seed: number): void {
    const r = rng(seed);
    const a = new Float32Array(n * 4); // ángulo, desvío radial, desvío vertical, brillo
    const b = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      // Densidad desigual a lo largo de la órbita: grumos que hacen visible el giro.
      let ang = r() * Math.PI * 2;
      if (r() < 0.35) ang = Math.floor(r() * 6) * (Math.PI / 3) + (r() - 0.5) * 0.35;
      const g = () => (r() + r() + r() - 1.5) / 1.5; // ~gaussiana
      a.set([ang, g() * width, g() * width * 0.6, r()], i * 4);
      b.set([r(), r(), r(), r()], i * 4);
    }
    const A = attr4(a);
    const B = attr4(b);
    const phase: U = uniform(0);
    // Las partículas interiores de la banda giran un poco más rápido: la banda "fluye".
    const ang = A.x.add(phase.mul(add(1, A.y.mul(8))));
    const rr = float(radius).add(A.y).mul(add(1, this.u.breath.mul(0.02)));
    const target = vec3(cos(ang).mul(rr), sin(ang).mul(rr), A.z);
    const scatter = vec3(cos(ang).mul(rr.mul(2.6)), sin(ang).mul(rr.mul(2.6)), A.z.add(B.x.sub(0.5)));
    const pos = this.arrive(target, scatter, B.y.mul(0.6).add(0.4));
    const tw = sin(this.t.mul(add(1, B.z.mul(2.5))).add(B.w.mul(50))).mul(0.3).add(0.7);
    const tint = mix(this.accent(), color(PALETTE.cyan), 0.4)
      .mul(add(0.38, A.w.mul(0.5), this.u.high.mul(B.x.mul(1.1)))).mul(sub(1, this.g.morph.mul(0.55)))
      .mul(tw).mul(this.u.glow.mul(0.6).add(0.5)).mul(this.u.build);
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(tiltX, 0, tiltZ));
    this.push(n, this.material(pos, add(1.9, B.z.mul(1.8)), tint), new THREE.Vector3(0, 0, 1), 0, { phase, orbitRate: rate, baseQuat: q });
  }

  private addDust(n: number): void {
    const r = rng(43);
    const a = new Float32Array(n * 4);
    const b = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      const [x, y, z] = sphereDir(r);
      a.set([x, y, z, 1.08 + Math.pow(r(), 1.6) * 0.9], i * 4);
      b.set([r(), r(), r(), r()], i * 4);
    }
    const A = attr4(a);
    const B = attr4(b);
    const dir = A.xyz;
    const sway = mx_noise_float(dir.mul(1.3).add(vec3(this.t.mul(0.04), 0, 0))).mul(0.06);
    const pos = this.arrive(dir.mul(A.w.add(sway)), dir.mul(A.w.mul(2.2)), B.y);
    const fade = smoothstep(1.98, 1.1, A.w); // se apaga hacia afuera
    const tw = sin(this.t.mul(add(0.5, B.z)).add(B.w.mul(60))).mul(0.4).add(0.6);
    const tint = mix(color(PALETTE.electricBlue), color(PALETTE.cyan), B.x).mul(add(0.16, this.u.high.mul(B.z).mul(0.5))).mul(fade).mul(tw).mul(this.u.glow.mul(0.5).add(0.5)).mul(this.u.build);
    this.push(n, this.material(pos, add(1.2, B.z.mul(1.5)), tint), new THREE.Vector3(0.1, 1, -0.2), 0.015);
  }

  get count(): number {
    return this.layers.reduce((s, l) => s + l.sprite.count, 0);
  }

  /**
   * @param dt segundos desde el cuadro anterior
   * @param activity 0..1 cuánto se aceleran las órbitas (partículas + turbulencia)
   * @param ringAlign 0..1 las órbitas se enderezan hacia el usuario al escuchar
   */
  update(t: number, dt: number, activity: number, ringAlign: number, radiusPx: number): void {
    this.t.value = t;
    this.pxToLocal.value = radiusPx > 0 ? 1 / radiusPx : 0;
    this.density.value = Math.min(1, Math.max(0.35, Math.pow(radiusPx / 420, 0.9)));
    const q = new THREE.Quaternion();
    const facing = new THREE.Quaternion();
    for (const l of this.layers) {
      if (l.phase && l.orbitRate !== undefined) {
        l.phase.value += dt * l.orbitRate * (1 + activity * 3.2);
        // Al escuchar las órbitas se alinean de frente (anillos concéntricos mirando al usuario).
        l.sprite.quaternion.copy(l.baseQuat).slerp(facing, ringAlign * 0.85);
      } else {
        l.angle += dt * l.spinRate * (1 + activity * 1.5);
        q.setFromAxisAngle(l.spinAxis, l.angle);
        l.sprite.quaternion.copy(l.baseQuat).multiply(q);
        // Las formas se arman de frente: mientras dura el morph, la capa deja de girar sobre sí misma.
        if (this.g.morph.value > 0.001) l.sprite.quaternion.slerp(this.identity, Math.min(1, this.g.morph.value * 1.2));
      }
    }
  }

  dispose(): void {
    for (const l of this.layers) (l.sprite.material as THREE.Material).dispose();
  }
}

/** 0..1 cuánto de la piel del corazón es una partícula (las de piel laten más con los graves). */
function skin0(w: N1): N1 {
  return smoothstep(0.26, 0.31, w);
}
