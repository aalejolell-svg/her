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
  add, clamp, color, cos, float, Fn, instancedBufferAttribute, length, mix, mx_noise_float, pow, sin, smoothstep, sub, uniform, uv, vec3, vec4,
} from 'three/tsl';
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

  constructor(private readonly u: ParticleUniforms, opts: ParticleCoreOptions = {}) {
    const k = opts.density ?? 1;
    this.addHeart(Math.round(26000 * k));
    this.addMantle(Math.round(22000 * k));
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
      return vec4(tint.mul(add(disc, hot)).mul(this.density), 1);
    })();
    return m;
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
  private arrive(target: N3, scatter: N3, delay: N1) {
    const k = smoothstep(0, 1, clamp(this.u.build.mul(1.6).sub(delay.mul(0.6)), 0, 1));
    return mix(scatter, target, k);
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
    const radius = A.w.mul(add(1, this.u.breath.mul(0.05), band.mul(0.035), wave.mul(this.u.voice).mul(0.12), flow.sub(0.5).mul(this.u.turbulence).mul(0.18), this.u.bass.mul(add(0.05, skin0(A.w).mul(0.04)))));
    const target = dir.mul(radius);
    const scatter = dir.mul(add(2.2, B.x.mul(2.5)));
    const pos = this.arrive(target, scatter, B.y);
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
    const radius = A.w.mul(add(1, drift.mul(add(0.05, this.u.turbulence.mul(0.25), this.u.mid.mul(0.12))), this.u.breath.mul(0.03), this.u.voice.mul(0.05), this.u.bass.mul(0.025)));
    const pos = this.arrive(dir.mul(radius), dir.mul(add(2.5, B.x.mul(3))), B.y);
    const tw = sin(this.t.mul(add(0.8, B.z.mul(2))).add(B.w.mul(30))).mul(0.35).add(0.65);
    const tint = mix(this.accent(), color(PALETTE.iceWhite), 0.45)
      .mul(add(0.45, drift.mul(0.5).add(0.5).mul(0.5), this.u.mid.mul(0.45), this.sceneWave(dir).mul(this.u.scene).mul(1.4)))
      .mul(tw).mul(this.u.glow.mul(0.7).add(0.4)).mul(this.u.build);
    this.push(n, this.material(pos, add(1.8, B.z.mul(1.6)), tint), new THREE.Vector3(-0.2, 1, 0.3), -0.045);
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
      .mul(add(0.38, A.w.mul(0.5), this.u.high.mul(B.x.mul(1.1))))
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
