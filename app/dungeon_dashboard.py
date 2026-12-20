"""Central de DGs com cartões temáticos e navegação por pesquisa."""

import logging
from pathlib import Path

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QVBoxLayout, QWidget, QSizePolicy
)

from .design_system.tokens import BASE_QSS
from .design_system.theme_manager import get_dungeon_theme
from .dungeon_catalog import filter_dungeons


logger = logging.getLogger(__name__)

BANNER_DIR = Path(__file__).resolve().parents[1] / "assets" / "banners"
BANNER_FILES = {
    "pesadelo": "belial.webp",
    "imperador": "imperador.webp",
    "base-imperador": "base_imperador.webp",
    "sdg": "sdg.webp",
    "darkweb": "darkweb.webp",
    "never": "never.webp",
}


class DungeonBanner(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.source = QPixmap()
        self.setMinimumWidth(0)

    def set_source(self, pixmap):
        self.source = pixmap
        self.refresh_image()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh_image()

    def refresh_image(self):
        if self.source.isNull() or self.width() <= 0 or self.height() <= 0:
            return
        scaled = self.source.scaled(
            self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled.copy(
            (scaled.width() - self.width()) // 2,
            (scaled.height() - self.height()) // 2,
            self.width(), self.height(),
        ))

    def sizeHint(self):
        return QSize(240, 120)

    def minimumSizeHint(self):
        return QSize(0, 120)


class DungeonCard(QFrame):
    selected = Signal(str)

    def __init__(self, dungeon, parent=None):
        super().__init__(parent)
        self.dungeon = dungeon
        self.setObjectName("dungeonCard")
        self.setMinimumHeight(285)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        theme = get_dungeon_theme(dungeon["theme"])

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 12)
        root.setSpacing(8)

        self.banner = DungeonBanner()
        self.banner.setFixedHeight(148)
        self.banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.banner.setStyleSheet(
            "background: %s; border-radius: 7px; color: %s; font-size: 20px; font-weight: 700;"
            % (theme["banner"], theme["accent"])
        )
        filename = BANNER_FILES.get(dungeon["id"])
        if filename:
            path = BANNER_DIR / filename
            reader = QImageReader(str(path), b"webp")
            image = reader.read()
            if image.isNull():
                logger.debug("Falha ao carregar banner %s: %s", path, reader.errorString())
            else:
                self.banner.set_source(QPixmap.fromImage(image))
        if self.banner.source.isNull():
            self.banner.setText("◆  " + (dungeon["acronym"] or dungeon["name"]).upper())
        root.addWidget(self.banner)

        body = QVBoxLayout()
        body.setContentsMargins(5, 1, 5, 0)
        body.setSpacing(5)
        code = QLabel(dungeon["acronym"] or "BELIAL")
        code.setObjectName("cardCode")
        code.setStyleSheet("color: %s; font-weight: 700;" % theme["accent"])
        body.addWidget(code)
        name = QLabel(dungeon["name"])
        name.setObjectName("cardTitle")
        name.setWordWrap(True)
        body.addWidget(name)
        access = "  ·  ".join(filter(None, (dungeon["npc"], dungeon["location"])))
        detail = QLabel(access or "Timer de mecânicas")
        detail.setObjectName("cardDetail")
        detail.setWordWrap(True)
        body.addWidget(detail)
        variants = QLabel("  ·  ".join(dungeon["difficulties"]) or "Dificuldades a definir")
        variants.setObjectName("cardDetail")
        variants.setWordWrap(True)
        body.addWidget(variants)
        root.addLayout(body)
        root.addStretch(1)

        action = "VER ACESSO"
        if dungeon["type"] == "timer":
            action = "ABRIR TIMER"
        elif dungeon["id"] == "never":
            action = "ABRIR GUIA"
        button = QPushButton(action)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if dungeon["type"] == "timer" or dungeon["id"] == "never":
            button.setObjectName("primaryAction")
        button.clicked.connect(lambda: self.selected.emit(dungeon["id"]))
        root.addWidget(button)
        self.action_button = button


