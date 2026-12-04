"""Consulta das mecânicas de Neverland fornecidas pelo usuário."""

from pathlib import Path

from PySide6.QtCore import QEvent, QFileSystemWatcher, QPoint, QRect, QTimer, Qt
from PySide6.QtGui import QGuiApplication, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (
    QDialog, QLabel, QMessageBox, QPushButton, QLayout,
    QScrollArea, QVBoxLayout, QWidget, QHBoxLayout, QSizePolicy,
)

from .config_manager import get_config_path, load_config, save_config
from .windows_hotkey import WindowHotkey


NEVERLAND_MECHANICS = (
    ("89%", "BRASÃO",
     "Use brasão. Junte o grupo em um ponto específico para evitar dano "
     "massivo em área. A sequência ocorre rapidamente."),
    ("69%", "REFLECT + MIKU OU LUCE",
     "Reflect de 100% do dano, combinado a ataque preto pesado. "
     "Use Miku ou Luce."),
    ("49%", "4 BRASÕES + PETS",
     "Use 4 brasões e elimine os pets rapidamente para evitar explosões "
     "e mortes. Mova-se para a área segura do círculo amarelo."),
    ("29%", "REFLECT + MIKU OU LUCE",
     "Reflect. Use Miku ou Luce."),
    ("9%", "BRASÃO + MIKU OU LUCE + REFLECT",
     "Use brasão e Miku ou Luce. Há reflect, skill verde e mecânica de juntar."),
    ("5%", "BRASÃO DO KIZUNA",
     "Use o brasão do Kizuna aos 5% de HP."),
    ("2%", "SKILL PRETA",
     "Skill preta aos 2% de HP."),
)


GUIDE_SIZES = {
    "full_hd": (540, 628, (140, 138, 260, 345), (152, 144, 237, 331)),
    "medium": (600, 630, (170, 139, 260, 345), (182, 145, 237, 331)),
    "small": (600, 628, (170, 138, 260, 345), (182, 144, 237, 331)),
}


def screen_size_preset(screen):
    physical_width = round(screen.geometry().width() * screen.devicePixelRatio())
    if physical_width <= 1920 or screen.availableGeometry().width() < 1600:
        return "full_hd"
    return "small"


class GuideFrame(QWidget):
    """Pinta a fonte original diretamente no backing store HiDPI do Qt."""

    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.source = QPixmap(str(image_path))
        self.preset = "small"
        self.background_opacity = 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(self.background_opacity)
        # Grade de nove partes preserva o painel enquanto acomoda a arte.
        _, _, (x, y, width, height), _ = GUIDE_SIZES[self.preset]
        target_x = (0, x, x + width, self.width())
        target_y = (0, y, y + height, self.height())
        source_x = (
            0, round(self.source.width() * 163 / 540),
            round(self.source.width() * 371 / 540), self.source.width()
        )
        source_y = (
            0, round(self.source.height() * 138 / 570),
            round(self.source.height() * 425 / 570), self.source.height()
        )
        for row in range(3):
            for column in range(3):
                target = QRect(
                    target_x[column], target_y[row],
                    target_x[column + 1] - target_x[column],
                    target_y[row + 1] - target_y[row]
                )
                source = QRect(
                    source_x[column], source_y[row],
                    source_x[column + 1] - source_x[column],
                    source_y[row + 1] - source_y[row]
                )
                painter.drawPixmap(target, self.source, source)
        painter.end()


