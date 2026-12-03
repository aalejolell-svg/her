/**
 * Núcleo de JARVIS: mecanismo de tres capas (alternativa B, confirmada).
 *
 *   1. Corazón de energía: chispa interior blanca, plasma con ruido animado,
 *      borde fresnel, onda de voz tridimensional y halo volumétrico.
 *   2. Mecanismo: retícula geodésica, tres anillos con marcas de medición y un
 *      anillo exterior de actividad con un segmento por tarea/agente REAL.
 *   3. Cáscara: 20 placas geodésicas con contorno luminoso que se abren y
 *      separan; son el origen visual de los paneles.
 *   + Partículas en órbita y halo.
 *
 * Unidades locales: radio exterior ≈ 1. El grupo se escala al diámetro en px.
 * No decide estados: recibe `HudFrame` del director y persigue sus parámetros.
 */
import * as THREE from 'three/webgpu';
import {
  abs, add, color, dot, float, Fn, mix, mx_noise_float, normalLocal, normalView, positionLocal, positionViewDirection,
  pow, sin, smoothstep, time, uniform, uv, vec3, length, clamp, sub,
} from 'three/tsl';
import { PALETTE } from '../identity/palette';
import { ParticleCore } from './ParticleCore';
import type { HudFrame } from '../director/HudDirector';
import { coreGesture } from '../state/coreGesture';

const SPARK = [new THREE.Color('#FFC24A'), new THREE.Color('#7FF3FF'), new THREE.Color('#6BFFA8')];

const SEGMENTS_MAX = 12;

type U<_T = number> = THREE.UniformNode<"float", number>;

interface Uniforms {
  glow: U<number>;
  turbulence: U<number>;
  voice: U<number>;
  breath: U<number>;
  violet: U<number>;
  alert: U<number>;
  flash: U<number>;
  build: U<number>;
  bass: U<number>;
  mid: U<number>;
  high: U<number>;
  warm: U<number>;
  night: U<number>;
  scene: U<number>;
}

const col = (hex: string) => new THREE.Color(hex);

export class CoreVisual {
  readonly root = new THREE.Group();
  private readonly u: Uniforms;
  private readonly lattice: THREE.LineSegments;
  private readonly rings: { pivot: THREE.Group; spin: THREE.Group; restTilt: THREE.Euler; material: THREE.LineBasicNodeMaterial | THREE.MeshBasicNodeMaterial }[] = [];
  private readonly segments: THREE.Mesh[] = [];
  private readonly segmentOn: U<number>[] = [];
  private readonly plates: { group: THREE.Group; normal: THREE.Vector3; seed: number }[] = [];
  private readonly plateMats: (THREE.LineBasicNodeMaterial | THREE.MeshBasicNodeMaterial)[] = [];
  readonly particleCore: ParticleCore;
  private readonly heartGroup = new THREE.Group();
  private readonly halo: THREE.Mesh;
  private ringAngles = [0, 0, 0];
  private latticeAngle = 0;
  private lastNow: number | null = null;

