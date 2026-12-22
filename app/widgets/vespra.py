"""Reprodutor dos sprites da Vespra. O relógio da DG é somente leitura."""

from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QWidget


ASSETS = Path(__file__).resolve().parents[2] / "assets" / "vespra"
SIZE = 160
COLUMNS = 10
FRAMES = {
    "idle": 150, "adormecer": 36, "descansando": 84, "acordar": 30,
    "perceber": 18, "atenta": 60, "relaxar": 18, "abrir": 18,
    "alerta": 36, "recolher": 18, "comemorar": 60, "irritada": 60,
}


class Vespra(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Vespra · Clique para comemorar ou use o botão direito para irritá-la.")
        self.opacity = 1.0
        self.sheets = {}
        self.clock = QTimer(self)
        self.clock.setTimerType(Qt.TimerType.PreciseTimer)
        self.clock.setInterval(33)
        self.clock.timeout.connect(self.advance)
        self.rest = QTimer(self)
        self.rest.setSingleShot(True)
        self.rest.setInterval(30000)
        self.rest.timeout.connect(self._sleep)
        self.reset()

    def reset(self):
        self.target = "idle"
        self.reaction = None
        self._play("idle")
        self.rest.stop()
        if self.isVisible():
            self.rest.start()

    def _play(self, clip):
        self.clip = clip
        self.frame = 0
        self.update()

    def _sleep(self):
        if self.target == "idle" and self.clip == "idle":
            self._play("adormecer")

    def set_countdown(self, remaining, visual_alerts):
        target = "alerta" if visual_alerts and 0 < remaining <= 3 else "atenta"
        if target == self.target:
            return
        self.target = target
        self.rest.stop()
        if self.clip in ("descansando", "adormecer"):
            self._play("acordar")
        elif self.clip == "idle":
            self._play("perceber")
        if target == "alerta":
            self.reaction = None
            if self.clip in ("atenta", "comemorar", "irritada", "relaxar"):
                self._play("abrir")
        elif self.clip in ("abrir", "alerta"):
            self._play("recolher")

    def react(self, button):
        # O alerta tem prioridade sobre brincadeiras durante a contagem.
        if self.target == "alerta" or self.clip in ("irritada", "comemorar"):
            return
        self.rest.stop()
        self.reaction = "irritada" if button == Qt.MouseButton.RightButton else "comemorar"
        if self.clip in ("adormecer", "descansando"):
            self._play("acordar")
        elif self.clip == "idle":
            self._play("perceber")
        elif self.clip == "atenta":
            self._next_pose()

    def _next_pose(self):
        if self.target == "alerta":
            self._play("abrir")
        elif self.reaction:
            self._play(self.reaction)
            self.reaction = None
        else:
            self._play("relaxar" if self.target == "idle" else "atenta")

    def advance(self):
        self.frame += 1
        if self.frame < FRAMES[self.clip]:
            self.update()
            return
        if self.clip == "adormecer":
            self._play("descansando")
        elif self.clip == "acordar":
            self._play("perceber")
        elif self.clip == "abrir":
            self._play("alerta")
        elif self.clip == "relaxar":
            if self.reaction or self.target != "idle":
                self._play("perceber")
            else:
                self.reset()
        elif self.clip in ("perceber", "recolher", "comemorar", "irritada"):
            self._next_pose()
        else:
            self._play(self.clip)

    def showEvent(self, event):
        super().showEvent(event)
        self.clock.start()
        if self.clip == "idle":
            self.rest.start()

    def hideEvent(self, event):
        self.clock.stop()
        self.rest.stop()
        self.sheets.clear()
        super().hideEvent(event)

    def paintEvent(self, event):
        if self.clip not in self.sheets:
            self.sheets[self.clip] = QImage(str(ASSETS / (self.clip + ".webp")))
        sheet = self.sheets[self.clip]
        row, column = divmod(self.frame, COLUMNS)
        source = QRect(column * SIZE, row * SIZE, SIZE, SIZE)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(self.opacity)
        painter.drawImage(self.rect(), sheet, source)
        painter.end()
