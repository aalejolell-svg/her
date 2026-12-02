/**
 * Intérprete de jugadas dichas en español ("caballo a f3", "e por d5", "enroque largo",
 * "peón a e8 corona dama", "de g1 a f3"). No inventa: si la frase no alcanza o es ambigua
 * devuelve el motivo y las candidatas para que Jarvis pregunte.
 */
import type { VoiceParse } from '../../core/types';

export interface LegalMoveLike {
  from: string;
  to: string;
  piece: 'p' | 'n' | 'b' | 'r' | 'q' | 'k';
  san: string;
  flags: string;
  promotion?: string;
  captured?: string;
}

export type ChessVoiceAction =
  | { kind: 'move'; from: string; to: string; promotion?: 'q' | 'r' | 'b' | 'n'; san: string }
  | { kind: 'undo' }
  | { kind: 'resign' }
  | { kind: 'hint' }
  | { kind: 'new-game' }
  | { kind: 'offer-draw' };

type Piece = LegalMoveLike['piece'];

const PIECES: Record<string, Piece> = {
  peon: 'p', peones: 'p',
  caballo: 'n', caballito: 'n', caballero: 'n',
  alfil: 'b',
  torre: 'r',
  dama: 'q', reina: 'q',
  rey: 'k',
};

const FILE_WORDS: Record<string, string> = {
  a: 'a', b: 'b', be: 'b', ve: 'b', c: 'c', ce: 'c', se: 'c', d: 'd', de: 'd', e: 'e',
  f: 'f', efe: 'f', g: 'g', ge: 'g', je: 'g', h: 'h', hache: 'h', ache: 'h',
};
/** Letras que también son palabras comunes: solo cuentan como columna en contexto claro. */
const AMBIGUOUS_FILES = new Set(['a', 'de', 'e', 'se', 'ce']);

const RANK_WORDS: Record<string, string> = {
  '1': '1', uno: '1', un: '1', '2': '2', dos: '2', '3': '3', tres: '3', '4': '4', cuatro: '4',
  '5': '5', cinco: '5', '6': '6', seis: '6', '7': '7', siete: '7', '8': '8', ocho: '8',
};

const CAPTURE = new Set(['come', 'comer', 'como', 'comiendo', 'toma', 'tomo', 'captura', 'capturo', 'por', 'x', 'cambia', 'cambio']);
const PROMOTE = new Set(['corona', 'coronar', 'corono', 'coronando', 'promociona', 'promocionar', 'promuevo', 'promueve', 'coronacion']);

export function normalize(text: string): string[] {
  const base = text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9= ]+/g, ' ')
    .replace(/=/g, ' corona ');
  const out: string[] = [];
  for (const raw of base.split(/\s+/).filter(Boolean)) {
    // "e2e4" -> e2 e4 ; "af3" -> a f3 ; "exd5" -> e x d5 ; "cf3" (SAN inglés no) se deja.
    let m: RegExpMatchArray | null;
    if ((m = raw.match(/^([a-h][1-8])([a-h][1-8])([qrbn])?$/))) out.push(m[1]!, m[2]!, ...(m[3] ? ['corona', m[3]] : []));
    else if ((m = raw.match(/^([a-h])x([a-h][1-8])$/))) out.push(m[1]!, 'x', m[2]!);
    else if ((m = raw.match(/^a([a-h][1-8])$/))) out.push('a', m[1]!);
    else out.push(raw);
  }
  return out;
}

const PROMO_LETTER: Record<string, 'q' | 'r' | 'b' | 'n'> = { q: 'q', r: 'r', b: 'b', n: 'n' };

function command(tokens: string[]): ChessVoiceAction | null {
  const s = ` ${tokens.join(' ')} `;
  if (/ (deshacer|deshace|atras|volver atras|anula|anular) /.test(s)) return { kind: 'undo' };
  if (/ (me rindo|abandono|rendirme|me retiro) /.test(s)) return { kind: 'resign' };
  if (/ (pista|ayuda|que juego|sugerencia|que me recomendas|que harias) /.test(s)) return { kind: 'hint' };
  if (/ (nueva partida|otra partida|revancha|empezar de nuevo) /.test(s)) return { kind: 'new-game' };
  if (/ (tablas|ofrezco tablas|empate) /.test(s)) return { kind: 'offer-draw' };
  return null;
}

