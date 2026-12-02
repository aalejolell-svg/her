import type { GameId, GameModuleInfo } from './types';

/** Catálogo de juegos. Truco se suma acá con su propio módulo cuando exista. */
export const GAMES: Record<GameId, GameModuleInfo> = {
  chess: {
    id: 'chess',
    name: 'Ajedrez holográfico',
    description: 'Partida contra Jarvis con Stockfish 18, dificultad ajustable y comentarios con personalidad.',
    status: 'disponible',
    voiceExamples: ['caballo a f3', 'peón e4', 'alfil come en c6', 'enroque corto', 'peón a e8 corona dama', 'deshacer', 'me rindo'],
  },
  truco: {
    id: 'truco',
    name: 'Truco',
    description: 'Truco argentino contra Jarvis (envido, truco, flor opcional).',
    status: 'en desarrollo',
    voiceExamples: ['envido', 'quiero', 'no quiero', 'truco', 'quiero retruco', 'me voy al mazo'],
  },
};

export function listGames(): GameModuleInfo[] {
  return Object.values(GAMES);
}
