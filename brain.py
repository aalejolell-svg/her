"""Función 5: charlar con un cerebro (Claude Code CLI, con Qwen3 8B local si Claude tarda más de 4 s)."""
import json
import logging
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
           "«¡qué lindo!» ni festejando.")
CLAUDE_MODEL = "haiku"  # ~1.4 s por turno vs ~1.7 s del modelo por defecto, y gasta menos cuota
CLAUDE_TIMEOUT_S = 4     # pasado esto, responde Qwen
QWEN_HEADSTART_S = 1.5   # si Claude no respondió en este tiempo, Qwen ya empieza a pensar
OLLAMA = "http://localhost:11434/api/chat"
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
            ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
             "--model", CLAUDE_MODEL, "--system-prompt", self.system, "--tools", "", "--strict-mcp-config", "--setting-sources", ""],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", bufsize=1)
        log.info(f"Claude ({CLAUDE_MODEL}) iniciado")

    def _claude(self, text):
        with self.lock:   # si el turno anterior se pasó de tiempo, esperamos a que termine
            if self.claude.poll() is not None:
                log.warning("Claude se cerró, lo reinicio")
                self._start_claude()
            msg = {"type": "user", "message": {"role": "user", "content": text}}
            self.claude.stdin.write(json.dumps(msg) + "\n")
            self.claude.stdin.flush()
            for line in self.claude.stdout:
                event = json.loads(line)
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
