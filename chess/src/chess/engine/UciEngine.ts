/**
 * Cliente UCI para Stockfish que corre aislado (Web Worker en el HUD, proceso en Node).
 * Stockfish es GPL-3 y se distribuye como binario aparte: acá solo hablamos texto UCI.
 */
import { difficulty, type DifficultyLevel } from './difficulty';

export interface EngineTransport {
  post(command: string): void;
  onLine(fn: (line: string) => void): void;
  onError(fn: (err: Error) => void): void;
  terminate(): void;
}

/** Evaluación desde el punto de vista del bando que mueve en la posición analizada. */
export type Score = { kind: 'cp'; value: number } | { kind: 'mate'; value: number };

export interface SearchResult {
  bestmove: string;
  ponder?: string;
  score: Score | null;
  depth: number;
  pv: string[];
}

export class EngineError extends Error {
  constructor(
    readonly code: 'engine_unavailable' | 'engine_timeout' | 'engine_crashed',
    message: string,
  ) {
    super(message);
  }
}

/** Transporte sobre un Web Worker (navegador/Electron). La URL apunta a stockfish-18-lite-single.js. */
export function workerTransport(url: string | URL): EngineTransport {
  const worker = new Worker(url);
  let errorFn: (e: Error) => void = () => {};
  worker.onerror = (ev) => {
    ev.preventDefault?.();
    errorFn(new Error(ev.message || 'No se pudo cargar el motor de ajedrez'));
  };
  return {
    post: (c) => worker.postMessage(c),
    onLine: (fn) => {
      worker.onmessage = (ev: MessageEvent) => {
        for (const l of String(ev.data).split('\n')) if (l.trim()) fn(l.trim());
      };
    },
    onError: (fn) => (errorFn = fn),
    terminate: () => worker.terminate(),
  };
}

export function parseInfo(line: string): { depth: number; score: Score | null; pv: string[]; multipv: number } | null {
  if (!line.startsWith('info ') || !line.includes(' score ')) return null;
  const tok = line.split(/\s+/);
  let depth = 0;
  let multipv = 1;
  let score: Score | null = null;
  let pv: string[] = [];
  for (let i = 1; i < tok.length; i++) {
    const t = tok[i];
    if (t === 'depth') depth = Number(tok[++i]);
    else if (t === 'multipv') multipv = Number(tok[++i]);
    else if (t === 'score') {
      const kind = tok[++i];
      const value = Number(tok[++i]);
      if (kind === 'cp' || kind === 'mate') score = { kind, value };
      if (tok[i + 1] === 'lowerbound' || tok[i + 1] === 'upperbound') i++;
    } else if (t === 'pv') {
      pv = tok.slice(i + 1);
      break;
    }
  }
  return { depth, score, pv, multipv };
}

type Waiter = { match: (l: string) => boolean; resolve: (l: string) => void; reject: (e: Error) => void; timer: ReturnType<typeof setTimeout> };

export class UciEngine {
  private waiters: Waiter[] = [];
  private infoSink: ((l: string) => void) | null = null;
  /** Progreso de la búsqueda en curso (línea principal), para mostrar lo que calcula. */
  onProgress: ((r: { depth: number; score: Score | null; pv: string[] }) => void) | null = null;
  private queue: Promise<unknown> = Promise.resolve();
  private failed: EngineError | null = null;
  private ready: Promise<void> | null = null;
  name = 'Stockfish';
  level: DifficultyLevel = difficulty(4);

  constructor(
    private readonly transport: EngineTransport,
    private readonly opts: { initTimeoutMs?: number } = {},
  ) {
    transport.onLine((line) => this.handle(line));
    transport.onError((err) => this.fail(new EngineError('engine_unavailable', err.message)));
  }

  private handle(line: string): void {
    if (line.startsWith('id name ')) this.name = line.slice(8);
    this.infoSink?.(line);
    const w = this.waiters.find((x) => x.match(line));
    if (w) {
      this.waiters.splice(this.waiters.indexOf(w), 1);
      clearTimeout(w.timer);
      w.resolve(line);
    }
  }

  private fail(err: EngineError): void {
    this.failed = err;
    for (const w of this.waiters.splice(0)) {
      clearTimeout(w.timer);
      w.reject(err);
    }
  }

  private waitFor(match: (l: string) => boolean, timeoutMs: number): Promise<string> {
    if (this.failed) return Promise.reject(this.failed);
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.waiters = this.waiters.filter((w) => w.timer !== timer);
        reject(new EngineError('engine_timeout', 'El motor no respondió a tiempo'));
      }, timeoutMs);
      this.waiters.push({ match, resolve, reject, timer });
    });
  }

  /** Arranca el protocolo UCI. Idempotente. */
  init(): Promise<void> {
    this.ready ??= (async () => {
      const t = this.opts.initTimeoutMs ?? 20000;
      const ok = this.waitFor((l) => l === 'uciok', t);
      this.transport.post('uci');
      await ok;
      await this.isReady(t);
      this.applyLevel();
    })();
    return this.ready;
  }

  private async isReady(timeoutMs = 10000): Promise<void> {
    const r = this.waitFor((l) => l === 'readyok', timeoutMs);
    this.transport.post('isready');
    await r;
  }

  setLevel(level: number): void {
    this.level = difficulty(level);
    if (this.ready) this.applyLevel();
  }

  private applyLevel(): void {
    this.transport.post(`setoption name Skill Level value ${this.level.skill}`);
  }

  newGame(): Promise<void> {
    return this.enqueue(async () => {
      await this.init();
      this.transport.post('ucinewgame');
      await this.isReady();
    });
  }

  /** Busca la mejor jugada para la posición dada (FEN). */
  search(fen: string, override?: { movetime?: number; depth?: number }): Promise<SearchResult> {
    return this.enqueue(async () => {
      await this.init();
      const lvl = this.level;
      const movetime = override?.movetime ?? lvl.movetime;
      const depth = override?.depth ?? lvl.depth;
      let last: SearchResult = { bestmove: '', score: null, depth: 0, pv: [] };
      this.infoSink = (l) => {
        const info = parseInfo(l);
        if (info && info.multipv === 1 && info.depth >= last.depth) {
          last = { ...last, depth: info.depth, score: info.score, pv: info.pv };
          this.onProgress?.({ depth: info.depth, score: info.score, pv: info.pv });
        }
      };
      const done = this.waitFor((l) => l.startsWith('bestmove'), movetime + 15000);
      this.transport.post(`position fen ${fen}`);
      this.transport.post(depth ? `go depth ${depth} movetime ${movetime}` : `go movetime ${movetime}`);
      try {
        const line = await done;
        const [, best = '', , ponder] = line.split(/\s+/);
        return { ...last, bestmove: best, ...(ponder ? { ponder } : {}) };
      } finally {
        this.infoSink = null;
      }
    });
  }

  stop(): void {
    this.transport.post('stop');
  }

  dispose(): void {
    this.fail(new EngineError('engine_crashed', 'Motor cerrado'));
    this.transport.post('quit');
    this.transport.terminate();
  }

  private enqueue<T>(fn: () => Promise<T>): Promise<T> {
    const p = this.queue.then(fn, fn);
    this.queue = p.catch(() => {});
    return p;
  }
}
