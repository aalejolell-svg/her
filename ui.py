"""Nivel 5: la parte visual de Her, en un proceso aparte (la charla no la espera nunca).
Función 32: núcleo de partículas a pantalla completa en el monitor izquierdo que reacciona a la voz.
Es una ventana común: no queda encima de todo ni es transparente; si abrís algo ahí, lo tapa.
Recibe los mensajes de Her por UDP (ui_bus.py)."""
import ctypes
import ctypes.wintypes
import json
import math
import socket
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from datetime import datetime

from PySide6.QtWidgets import QApplication, QFrame, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

import frames
import ui_bus

N = 1600                 # partículas
W, H = 640, 360          # se dibuja chico y se escala (liviano): 1/9 de los píxeles de 1080p
FPS = 30
SUBTITLE_LINGER_S = 3.0  # el subtítulo queda un poco después de que Her se calla
IDLE_FPS = 15           # sin voz alcanza con menos: la respiración es lenta


def fibonacci_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(theta) * np.sin(phi), np.sin(theta) * np.sin(phi), np.cos(phi)], 1).astype(np.float32)


class Bus:
    """Lee lo que manda Her sin bloquear."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", ui_bus.PORT))
        self.sock.setblocking(False)

    def poll(self):
        out = []
        while True:
            try:
                out.append(json.loads(self.sock.recv(65536)))
            except (BlockingIOError, ConnectionResetError):
                return out
            except ValueError:
                continue


class Core(QWidget):
    """El núcleo: una nube de partículas que respira sola y late con la voz (la de Her y la tuya)."""

    def __init__(self, bus):
        super().__init__()
        self.bus = bus
        self.setWindowTitle("Her — núcleo")
        self.setStyleSheet("background: black;")
        self.base = fibonacci_sphere(N)
        self.jitter = np.random.default_rng(1).normal(0, 1, (N, 3)).astype(np.float32)
        self.t0 = time.perf_counter()
        self.her_level = 0.0     # 0..1, voz de Her
        self.mic_level = 0.0     # 0..1, tu voz
        self.level = 0.0         # suavizado
        self.buf = np.zeros((H, W), np.float32)
        self.frame_ms = 0.0
        self.subtitle = ""          # función 33: lo que Her está diciendo
        self.subtitle_until = 0.0   # se desvanece un rato después de que termina
        self.subtitles_on = True
        self.listeners = []         # otras ventanas que también reciben los mensajes de Her
        self.state = "idle"         # función 36: el color sigue al estado
        self.color = np.array(CORE_COLORS["idle"], np.float32)
        self.spin = 0.25            # vueltas: más rápido cuando piensa
        self.angle = 0.0
        self.last_t = 0.0
        self.timer = QTimer(self, timeout=self.tick)
        self.timer.start(1000 // FPS)

    def handle(self, msg):
        k = msg["k"]
        if k == "her_level":
            self.her_level = msg["v"]
        elif k == "mic_level":
            self.mic_level = msg["v"]
        elif k == "state":
            self.state = msg["state"] if msg["state"] in CORE_COLORS else "idle"
        elif k == "say":
            self.subtitle, self.subtitle_until = msg["text"], float("inf")
        elif k == "say_end":
            self.subtitle_until = time.perf_counter() + SUBTITLE_LINGER_S
        elif k == "frames":
            frames.set_on(msg["on"])
        elif k == "subtitles":
            self.subtitles_on = msg["on"]
        elif k == "quit":
            QApplication.quit()
        elif k == "snapshot":   # para probar sin tocar tus ventanas: guarda lo que dibuja
            self.grab().scaled(960, 540).save(msg["path"])

    def tick(self):
        for msg in self.bus.poll():
            self.handle(msg)
            for other in self.listeners:
                other.handle(msg)
        self.mic_level *= 0.85   # si dejan de llegar niveles, se apaga solo
        self.her_level *= 0.9
        self.color += (np.array(CORE_COLORS[self.state], np.float32) - self.color) * 0.12   # transición suave
        self.spin += ((1.4 if self.state == "thinking" else 0.25) - self.spin) * 0.08
        target = max(self.her_level, self.mic_level * 0.7)
        self.level += (target - self.level) * (0.5 if target > self.level else 0.15)
        calm = self.level < 0.03 and self.state in ("idle", "dnd", "sleep") and abs(self.spin - 0.25) < 0.05
        self.timer.setInterval(1000 // (IDLE_FPS if calm else FPS))   # en reposo, menos cuadros
        if not self.isMinimized():
            self.update()

    def render(self, t):
        start = time.perf_counter()
        lv = self.level
        breath = 0.04 * math.sin(t * 1.3)
        pts = self.base * (1 + breath + lv * 0.35) + self.jitter * (0.01 + lv * 0.06) * math.sin(t * 7)
        self.angle += self.spin * (t - self.last_t)
        self.last_t = t
        a, b = self.angle, 0.35 + 0.1 * math.sin(t * 0.2)
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        x = pts[:, 0] * ca - pts[:, 2] * sa
        z = pts[:, 0] * sa + pts[:, 2] * ca
        y = pts[:, 1] * cb - z * sb
        z = pts[:, 1] * sb + z * cb
        scale = H * 0.3 / (1.6 - z * 0.4)
        px = (W / 2 + x * scale).astype(np.int32)
        py = (H / 2 + y * scale).astype(np.int32)
        ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
        self.buf *= 0.55   # estela corta
        np.add.at(self.buf, (py[ok], px[ok]), (0.35 + 0.65 * (z[ok] + 1) / 2) * (0.6 + lv))
        glow = _blur(self.buf)
        img = np.clip(self.buf * 0.9 + glow * 2.2, 0, 1)
        self.frame_ms = self.frame_ms * 0.95 + (time.perf_counter() - start) * 1000 * 0.05
        return img

    def paintEvent(self, _):
        img = self.render(time.perf_counter() - self.t0)
        rgb = np.empty((H, W, 4), np.uint8)
        col = self.color * (0.45 if self.state in ("dnd", "sleep") else 1.0)   # en pausa, más apagado
        for i, c in enumerate(col[::-1]):   # BGRA
            rgb[..., i] = (img * c * 255).astype(np.uint8)
        rgb[..., 3] = 255
        q = QImage(rgb.data, W, H, W * 4, QImage.Format_RGB32)
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        side = self.rect()
        p.drawImage(side, q)
        self.draw_subtitle(p)
        p.end()

    def draw_subtitle(self, p):
        """Función 33: subtítulo debajo del núcleo, que se apaga despacio al terminar."""
        left = self.subtitle_until - time.perf_counter()
        if not self.subtitles_on or not self.subtitle or left <= 0:
            return
        alpha = int(255 * min(1.0, left / 0.8)) if left != float("inf") else 255
        r = self.rect()
        box = r.adjusted(r.width() // 8, int(r.height() * 0.74), -r.width() // 8, -int(r.height() * 0.06))
        p.setFont(QFont("Segoe UI", max(14, r.height() // 36)))
        p.setPen(QColor(200, 235, 255, alpha))
        p.drawText(box, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.subtitle)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.showMinimized()
        elif e.key() == Qt.Key_S:   # S: subtítulos sí/no
            self.subtitles_on = not self.subtitles_on


def _blur(a):
    """Brillo difuso barato: se achica 4 veces, se difumina ahí (caja separable) y se vuelve a agrandar."""
    h, w = a.shape
    small = a.reshape(h // 4, 4, w // 4, 4).mean((1, 3))
    for axis in (0, 1):
        for _ in range(2):
            small = (small + np.roll(small, 1, axis) + np.roll(small, -1, axis)
                     + np.roll(small, 2, axis) + np.roll(small, -2, axis)) / 5
    up = np.repeat(np.repeat(small, 4, 0), 4, 1)
    return (up + np.roll(up, 2, 0) + np.roll(up, 2, 1) + np.roll(np.roll(up, 2, 0), 2, 1)) / 4


CORE_COLORS = {"idle": (0.30, 0.75, 1.0), "listening": (0.25, 1.0, 0.95), "thinking": (1.0, 0.68, 0.22),
               "speaking": (0.75, 0.92, 1.0), "dnd": (0.55, 0.45, 0.95), "sleep": (0.45, 0.5, 0.55)}
STATES = {"idle": ("En espera", "#5fb8d6"), "listening": ("Escuchando", "#4fe3ff"),
          "thinking": ("Pensando", "#ffb547"), "speaking": ("Hablando", "#e8f6ff"),
          "dnd": ("No molestar", "#8a7bd1"), "sleep": ("Descansando", "#55606a")}
DESK_CSS = """
QWidget#desk { background: #070b10; }
QFrame.panel { background: #0c141c; border: 1px solid #16303d; border-radius: 10px; }
QLabel { color: #b9d9e6; font-family: 'Segoe UI'; font-size: 13px; }
QLabel.title { color: #4fc3e0; font-size: 11px; letter-spacing: 2px; font-weight: 600; }
QLabel#clock { color: #e6f7ff; font-size: 46px; font-weight: 300; }
QLabel#state { font-size: 18px; }
"""


STATE_FILE = Path(__file__).with_name("ui_state.json")   # qué paneles dejaste minimizados


def _ui_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class Panel(QFrame):
    """Función 35: panel minimizable: clic en el título lo pliega o despliega (y se acuerda)."""

    def __init__(self, title, grow=False):
        super().__init__()
        self.title, self.grow = title, grow
        self.setProperty("class", "panel")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 12)
        self.head = QPushButton(cursor=Qt.PointingHandCursor, flat=True)
        self.head.setStyleSheet("QPushButton { color: #4fc3e0; font: 600 11px 'Segoe UI'; letter-spacing: 2px;"
                                " text-align: left; border: none; padding: 0; }")
        self.head.clicked.connect(self.toggle)
        outer.addWidget(self.head)
        self.body = QWidget()
        self.box = QVBoxLayout(self.body)
        self.box.setContentsMargins(0, 4, 0, 0)
        outer.addWidget(self.body, 1)
        self.set_open(not _ui_state().get("closed", {}).get(title, False))

    def set_open(self, on):
        self.body.setVisible(on)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding if on and self.grow else QSizePolicy.Maximum)
        self.head.setText(("▾  " if on else "▸  ") + self.title.upper())

    def toggle(self):
        self.set_open(not self.body.isVisible())
        state = _ui_state()
        state.setdefault("closed", {})[self.title] = not self.body.isVisible()
        STATE_FILE.write_text(json.dumps(state), encoding="utf-8")


class Desk(QWidget):
    """Función 34: escritorio principal liviano (monitor principal): hora, estado, avisos y charla.
    Ventana común y angosta al costado: no tapa nada que no quieras, se mueve y se minimiza como cualquiera."""
    CHAT_LINES = 14

    def __init__(self):
        super().__init__()
        self.setObjectName("desk")
        self.setWindowTitle("Her")
        self.setStyleSheet(DESK_CSS)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)
        self.p_time, self.p_state = Panel("Hora"), Panel("Estado")
        self.p_notes, self.p_chat = Panel("Avisos"), Panel("Charla", grow=True)
        self.clock, self.date = QLabel(objectName="clock"), QLabel()
        self.p_time.box.addWidget(self.clock)
        self.p_time.box.addWidget(self.date)
        self.state, self.detail = QLabel(objectName="state"), QLabel()
        self.p_state.box.addWidget(self.state)
        self.p_state.box.addWidget(self.detail)
        self.notes = QLabel(wordWrap=True)
        self.p_notes.box.addWidget(self.notes)
        self.chat = QLabel(wordWrap=True, textFormat=Qt.RichText)
        self.chat.setAlignment(Qt.AlignTop)
        self.p_chat.box.addWidget(self.chat, 1)
        for p in (self.p_time, self.p_state, self.p_notes, self.p_chat):
            lay.addWidget(p)
        lay.addStretch(1)
        self.lines, self.reminders, self.alerts = [], [], []
        self.set_state("idle")
        self.refresh_notes()
        self.tick()
        QTimer(self, timeout=self.tick, interval=1000).start()   # el reloj: una vez por segundo, nada más

    def tick(self):
        now = datetime.now()
        self.clock.setText(now.strftime("%H:%M"))
        days = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
        months = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                  "octubre", "noviembre", "diciembre"]
        self.date.setText(f"{days[now.weekday()]} {now.day} de {months[now.month - 1]}")

    def set_state(self, state, detail=""):
        name, color = STATES.get(state, STATES["idle"])
        self.state.setText(f"<span style='color:{color}'>●</span>&nbsp; {name}")
        if detail:
            self.detail.setText(detail)

    def refresh_notes(self):
        items = [f"⏰ {r}" for r in self.reminders] + [f"💡 {a}" for a in self.alerts[-3:]]
        self.notes.setText("<br>".join(items) if items else "<span style='color:#4a6470'>Nada pendiente.</span>")

    def handle(self, msg):
        k = msg["k"]
        if k == "state":
            self.set_state(msg["state"], msg.get("detail", ""))
        elif k == "chat":
            who = "<b style='color:#4fe3ff'>Her</b>" if msg["who"] == "her" else "<b style='color:#ffb547'>Vos</b>"
            text = msg["text"].replace("&", "&amp;").replace("<", "&lt;")
            self.lines = (self.lines + [f"{who}&nbsp; {text}"])[-self.CHAT_LINES:]
            self.chat.setText("<br><br>".join(self.lines))
        elif k == "reminders":
            self.reminders = msg["items"]
            self.refresh_notes()
        elif k == "notice":
            self.alerts.append(msg["text"])
            self.refresh_notes()
        elif k == "desk_snapshot":
            self.grab().save(msg["path"])


class AltJ:
    """Función 35: Alt+J en cualquier lado muestra u oculta a Her (núcleo y escritorio).
    Atajo global de Windows (RegisterHotKey) en un hilo propio; la ventana lo lee en su timer."""
    MOD_ALT, MOD_NOREPEAT, WM_HOTKEY = 0x1, 0x4000, 0x312

    def __init__(self):
        self.pressed = threading.Event()
        self.ok = threading.Event()
        threading.Thread(target=self.loop, daemon=True).start()
        self.ok.wait(1)

    def loop(self):
        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, 1, self.MOD_ALT | self.MOD_NOREPEAT, ord("J")):
            return   # otro programa ya usa Alt+J
        self.ok.set()
        msg = ctypes.wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == self.WM_HOTKEY:
                self.pressed.set()


def toggle_all(windows):
    """Si están a la vista, se minimizan; si no, vuelven (sin quedar 'siempre encima')."""
    showing = any(w.isVisible() and not w.isMinimized() for w in windows)
    for w in windows:
        if showing:
            w.showMinimized()
        else:
            w.showNormal()
            w.raise_()
            w.activateWindow()


def left_screen(app):
    """El monitor izquierdo (o el único que haya)."""
    return min(app.screens(), key=lambda s: s.geometry().x())


def main():
    app = QApplication(sys.argv)
    try:
        bus = Bus()
    except OSError:
        return   # ya hay una pantalla de Her abierta
    core = Core(bus)
    screen = left_screen(app)
    core.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)   # sin marco, pero NO "siempre encima"
    core.setGeometry(screen.geometry())
    core.show()
    core.windowHandle().setScreen(screen)
    core.setGeometry(screen.geometry())
    desk = Desk()
    core.listeners.append(desk)
    main_area = app.primaryScreen().availableGeometry()
    desk.setGeometry(main_area.right() - 400, main_area.top() + 40, 380, main_area.height() - 80)
    desk.show()
    frames.start()
    app.aboutToQuit.connect(frames.restore_all)   # al cerrar, cada ventana vuelve a su color
    hotkey = AltJ()
    if not hotkey.ok.is_set():
        print("Alt+J ya lo usa otro programa")

    def check_hotkey():
        if hotkey.pressed.is_set():
            hotkey.pressed.clear()
            toggle_all([core, desk])
    QTimer(core, timeout=check_hotkey, interval=100).start()
    app.exec()


if __name__ == "__main__":
    main()