class DungeonDashboard(QWidget):
    belial_requested = Signal()
    settings_requested = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("dashboard")
        self.setWindowTitle("BelialTimer | Central de DGs")
        self.resize(1160, 850)
        self.setMinimumSize(650, 470)
        self.setStyleSheet(BASE_QSS)
        self.cards = []
        self._neverland_guide = None
        self._columns = 0
        self._empty = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        bar = QFrame()
        bar.setObjectName("topBar")
        top = QHBoxLayout(bar)
        top.setContentsMargins(24, 14, 24, 14)
        top.setSpacing(10)
        mark = QLabel("BT")
        mark.setObjectName("brandMark")
        mark.setFixedSize(36, 36)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(mark)
        brand = QLabel("Belial Timer")
        brand.setObjectName("brand")
        top.addWidget(brand)
        top.addStretch(1)
        self.settings_button = QPushButton("⚙  Configurações")
        self.settings_button.setObjectName("settingsNavigation")
        self.settings_button.setToolTip("Configurar timer, alertas e mecânicas.")
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.setAutoDefault(False)
        self.settings_button.clicked.connect(self.settings_requested.emit)
        top.addWidget(self.settings_button)
        root.addWidget(bar)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 22, 24, 16)
        layout.setSpacing(12)
        heading = QLabel("Central de DGs")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        description = QLabel("Escolha uma dungeon para abrir o timer, consultar as mecânicas ou o acesso.")
        description.setObjectName("subheading")
        description.setWordWrap(True)
        layout.addWidget(description)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("search")
        self.search_input.setPlaceholderText("Buscar por DG, sigla ou NPC...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(120)
        self.search_input.textChanged.connect(self.refresh_cards)
        filters = QHBoxLayout()
        filters.addWidget(self.search_input, 1)
        filters.setSpacing(7)
        self.filter_buttons = {}
        for difficulty in ("Todas", "Normal", "Difícil", "Fácil"):
            button = QPushButton(difficulty)
            button.setObjectName("filter")
            button.setCheckable(True)
            button.setChecked(difficulty == "Todas")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, name=difficulty: self.set_difficulty(name))
            self.filter_buttons[difficulty] = button
            filters.addWidget(button)
        self.results_count = QLabel()
        self.results_count.setObjectName("resultsCount")
        filters.addWidget(self.results_count)
        layout.addLayout(filters)
        self.active_difficulty = "Todas"

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid_container = QWidget()
        self.grid = QGridLayout(self.grid_container)
        self.grid.setContentsMargins(0, 0, 3, 3)
        self.grid.setSpacing(14)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.grid_container)
        self.scroll.viewport().installEventFilter(self)
        layout.addWidget(self.scroll, 1)
        root.addWidget(content, 1)
        self.refresh_cards()

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            self._reflow()
        return super().eventFilter(watched, event)

    def set_difficulty(self, difficulty):
        self.active_difficulty = difficulty
        for name, button in self.filter_buttons.items():
            button.setChecked(name == difficulty)
        self.refresh_cards()

    def _reflow(self, force=False):
        width = self.scroll.viewport().width()
        columns = 3 if width >= 825 else 2 if width >= 520 else 1
        if columns == self._columns and not force:
            return
        self._columns = columns
        while self.grid.count():
            self.grid.takeAt(0)
        for col in range(3):
            self.grid.setColumnStretch(col, 1 if col < columns else 0)
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // columns, index % columns)
        if self._empty is not None:
            self.grid.addWidget(self._empty, 0, 0, 1, columns)

    def refresh_cards(self, *_):
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        self.cards = []
        self._empty = None
        self.open_belial_button = None
        matches = filter_dungeons(self.search_input.text(), self.active_difficulty)
        # Os módulos disponíveis aparecem primeiro, sem duplicar o catálogo.
        matches.sort(key=lambda d: 0 if d["id"] == "pesadelo" else 1 if d["id"] == "never" else 2)
        self.results_count.setText("{} DG{}".format(len(matches), "" if len(matches) == 1 else "s"))
        for dungeon in matches:
            card = DungeonCard(dungeon, self.grid_container)
            card.selected.connect(self.open_dungeon)
            self.cards.append(card)
            if dungeon["id"] == "pesadelo":
                self.open_belial_button = card.action_button
        if not matches:
            self._empty = QLabel("Nenhuma DG encontrada. Tente outra busca ou dificuldade.")
            self._empty.setObjectName("emptyState")
            self._empty.setWordWrap(True)
        self._reflow(force=True)

    def open_dungeon(self, dungeon_id):
        if dungeon_id == "pesadelo":
            self.belial_requested.emit()
            return
        if dungeon_id == "never":
            from .dungeon_guide import DungeonGuide

            if self._neverland_guide is None:
                self._neverland_guide = DungeonGuide(self)
            self._neverland_guide.show()
            self._neverland_guide.raise_()
            return
        from .dungeon_catalog import DUNGEONS
        dungeon = next(d for d in DUNGEONS if d["id"] == dungeon_id)
        difficulty = ", ".join(dungeon["difficulties"]) or "A definir"
        QMessageBox.information(
            self,
            dungeon["name"],
            "NPC: {}\nAcesso: {}\nDificuldades: {}\n\n"
            "Guia de mecânicas em preparação.".format(
                dungeon["npc"], dungeon["location"], difficulty
            ),
        )

    def closeEvent(self, event):
        if self._neverland_guide is not None:
            self._neverland_guide.close()
        super().closeEvent(event)
