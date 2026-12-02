/**
 * Envolvente musical para el núcleo, a partir de `media.spectrum` (16 bandas reales 0..1
 * que manda el puente a ~20 Hz solo mientras suena algo).
 *
 * Reglas de honestidad: sin tramas recientes el núcleo no "baila"; la envolvente cae a cero.
 * Mientras JARVIS escucha o habla, la voz manda y la música queda de fondo.
 */
export interface MusicLevels {
  bass: number;
  mid: number;
  high: number;
}

export const SILENT: MusicLevels = Object.freeze({ bass: 0, mid: 0, high: 0 });

/** Tramas más viejas que esto se consideran silencio (el puente manda cada ~50 ms). */
export const SPECTRUM_STALE_MS = 400;

/** Reduce 16 bandas a graves / medios / agudos (promedio con un poco de pico). */
export function splitBands(bands: readonly number[]): MusicLevels {
  if (!bands.length) return SILENT;
  const n = bands.length;
  const zone = (a: number, b: number) => {
    const lo = Math.floor(a * n);
    const hi = Math.max(lo + 1, Math.floor(b * n));
    let sum = 0;
    let peak = 0;
    for (let i = lo; i < hi; i++) {
      const v = clamp01(bands[i] ?? 0);
      sum += v;
      if (v > peak) peak = v;
    }
    return clamp01((sum / (hi - lo)) * 0.6 + peak * 0.4);
  };
  return { bass: zone(0, 0.25), mid: zone(0.25, 0.625), high: zone(0.625, 1) };
}

export class MusicEnvelope {
  private target: MusicLevels = SILENT;
  private at = -Infinity;
  private level: MusicLevels = { ...SILENT };

  /** Trama nueva del espectro (`ts` del evento, ms). */
  spectrum(bands: readonly number[], ts: number): void {
    this.target = splitBands(bands);
    this.at = ts;
  }

  /** La música se pausó o se cortó: se apaga ya, sin esperar a que envejezca la trama. */
  stop(): void {
    this.target = SILENT;
  }

  /**
   * @param gain 0..1 cuánto deja reaccionar el estado (1 en reposo, bajo con voz, 0 si está apagado)
   */
  step(now: number, dt: number, gain: number): MusicLevels {
    const fresh = now - this.at <= SPECTRUM_STALE_MS;
    const g = clamp01(gain);
    const tgt = fresh ? this.target : SILENT;
    for (const k of ['bass', 'mid', 'high'] as const) {
      const want = tgt[k] * g;
      const cur = this.level[k];
      // Ataque rápido (golpe del bombo), caída más lenta (no titila).
      const rate = want > cur ? (k === 'bass' ? 28 : 20) : k === 'bass' ? 5 : 7;
      this.level[k] = cur + (want - cur) * (1 - Math.exp(-dt * rate));
      if (this.level[k] < 1e-4) this.level[k] = 0;
    }
    return { ...this.level };
  }
}

function clamp01(v: number): number {
  return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 0;
}
