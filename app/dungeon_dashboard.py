"""Central de DGs: destaque cinematográfico, seleção, busca e favoritos."""

import logging
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSettings, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import (
    QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from .design_system.tokens import BASE_QSS, CENTRAL_QSS
from .design_system.theme_manager import get_dungeon_theme
from .dungeon_catalog import DUNGEONS, filter_dungeons


logger = logging.getLogger(__name__)
BANNER_DIR = Path(__file__).resolve().parents[1] / "assets" / "banners"
BANNER_FILES = {
    "pesadelo": "belial.webp", "imperador": "imperador.webp",
    "base-imperador": "base_imperador.webp", "sdg": "sdg.webp",
    "darkweb": "darkweb.webp", "never": "never.webp",
}
DUNGEON_BY_ID = {dungeon["id"]: dungeon for dungeon in DUNGEONS}
ACCENTS = {
    "pesadelo": "#ED8FAD", "never": "#82DCC0", "imperador": "#E9BC82",
    "base-imperador": "#86BDEF", "sdg": "#E5AE80", "darkweb": "#C49AFA",
}


def load_banner(dungeon):
    filename = BANNER_FILES.get(dungeon["id"])
    if filename:
        path = BANNER_DIR / filename
        reader = QImageReader(str(path), b"webp")
        image = reader.read()
        if not image.isNull():
            return QPixmap.fromImage(image)
        logger.debug("Falha ao carregar banner %s: %s", path, reader.errorString())
    return QPixmap()


def action_for(dungeon):
    if dungeon["type"] == "timer":
        return "Abrir timer", "Timer de mecânicas", "Timer"
    if dungeon["id"] == "never":
        return "Abrir guia", "Guia de mecânicas por HP", "Guia"
    return "Ver acesso", "Guia de mecânicas em preparação", "Acesso"


def action_icon(kind, color, size=20):
    """Pequenos ícones originais, rasterizados uma vez por atualização de seleção."""
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 20, size / 20)
    pen = QPen(QColor(color), 1.65)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    if kind == "Timer":
        painter.drawEllipse(QRectF(3.6, 5, 13, 13))
        painter.drawLine(QPointF(10.1, 2), QPointF(10.1, 5))
        painter.drawLine(QPointF(8, 2), QPointF(12, 2))
        painter.drawLine(QPointF(10, 8), QPointF(10, 12))
        painter.drawLine(QPointF(10, 12), QPointF(12.8, 13.6))
    elif kind == "Guia":
        path = QPainterPath(QPointF(10, 5))
        path.lineTo(2.5, 3.5); path.lineTo(2.5, 15.5); path.lineTo(10, 17)
        path.lineTo(17.5, 15.5); path.lineTo(17.5, 3.5); path.lineTo(10, 5)
        path.lineTo(10, 17)
        painter.drawPath(path)
    else:
        path = QPainterPath(QPointF(9, 4))
        path.lineTo(3, 4); path.lineTo(3, 17); path.lineTo(16, 17); path.lineTo(16, 11)
        painter.drawPath(path)
        painter.drawLine(QPointF(9, 11), QPointF(17, 3))
        painter.drawLine(QPointF(12, 3), QPointF(17, 3))
        painter.drawLine(QPointF(17, 3), QPointF(17, 8))
    painter.end()
    return pixmap


def cover_pixmap(pixmap, size, vertical_anchor=.5):
    if pixmap.isNull() or size.width() <= 0 or size.height() <= 0:
        return QPixmap()
    scaled = pixmap.scaled(size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                           Qt.TransformationMode.SmoothTransformation)
    return scaled.copy((scaled.width() - size.width()) // 2,
                       round((scaled.height() - size.height()) * vertical_anchor),
                       size.width(), size.height())


