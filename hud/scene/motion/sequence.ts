/**
 * Secuencias coreografiadas con compuerta.
 *
 * Una secuencia (apertura, construir un mapa, abrir un panel) es una lista de
 * pasos. Cada paso puede declarar una COMPUERTA: el evento real que representa.
 * Un paso termina cuando:
 *   1. su compuerta se abrió (o falló: el fallo también es un hecho real que se muestra), y
 *   2. pasó su duración mínima DECORATIVA para el modo actual.
 *
 * Las compuertas se "enganchan" aunque el evento llegue antes de que el paso
 * empiece: si la inicialización real es más rápida que la coreografía, los pasos
 * se comprimen; si es más lenta, el paso espera en estado honesto ("waiting"),
 * sin progreso inventado. La duración decorativa puede superar a la real
 * (decisión confirmada), pero nunca se marca un módulo como listo antes de su evento.
 */
import type { AnyHudEvent } from '../contracts/events';

export type SequenceMode = 'full' | 'brief' | 'skip';
export type GateResult = 'open' | 'failed' | null;
export type BeatStatus = 'pending' | 'active' | 'waiting' | 'done' | 'failed' | 'skipped';

export interface BeatSpec {
  id: string;
  /** Devuelve 'open' o 'failed' cuando el evento real llega; null si no le corresponde. Sin compuerta = paso puramente decorativo. */
  gate?: (ev: AnyHudEvent) => GateResult;
  /** Duración decorativa mínima por modo (ms). 'skip' siempre es 0. */
  minMs: { full: number; brief: number };
}

export interface BeatState {
  id: string;
  status: BeatStatus;
  /** Resultado de la compuerta (enganchado aunque llegue antes). */
  gate: GateResult;
  /** Cuándo llegó el evento real de la compuerta (null si es decorativo o no llegó). */
  gateAt: number | null;
  startedAt: number | null;
  endedAt: number | null;
}

export interface SequenceSnapshot {
  mode: SequenceMode;
  beats: readonly BeatState[];
  /** Índice del paso en curso; igual a beats.length cuando terminó. */
  index: number;
  finished: boolean;
  skipped: boolean;
  /** Progreso local (0..1) del paso actual según su tiempo decorativo; útil para animar, NO es progreso de carga. */
  beatT: number;
}

export type SequenceListener = (snap: SequenceSnapshot, changedBeat: BeatState | null) => void;

export class GatedSequence {
  private readonly states: BeatState[];
  private index = 0;
  private started = false;
  private skippedAll = false;
  private listeners = new Set<SequenceListener>();
  private now = 0;

  constructor(
    readonly specs: readonly BeatSpec[],
    private mode: SequenceMode = 'full',
  ) {
    const ids = new Set(specs.map((s) => s.id));
    if (ids.size !== specs.length) throw new Error('ids de pasos repetidos');
    this.states = specs.map((s) => ({ id: s.id, status: 'pending', gate: s.gate ? null : 'open', gateAt: null, startedAt: null, endedAt: null }));
  }

  subscribe(fn: SequenceListener): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  start(now: number, mode: SequenceMode = this.mode): void {
    if (this.started) return;
    this.started = true;
    this.mode = mode;
    this.now = now;
    if (mode === 'skip') {
      this.skip(now);
      return;
    }
    this.activate(0, now);
    this.advance(now);
  }

  /** Engancha compuertas con un evento real; puede llegar antes o durante la secuencia. */
  onEvent(ev: AnyHudEvent, now: number = ev.ts): void {
    this.now = Math.max(this.now, now);
    this.specs.forEach((spec, i) => {
      const st = this.states[i]!;
      if (!spec.gate || st.gate === 'open' || st.gate === 'failed') return;
      const r = spec.gate(ev);
      if (r) {
        st.gate = r;
        st.gateAt = this.now;
      }
    });
    if (this.started) this.advance(this.now);
  }

  /** Avanza el reloj (llamar en cada cuadro). */
  update(now: number): void {
    this.now = Math.max(this.now, now);
    if (this.started) this.advance(this.now);
  }

  /** Omitir: lleva directo al estado final coherente. Las compuertas pendientes quedan registradas como tales. */
  skip(now: number = this.now): void {
    this.started = true;
    this.skippedAll = true;
    this.now = Math.max(this.now, now);
    for (const st of this.states) {
      if (st.status === 'done' || st.status === 'failed') continue;
      st.status = 'skipped';
      st.startedAt ??= this.now;
      st.endedAt = this.now;
    }
    this.index = this.states.length;
    this.emit(null);
  }

  snapshot(): SequenceSnapshot {
    const cur = this.states[this.index];
    const spec = this.specs[this.index];
    let beatT = 1;
    if (cur && spec && cur.startedAt !== null && this.mode !== 'skip') {
      const min = spec.minMs[this.mode];
      beatT = min <= 0 ? 1 : Math.min(1, (this.now - cur.startedAt) / min);
    }
    return {
      mode: this.mode,
      beats: this.states.map((s) => ({ ...s })),
      index: this.index,
      finished: this.index >= this.states.length,
      skipped: this.skippedAll,
      beatT,
    };
  }

  private activate(i: number, now: number): void {
    const st = this.states[i];
    if (!st) return;
    st.status = 'active';
    st.startedAt = now;
    this.emit(st);
  }

  private advance(now: number): void {
    while (this.index < this.states.length) {
      const st = this.states[this.index]!;
      const spec = this.specs[this.index]!;
      if (st.status === 'pending') this.activate(this.index, now);
      const min = this.mode === 'skip' ? 0 : spec.minMs[this.mode];
      const elapsed = now - (st.startedAt ?? now);
      if (elapsed < min) return;
      if (st.gate === null) {
        if (st.status !== 'waiting') {
          st.status = 'waiting';
          this.emit(st);
        }
        return;
      }
      st.status = st.gate === 'failed' ? 'failed' : 'done';
      // El paso siguiente arranca cuando terminó el decorativo mínimo de este, o
      // ahora si la compuerta llegó más tarde: así la cadena no acumula retraso
      // por la granularidad de los cuadros.
      st.endedAt = Math.max((st.startedAt ?? now) + min, st.gateAt ?? 0);
      this.emit(st);
      this.index += 1;
      if (this.index < this.states.length) this.activate(this.index, st.endedAt);
    }
  }

  private emit(changed: BeatState | null): void {
    if (this.listeners.size === 0) return;
    const snap = this.snapshot();
    for (const fn of this.listeners) fn(snap, changed ? { ...changed } : null);
  }
}