  constructor(opts: { density?: number } = {}) {
    this.u = {
      glow: uniform(0.5),
      turbulence: uniform(0.05),
      voice: uniform(0),
      breath: uniform(0),
      violet: uniform(0),
      alert: uniform(0),
      flash: uniform(0),
      build: uniform(1),
      bass: uniform(0),
      mid: uniform(0),
      high: uniform(0),
      warm: uniform(0),
      night: uniform(0),
      scene: uniform(0),
    };
    const accent = this.accentNode();

    // ── 1. Corazón ───────────────────────────────────────────────────────────
    this.root.add(this.heartGroup);

    // Chispa interior: blanco hielo, muy intensa (alimenta el bloom).
    const sparkMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    sparkMat.colorNode = Fn(() => {
      const fres = pow(sub(1, abs(dot(normalView, positionViewDirection))), 1.5);
      const core = mix(color(PALETTE.iceWhite), color(PALETTE.cyan), fres);
      return core.mul(add(float(0.9), this.u.voice.mul(1.6), this.u.flash.mul(2.5)).mul(this.u.glow).mul(this.u.build));
    })();
    this.heartGroup.add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 4), sparkMat));

    // Plasma con onda de voz.
    const plasmaMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const voiceWave = Fn(() => {
      const p = positionLocal;
      // Ondas viajando sobre la superficie; amplitud = voz real.
      const w1 = sin(p.y.mul(54).sub(time.mul(9)));
      const w2 = sin(p.x.mul(39).add(p.z.mul(33)).add(time.mul(6.5)));
      const n = mx_noise_float(p.mul(9.6).add(vec3(0, time.mul(0.7), 0)));
      return w1.mul(0.55).add(w2.mul(0.45)).mul(this.u.voice).mul(0.035).add(n.mul(this.u.turbulence).mul(0.015)).add(this.u.breath.mul(0.012));
    });
    plasmaMat.positionNode = positionLocal.add(normalLocal.mul(voiceWave()));
    plasmaMat.colorNode = Fn(() => {
      const fres = pow(sub(1, abs(dot(normalView, positionViewDirection))), 2.2);
      const flow = mx_noise_float(positionLocal.mul(13.5).add(vec3(time.mul(0.35), time.mul(-0.5), time.mul(0.25)))).mul(0.5).add(0.5);
      const veins = smoothstep(0.45, 0.5, flow).sub(smoothstep(0.5, 0.55, flow)); // filamentos de energía
      const base = mix(mix(color(PALETTE.iceWhite), accent, 0.35), color(PALETTE.cyan), fres);
      // Centro más oscuro y borde brillante = esfera con volumen; los filamentos dan vida interna.
      const energy = pow(fres, 2.4).mul(1.6).add(float(0.12)).add(veins.mul(add(0.7, this.u.turbulence.mul(1.4)))).add(flow.mul(flow).mul(0.1));
      return base.mul(energy).mul(this.u.glow).mul(add(1, this.u.voice.mul(1.2), this.u.flash.mul(1.5))).mul(this.u.build);
    })();
    this.heartGroup.add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.115, 6), plasmaMat));

    // Halo volumétrico: billboard con caída radial suave (da volumen aun sin bloom).
    const haloMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    haloMat.colorNode = Fn(() => {
      const d = length(uv().sub(0.5)).mul(2);
      const fall = pow(clamp(sub(1, d), 0, 1), 3.2);
      return mix(accent, color(PALETTE.cyan), 0.35).mul(fall).mul(this.u.glow).mul(add(0.45, this.u.voice.mul(0.5), this.u.flash)).mul(this.u.build);
    })();
    this.halo = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), haloMat);
    this.halo.renderOrder = -1;
    this.root.add(this.halo);

    // ── 2. Mecanismo ─────────────────────────────────────────────────────────
    // Retícula geodésica (estructura geométrica reconocible).
    const latticeMat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    latticeMat.colorNode = color(PALETTE.cyan).mul(0.22).mul(this.u.glow.mul(0.6).add(0.4)).mul(this.u.build);
    this.lattice = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(0.47, 1)), latticeMat);
    // La retícula queda fuera del cuerpo de partículas: solo aparece al ejecutar (ver update).
    this.root.add(this.lattice);

    // Tres anillos con marcas; inclinaciones de reposo distintas = silueta reconocible.
    const ringDefs = [
      { r: 0.62, tube: 0.006, ticks: 72, tickLen: 0.03, tilt: new THREE.Euler(1.15, 0.25, 0), gap: 0 },
      { r: 0.71, tube: 0.004, ticks: 120, tickLen: 0.018, tilt: new THREE.Euler(-0.9, 0.55, 0.3), gap: Math.PI / 5 },
      { r: 0.8, tube: 0.0035, ticks: 36, tickLen: 0.05, tilt: new THREE.Euler(0.2, -0.95, 0.4), gap: Math.PI / 9 },
    ];
    for (const d of ringDefs) {
      const pivot = new THREE.Group();
      const spin = new THREE.Group();
      pivot.rotation.copy(d.tilt);
      pivot.add(spin);
      const mat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
      mat.colorNode = color(PALETTE.cyan).mul(add(0.05, this.u.glow.mul(0.08))).mul(this.u.build);
      spin.add(new THREE.Mesh(new THREE.TorusGeometry(d.r, d.tube * 0.3, 4, 384, Math.PI * 2 - d.gap), mat));
      const tickMat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
      tickMat.colorNode = color(PALETTE.iceWhite).mul(0.12).mul(this.u.glow.mul(0.7).add(0.3)).mul(this.u.build);
      spin.add(new THREE.LineSegments(tickGeometry(d.r, d.ticks, d.tickLen, d.gap), tickMat));
      this.root.add(pivot);
      this.rings.push({ pivot, spin, restTilt: d.tilt.clone(), material: mat });
    }

    // Anillo exterior de actividad: un segmento por tarea o agente real.
    const segArc = (Math.PI * 2) / SEGMENTS_MAX;
    for (let i = 0; i < SEGMENTS_MAX; i++) {
      const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
      const on = uniform(0);
      const pulse = sin(time.mul(3).add(i * 0.7)).mul(0.25).add(0.75);
      m.colorNode = mix(color(PALETTE.deepBlue).mul(1.6), color(PALETTE.electricBlue).mul(pulse.mul(2.4)), on).mul(this.u.build);
      this.segmentOn.push(on);
      const mesh = new THREE.Mesh(new THREE.TorusGeometry(1.14, 0.007, 4, 48, segArc * 0.8), m);
      mesh.rotation.z = Math.PI / 2 - i * segArc - segArc * 0.89;
      this.root.add(mesh);
      this.segments.push(mesh);
    }

    // ── 3. Cáscara de placas ────────────────────────────────────────────────
    const ico = new THREE.IcosahedronGeometry(0.52, 0); // ya no indexada: 3 vértices por cara
    const pos = ico.getAttribute('position');
    for (let f = 0; f < pos.count; f += 3) {
      const a = new THREE.Vector3().fromBufferAttribute(pos, f);
      const b = new THREE.Vector3().fromBufferAttribute(pos, f + 1);
      const c = new THREE.Vector3().fromBufferAttribute(pos, f + 2);
      const centroid = a.clone().add(b).add(c).divideScalar(3);
      const shrink = (v: THREE.Vector3) => v.clone().sub(centroid).multiplyScalar(0.86);
      const pa = shrink(a);
      const pb = shrink(b);
      const pc = shrink(c);
      const group = new THREE.Group();
      group.position.copy(centroid);
      const fillGeo = new THREE.BufferGeometry().setFromPoints([pa, pb, pc]);
      fillGeo.computeVertexNormals();
      const fillMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
      // Placa de vidrio energético: más luminosa en el borde de la silueta (da volumen).
      fillMat.colorNode = Fn(() => {
        const fres = pow(sub(1, abs(dot(normalView, positionViewDirection))), 1.8);
        return mix(color(PALETTE.deepBlue), color(PALETTE.electricBlue), add(0.15, fres.mul(0.6))).mul(add(0.12, fres.mul(0.45))).mul(this.u.build);
      })();
      const edgeMat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
      edgeMat.colorNode = mix(color(PALETTE.cyan), color(PALETTE.iceWhite), 0.35).mul(add(0.1, this.u.glow.mul(0.2))).mul(this.u.build);
      const innerMat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
      innerMat.colorNode = color(PALETTE.cyan).mul(add(0.03, this.u.glow.mul(0.07))).mul(this.u.build);
      group.add(new THREE.Mesh(fillGeo, fillMat));
      // Contorno con trazo interior tenue (detalle de precisión).
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([pa, pb, pc, pa]), edgeMat));
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([pa, pb, pc, pa].map((v) => v.clone().multiplyScalar(0.8))), innerMat));
      this.plateMats.push(innerMat);
      this.root.add(group);
      this.plates.push({ group, normal: centroid.clone().normalize(), seed: f / 3 });
      this.plateMats.push(fillMat, edgeMat);
    }

    // ── Cuerpo de partículas (GPU) ─────────────────────────────────────────
    this.particleCore = new ParticleCore(this.u, { density: opts.density ?? 1 });
    this.root.add(this.particleCore.root);
  }

  /** Color de acento: azul eléctrico → violeta (confirmación) → ámbar (error real). */
  private accentNode() {
    const base = color(PALETTE.electricBlue);
    const withViolet = mix(base, color(PALETTE.violetAccent), this.u.violet);
    return mix(withViolet, color(PALETTE.alertAmber), this.u.alert.mul(0.85));
  }

  update(frame: HudFrame): void {
    const dt = this.lastNow === null ? 0 : Math.min(0.1, (frame.now - this.lastNow) / 1000);
    this.lastNow = frame.now;
    const p = frame.params;
    const t = frame.now / 1000;

    // MOTOR 1: lenguaje corporal (forma, cara, destello, mirada, sueño, alerta, armado, baile).
    const g = coreGesture.update(dt, frame.now, frame.activity, frame.music.bass + frame.music.mid * 0.3);
    const G = this.particleCore.g;
    G.wRing.value = g.ring; G.wColumn.value = g.column; G.wWheel.value = g.wheel; G.wPulse.value = g.pulse;
    G.morph.value = Math.min(1, g.ring + g.column + g.wheel + g.pulse);
    G.red.value = g.red; G.sleep.value = g.sleep; G.pieces.value = g.pieces; G.kick.value = g.kick * g.dance; G.dance.value = g.dance;
    const arr = this.particleCore.bands.array as number[];
    for (let i = 0; i < 16; i++) arr[i] = g.bands[i]!; G.spark.value = g.spark;
    G.sparkCol.value.copy(SPARK[g.sparkHue] ?? SPARK[0]!);
    const f = g.face;
    G.faceOn.value = f.on; G.eyeOpen.value = Math.max(0.03, f.open * f.blink); G.eyeSmile.value = f.smile; G.eyeSad.value = f.sad;
    G.eyeSize.value = f.size; G.mouthCurve.value = f.curve; G.mouthOpen.value = f.mouthOpen; G.mouthWidth.value = f.width;
    G.faceTilt.value = f.tilt; G.lookX.value = f.lookX; G.lookY.value = f.lookY;

    // Dormida: respira lento y hondo (≈7 por minuto).
    const sleepBreath = Math.sin(t * Math.PI * 2 * 0.12) * 0.9;
    const awakeBreath = p.breathHz > 0 ? Math.sin(t * Math.PI * 2 * p.breathHz) * p.breathDepth : 0;
    const breath = awakeBreath + (sleepBreath - awakeBreath) * g.sleep;
    this.u.glow.value = p.heartGlow * (1 + breath * 0.35) * (1 - frame.tone.night * 0.18) * (1 - f.on * 0.38) * (1 - g.sleep * 0.35) * (1 + g.red * 0.35) * (1 - g.holo * 0.45);
    this.u.warm.value = frame.tone.warm;
    this.u.night.value = frame.tone.night;
    this.u.scene.value = frame.scene;
    this.u.turbulence.value = p.turbulence;
    this.u.voice.value = frame.voiceLevel * p.voiceCoupling;
    const boost = 1 + g.dance * 0.9; // bailando, la música mueve más
    this.u.bass.value = Math.min(1.4, frame.music.bass * boost);
    this.u.mid.value = Math.min(1.4, frame.music.mid * boost);
    this.u.high.value = Math.min(1.4, frame.music.high * boost);
    this.u.breath.value = breath;
    this.u.violet.value = p.violet;
    this.u.alert.value = p.alert * (1 - g.red);
    this.u.flash.value = p.flash * Math.max(0, Math.sin(Math.min(1, (frame.now % 900) / 900) * Math.PI));
    this.u.build.value = g.build ?? Math.min(1, frame.coreBuild * 1.25);

    // Posición y escala en el mundo.
    // Mira hacia donde pasa algo: se corre un poco y gira hacia ese lado. Dormida: se achica.
    const shake = g.red > 0.05 ? Math.sin(t * 61) * g.red * frame.core.diameter * 0.004 : 0;
    this.root.position.set(frame.core.x + g.look.x * frame.core.diameter * 0.06 + shake, frame.core.y + g.look.y * frame.core.diameter * 0.04, 0);
    this.root.rotation.set(-g.look.y * 0.28, g.look.x * 0.4, 0);
    this.root.scale.setScalar((frame.core.diameter / 2) * (1 - g.sleep * 0.42 + breath * g.sleep * 0.03) * (1 - g.holo * 0.72));
    this.root.visible = frame.core.diameter > 0;

    // Construcción progresiva (apertura): cada capa aparece en su tramo.
    const b = frame.coreBuild;
    const stage = (a: number, z: number) => smooth01((b - a) / (z - a));
    this.lattice.scale.setScalar((0.6 + 0.4 * stage(0, 0.3)) * 1.45);
    this.lattice.visible = false;
    this.latticeAngle += dt * (0.05 + p.turbulence * 0.4);
    this.lattice.rotation.set(this.latticeAngle * 0.6, this.latticeAngle, 0);

    // Anillos: giro + alineación hacia el usuario (escucha).
    this.rings.forEach((r, i) => {
      this.ringAngles[i]! += dt * p.ringSpeeds[i]!;
      r.spin.rotation.z = this.ringAngles[i]!;
      const align = p.ringAlign;
      r.pivot.rotation.set(r.restTilt.x * (1 - align), r.restTilt.y * (1 - align), r.restTilt.z * (1 - align));
      r.pivot.scale.setScalar((0.2 + 0.8 * stage(0.15 + i * 0.1, 0.55 + i * 0.1)) * 1.3);
    });

    // Segmentos de actividad: encendidos = tareas/agentes reales.
    const active = Math.min(SEGMENTS_MAX, p.segments);
    this.segmentOn.forEach((u, i) => {
      const target = i < active ? 1 : 0;
      u.value += (target - u.value) * Math.min(1, dt * 8); // encendido suave, conteo exacto
    });
    this.segments.forEach((s) => s.scale.setScalar(0.85 + 0.15 * stage(0.5, 0.9)));

    // Placas: abiertas según estado; llegan desde afuera durante la construcción.
    const open = p.shellOpen;
    const arrive = stage(0.35, 0.85);
    this.plates.forEach((pl) => {
      const wobble = Math.sin(t * 1.3 + pl.seed * 1.7) * 0.012 * (0.3 + open);
      const out = 0.72 + open * (0.16 + 0.06 * Math.sin(pl.seed * 2.3)) + wobble + (1 - arrive) * (1.6 + (pl.seed % 5) * 0.3);
      pl.group.position.copy(pl.normal).multiplyScalar(out);
      pl.group.lookAt(pl.normal.clone().multiplyScalar(10));
      pl.group.rotateZ(open * 0.35 * Math.sin(pl.seed));
      // Las placas quedan reservadas para el nacimiento de paneles 3D; sobre el cuerpo
      // de partículas ensucian la silueta, así que no se muestran.
      pl.group.visible = false;
    });

    // Cuerpo de partículas: la GPU anima; acá solo tiempo, ritmo y alineación.
    const activity = Math.min(1, p.particleRate * 1.2 + p.turbulence);
    this.particleCore.update(t, dt, activity, p.ringAlign, frame.core.diameter / 2);

    // El halo mira siempre a la cámara (está en el plano del vidrio).
    this.halo.scale.setScalar(1 + this.u.voice.value * 0.15 + breath * 0.04 + frame.music.bass * 0.05);
  }

  dispose(): void {
    this.root.traverse((o) => {
      const m = o as THREE.Mesh;
      m.geometry?.dispose();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose();
    });
  }
}

function tickGeometry(r: number, count: number, len: number, gap: number): THREE.BufferGeometry {
  const pts: number[] = [];
  const span = Math.PI * 2 - gap;
  for (let i = 0; i < count; i++) {
    const a = (i / count) * span;
    const major = i % 6 === 0;
    const l = major ? len * 1.8 : len;
    pts.push(Math.cos(a) * r, Math.sin(a) * r, 0, Math.cos(a) * (r - l), Math.sin(a) * (r - l), 0);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  return g;
}

function smooth01(x: number): number {
  const c = Math.min(1, Math.max(0, x));
  return c * c * (3 - 2 * c);
}
