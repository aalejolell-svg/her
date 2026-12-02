"""Nivel 5: la parte visual de Her, en un proceso aparte (la charla no la espera nunca).
Función 32: núcleo de partículas a pantalla completa en el monitor izquierdo que reacciona a la voz.
Es una ventana común: no queda encima de todo ni es transparente; si abrís algo ahí, lo tapa.
Recibe los mensajes de Her por UDP (ui_bus.py)."""
import json
import math
import socket
import sys
import time

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication, QWidget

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
        self.timer = QTimer(self, timeout=self.tick)
        self.timer.start(1000 // FPS)

    def handle(self, msg):
        k = msg["k"]
        if k == "her_level":
            self.her_level = msg["v"]
        elif k == "mic_level":
            self.mic_level = msg["v"]
        elif k == "say":
            self.subtitle, self.subtitle_until = msg["text"], float("inf")
        elif k == "say_end":
            self.subtitle_until = time.perf_counter() + SUBTITLE_LINGER_S
        elif k == "subtitles":
            self.subtitles_on = msg["on"]
        elif k == "quit":
            QApplication.quit()
        elif k == "snapshot":   # para probar sin tocar tus ventanas: guarda lo que dibuja
            self.grab().scaled(960, 540).save(msg["path"])

    def tick(self):
        for msg in self.bus.poll():
            self.handle(msg)
        self.mic_level *= 0.85   # si dejan de llegar niveles, se apaga solo
        self.her_level *= 0.9
        target = max(self.her_level, self.mic_level * 0.7)
        self.level += (target - self.level) * (0.5 if target > self.level else 0.15)
        calm = self.level < 0.03
        self.timer.setInterval(1000 // (IDLE_FPS if calm else FPS))   # en reposo, menos cuadros
        if not self.isMinimized():
            self.update()

    def render(self, t):
        start = time.perf_counter()
        lv = self.level
        breath = 0.04 * math.sin(t * 1.3)
        pts = self.base * (1 + breath + lv * 0.35) + self.jitter * (0.01 + lv * 0.06) * math.sin(t * 7)
        a, b = t * 0.25, 0.35 + 0.1 * math.sin(t * 0.2)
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
        col = (0.35, 0.85, 1.0)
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
    app.exec()


if __name__ == "__main__":
    main()