class DungeonGuide(QDialog):
    def __init__(self, parent=None, size="auto", preferences=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("Neverland — Mecânicas por HP")
        self.setObjectName("dungeonGuide")
        self._automatic_size = size == "auto"
        preset = screen_size_preset(self.screen()) if self._automatic_size else size
        width, height, panel_geometry, opening_geometry = GUIDE_SIZES[preset]
        self.setFixedSize(width, height)
        self._drag_position = None
        self._position_tracking_ready = False
        self._persistent = preferences is None
        self._hotkey = None
        self._position_save_timer = QTimer(self)
        self._position_save_timer.setSingleShot(True)
        self._position_save_timer.setInterval(400)
        self._position_save_timer.timeout.connect(self._save_position)
        self._config_path = Path(get_config_path())
        config = preferences
        if config is None:
            config, _ = load_config(self._config_path)

        self._show_character_art = config["show_character_art"]
        alpha = round(config["background_opacity"] * 255 / 100)
        text_alpha = round(config["text_opacity"] * 255 / 100)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._style_template = """
            QDialog#dungeonGuide { background: transparent; }
            QWidget#guidePanel {
                background: rgba(16, 16, 16, %d);
                border: 1px solid #70cfe0;
                border-radius: 8px;
            }
            QLabel { font-family: "Segoe UI"; font-size: 13px; color: rgba(238, 238, 238, %d); background: transparent; }
            QLabel#guideTitle {
                font-size: 17px; font-weight: bold;
                padding: 1px 0 3px 0;
            }
            QWidget#mechanicRow, QWidget#detailCard {
                background: rgba(54, 64, 102, %d);
                border: 1px solid #35466b;
                border-radius: 5px;
            }
            QLabel#summaryText { font-size: 15px; font-weight: normal; }
            QPushButton:hover { background: #30476b; border-color: #b5a1ff; }
            QPushButton { border-radius: 5px; }
            QLabel#mechanicTitle { color: rgba(157, 224, 244, %d); font-size: 15px; font-weight: bold; }
            QPushButton {
                color: #eeeeee; background: #1c2b40;
                border: 1px solid #70cfe0; padding: 4px; font-family: "Segoe UI"; font-size: 13px;
            }
            QLabel#detailTitle { font-size: 14px; font-weight: 600; }
            QLabel#detailText { font-size: 14px; }
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: #182233; width: 8px; border-radius: 4px;
                margin: 2px 0;
            }
            QScrollBar::handle:vertical {
                background: #7ca9cc; min-height: 28px; border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover { background: #b5a1ff; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
            QWidget#guideContent { background: transparent; }
        """
        self.setStyleSheet(self._style_template % (
            alpha, text_alpha,
            round(65 * config["background_opacity"] / 100), text_alpha
        ))
        panel = QWidget(self)
        self.panel = panel
        panel.setGeometry(*panel_geometry)
        panel.setObjectName("guidePanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(4)
        title = QLabel("Neverland")
        title.setObjectName("guideTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout.addWidget(title)
        summary = QWidget(panel)
        summary.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        table = QVBoxLayout(summary)
        table.setContentsMargins(0, 0, 0, 0)
        table.setSpacing(3)
        for hp, name, _ in NEVERLAND_MECHANICS:
            row = QWidget(summary)
            row.setObjectName("mechanicRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(9, 2, 6, 2)
            row_layout.setSpacing(5)
            hp_label = QLabel(hp)
            hp_label.setObjectName("mechanicTitle")
            hp_label.setFixedWidth(36)
            hp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(hp_label)
            label = QLabel(name, row)
            label.setObjectName("summaryText")
            label.setMargin(1)
            label.setWordWrap(True)
            label.ensurePolished()
            label.setMinimumHeight(max(
                24, label.heightForWidth(panel_geometry[2] - 84) + 2
            ))
            row_layout.addWidget(label, 1)
            table.addWidget(row)
        table.addStretch(1)
        self.summary = summary
        layout.addWidget(summary, 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        content = QWidget(scroll)
        content.setObjectName("guideContent")
        rows = QVBoxLayout(content)
        rows.setContentsMargins(0, 0, 7, 4)
        rows.setSpacing(9)
        rows.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)
        for hp, name, description in NEVERLAND_MECHANICS:
            card = QWidget(content)
            card.setObjectName("detailCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(10, 10, 10, 12)
            card_layout.setSpacing(8)
            heading_row = QHBoxLayout()
            heading_row.setSpacing(8)
            hp_label = QLabel(hp, card)
            hp_label.setObjectName("mechanicTitle")
            hp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hp_label.setFixedWidth(36)
            heading_row.addWidget(hp_label, 0, Qt.AlignmentFlag.AlignTop)
            heading = QLabel(name, card)
            heading.setObjectName("detailTitle")
            heading.setWordWrap(True)
            heading_row.addWidget(heading, 1)
            card_layout.addLayout(heading_row)
            detail = QLabel(description, card)
            detail.setObjectName("detailText")
            detail.setWordWrap(True)
            detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            card_layout.addWidget(detail)
            rows.addWidget(card)
        rows.addStretch(1)
        scroll.setWidget(content)
        self.details_scroll = scroll
        scroll.hide()
        layout.addWidget(scroll, 1)
        controls = QHBoxLayout()
        self.details_button = QPushButton("Detalhes e dicas")
        self.details_button.setCheckable(True)
        self.details_button.toggled.connect(self._toggle_details)
        controls.addWidget(self.details_button)
        central = QPushButton("Central")
        central.clicked.connect(self.accept)
        controls.addWidget(central)
        layout.addLayout(controls)
        frame_path = Path(__file__).resolve().parents[1] / "assets" / "neverland" / "window_frame_cyan.png"
        self.frame = GuideFrame(frame_path, self)
        self._preset = preset
        self.apply_display_opacities(config["background_opacity"], config["text_opacity"])
        self._apply_size(preset)
        self.frame.raise_()
        self.installEventFilter(self)
        for child in self.findChildren(QWidget):
            child.installEventFilter(self)
        if self._persistent:
            self._restore_position(config["neverland_position"])
        self._config_watcher = QFileSystemWatcher(self)
        if preferences is None and self._config_path.parent.is_dir():
            self._config_watcher.addPath(str(self._config_path.parent))
            self._config_watcher.directoryChanged.connect(self._reload_preferences)

    def _restore_position(self, position):
        if position is None:
            return
        point = QPoint(*position)
        screen = QGuiApplication.screenAt(point) or self.screen()
        if self._automatic_size:
            self._apply_size(screen_size_preset(screen))
        bounds = screen.availableGeometry()
        x = max(bounds.left(), min(point.x(), max(bounds.left(), bounds.right() - self.width() + 1)))
        y = max(bounds.top(), min(point.y(), max(bounds.top(), bounds.bottom() - self.height() + 1)))
        self.move(x, y)

    def moveEvent(self, event):
        super().moveEvent(event)
        if self._persistent and self._position_tracking_ready and self.isVisible():
            self._position_save_timer.start()

    def _save_position(self):
        self._position_save_timer.stop()
        if not self._persistent or not self._position_tracking_ready:
            return
        config, warning = load_config(self._config_path)
        if warning is not None:
            return
        position = [self.pos().x(), self.pos().y()]
        if config["neverland_position"] == position:
            return
        config["neverland_position"] = position
        try:
            save_config(config, self._config_path)
        except OSError as error:
            QMessageBox.warning(
                self, "Posição da Neverland",
                "Não foi possível salvar a posição da janela.\n{}".format(error)
            )

    def hideEvent(self, event):
        self._save_position()
        super().hideEvent(event)

    def closeEvent(self, event):
        self._save_position()
        if self._hotkey is not None:
            self._hotkey.close()
        super().closeEvent(event)

    def done(self, result):
        self._save_position()
        if self._hotkey is not None:
            self._hotkey.close()
        super().done(result)

    def nativeEvent(self, event_type, message):
        if (
            event_type == b"windows_generic_MSG"
            and self._hotkey is not None
            and self._hotkey.matches(message)
        ):
            QTimer.singleShot(0, self._toggle_visibility)
            return True, 0
        return super().nativeEvent(event_type, message)

    def _toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def apply_display_opacities(self, background, text):
        background = max(0, min(100, int(background)))
        text = max(0, min(100, int(text)))
        self.setStyleSheet(self._style_template % (
            round(background * 255 / 100),
            round(text * 255 / 100),
            round(65 * background / 100),
            round(text * 255 / 100)
        ))
        self.frame.background_opacity = background / 100
        self.frame.update()

    def set_character_art_visible(self, visible):
        self._show_character_art = bool(visible)
        self._apply_size(self._preset)

    def _reload_preferences(self, *_):
        if not self._config_path.is_file():
            return
        config, warning = load_config(self._config_path)
        if warning is None:
            self.apply_display_opacities(
                config["background_opacity"], config["text_opacity"]
            )
            self.set_character_art_visible(config["show_character_art"])

    def _apply_size(self, preset):
        self._preset = preset
        width, height, panel_geometry, opening_geometry = GUIDE_SIZES[preset]
        if not self._show_character_art:
            self.setFixedSize(panel_geometry[2], panel_geometry[3])
            self.panel.setGeometry(0, 0, panel_geometry[2], panel_geometry[3])
            self.frame.hide()
            return
        self.setFixedSize(width, height)
        self.panel.setGeometry(*panel_geometry)
        self.frame.setGeometry(self.rect())
        self.frame.preset = preset
        self.frame.update()
        opening = QRegion(QRect(*opening_geometry))
        self.frame.setMask(QRegion(self.frame.rect()).subtracted(opening))
        self.frame.show()

    def showEvent(self, event):
        super().showEvent(event)
        self._position_tracking_ready = True
        if self._persistent and QGuiApplication.platformName() == "windows":
            if self._hotkey is None or not self._hotkey.registered:
                self._hotkey = WindowHotkey(int(self.winId()))
                self.destroyed.connect(self._hotkey.close)
                if self._hotkey.registered:
                    self.setToolTip("Ctrl+Alt+N para ocultar ou mostrar a Neverland.")
                else:
                    self.setToolTip("Ctrl+Alt+N indisponível: combinação já em uso.")
        if self._automatic_size and not getattr(self, "_screen_connected", False):
            self.windowHandle().screenChanged.connect(self._screen_changed)
            self._screen_connected = True
            self._screen_changed(self.windowHandle().screen())

    def _screen_changed(self, screen):
        if screen is not None:
            self._apply_size(screen_size_preset(screen))

    def _toggle_details(self, visible):
        self.details_scroll.setVisible(visible)
        self.details_button.setText(
            "Voltar ao resumo" if visible else "Detalhes e dicas"
        )
        self.summary.setVisible(not visible)

    def eventFilter(self, watched, event):
        draggable = (
            watched is self or watched is self.panel
            or (
                isinstance(watched, QLabel)
                and not watched.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse
            )
        )
        if draggable and event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                self._drag_position = event.globalPosition().toPoint() - self.pos()
        elif event.type() == QEvent.Type.MouseMove and self._drag_position is not None:
            if event.buttons() & Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._drag_position)
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            self._drag_position = None
        return super().eventFilter(watched, event)
