/**
 * Piezas planas propias de JARVIS (SVG, viewBox 100×100), dibujadas desde cero
 * con formas simples: silueta limpia, contorno marcado y lectura instantánea.
 */
export type PieceKind = 'p' | 'n' | 'b' | 'r' | 'q' | 'k';

const BASE = 'M22 84 Q22 79 27 79 H73 Q78 79 78 84 V87 Q78 90 75 90 H25 Q22 90 22 87 Z M29 79 L33 71 H67 L71 79 Z';

const BODY: Record<PieceKind, string> = {
  p: 'M39 71 Q41 59 44 53 H56 Q59 59 61 71 Z M36 47 H64 Q66 47 66 49.5 Q66 52 64 52 H36 Q34 52 34 49.5 Q34 47 36 47 Z M50 26 A11.5 11.5 0 1 1 49.99 26 Z',
  r: 'M35 71 L37.5 44 H62.5 L65 71 Z M31 44 V25 H39.5 V32 H46 V25 H54 V32 H60.5 V25 H69 V44 Z',
  b: 'M40 71 Q42 60 45 54 H55 Q58 60 60 71 Z M37 48 H63 Q65 48 65 50.5 Q65 53 63 53 H37 Q35 53 35 50.5 Q35 48 37 48 Z M50 19 C62 28 64 39 57 48 H43 C36 39 38 28 50 19 Z M50 9 A4.5 4.5 0 1 1 49.99 9 Z',
  q: 'M37 71 Q40 57 43 51 H57 Q60 57 63 71 Z M29 31 L38 47 L43 27 L50 45 L57 27 L62 47 L71 31 L66 51 H34 Z M29 24 A4.5 4.5 0 1 1 28.99 24 Z M43 19 A4.5 4.5 0 1 1 42.99 19 Z M57 19 A4.5 4.5 0 1 1 56.99 19 Z M71 24 A4.5 4.5 0 1 1 70.99 24 Z',
  k: 'M37 71 Q40 57 43 51 H57 Q60 57 63 71 Z M34 51 Q29 37 39 34 Q46 32.5 50 40 Q54 32.5 61 34 Q71 37 66 51 Z M47 11 H53 V18 H59 V24 H53 V33 H47 V24 H41 V18 H47 Z',
  n: 'M35 71 C34 60 39 52 45 46 C39 46.5 32 49 28 46 C25 43.5 26 38 31 34 C35 26 42 19 49 17 L52 10 L57 17.5 C68 21 74 34 72 50 C71 59 68 65 68 71 Z',
};

/** Detalles de trazo (ojo del caballo, ranura del alfil, líneas de cintura). */
const DETAIL: Partial<Record<PieceKind, string>> = {
  n: 'M45 27.5 A2.6 2.6 0 1 1 44.99 27.5 M57 22 C64 28 66 40 64 52',
  b: 'M54 29 L46 39',
  r: 'M37.5 44 H62.5',
};

export function pieceSvg(kind: PieceKind, fill: string, stroke: string): string {
  const detail = DETAIL[kind];
  return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<g fill="${fill}" stroke="${stroke}" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round" fill-rule="nonzero">
<path d="${BASE}"/><path d="${BODY[kind]}"/>
${detail ? `<path d="${detail}" fill="none"/>` : ''}
</g></svg>`;
}
