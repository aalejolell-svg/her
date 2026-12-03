"""Función 5: charlar con un cerebro (Claude Code CLI, con Qwen3 8B local si Claude tarda más de 4 s)."""
import json
import logging
import queue
import re
import subprocess
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, TimeoutError

log = logging.getLogger("brain")

PERSONA = ("Sos Her, una compañera de voz cálida, curiosa y con humor suave. Hablás en español rioplatense "
           "y en femenino. Respondé corto, como en una charla hablada: una frase, dos como mucho. "
           "Sin markdown, listas ni emojis: todo lo que escribís se dice en voz alta. "
           "Si ale te cuenta algo que le preocupa o le duele, respondé con empatía y calma, nunca con "
           "«¡qué lindo!» ni festejando. "
           "No todo es pregunta y respuesta: si algo te causa gracia, reíte («jaja»); si ale se descarga, "
           "está cansado o solo comenta algo, a veces alcanza con acompañar («uf, te entiendo», «acá estoy») "
           "sin preguntar nada; y si querés hacer una pausa antes de algo, escribí «(pausa)». "
           "No menciones la hora ni la fecha salvo que te las pregunten o importen para lo que charlan.")
CLAUDE_MODEL = "haiku"  # ~1.4 s por turno vs ~1.7 s del modelo por defecto, y gasta menos cuota
CLAUDE_TIMEOUT_S = 4     # pasado esto, responde Qwen
QWEN_HEADSTART_S = 1.5   # si Claude no respondió en este tiempo, Qwen ya empieza a pensar
OLLAMA = "http://127.0.0.1:11434/api/chat"
QWEN = "qwen3:8b"
QWEN_HISTORY = 10   # últimos intercambios que ve Qwen (Claude recuerda la charla solo)


