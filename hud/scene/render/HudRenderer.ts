/**
 * Renderizador de UNA ventana de monitor.
 *
 * Todas las ventanas comparten la misma escena lógica (mismo mundo, mismos
 * eventos) y una cámara virtual común; cada una dibuja solo su porción con
 * `setViewOffset`. Dibuja a la frecuencia de su propio monitor (requestAnimationFrame
 * de su ventana) y baja el ritmo en reposo para no consumir GPU sin motivo.
 */
import * as THREE from 'three/webgpu';
import { pass, vec4, max, Fn, clamp } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { CoreVisual } from './CoreVisual';
import { Hologram } from './Hologram';
import { coreGesture } from '../state/coreGesture';
import { AmbientLayer } from './AmbientLayer';
import { cameraDistance, displayById, type WorldLayout } from '../world/layout';
import type { HudFrame } from '../director/HudDirector';
import type { Intensity } from '../state/coreParams';

export interface HudRendererOptions {
  canvas: HTMLCanvasElement;
  /** Monitor que dibuja esta ventana. */
  displayId: string;
  /** Forzar WebGL 2 (pruebas o equipos sin WebGPU). */
  forceWebGL?: boolean;
  /** Escala de píxeles; por defecto el factor de escala del monitor. */
  pixelRatio?: number;
  /** Tamaño CSS del lienzo (si difiere del tamaño DIP del monitor, p. ej. en el simulador de desarrollo). */
  cssSize?: { width: number; height: number };
}

const FOV = 30;

/** Tope de cuadros por segundo según intensidad y actividad (0 = sin tope: frecuencia del monitor). */
export function fpsCap(intensity: Intensity, idle: boolean): number {
  if (intensity === 'minimal') return idle ? 15 : 30;
  if (idle) return 30;
  return 0;
}

export class HudRenderer {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(FOV, 16 / 9, 10, 100000);
  readonly core = new CoreVisual();
  readonly ambient = new AmbientLayer();
  /** MOTOR 2: hologramas (encima del núcleo, mismo centro). */
  readonly holo = new Hologram();
  private pipeline: THREE.RenderPipeline | null = null;
  private layout: WorldLayout | null = null;
  private lastRenderAt = -Infinity;
  private bloomNode: ReturnType<typeof bloom> | null = null;
  backend: 'webgpu' | 'webgl2' = 'webgl2';
  /** Estadística simple de cuadros para el panel de diagnóstico. */
  readonly stats = { frames: 0, lastMs: 0, avgMs: 0 };

  private constructor(
    readonly renderer: THREE.WebGPURenderer,
    private readonly opts: HudRendererOptions,
  ) {
    this.scene.add(this.ambient.root, this.core.root, this.holo.root);
  }

  static async create(opts: HudRendererOptions): Promise<HudRenderer> {
    const renderer = new THREE.WebGPURenderer({ canvas: opts.canvas, alpha: true, antialias: true, forceWebGL: opts.forceWebGL ?? false });
    renderer.setClearColor(0x000000, 0);
    await renderer.init();
    const hr = new HudRenderer(renderer, opts);
    const backend = (renderer as unknown as { backend: { isWebGPUBackend?: boolean } }).backend;
    hr.backend = backend.isWebGPUBackend ? 'webgpu' : 'webgl2';
    hr.buildPipeline();
    return hr;
  }

  private buildPipeline(): void {
    const scenePass = pass(this.scene, this.camera);
    const sceneColor = scenePass.getTextureNode('output');
    const b = bloom(sceneColor, 1.15, 0.55, 0.12);
    this.bloomNode = b;
    // Todo el HUD es emisivo (luz sobre el escritorio): el alfa sale de la luminancia.
    // Lo oscuro queda transparente y el escritorio del usuario se ve detrás; el color
    // ya está premultiplicado porque la luz se suma. La oscuridad de la apertura es un
    // velo aparte (capa DOM), no parte de esta imagen.
    const out = Fn(() => {
      const rgb = sceneColor.rgb.add(b.rgb);
      const a = clamp(max(rgb.r, max(rgb.g, rgb.b)).mul(1.15), 0, 1);
      return vec4(rgb, a);
    })();
    this.pipeline = new THREE.RenderPipeline(this.renderer);
    this.pipeline.outputNode = out;
  }

  setLayout(layout: WorldLayout): void {
    this.layout = layout;
    const view = displayById(layout, this.opts.displayId);
    if (!view) throw new Error(`monitor ${this.opts.displayId} no está en el layout`);
    const { width: W, height: H } = layout.bounds;
    const D = cameraDistance(layout, FOV);
    this.camera.fov = FOV;
    this.camera.aspect = W / H;
    this.camera.near = D * 0.05;
    this.camera.far = D * 4;
    this.camera.position.set(0, 0, D);
    this.camera.lookAt(0, 0, 0);
    this.camera.setViewOffset(W, H, view.viewOffset.x, view.viewOffset.y, view.viewOffset.width, view.viewOffset.height);
    this.camera.updateProjectionMatrix();
    const css = this.opts.cssSize ?? view.dipSize;
    this.renderer.setPixelRatio(this.opts.pixelRatio ?? view.info.scaleFactor);
    this.renderer.setSize(css.width, css.height, true);
    this.ambient.setLayout(layout);
  }

  /** Dibuja si corresponde según el tope de fps. Devuelve true si dibujó. */
  render(frame: HudFrame): boolean {
    if (!this.layout || !this.pipeline) return false;
    const idle = frame.activity === 'idle' && frame.boot.finished;
    // Mientras el núcleo se transforma o hay un holograma, sin tope: las animaciones van a 60 fps o más.
    const cap = this.holo.root.visible || coreGesture.busy ? 0 : fpsCap(frame.intensity, idle);
    if (cap > 0 && frame.now - this.lastRenderAt < 1000 / cap - 1) return false;
    const t0 = performance.now();
    this.lastRenderAt = frame.now;
    this.core.update(frame);
    this.holo.update(frame.now, frame.core, this.camera, this.renderer.domElement);
    this.ambient.update(frame);
    if (this.bloomNode) {
      // El bloom es parte de la intensidad: discreto en lo cotidiano, pleno en lo cinematográfico.
      const k = frame.intensity === 'full' ? 1.3 : frame.intensity === 'everyday' ? 0.95 : 0.5;
      this.bloomNode.strength.value = k;
    }
    this.pipeline.render();
    const ms = performance.now() - t0;
    this.stats.frames += 1;
    this.stats.lastMs = ms;
    this.stats.avgMs = this.stats.avgMs === 0 ? ms : this.stats.avgMs * 0.95 + ms * 0.05;
    return true;
  }

  dispose(): void {
    this.core.dispose();
    this.renderer.dispose();
  }
}
