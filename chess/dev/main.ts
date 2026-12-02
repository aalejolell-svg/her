import { ChessMatch, UciEngine, workerTransport, difficulty, type SarcasmLevel, type ChessEvent } from '../src';
import { ChessHolo } from '../src/chess/render';
import { ChessBoard2D } from '../src/chess/board2d';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const params = new URLSearchParams(location.search);
const IN_HER = params.get('her') === '1';
const OPENED = Date.now() / 1000;

const engine = new UciEngine(workerTransport(new URL('./stockfish-18-lite-single.js', location.href).href));
const match = new ChessMatch({ engine, level: Number(params.get('level') ?? 4), sarcasm: Number(params.get('sarcasm') ?? 2) as SarcasmLevel, address: params.get('address') ?? 'señor' });
// Vista por defecto: la mesa holográfica vista desde arriba (pedido de ale).
// "Inclinada" es la misma escena con cámara en perspectiva; "Plana" es el tablero 2D.
const board = new ChessBoard2D();
board.mount($('board'));
board.attach(match);
let holo: ChessHolo | null = null;
type View = 'mesa' | 'inclinada' | 'plana';
let mode: View = (['mesa', 'inclinada', 'plana'] as const).find((v) => v === params.get('view')) ?? 'plana';   // Her: el plano es el de entrada (más fácil para jugar)
function setView(v: View) {
  mode = v;
  press('view', v);
  $('flat').hidden = v !== 'plana';
  $('stage').hidden = v === 'plana';
  if (v !== 'plana') {
    if (!holo) {
      holo = new ChessHolo();
      holo.mount($('stage'), { camera: v === 'mesa' ? 'top' : 'perspective' });
      holo.attach(match);
    } else holo.setCamera(v === 'mesa' ? 'top' : 'perspective');
  } else if (holo) {
    holo.dispose();
    holo = null;
  }
  if (v === 'plana') board.setFen(match.fen);
}
(window as unknown as { __chess: unknown }).__chess = { match, board, get view() { return holo; } };

const LEVEL = $<HTMLInputElement>('level');
const SARC = ['Cortés', 'Irónico', 'Picante', 'Sin filtro'];
LEVEL.value = String(match.level);
const renderLevel = () => ($('lvlname').textContent = `${match.level} · ${difficulty(match.level).name}`);
renderLevel();
LEVEL.oninput = () => {
  match.setLevel(Number(LEVEL.value));
  renderLevel();
};
const press = (groupId: string, v: string) => $(groupId).querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
press('sarcasm', String(match.commentator.sarcasm));
$('sarcname').textContent = SARC[match.commentator.sarcasm]!;
$('sarcasm').onclick = (e) => {
  const v = (e.target as HTMLElement).dataset.v;
  if (v === undefined) return;
  match.commentator.sarcasm = Number(v) as SarcasmLevel;
  press('sarcasm', v);
  $('sarcname').textContent = SARC[Number(v)]!;
};
setView(mode);
$('view').onclick = (e) => {
  const v = (e.target as HTMLElement).dataset.v as View | undefined;
  if (v && v !== mode) setView(v);
};
$('close').onclick = () => document.body.classList.add('closed');
$('open').onclick = () => document.body.classList.remove('closed');
let side: 'w' | 'b' = params.get('side') === 'b' ? 'b' : 'w';
press('side', side);
$('side').onclick = (e) => {
  const v = (e.target as HTMLElement).dataset.v as 'w' | 'b' | undefined;
  if (!v) return;
  side = v;
  press('side', v);
  void match.start({ userColor: side });
};

$('new').onclick = () => void match.start({ userColor: side });
$('undo').onclick = () => match.undo();
$('hint').onclick = () => void match.hint();
$('resign').onclick = () => match.resign();
const say = $<HTMLInputElement>('say');
say.onkeydown = (e) => {
  if (e.key === 'Enter' && say.value.trim()) {
    void match.voice(say.value);
    say.value = '';
  }
};

