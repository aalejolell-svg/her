"""Nivel 5: la parte visual de Her, en un proceso aparte (la charla no la espera nunca).
Monitor izquierdo: el HUD del Jarvis viejo tal cual (núcleo de partículas Three.js, paneles, fuentes,
subtítulos y apertura), en una ventana común de Edge (hud_server.py). Monitor principal: el escritorio liviano.
Ninguna ventana queda encima de todo ni es transparente. Recibe los mensajes de Her por UDP (ui_bus.py)."""
import ctypes
import ctypes.wintypes
import json
import socket
import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

import frames
import hud_server
import ui_bus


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


class Hub:
    """Reparte cada mensaje de Her: al HUD del monitor izquierdo, al escritorio y a lo propio de esta ventana."""

    def __init__(self, bus):
        self.bus = bus
        self.listeners = []
        self.timer = QTimer(timeout=self.tick, interval=16)
        self.timer.start()

    def tick(self):
        for msg in self.bus.poll():
            k = msg.get("k")
            if k == "frames":
                frames.set_on(msg["on"])
            elif k == "quit":
                QApplication.quit()
            elif k == "hud?":
                reply(msg, shown=hud_server.is_shown(), window=bool(hud_server.find_window()), **hud_server.stats)
            hud_server.publish(msg)
            for other in self.listeners:
                other.handle(msg)


def reply(msg, **data):
    """Respuesta para pruebas, a quien preguntó."""
    if "port" in msg:
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(json.dumps(data).encode(), ("127.0.0.1", msg["port"]))


STATES = {"idle": ("En espera", "#087BFF"), "listening": ("Escuchando", "#00CFFF"),
          "thinking": ("Pensando", "#BDEFFF"), "speaking": ("Hablando", "#EAF9FF"),
          "dnd": ("No molestar", "#8A5CFF"), "sleep": ("Descansando", "#3A4A5A")}
# Paleta Stark y fuentes del Jarvis viejo (palette.ts, PanelHost.ts, Dashboard.ts)
DESK_CSS = """
QWidget#desk { background: #05080D; }
QFrame.panel { background: transparent; }
QLabel { color: #CFEFFF; font-family: 'Segoe UI Variable Text', 'Segoe UI'; font-size: 13px; }
QLabel#clock { color: #F0FBFF; font-family: 'Segoe UI Variable Display', 'Segoe UI'; font-size: 54px; font-weight: 200; }
QLabel#state { font-size: 17px; color: #EAF9FF; }
QLabel#muted { color: rgba(189,239,255,128); font-size: 12px; letter-spacing: 1px; }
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
        outer.setContentsMargins(26, 16, 22, 20)
        self.head = QPushButton(cursor=Qt.PointingHandCursor, flat=True)
        self.head.setStyleSheet("QPushButton { color: #9FE6FF; font: 600 12px 'Segoe UI Variable Text'; letter-spacing: 3px;"
                                " text-align: left; border: none; padding: 0; }")
        self.head.clicked.connect(self.toggle)
        outer.addWidget(self.head)
        self.body = QWidget()
        self.box = QVBoxLayout(self.body)
        self.box.setContentsMargins(0, 14, 0, 0)
        outer.addWidget(self.body, 1)
        self.set_open(not _ui_state().get("closed", {}).get(title, False))

    def set_open(self, on):
        self.body.setVisible(on)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding if on and self.grow else QSizePolicy.Maximum)
        self.head.setText(("▾  " if on else "▸  ") + self.title.upper())

    def paintEvent(self, _):
        """Vidrio oscuro con contorno de precisión y esquinas luminosas (.jv-panel del viejo)."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        bg = QLinearGradient(0, 0, 0, r.height())
        bg.setColorAt(0, QColor(10, 24, 42, 200))
        bg.setColorAt(1, QColor(5, 10, 18, 180))
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        p.fillPath(path, bg)
        glow = QRadialGradient(0, 0, max(r.width(), r.height()) * 0.9)
        glow.setColorAt(0, QColor(0, 207, 255, 18))
        glow.setColorAt(1, QColor(0, 207, 255, 0))
        p.fillPath(path, glow)
        p.setPen(QPen(QColor(0, 207, 255, 41), 1))
        p.drawPath(path)
        # esquinas: arriba a la izquierda y abajo a la derecha
        pen = QPen(QColor(0, 207, 255, 216), 1.5)
        p.setPen(pen)
        s, m = 18, 8
        p.drawPolyline([QPointF(m, m + s), QPointF(m, m + 6), QPointF(m + 6, m), QPointF(m + s, m)])
        w, h = r.width(), r.height()
        p.drawPolyline([QPointF(w - m, h - m - s), QPointF(w - m, h - m - 6), QPointF(w - m - 6, h - m),
                        QPointF(w - m - s, h - m)])
        # línea bajo el título: degradé que se apaga
        if self.body.isVisible():
            y = self.head.geometry().bottom() + 6
            rule = QLinearGradient(20, 0, w - 20, 0)
            rule.setColorAt(0, QColor(0, 207, 255, 153))
            rule.setColorAt(0.6, QColor(0, 207, 255, 20))
            rule.setColorAt(1, QColor(0, 207, 255, 0))
            p.fillRect(QRectF(20, y, w - 40, 1), rule)
        p.end()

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
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(12)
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
        self.chat.setStyleSheet("font-size: 13px; line-height: 140%;")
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
        self.notes.setText("<br>".join(items) if items else "<span style='color:#5F7F8F'>Nada pendiente.</span>")

    def handle(self, msg):
        k = msg["k"]
        if k == "state":
            self.set_state(msg["state"], msg.get("detail", ""))
        elif k == "chat":
            who = "<b style='color:#00CFFF'>Her</b>" if msg["who"] == "her" else "<b style='color:#7FA9BD'>Vos</b>"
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
    showing = hud_server.is_shown() or any(w.isVisible() and not w.isMinimized() for w in windows)
    hud_server.show(not showing)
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
    hub = Hub(bus)
    hud_server.serve()
    g = left_screen(app).geometry()
    edge = hud_server.open_window(g.x(), g.y(), g.width(), g.height())
    desk = Desk()
    hub.listeners.append(desk)
    main_area = app.primaryScreen().availableGeometry()
    desk.setGeometry(main_area.right() - 400, main_area.top() + 40, 380, main_area.height() - 80)
    desk.show()
    frames.start()
    app.aboutToQuit.connect(frames.restore_all)   # al cerrar, cada ventana vuelve a su color
    app.aboutToQuit.connect(lambda: hud_server.close(edge))
    hotkey = AltJ()
    if not hotkey.ok.is_set():
        print("Alt+J ya lo usa otro programa")

    def check_hotkey():
        if hotkey.pressed.is_set():
            hotkey.pressed.clear()
            toggle_all([desk])
    QTimer(desk, timeout=check_hotkey, interval=100).start()
    app.exec()


if __name__ == "__main__":
    main()
