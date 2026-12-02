/**
 * Puente entre la partida y los contratos v1 (`game.*`, PR #29).
 * - `toContractEvent`: ChessEvent → { type, payload } listo para publicar en el gateway.
 * - `handleGameCommand`: atiende `game.command` (voz / kernel) sobre la partida abierta.
 */
import type { EventPayloads, GameCommand, GameError, GameMoveInfo } from '@jarvis/contracts';
import type { ChessEvent, ChessMatch, ChessMoveInfo, Color } from './ChessMatch';

export type GameContractEvent = {
  [K in keyof EventPayloads & `game.${string}`]: { type: K; payload: EventPayloads[K] };
}[keyof EventPayloads & `game.${string}`];

export function moveInfo(m: ChessMoveInfo): GameMoveInfo {
  return {
    notation: m.san,
    from_sq: m.from,
    to_sq: m.to,
    piece: m.piece,
    captured: m.captured ?? null,
    promotion: m.promotion ?? null,
    check: m.check,
    state: m.fen,
  };
}

/** Traduce un evento de la partida. `userColor` convierte el ganador (w/b) a user/jarvis. */
export function toContractEvent(e: ChessEvent, userColor: Color): GameContractEvent | null {
  const base = { game: 'chess' as const, session_id: e.sessionId, at: e.at };
  switch (e.type) {
    case 'game.started':
      return { type: 'game.started', payload: { ...base, user_side: e.userSide } };
    case 'game.move':
      return { type: 'game.move', payload: { ...base, by: e.by, move: moveInfo(e.move) } };
    case 'game.thinking':
      return { type: 'game.thinking', payload: { ...base, by: e.by, active: e.active } };
    case 'game.analysis':
      return { type: 'game.analysis', payload: { ...base, depth: e.depth, pv: e.pv.slice(0, 32), eval_user: e.evalUser } };
    case 'game.comment':
      return { type: 'game.comment', payload: { ...base, text: e.comment.text, mood: e.comment.mood, priority: e.comment.priority } };
    case 'game.hint':
      return { type: 'game.hint', payload: { ...base, notation: e.san, from_sq: e.from, to_sq: e.to } };
    case 'game.undo':
      return { type: 'game.undo', payload: { ...base, state: e.fen } };
    case 'game.ended': {
      const w = e.result.winner;
      return { type: 'game.ended', payload: { ...base, winner: w === null ? null : w === userColor ? 'user' : 'jarvis', reason: e.result.reason } };
    }
    case 'game.error':
      return { type: 'game.error', payload: { ...base, code: e.code, message: e.message } };
    default:
      return null;
  }
}

/**
 * Atiende un `game.command`. La respuesta normal llega por los eventos de la partida
 * (game.move / game.comment); acá solo se devuelve el error cuando no hay partida.
 */
export async function handleGameCommand(match: ChessMatch | null, cmd: GameCommand, now = Date.now): Promise<GameError | null> {
  if (cmd.game !== 'chess') return { game: cmd.game, session_id: cmd.session_id ?? '', at: now(), code: 'unsupported_game', message: 'Ese juego todavía no está disponible.' };
  if (!match || !match.sessionId || match.status === 'idle' || (cmd.session_id && cmd.session_id !== match.sessionId)) {
    return { game: 'chess', session_id: cmd.session_id ?? '', at: now(), code: 'no_session', message: 'No hay una partida de ajedrez abierta.' };
  }
  await match.voice(cmd.text);
  return null;
}