// Voz en el simulador: Web Speech API (en el HUD la voz llega del núcleo).
type SR = { lang: string; interimResults: boolean; onresult: (e: { results: { 0: { transcript: string } }[] }) => void; onend: () => void; start: () => void; stop: () => void };
const SRC = (window as unknown as { SpeechRecognition?: new () => SR; webkitSpeechRecognition?: new () => SR }).SpeechRecognition ?? (window as unknown as { webkitSpeechRecognition?: new () => SR }).webkitSpeechRecognition;
let rec: SR | null = null;
$('mic').onclick = () => {
  if (!SRC) return showSub('Este navegador no tiene reconocimiento de voz. Escriba la jugada como la diría.');
  if (rec) return rec.stop();
  rec = new SRC();
  rec.lang = 'es-AR';
  rec.interimResults = false;
  $('mic').classList.add('on');
  rec.onresult = (e) => {
    const text = e.results[0]?.[0].transcript ?? '';
    say.value = text;
    void match.voice(text);
  };
  rec.onend = () => {
    rec = null;
    $('mic').classList.remove('on');
  };
  rec.start();
};

let subTimer = 0;
function showSub(text: string) {
  const p = $('sub');
  p.querySelector('span')!.textContent = text;
  p.classList.add('show');
  clearTimeout(subTimer);
  subTimer = window.setTimeout(() => p.classList.remove('show'), 3200 + text.length * 45);
  if (IN_HER) {
    // Her (TRAER 41): el rival habla con la voz de Her, no con la del navegador
    void fetch('../say', { method: 'POST', body: JSON.stringify({ text }) }).catch(() => {});
  } else if (params.get('tts') !== '0' && 'speechSynthesis' in window) {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'es-ES';
    const v = speechSynthesis.getVoices().find((x) => x.lang.startsWith('es') && /male|jorge|pablo|alvaro|raul/i.test(x.name));
    if (v) u.voice = v;
    u.rate = 1.02;
    u.pitch = 0.9;
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  }
}

function setStatus(text: string, cls = '') {
  $('status').textContent = text;
  $('dot').className = `dot ${cls}`;
}

function setEval(cp: number | null) {
  if (cp === null) return;
  const c = Math.max(-1000, Math.min(1000, cp));
  const pct = 50 + 50 * (2 / (1 + Math.exp(-0.004 * c)) - 1);
  $('evalfill').style.height = `${pct}%`;
  $('evaltxt').textContent = Math.abs(cp) > 90000 ? `M${cp > 0 ? '+' : '−'}` : Math.abs(cp) < 5 ? '0.0' : `${cp > 0 ? '+' : '−'}${(Math.abs(cp) / 100).toFixed(1)}`;
}

function renderMoves() {
  const h = match.chess.history();
  let html = '';
  for (let i = 0; i < h.length; i += 2) html += `<div><span>${i / 2 + 1}.</span>${h[i]} ${h[i + 1] ?? ''}</div>`;
  const el = $('moves');
  el.innerHTML = html;
  el.scrollTop = el.scrollHeight;
}

match.events.on((e: ChessEvent) => {
  if (e.type === 'game.comment') showSub(e.comment.text);
  if (e.type === 'game.analysis') setEval(e.evalUser);
  if (e.type === 'game.move' || e.type === 'game.undo' || e.type === 'game.started') {
    renderMoves();
    if (e.type !== 'game.move' || e.by === 'jarvis') setEval(match.evalUser);
  }
  if (e.type === 'game.thinking') setStatus(e.active ? 'Jarvis está pensando…' : 'Su turno', e.active ? 'think' : '');
  if (e.type === 'game.error') setStatus(`Motor no disponible: ${e.message}`, 'down');
  if (e.type === 'game.ended') {
    const r = e.result;
    setStatus(r.winner === null ? 'Tablas' : r.winner === match.userColor ? 'Ganó usted' : 'Ganó Jarvis');
  }
});

match.start({ userColor: side }).then(() => {
  if (match.status === 'user-turn') setStatus(`Su turno · ${engine.name}`);
});

// Her (TRAER 41): lo que le decís a Her durante la partida ("caballo a f3", "rendirme", "deshacé") llega acá por
// el canal del HUD (/events) y se juega como si lo escribieras abajo.
if (IN_HER) {
  const es = new EventSource('../events');
  es.onmessage = (e) => {
    try {
      const m = JSON.parse(e.data) as { k?: string; text?: string; at?: number };
      if (m.k !== 'chess' || !m.text || (m.at ?? 0) < OPENED) return;   // lo viejo del historial no se rejuega
      say.value = m.text;
      void match.voice(m.text);
      say.value = '';
    } catch { /* mensaje ajeno */ }
  };
}
