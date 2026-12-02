/**
 * Niveles de dificultad de Jarvis. Combinan el "Skill Level" de Stockfish (0..20,
 * que introduce errores deliberados y realistas) con un límite de tiempo o profundidad.
 * Los nombres son de Jarvis; no se publican Elo porque dependen del equipo.
 */
export interface DifficultyLevel {
  level: number;
  name: string;
  description: string;
  skill: number;
  /** Tiempo de búsqueda por jugada (ms). */
  movetime: number;
  /** Profundidad máxima (opcional; los niveles bajos la usan para errar como humanos). */
  depth?: number;
}

export const DIFFICULTY_LEVELS: readonly DifficultyLevel[] = [
  { level: 1, name: 'Cortesía', description: 'Juega casi al azar con buenos modales.', skill: 0, movetime: 80, depth: 1 },
  { level: 2, name: 'Aprendiz', description: 'Ve una jugada adelante y a veces ninguna.', skill: 2, movetime: 120, depth: 2 },
  { level: 3, name: 'Club de barrio', description: 'Táctica básica, errores frecuentes.', skill: 4, movetime: 200, depth: 4 },
  { level: 4, name: 'Aficionado serio', description: 'Castiga regalos evidentes.', skill: 7, movetime: 300, depth: 6 },
  { level: 5, name: 'Torneo local', description: 'Sólido, todavía falible.', skill: 10, movetime: 450 },
  { level: 6, name: 'Experto', description: 'Planes coherentes y buena táctica.', skill: 13, movetime: 700 },
  { level: 7, name: 'Maestro', description: 'Pocos errores; hay que ganárselo.', skill: 16, movetime: 1000 },
  { level: 8, name: 'Gran maestro', description: 'Muy fuerte. Traiga café.', skill: 18, movetime: 1500 },
  { level: 9, name: 'Laboratorio', description: 'Fuerza casi completa del motor.', skill: 20, movetime: 2200 },
  { level: 10, name: 'Sin piedad', description: 'Todo el motor, a fondo.', skill: 20, movetime: 4000 },
];

export const DEFAULT_LEVEL = 4;

export function difficulty(level: number): DifficultyLevel {
  const clamped = Math.min(10, Math.max(1, Math.round(level)));
  return DIFFICULTY_LEVELS[clamped - 1]!;
}