class DungeonBanner(QLabel):
    """Banner com cache de recorte; a pintura do degradê não altera a arte-fonte."""

    def __init__(self, dungeon, parent=None):
        super().__init__(parent)
        self.source = QPixmap()
        self._gallery_art = QPixmap()
        self.accent = QColor(ACCENTS[dungeon["id"]])
        self.fallback = QColor(get_dungeon_theme(dungeon["theme"])["banner"])
        self.selected = False
        self.setMinimumWidth(0)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.set_source(load_banner(dungeon))
        if self.source.isNull():
            self.setText("◆  " + (dungeon["acronym"] or dungeon["name"]).upper())

    def set_source(self, pixmap):
        self.source = pixmap
        self.refresh_image()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh_image()

    def refresh_image(self):
        if not self.source.isNull():
            self.setPixmap(cover_pixmap(self.source, self.size()))
            self._gallery_art = cover_pixmap(self.source, QSize(self.width(), round(self.height() * .80)), 0)
        self.update()

    def sizeHint(self):
        return QSize(185, 270)

    def minimumSizeHint(self):
        return QSize(0, 0)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 13, 13)
        painter.setClipPath(path)
        painter.fillPath(path, self.fallback)
        if not self.source.isNull():
            painter.drawPixmap(0, 0, self._gallery_art)
        else:
            painter.setPen(self.accent)
            painter.drawText(self.rect().adjusted(6, 0, -6, -95),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.text())
        shadow = QLinearGradient(0, 0, 0, self.height())
        shadow.setColorAt(0.0, QColor(8, 10, 20, 0))
        shadow.setColorAt(0.40, QColor(8, 10, 20, 8))
        shadow.setColorAt(0.63, QColor(15, 17, 29, 204))
        shadow.setColorAt(0.80, QColor(19, 21, 35, 255))
        shadow.setColorAt(1.0, QColor(19, 21, 35, 255))
        painter.fillPath(path, shadow)
        glow = QLinearGradient(0, self.height() * .7, 0, self.height())
        tint = QColor(self.accent)
        tint.setAlpha(0)
        glow.setColorAt(0, tint)
        tint.setAlpha(42 if not self.selected else 95)
        glow.setColorAt(1, tint)
        painter.fillPath(path, glow)
        painter.setClipping(False)
        border = QColor("#F4C57C") if self.selected else QColor(self.accent)
        if not self.selected:
            border.setAlpha(120)
        painter.setPen(QPen(border, 2.5 if self.selected else 1))
        painter.drawPath(path)
        painter.end()


class DungeonCard(QFrame):
    selected = Signal(str)

    def __init__(self, dungeon, parent=None):
        super().__init__(parent)
        self.dungeon = dungeon
        self.setObjectName("cinematicCard")
        self.setMinimumWidth(0)
        self.setFixedHeight(270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.banner = DungeonBanner(dungeon, self)
        root = QVBoxLayout(self)
        root.setContentsMargins(13, 10, 13, 13)
        root.setSpacing(4)
        root.addStretch(1)
        self.code = QLabel(dungeon["acronym"] or "BELIAL")
        self.code.setObjectName("cardCode")
        self.code.setStyleSheet("color: {}; background: transparent; font-weight: 700;".format(ACCENTS[dungeon["id"]]))
        root.addWidget(self.code)
        self.name = QLabel(dungeon["name"])
        self.name.setObjectName("cinematicTitle")
        self.name.setWordWrap(True)
        self.name.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.name.setMinimumHeight(48)
        root.addWidget(self.name)
        self.kind = QLabel(action_for(dungeon)[2])
        self.kind.setObjectName("cinematicKind")
        kind_row = QHBoxLayout()
        kind_row.setSpacing(6)
        icon = QLabel()
        icon.setPixmap(action_icon(action_for(dungeon)[2], ACCENTS[dungeon["id"]], 17))
        kind_row.addWidget(icon)
        kind_row.addWidget(self.kind)
        kind_row.addStretch(1)
        root.addLayout(kind_row)
        # Um único botão transparente ocupa o cartão e permite seleção por mouse e teclado.
        self.action_button = QPushButton(self)
        self.action_button.setObjectName("cardSelector")
        self.action_button.setAccessibleName("Selecionar " + dungeon["name"])
        self.action_button.setToolTip("Selecionar " + dungeon["name"])
        self.action_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_button.clicked.connect(lambda: self.selected.emit(dungeon["id"]))
        self.action_button.raise_()

    def set_selected(self, selected):
        self.banner.selected = selected
        self.banner.update()
        self.action_button.setProperty("selected", selected)
        self.action_button.setAccessibleDescription("Selecionada" if selected else "")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.banner.setGeometry(self.rect())
        self.action_button.setGeometry(self.rect())
        self.banner.lower()
        self.action_button.raise_()


class HeroArtwork(QFrame):
    """Composição proporcional da arte original e transição escura atrás do título."""

    def __init__(self):
        super().__init__()
        self.source = QPixmap()
        self.cropped = QPixmap()
        self.tint = QColor("#281633")
        self.setMinimumHeight(285)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_art(self, source, theme):
        self.source = source
        self.tint = QColor(theme)
        self._refresh_crop()

    def _refresh_crop(self):
        self.cropped = cover_pixmap(self.source, QSize(max(1, round(self.width() * .83)), self.height()), 0)
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_crop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 15, 15)
        painter.setClipPath(path)
        painter.fillPath(path, QColor(15, 13, 24))
        if not self.cropped.isNull():
            painter.drawPixmap(self.width() - self.cropped.width(), 0, self.cropped)
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0, QColor(15, 13, 24, 255))
        gradient.setColorAt(.19, QColor(15, 13, 24, 255))
        gradient.setColorAt(.42, QColor(15, 13, 24, 160))
        gradient.setColorAt(.65, QColor(15, 13, 24, 22))
        gradient.setColorAt(1, QColor(15, 13, 24, 5))
        painter.fillPath(path, gradient)
        painter.setClipping(False)
        border = QColor(self.tint.lighter(210))
        border.setAlpha(160)
        painter.setPen(QPen(border, 1))
        painter.drawPath(path)
        painter.end()


