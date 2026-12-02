/**
 * Estado de las 3 piezas de Jarvis (ventana, núcleo, puente de Windows) para la barra del tablero:
 * verde = conectada, ámbar = arrancando, rojo = caída, con una nota corta de qué falta.
 * Solo hechos: el puente se da por conectado si sus métricas (cada 2 s) llegaron hace menos de 10 s,
 * porque el núcleo no avisa cuando el puente se desconecta.
 */
export type PieceTone = 'ok' | 'warn' | 'off';

export interface PieceStatus {
  id: 'ventana' | 'nucleo' | 'puente';
  label: string;
  tone: PieceTone;
  /** Qué pasa o qué falta, en castellano. */
  note: string;
}

export const PIECE_COLOR: Record<PieceTone, string> = { ok: '#3BE38B', warn: '#FFB547', off: '#FF5C5C' };

export interface PieceFacts {
  /** Conexión con el núcleo: null = todavía buscando. */
  connected: boolean | null;
  kernelReady: boolean;
  /** Milisegundos desde las últimas métricas del puente (null = nunca llegaron). */
  bridgeAgeMs: number | null;
}

const BRIDGE_FRESH_MS = 10_000;

export function pieces(f: PieceFacts): PieceStatus[] {
  const ventana: PieceStatus = { id: 'ventana', label: 'Ventana', tone: 'ok', note: 'en pantalla' };

  const nucleo: PieceStatus =
    f.connected === false
      ? { id: 'nucleo', label: 'Núcleo', tone: 'off', note: 'caído · se reinicia solo' }
      : f.connected === null
        ? { id: 'nucleo', label: 'Núcleo', tone: 'warn', note: 'buscando…' }
        : f.kernelReady
          ? { id: 'nucleo', label: 'Núcleo', tone: 'ok', note: 'conectado' }
          : { id: 'nucleo', label: 'Núcleo', tone: 'warn', note: 'iniciando' };

  const puente: PieceStatus =
    f.connected !== true
      ? { id: 'puente', label: 'Puente', tone: 'off', note: 'sin núcleo, no se puede saber' }
      : f.bridgeAgeMs !== null && f.bridgeAgeMs < BRIDGE_FRESH_MS
        ? { id: 'puente', label: 'Puente', tone: 'ok', note: 'conectado' }
        : { id: 'puente', label: 'Puente', tone: 'off', note: f.bridgeAgeMs === null ? 'no conectado' : 'sin señal · se reinicia solo' };

  return [ventana, nucleo, puente];
}
