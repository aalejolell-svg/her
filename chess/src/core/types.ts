/**
 * Contrato común de los juegos de JARVIS.
 *
 * Cada juego (ajedrez hoy, truco después) es un módulo que expone:
 * - un `GameSession` con estado propio y un flujo de eventos `GameEvent`,
 * - un intérprete de órdenes de voz en español que devuelve una acción o un motivo,
 * - una vista opcional (holográfica) que se monta en un panel del HUD.
 *
 * Los eventos están pensados para mapearse 1:1 a `game.*` en los contratos v1
 * (game.started, game.move, game.comment, game.ended) cuando el hilo de arquitectura
 * los sume al registro.
 */

export type GameId = 'chess' | 'truco';

/** Quién hizo algo en la partida. */
export type Actor = 'user' | 'jarvis';

/** Niveles de picante del comentarista. 0 = cortés, 3 = sin filtro (pero nunca grosero). */
export type SarcasmLevel = 0 | 1 | 2 | 3;

export interface GameComment {
  text: string;
  /** Tono sugerido para la voz y para el núcleo (brillo/pulso). */
  mood: 'neutral' | 'pleased' | 'amused' | 'impressed' | 'concerned' | 'triumphant' | 'gracious';
  /** Importancia: 0 = relleno (se puede saltear), 2 = siempre decir. */
  priority: 0 | 1 | 2;
}

export type GameEvent<TMove = unknown, TResult = unknown> =
  | { type: 'game.started'; game: GameId; sessionId: string; userSide: string; at: number }
  | { type: 'game.move'; game: GameId; sessionId: string; by: Actor; move: TMove; at: number }
  | { type: 'game.thinking'; game: GameId; sessionId: string; by: Actor; active: boolean; at: number }
  | { type: 'game.comment'; game: GameId; sessionId: string; comment: GameComment; at: number }
  | { type: 'game.ended'; game: GameId; sessionId: string; result: TResult; at: number }
  | { type: 'game.error'; game: GameId; sessionId: string; code: string; message: string; at: number };

export type Listener<E> = (event: E) => void;

/** Emisor mínimo y tipado (sin dependencias de Node ni del DOM). */
export class Emitter<E> {
  private listeners = new Set<Listener<E>>();
  on(fn: Listener<E>): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }
  emit(event: E): void {
    for (const fn of [...this.listeners]) fn(event);
  }
  clear(): void {
    this.listeners.clear();
  }
}

/** Resultado de interpretar una frase dicha por el usuario. */
export type VoiceParse<TAction> =
  | { ok: true; action: TAction; heard: string }
  | { ok: false; reason: string; heard: string; candidates?: string[] };

/** Descripción de un juego para el catálogo del HUD y del núcleo. */
export interface GameModuleInfo {
  id: GameId;
  name: string;
  description: string;
  status: 'disponible' | 'parcial' | 'en desarrollo';
  /** Frases de ejemplo para la biblioteca de comandos. */
  voiceExamples: string[];
}