class AmbientSurface(QWidget):
    """Iluminação leve, sem animações contínuas nem efeitos por quadro."""

    def __init__(self):
        super().__init__()
        self.accent = QColor("#A383ED")

    def set_accent(self, color):
        self.accent = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10131C"))
        for x, y, radius, alpha in ((.89, .12, .65, 42), (.15, .95, .68, 24)):
            gradient = QRadialGradient(self.width() * x, self.height() * y,
                                       max(self.width(), self.height()) * radius)
            color = QColor(self.accent)
            color.setAlpha(alpha)
            gradient.setColorAt(0, color)
            color.setAlpha(0)
            gradient.setColorAt(1, color)
            painter.fillRect(self.rect(), gradient)
        painter.end()


class DungeonDashboard(QWidget):
    belial_requested = Signal()
    settings_requested = Signal()

    def __init__(self, preferences=None):
        super().__init__()
        self.setObjectName("dashboard")
        self.setWindowTitle("BelialTimer | Central de DGs")
        self.resize(1450, 840)
        self.setMinimumSize(650, 470)
        self.setStyleSheet(BASE_QSS + CENTRAL_QSS)
        self.cards = []
        self._neverland_guide = None
        self._columns = 0
        self._empty = None
        self.selected_id = "pesadelo"
        self.favorites_only = False
        # Preferências da Central isoladas do JSON do motor, sem mudar seu esquema.
        self.preferences = preferences if preferences is not None else QSettings("BelialTimer", "Central")
        saved = self.preferences.value("favorites", [], type=list) or []
        self.favorites = {dungeon_id for dungeon_id in saved if isinstance(dungeon_id, str) and dungeon_id in DUNGEON_BY_ID}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_topbar())
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content = AmbientSurface()
        self.content.setMinimumWidth(0)
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(24, 20, 24, 24)
        self.content_layout.setSpacing(16)
        self._build_toolbar()
        self._build_hero()
        self._build_gallery()
        self.content_layout.addStretch(1)
        self.scroll.setWidget(self.content)
        self.scroll.viewport().installEventFilter(self)
        root.addWidget(self.scroll, 1)
        self.refresh_cards()

    def _build_topbar(self):
        bar = QFrame()
        bar.setObjectName("topBar")
        top = QHBoxLayout(bar)
        top.setContentsMargins(22, 11, 22, 11)
        top.setSpacing(12)
        mark = QLabel("BT")
        mark.setObjectName("launcherMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(mark)
        self.brand = QLabel("Belial Timer")
        self.brand.setObjectName("brand")
        top.addWidget(self.brand)
        self.central_nav = QPushButton("Central de DGs")
        self.favorites_nav = QPushButton("☆  Favoritos")
        for button in (self.central_nav, self.favorites_nav):
            button.setObjectName("centralNav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            top.addWidget(button)
        self.central_nav.setChecked(True)
        self.central_nav.clicked.connect(lambda: self.set_favorites_only(False))
        self.favorites_nav.clicked.connect(lambda: self.set_favorites_only(True))
        top.addStretch(1)
        self.settings_button = QPushButton("⚙  Configurações")
        self.settings_button.setObjectName("settingsNavigation")
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.clicked.connect(self.settings_requested.emit)
        top.addWidget(self.settings_button)
        return bar

    def _build_toolbar(self):
        self.toolbar = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.toolbar.setSpacing(14)
        self.heading = QLabel("Central de DGs")
        self.heading.setObjectName("launcherHeading")
        self.toolbar.addWidget(self.heading)
        self.toolbar.addStretch(1)
        self.filters = QHBoxLayout()
        self.filters.setSpacing(7)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("search")
        self.search_input.setPlaceholderText("Buscar DG, sigla ou NPC...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(110)
        self.search_input.textChanged.connect(self.refresh_cards)
        self.filters.addWidget(self.search_input, 1)
        self.filter_buttons = {}
        for difficulty in ("Todas", "Normal", "Difícil", "Fácil"):
            button = QPushButton(difficulty)
            button.setObjectName("filter")
            button.setCheckable(True)
            button.setChecked(difficulty == "Todas")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, name=difficulty: self.set_difficulty(name))
            self.filter_buttons[difficulty] = button
            self.filters.addWidget(button)
        self.toolbar.addLayout(self.filters, 2)
        self.content_layout.addLayout(self.toolbar)
        self.active_difficulty = "Todas"

    def _build_hero(self):
        self.hero = QWidget()
        self.hero_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self.hero)
        self.hero_layout.setContentsMargins(0, 0, 0, 0)
        self.hero_layout.setSpacing(10)
        self.hero_art = HeroArtwork()
        art_layout = QVBoxLayout(self.hero_art)
        art_layout.setContentsMargins(26, 24, 19, 23)
        art_layout.setSpacing(7)
        art_layout.addStretch(1)
        self.hero_code = QLabel()
        self.hero_code.setObjectName("heroCode")
        art_layout.addWidget(self.hero_code)
        self.hero_title = QLabel()
        self.hero_title.setObjectName("heroTitle")
        self.hero_title.setWordWrap(True)
        self.hero_title.setMaximumWidth(455)
        art_layout.addWidget(self.hero_title)
        self.hero_description = QLabel()
        self.hero_description.setObjectName("heroDescription")
        self.hero_description.setWordWrap(True)
        self.hero_description.setMaximumWidth(330)
        art_layout.addWidget(self.hero_description)
        actions = QHBoxLayout()
        actions.setSpacing(9)
        self.hero_action = QPushButton()
        self.hero_action.setObjectName("heroAction")
        self.hero_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hero_action.clicked.connect(self._open_selected)
        self.favorite_button = QPushButton("☆")
        self.favorite_button.setObjectName("favoriteStar")
        self.favorite_button.setFixedSize(48, 45)
        self.favorite_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.favorite_button.clicked.connect(self.toggle_favorite)
        actions.addWidget(self.hero_action)
        actions.addWidget(self.favorite_button)
        actions.addStretch(1)
        art_layout.addSpacing(11)
        art_layout.addLayout(actions)
        art_layout.addStretch(1)
        self.hero_layout.addWidget(self.hero_art, 3)

        self.info = QFrame()
        self.info.setObjectName("heroInfo")
        self.info.setMinimumWidth(0)
        info_layout = QVBoxLayout(self.info)
        info_layout.setContentsMargins(18, 17, 18, 16)
        info_layout.setSpacing(13)
        info_title = QLabel("Acesso")
        info_title.setObjectName("sectionHeading")
        info_layout.addWidget(info_title)
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background: #354056; border: none;")
        info_layout.addWidget(separator)
        self.hero_npc = QLabel()
        self.hero_location = QLabel()
        for title, value in (("NPC", self.hero_npc), ("Local", self.hero_location)):
            row = QHBoxLayout()
            label = QLabel(title)
            label.setObjectName("infoLabel")
            label.setFixedWidth(46)
            value.setObjectName("infoValue")
            value.setWordWrap(True)
            row.addWidget(label)
            row.addWidget(value, 1)
            info_layout.addLayout(row)
        label = QLabel("Dificuldades")
        label.setObjectName("infoLabel")
        info_layout.addWidget(label)
        self.difficulty_chips = QHBoxLayout()
        self.difficulty_chips.setSpacing(5)
        info_layout.addLayout(self.difficulty_chips)
        info_layout.addStretch(1)
        self.configure_timer = QPushButton("⚙  Configurar timer")
        self.configure_timer.setObjectName("settingsNavigation")
        self.configure_timer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.configure_timer.clicked.connect(self.settings_requested.emit)
        info_layout.addWidget(self.configure_timer)
        self.hero_layout.addWidget(self.info, 1)
        self.content_layout.addWidget(self.hero)
        self.open_belial_button = None  # Compatibilidade com a API anterior.

    def _build_gallery(self):
        section = QHBoxLayout()
        self.gallery_heading = QLabel("Todas as DGs")
        self.gallery_heading.setObjectName("galleryHeading")
        section.addWidget(self.gallery_heading)
        section.addStretch(1)
        self.results_count = QLabel()
        self.results_count.setObjectName("resultsCount")
        section.addWidget(self.results_count)
        self.content_layout.addLayout(section)
        self.grid_container = QWidget()
        self.grid = QGridLayout(self.grid_container)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.content_layout.addWidget(self.grid_container)

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            self._reflow()
        return super().eventFilter(watched, event)

    def set_difficulty(self, difficulty):
        self.active_difficulty = difficulty
        for name, button in self.filter_buttons.items():
            button.setChecked(name == difficulty)
        self.refresh_cards()

    def set_favorites_only(self, enabled):
        self.favorites_only = enabled
        self.central_nav.setChecked(not enabled)
        self.favorites_nav.setChecked(enabled)
        self.gallery_heading.setText("Favoritos" if enabled else "Todas as DGs")
        self.refresh_cards()

    def _reflow(self, force=False):
        width = self.scroll.viewport().width()
        if width < 100:
            width = self.width()
        self.brand.setVisible(width >= 780)
        self.toolbar.setDirection(QBoxLayout.Direction.LeftToRight if width >= 870 else QBoxLayout.Direction.TopToBottom)
        self.hero_layout.setDirection(QBoxLayout.Direction.LeftToRight if width >= 850 else QBoxLayout.Direction.TopToBottom)
        self.hero_art.setMinimumHeight(320 if width >= 1130 else 280)
        self.info.setMinimumWidth(280 if width >= 850 else 0)
        columns = 6 if width >= 1130 else 3 if width >= 830 else 2
        for card in self.cards:
            card.setFixedHeight(285 if width >= 1330 else 255)
        if columns == self._columns and not force:
            return
        self._columns = columns
        while self.grid.count():
            self.grid.takeAt(0)
        for col in range(6):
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
        matches = filter_dungeons(self.search_input.text(), self.active_difficulty)
        matches.sort(key=lambda d: 0 if d["id"] == "pesadelo" else 1 if d["id"] == "never" else 2)
        if self.favorites_only:
            matches = [d for d in matches if d["id"] in self.favorites]
        self.results_count.setText("{} DG{}".format(len(matches), "" if len(matches) == 1 else "s"))
        for dungeon in matches:
            card = DungeonCard(dungeon, self.grid_container)
            card.selected.connect(self._select_from_card)
            self.cards.append(card)
        if not matches:
            message = ("Nenhum favorito. Volte à Central e marque uma DG com a estrela."
                       if self.favorites_only and not self.favorites else
                       "Nenhuma DG encontrada. Tente outra busca ou dificuldade.")
            self._empty = QLabel(message)
            self._empty.setObjectName("emptyState")
            self._empty.setWordWrap(True)
            self.selected_id = None
            self.open_belial_button = None
            self.hero.hide()
        else:
            visible_ids = {d["id"] for d in matches}
            self.select_dungeon(self.selected_id if self.selected_id in visible_ids else matches[0]["id"])
        self._reflow(force=True)

    def _select_from_card(self, dungeon_id):
        self.select_dungeon(dungeon_id)
        # Em telas pequenas, o destaque pode estar acima da galeria.
        self.scroll.verticalScrollBar().setValue(0)

    def select_dungeon(self, dungeon_id):
        card = next((card for card in self.cards if card.dungeon["id"] == dungeon_id), None)
        if card is None:
            return
        dungeon = card.dungeon
        self.selected_id = dungeon_id
        self.hero.show()
        action, description, _ = action_for(dungeon)
        accent = ACCENTS[dungeon_id]
        self.content.set_accent(accent)
        self.hero_art.set_art(card.banner.source, get_dungeon_theme(dungeon["theme"])["banner"])
        self.hero_code.setText(dungeon["acronym"] or "BELIAL")
        self.hero_code.setStyleSheet("color: {}; background: transparent;".format(accent))
        self.hero_title.setText(dungeon["name"])
        self.hero_description.setText(description)
        self.hero_action.setText(action)
        self.hero_action.setIcon(QIcon(action_icon(action_for(dungeon)[2], "#211A12")))
        self.hero_action.setIconSize(QSize(20, 20))
        self.hero_npc.setText(dungeon["npc"] or "A definir")
        self.hero_location.setText(dungeon["location"] or "A definir")
        while self.difficulty_chips.count():
            item = self.difficulty_chips.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        for difficulty in dungeon["difficulties"] or ("A definir",):
            chip = QLabel(difficulty)
            chip.setObjectName("difficultyChip")
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.difficulty_chips.addWidget(chip)
        self.difficulty_chips.addStretch(1)
        self.configure_timer.setVisible(dungeon_id == "pesadelo")
        self.open_belial_button = self.hero_action if dungeon_id == "pesadelo" else None
        self._update_favorite_button()
        for item in self.cards:
            item.set_selected(item is card)

    def _update_favorite_button(self):
        favorite = self.selected_id in self.favorites
        self.favorite_button.setText("★" if favorite else "☆")
        self.favorite_button.setToolTip("Remover dos favoritos" if favorite else "Adicionar aos favoritos")
        self.favorite_button.setAccessibleName(self.favorite_button.toolTip())

    def toggle_favorite(self):
        if not self.selected_id:
            return
        if self.selected_id in self.favorites:
            self.favorites.remove(self.selected_id)
        else:
            self.favorites.add(self.selected_id)
        self.preferences.setValue("favorites", sorted(self.favorites))
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            QMessageBox.warning(self, "Favoritos", "Não foi possível salvar os favoritos neste dispositivo.")
        if self.favorites_only:
            self.refresh_cards()
        else:
            self._update_favorite_button()

    def _open_selected(self):
        if self.selected_id:
            self.open_dungeon(self.selected_id)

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
        dungeon = DUNGEON_BY_ID[dungeon_id]
        difficulty = ", ".join(dungeon["difficulties"]) or "A definir"
        QMessageBox.information(self, dungeon["name"],
                                "NPC: {}\nAcesso: {}\nDificuldades: {}\n\nGuia de mecânicas em preparação.".format(
                                    dungeon["npc"], dungeon["location"], difficulty))

    def closeEvent(self, event):
        if self._neverland_guide is not None:
            self._neverland_guide.close()
        super().closeEvent(event)
