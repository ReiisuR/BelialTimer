from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QFrame,
    QPushButton,
    QVBoxLayout,
    QWidget
)

from .vespra import Vespra
from .header_widget import BELIAL_ELBOW_ART, BELIAL_ART_OPTIONS, HeaderArtWidget


class CompactWindow(QWidget):

    position_changed = Signal()

    def __init__(
        self,
        start_callback,
        restore_callback,
        close_callback
    ):

        super().__init__(
            None,
            Qt.WindowType.Tool
            |
            Qt.WindowType.FramelessWindowHint
            |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True
        )

        self.setFixedSize(380, 330)

        self.setToolTip(
            "Dê duplo clique para voltar à Central de DGs."
        )

        self._drag_position = None
        self._build_ui(
            start_callback,
            restore_callback,
            close_callback
        )

        self.installEventFilter(self)

        for child in self.findChildren(QWidget):
            child.installEventFilter(self)

        self.hide()

    def set_character_art(self, art_name):
        paths = {**BELIAL_ART_OPTIONS, "cotovelo": BELIAL_ELBOW_ART}
        if art_name not in paths and art_name != "vespra":
            raise ValueError("Arte compacta desconhecida: {}".format(art_name))
        self.character_art.setVisible(art_name != "vespra")
        self.vespra.setVisible(art_name == "vespra")
        if art_name == "vespra":
            return
        self.character_art.set_image_path(paths[art_name])
        self.character_art.set_mirrored_horizontally(art_name == "deitada")
        self.character_art.update()
        self.content_panel.raise_()

    def set_background_opacity(self, opacity):

        opacity = max(0, min(100, int(opacity)))
        alpha = opacity / 100
        self.content_panel.setStyleSheet("""
            QWidget#compactPanel {{
                background: rgba(16, 19, 28, {alpha:.2f});
                border: 1px solid rgba(100, 83, 65, {alpha:.2f});
                border-radius: 14px;
            }}
        """.format(alpha=alpha))
        self.character_art.set_background_opacity(alpha)
        self.vespra.opacity = alpha
        self.vespra.update()

    def _build_ui(
        self,
        start_callback,
        restore_callback,
        close_callback
    ):

        # A arte tem uma área exclusiva: não cobre o cronômetro nem os botões.
        self.character_art = HeaderArtWidget(self, image_path=BELIAL_ELBOW_ART)
        self.character_art.setGeometry(12, 0, self.width() - 24, 126)
        self.vespra = Vespra(self)
        self.vespra.setGeometry((self.width() - 126) // 2, 0, 126, 126)
        self.vespra.hide()
        self._pet_press = None
        self.content_panel = QWidget(self)
        self.content_panel.setObjectName("compactPanel")
        self.content_panel.setGeometry(8, 126, self.width() - 16, self.height() - 134)

        layout = QVBoxLayout(self.content_panel)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)
        title = QLabel("PESADELO · BELIAL")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #E9BC82; background: transparent;")
        title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        secondary = """
            QPushButton { color: #F3F5F9; background: #252E40; border: 1px solid #43516B; border-radius: 6px; padding: 0 5px; font-weight: 600; }
            QPushButton:hover { background: #34415A; border-color: #E9BC82; }
            QPushButton:focus { border-color: #E9BC82; }
        """
        self.close_button = QPushButton("X", self.content_panel)
        self.close_button.setFixedSize(26, 26)
        self.close_button.setToolTip("Fechar o timer.")
        self.close_button.setStyleSheet(secondary)
        self.close_button.clicked.connect(close_callback)
        self.restore_button = QPushButton("NORMAL", self.content_panel)
        self.restore_button.setFixedSize(72, 26)
        self.restore_button.setToolTip("Voltar à janela principal.")
        self.restore_button.setStyleSheet(secondary)
        self.restore_button.clicked.connect(restore_callback)
        header = QGridLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setHorizontalSpacing(4)
        header.setColumnMinimumWidth(0, self.restore_button.width())
        header.setColumnMinimumWidth(2, self.restore_button.width())
        header.setColumnStretch(1, 1)
        header.addWidget(self.restore_button, 0, 0, Qt.AlignmentFlag.AlignLeft)
        header.addWidget(title, 0, 1, Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self.close_button, 0, 2, Qt.AlignmentFlag.AlignRight)

        self.mechanic_label = QLabel("AGUARDANDO...", self.content_panel)
        self.mechanic_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mechanic_label.setFixedHeight(24)
        self.mechanic_label.setStyleSheet("color: #F3F5F9; background: transparent;")
        self.mechanic_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.countdown_label = QLabel("--", self.content_panel)
        self.countdown_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.countdown_label.setFixedHeight(62)
        self.countdown_label.setStyleSheet("color: #ffffff; background: transparent;")
        self.countdown_label.setFont(QFont("Consolas", 36, QFont.Weight.Bold))

        self.start_button = QPushButton("INICIAR TIMER", self.content_panel)
        self.start_button.setFixedHeight(30)
        self.start_button.setStyleSheet("""
            QPushButton { color: #211A12; background: #E9BC82; border: 1px solid #E9BC82; border-radius: 7px; padding: 0 8px; font-weight: 700; }
            QPushButton:hover { background: #F4D5AB; }
            QPushButton:focus { border-color: #FFFFFF; }
            QPushButton:disabled { color: #ACB7CB; background: #252E40; border-color: #43516B; }
        """)
        self.start_button.clicked.connect(start_callback)
        self.next_label = QLabel("PRÓXIMA: --", self.content_panel)
        self.next_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.next_label.setFixedHeight(19)
        self.next_label.setStyleSheet("color: #ACB7CB; background: transparent;")
        self.next_label.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))

        divider = QFrame(self.content_panel)
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: #354056; border: none;")
        layout.addLayout(header)
        layout.addWidget(divider)
        layout.addWidget(self.mechanic_label)
        layout.addWidget(self.countdown_label)
        layout.addWidget(self.next_label)
        layout.addWidget(self.start_button)
        self.set_background_opacity(100)
        self.content_panel.raise_()

    def eventFilter(
        self,
        watched,
        event
    ):

        if isinstance(watched, QPushButton):
            return super().eventFilter(watched, event)

        if watched is self.vespra:
            if event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.RightButton:
                    self.vespra.react(event.button())
                    return True
                self._pet_press = event.globalPosition().toPoint()
            elif event.type() == QEvent.Type.MouseButtonRelease and self._pet_press is not None:
                delta = event.globalPosition().toPoint() - self._pet_press
                self._pet_press = None
                if event.button() == Qt.MouseButton.LeftButton and delta.manhattanLength() < 5:
                    self.vespra.react(event.button())

        if event.type() == QEvent.Type.MouseButtonDblClick:
            self._drag_position = None
            self.restore_button.click()
            return True

        if (
            event.type() == QEvent.Type.MouseButtonPress
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )
            return True

        if (
            event.type() == QEvent.Type.MouseMove
            and self._drag_position is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.move(
                event.globalPosition().toPoint()
                - self._drag_position
            )
            return True

        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._drag_position = None
            return True

        return super().eventFilter(watched, event)

    def moveEvent(self, event):

        super().moveEvent(event)
        self.position_changed.emit()
