/**
 * Capa de ambiente de la apertura, a escala de TODO el escritorio (ambos monitores):
 *  (el velo de oscuridad inicial es una capa DOM debajo del lienzo: ver HudFrame.veil),
 *  - señales: puntos de energía dispersos que derivan hacia el núcleo,
 *  - conexión: haces que se trazan de un monitor al otro con cabeza brillante.
 *
 * Fuera de la apertura no dibuja nada: en el uso diario el escritorio se ve limpio.
 */
import * as THREE from 'three/webgpu';
import { add, color, float, Fn, mix, positionLocal, pow, smoothstep, sub, time, uniform, abs, sin, clamp } from 'three/tsl';
import { PALETTE } from '../identity/palette';
import type { HudFrame } from '../director/HudDirector';
import type { WorldLayout } from '../world/layout';

const SIGNALS = 700;
const BEAMS = 7;

export class AmbientLayer {
  readonly root = new THREE.Group();
  private beams: THREE.LineSegments | null = null;
  private signals: THREE.Points | null = null;
  private signalSeeds = new Float32Array(SIGNALS * 3);
  private signalPos = new Float32Array(SIGNALS * 3);
  private readonly uLink = uniform(0);
  private readonly uSignals = uniform(0);
  private readonly uMinX = uniform(0);
  private readonly uWidth = uniform(1);
  private layout: WorldLayout | null = null;

  setLayout(layout: WorldLayout): void {
    this.layout = layout;
    this.root.clear();
    const { width: W, height: H } = layout.bounds;
    this.uMinX.value = -W / 2;
    this.uWidth.value = W;

    // Haces de conexión que cruzan todo el ancho: se dibujan de izquierda a derecha.
    const pts: number[] = [];
    for (let i = 0; i < BEAMS; i++) {
      const y = (i - (BEAMS - 1) / 2) * (H / (BEAMS + 3)) * (1 + 0.15 * Math.sin(i * 2.1));
      const segs = 160;
      for (let s = 0; s < segs; s++) {
        const x0 = -W / 2 + (s / segs) * W;
        const x1 = -W / 2 + ((s + 1) / segs) * W;
        // leve curvatura hacia el centro (convergen en el núcleo)
        const bend = (x: number) => y * (0.55 + 0.45 * (Math.abs(x) / (W / 2)) ** 1.5);
        pts.push(x0, bend(x0), -50, x1, bend(x1), -50);
      }
    }
    const beamGeo = new THREE.BufferGeometry();
    beamGeo.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    const beamMat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    beamMat.colorNode = Fn(() => {
      const xn = positionLocal.x.sub(this.uMinX).div(this.uWidth); // 0..1 a lo ancho del escritorio
      const head = this.uLink;
      const drawn = smoothstep(head, head.sub(0.02), xn); // 1 detrás de la cabeza
      const glowHead = pow(clamp(sub(1, abs(xn.sub(head)).mul(25)), 0, 1), 2).mul(3);
      const shimmer = sin(xn.mul(80).sub(time.mul(6))).mul(0.15).add(0.85);
      const fade = smoothstep(1.0, 0.85, head); // al completar se desvanece suave
      return mix(color(PALETTE.electricBlue), color(PALETTE.cyan), 0.5).mul(add(drawn.mul(0.5).mul(shimmer), glowHead)).mul(add(fade, float(0.15)));
    })();
    this.beams = new THREE.LineSegments(beamGeo, beamMat);
    this.root.add(this.beams);

    // Señales: puntos dispersos en todo el escritorio.
    for (let i = 0; i < SIGNALS; i++) {
      this.signalSeeds[i * 3] = (Math.random() - 0.5) * W;
      this.signalSeeds[i * 3 + 1] = (Math.random() - 0.5) * H;
      this.signalSeeds[i * 3 + 2] = Math.random();
    }
    const sGeo = new THREE.BufferGeometry();
    sGeo.setAttribute('position', new THREE.BufferAttribute(this.signalPos, 3));
    const sMat = new THREE.PointsNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: false });
    sMat.colorNode = color(PALETTE.cyan).mul(this.uSignals.mul(1.4));
    sMat.sizeNode = float(2.0);
    this.signals = new THREE.Points(sGeo, sMat);
    this.root.add(this.signals);
  }

  update(frame: HudFrame): void {
    if (!this.layout) return;
    const ids = frame.boot.beats.map((b) => b.id);
    const idx = frame.boot.index;
    const finished = frame.boot.finished;
    const signalsOn = !finished && idx >= ids.indexOf('signals') && idx <= ids.indexOf('core');
    const target = signalsOn ? 1 : 0;
    this.uSignals.value += (target - this.uSignals.value) * 0.08;
    this.uLink.value = frame.link;
    this.root.visible = !finished || this.uSignals.value > 0.01;

    // Las señales derivan lentamente hacia el núcleo (convergencia).
    const pull = idx >= ids.indexOf('core') ? 0.35 + 0.65 * frame.boot.beatT : 0.08 * frame.boot.beatT;
    const t = frame.now / 1000;
    for (let i = 0; i < SIGNALS; i++) {
      const sx = this.signalSeeds[i * 3]!;
      const sy = this.signalSeeds[i * 3 + 1]!;
      const ph = this.signalSeeds[i * 3 + 2]!;
      const k = Math.min(1, pull * (0.6 + ph * 0.6));
      this.signalPos[i * 3] = sx + (frame.core.x - sx) * k + Math.sin(t * 0.7 + ph * 40) * 6;
      this.signalPos[i * 3 + 1] = sy + (frame.core.y - sy) * k + Math.cos(t * 0.6 + ph * 30) * 6;
      this.signalPos[i * 3 + 2] = -100;
    }
    if (this.signals) (this.signals.geometry.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
  }
}