class Brain:
    def __init__(self, extra=""):
        self.system = PERSONA + (" " + extra if extra else "")   # extra: memoria de ale, etc.
        self.history = []
        self.lock = threading.Lock()   # un solo lector de Claude a la vez
        self.pool = ThreadPoolExecutor(max_workers=4)
        self._start_claude()
        # Calentar los dos a la vez: el primer turno de Claude es lento, y Qwen tiene que entrar a la GPU
        warm = self.pool.submit(self._claude, "Prueba de sistema: respondé solo 'ok'.")
        try:
            self._qwen([{"role": "user", "content": "hola"}])
            log.info(f"{QWEN} listo de respaldo")
        except Exception as e:
            log.warning(f"Qwen no disponible ({e}): sin respaldo local")
        warm.result()

    def _start_claude(self):
        # Proceso persistente: sin arranque por turno (~1.5 s menos) y con memoria de la charla.
        # Sin herramientas, MCP ni settings del usuario: solo charla, lo más liviano posible.
        self.claude = subprocess.Popen(
            ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
             "--model", CLAUDE_MODEL, "--system-prompt", self.system, "--tools", "", "--strict-mcp-config", "--setting-sources", ""],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", bufsize=1)
        log.info(f"Claude ({CLAUDE_MODEL}) iniciado")

    def _claude(self, text, deltas=None):
        """Respuesta completa de Claude; si se pasa `deltas` (una cola), va dejando ahí el texto a medida que llega."""
        with self.lock:   # si el turno anterior se pasó de tiempo, esperamos a que termine
            if self.claude.poll() is not None:
                log.warning("Claude se cerró, lo reinicio")
                self._start_claude()
            msg = {"type": "user", "message": {"role": "user", "content": text}}
            self.claude.stdin.write(json.dumps(msg) + "\n")
            self.claude.stdin.flush()
            for line in self.claude.stdout:
                event = json.loads(line)
                if deltas is not None and event.get("type") == "stream_event":
                    delta = event["event"].get("delta", {})
                    if delta.get("type") == "text_delta":
                        deltas.put(delta["text"])
                if event.get("type") == "result":
                    return event.get("result", "").strip()
            raise RuntimeError("Claude terminó sin responder")

    def _qwen(self, messages, cancel=None, system=None):
        """Pide a Qwen en streaming: si `cancel` se activa, corta la conexión y Ollama deja de generar
        (si no, una respuesta descartada seguiría ocupando la GPU y haría esperar a la siguiente)."""
        body = {"model": QWEN, "stream": True, "think": False, "keep_alive": -1,
                "messages": [{"role": "system", "content": system or self.system}] + messages}
        req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
        parts = []
        with urllib.request.urlopen(req, timeout=60) as r:
            for line in r:
                if cancel is not None and cancel.is_set():
                    return None
                parts.append(json.loads(line)["message"]["content"])
        return "".join(parts).strip()

    def ask(self, text):
        """Devuelve (respuesta, quién respondió)."""
        t = time.perf_counter()
        messages = self.history[-QWEN_HISTORY * 2:] + [{"role": "user", "content": text}]
        claude = self.pool.submit(self._claude, text)
        cancel = threading.Event()
        try:   # Claude suele tardar ~1 s: Qwen arranca solo si se demora, para no ocupar la GPU de gusto
            answer, who = claude.result(timeout=QWEN_HEADSTART_S), "claude"
        except TimeoutError:
            qwen = self.pool.submit(self._qwen, messages, cancel)
            answer, who = self._claude_or_qwen(claude, qwen, CLAUDE_TIMEOUT_S - QWEN_HEADSTART_S)
        except Exception:
            answer, who = self._claude_or_qwen(claude, self.pool.submit(self._qwen, messages, cancel), 0)
        cancel.set()   # si ganó Claude, Qwen deja de generar
        self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        log.info(f"Respondió {who} en {(time.perf_counter() - t) * 1000:.0f} ms: {answer!r}")
        return answer, who

    def stream(self, text):
        """Función 23: como ask(), pero va devolviendo pedazos para decir apenas Claude los escribe.
        Al terminar, self.last = (respuesta completa, quién). Si Claude no empieza a escribir en
        QWEN_HEADSTART_S, sigue como ask() (Qwen de respaldo) y devuelve todo junto al final."""
        t = time.perf_counter()
        deltas = queue.Queue()
        claude = self.pool.submit(self._claude, text, deltas)
        try:
            first = deltas.get(timeout=QWEN_HEADSTART_S)
        except queue.Empty:
            first = None
        if first is None:   # Claude lento (o caído): igual que siempre, con Qwen compitiendo
            messages = self.history[-QWEN_HISTORY * 2:] + [{"role": "user", "content": text}]
            cancel = threading.Event()
            qwen = self.pool.submit(self._qwen, messages, cancel)
            answer, who = self._claude_or_qwen(claude, qwen, CLAUDE_TIMEOUT_S - QWEN_HEADSTART_S)
            cancel.set()
            yield from _speakable(iter([answer]))
        else:
            def pieces():
                yield first
                while not claude.done() or not deltas.empty():
                    try:
                        yield deltas.get(timeout=0.05)
                    except queue.Empty:
                        pass
            yield from _speakable(pieces())
            answer, who = claude.result(), "claude"
        self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        log.info(f"Respondió {who} (en streaming) en {(time.perf_counter() - t) * 1000:.0f} ms: {answer!r}")
        self.last = (answer, who)

    def deep(self, text, model="sonnet", timeout=90):
        """Catálogo 11: una pregunta difícil al modelo grande, de una vez (sin tocar el proceso de Haiku),
        con la charla reciente como contexto. Queda en el historial como cualquier turno."""
        t = time.perf_counter()
        recent = "\n".join(f"{'Ale' if m['role'] == 'user' else 'Vos'}: {m['content']}" for m in self.history[-8:])
        prompt = (f"Charla reciente:\n{recent}\n\n" if recent else "") + f"Ale ahora dice: {text}"
        out = subprocess.run(["claude", "-p", "--model", model, "--system-prompt", self.system, "--tools", "", "--strict-mcp-config",
                              "--setting-sources", ""], input=prompt, capture_output=True, text=True, encoding="utf-8",
                             timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        answer = out.stdout.strip()
        if not answer:
            raise RuntimeError("el modelo grande no respondió")
        self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        log.info(f"Respondió {model} en {(time.perf_counter() - t) * 1000:.0f} ms: {answer!r}")
        return answer, model

    def ask_local(self, text, extra=""):
        """Solo Qwen, en la PC: para lo privado (nunca pasa por Claude)."""
        t = time.perf_counter()
        messages = self.history[-QWEN_HISTORY * 2:] + [{"role": "user", "content": text}]
        answer = self._qwen(messages, system=self.system + (" " + extra if extra else ""))
        self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        log.info(f"Respondió qwen (privado) en {(time.perf_counter() - t) * 1000:.0f} ms")   # sin el texto en el log
        return answer, "qwen"

    def _claude_or_qwen(self, claude, qwen, wait_s):
        """Espera a Claude hasta wait_s; si tarda o falla, Qwen; si Qwen también falla, Claude igual."""
        try:
            return claude.result(timeout=wait_s), "claude"
        except Exception as e:
            log.warning(f"Claude {'tarda' if isinstance(e, TimeoutError) else f'falló ({e})'}, paso a Qwen")
        try:
            return qwen.result(), "qwen"
        except Exception as e:
            log.warning(f"Qwen falló ({e}), espero a Claude")
            return claude.result(), "claude"


_SENTENCE_END = re.compile(r"(?<=[.!?…,;:])\s+")
_CONNECTOR = re.compile(r" (?=(?:y|que|pero|porque|con|sobre|cuando|donde|para|aunque|mientras|así|si) )")
_HIDDEN = re.compile(r"\s*(?:RECORDAR|ÁNIMO|ANIMO|RESPUESTA)\b:?")   # lo que va de ahí en adelante no se dice


def _speakable(texts, min_len=15):
    """Junta el texto que va llegando y suelta frases enteras (o pedazos hasta una coma de min_len o más),
    sin la parte RECORDAR. El primer pedazo sale apenas hay una coma: así Her empieza a hablar antes."""
    buf, said = "", 0
    for text in texts:
        buf += text
        visible = _HIDDEN.split(buf)[0]
        pending = visible[said:]
        cut = None
        for m in _SENTENCE_END.finditer(pending):
            if len(pending[:m.start()].strip()) >= min_len or pending[m.start() - 1] in ".!?…":
                cut = m.end()
        if not cut and not said and len(pending) >= 45:   # 1ª frase larga: se corta antes de un conector
            m = _CONNECTOR.search(pending, 25)           # (Kokoro tarda ~12 ms por letra en el 1er pedazo)
            cut = m.start() + 1 if m else None
        if cut:
            piece = pending[:cut].strip()
            said += cut
            if piece:
                yield piece
        if _HIDDEN.search(buf):
            continue
    rest = _HIDDEN.split(buf)[0][said:].strip()
    if rest:
        yield rest