export function parseSpokenMove(text: string, legal: readonly LegalMoveLike[]): VoiceParse<ChessVoiceAction> {
  const heard = text.trim();
  const t = normalize(text);
  const cmd = command(t);
  if (cmd) return { ok: true, action: cmd, heard };

  const joined = ` ${t.join(' ')} `;
  if (/ enroque| enroco| enroca/.test(joined)) {
    const wantLong = / (largo|lado de dama|flanco de dama|ooo) /.test(joined);
    const wantShort = / (corto|lado de rey|flanco de rey|oo) /.test(joined);
    const castles = legal.filter((m) => m.flags.includes('k') || m.flags.includes('q'));
    const pick = castles.filter((m) => (wantLong ? m.flags.includes('q') : wantShort ? m.flags.includes('k') : true));
    if (pick.length === 1) return ok(pick[0]!, heard);
    if (pick.length === 0) return { ok: false, reason: 'El enroque no es legal en esta posición.', heard };
    return { ok: false, reason: '¿Enroque corto o largo?', heard, candidates: pick.map((m) => m.san) };
  }

  let piece: Piece | undefined;
  let promotion: 'q' | 'r' | 'b' | 'n' | undefined;
  let capture = false;
  const squares: string[] = [];
  let fromFile: string | undefined;

  for (let i = 0; i < t.length; i++) {
    const w = t[i]!;
    const next = t[i + 1];
    if (PROMOTE.has(w)) {
      // "corona dama" / "corona a dama" / "corona q"
      for (let j = i + 1; j < Math.min(t.length, i + 4); j++) {
        const p = PIECES[t[j]!] ?? PROMO_LETTER[t[j]!];
        if (p && p !== 'p' && p !== 'k') {
          promotion = p as 'q' | 'r' | 'b' | 'n';
          i = j;
          break;
        }
      }
      continue;
    }
    if (/^[a-h][1-8]$/.test(w)) {
      squares.push(w);
      continue;
    }
    if (FILE_WORDS[w] && next && RANK_WORDS[next]) {
      squares.push(FILE_WORDS[w] + RANK_WORDS[next]);
      i++;
      continue;
    }
    if (CAPTURE.has(w)) {
      capture = true;
      continue;
    }
    if (PIECES[w]) {
      // Tras una casilla, "dama" sin "corona" también indica coronación ("e8 dama").
      const promotable = PIECES[w] !== 'p' && PIECES[w] !== 'k';
      if (squares.length && /[18]$/.test(squares.at(-1)!) && promotable && (!piece || piece === 'p')) promotion = PIECES[w] as 'q';
      else if (!piece) piece = PIECES[w];
      else if (PIECES[w] !== 'p' && PIECES[w] !== 'k') promotion = PIECES[w] as 'q';
      continue;
    }
    if (FILE_WORDS[w] && !squares.length) {
      const clear = !AMBIGUOUS_FILES.has(w) || (next !== undefined && CAPTURE.has(next));
      if (clear) fromFile = FILE_WORDS[w];
    }
  }

  if (!squares.length) return { ok: false, reason: 'No escuché la casilla de destino.', heard };

  const to = squares.at(-1)!;
  const from = squares.length >= 2 ? squares.at(-2) : undefined;
  let cands = legal.filter((m) => m.to === to);
  if (from) cands = cands.filter((m) => m.from === from);
  if (fromFile) cands = cands.filter((m) => m.from[0] === fromFile);
  if (piece) cands = cands.filter((m) => m.piece === piece);
  else if (!from) {
    const pawns = cands.filter((m) => m.piece === 'p');
    if (pawns.length) cands = pawns;
  }
  if (capture && cands.some((m) => m.captured)) cands = cands.filter((m) => m.captured);

  // Coronación: si no la dijo, se pregunta (no se asume dama).
  const promos = cands.filter((m) => m.promotion);
  if (promos.length) {
    if (!promotion) return { ok: false, reason: '¿A qué pieza corona? Dama, torre, alfil o caballo.', heard, candidates: unique(promos.map((m) => m.san)) };
    cands = promos.filter((m) => m.promotion === promotion);
  }

  if (cands.length === 1) return ok(cands[0]!, heard);
  if (cands.length === 0) {
    const what = piece ? NAMES[piece] : 'ninguna pieza';
    return { ok: false, reason: `No hay jugada legal: ${what} no puede ir a ${to}.`, heard };
  }
  return { ok: false, reason: `Hay varias jugadas posibles a ${to}. ¿Cuál?`, heard, candidates: unique(cands.map((m) => m.san)) };
}

const NAMES: Record<Piece, string> = { p: 'ningún peón', n: 'ningún caballo', b: 'ningún alfil', r: 'ninguna torre', q: 'la dama', k: 'el rey' };

function unique(xs: string[]): string[] {
  return [...new Set(xs)];
}

function ok(m: LegalMoveLike, heard: string): VoiceParse<ChessVoiceAction> {
  return {
    ok: true,
    heard,
    action: { kind: 'move', from: m.from, to: m.to, san: m.san, ...(m.promotion ? { promotion: m.promotion as 'q' } : {}) },
  };
}
