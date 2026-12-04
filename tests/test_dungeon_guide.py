import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel

from app.dungeon_guide import DungeonGuide, screen_size_preset


class DungeonGuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from app.config_manager import DEFAULT_CONFIG, save_config
        self.directory = TemporaryDirectory()
        self.config_path = Path(self.directory.name) / "config.json"
        save_config(DEFAULT_CONFIG, self.config_path)
        self.path_patch = patch(
            "app.dungeon_guide.get_config_path", return_value=self.config_path
        )
        self.path_patch.start()

    def tearDown(self):
        self.path_patch.stop()
        self.directory.cleanup()

    def test_resolution_selection_accounts_for_windows_scaling(self):
        for physical_width, scale, expected in (
            (1920, 1, "full_hd"),
            (1920, 1.25, "full_hd"),
            (2560, 1.25, "small"),
            (2560, 1.5, "small"),
            (2560, 2, "full_hd"),
        ):
            with self.subTest(width=physical_width, scale=scale):
                screen = Mock()
                screen.geometry.return_value = QRect(
                    0, 0, round(physical_width / scale), 900
                )
                screen.availableGeometry.return_value = screen.geometry()
                screen.devicePixelRatio.return_value = scale
                self.assertEqual(screen_size_preset(screen), expected)

    def test_frame_renders_high_dpi_without_downsampling_source(self):
        # Uma redução prévia perde detalhe antes do backing store HiDPI.
        with patch.object(
            QPixmap, "scaled",
            side_effect=AssertionError("Redução intermediária da arte")
        ):
            guide = DungeonGuide(size="full_hd")
            try:
                guide.show()
                self.app.processEvents()
                source_size = guide.frame.source.size()
                self.assertGreater(source_size.width(), 1000)
                for ratio in (1.0, 1.25, 1.5, 2.0):
                    with self.subTest(ratio=ratio):
                        image = QImage(
                            round(guide.width() * ratio),
                            round(guide.height() * ratio),
                            QImage.Format.Format_ARGB32_Premultiplied
                        )
                        image.setDevicePixelRatio(ratio)
                        image.fill(Qt.GlobalColor.transparent)
                        guide.frame.render(image)
                        # A cabeça fica visível acima da abertura do painel.
                        self.assertGreater(
                            image.pixelColor(
                                round(guide.width() * ratio / 2),
                                round(80 * ratio)
                            ).alpha(), 0
                        )
                        self.assertEqual(guide.frame.source.size(), source_size)
            finally:
                guide.close()

    def test_summary_text_stays_readable_inside_compact_panel(self):
        guide = DungeonGuide(size="full_hd")
        try:
            guide.show()
            self.app.processEvents()
            labels = [
                label for label in guide.summary.findChildren(QLabel)
                if label.objectName() == "summaryText"
            ]
            self.assertEqual(len(labels), 7)
            for label in labels:
                self.assertGreaterEqual(label.font().pixelSize(), 15)
                self.assertGreaterEqual(
                    label.height(), label.heightForWidth(label.width())
                )
            self.assertTrue(guide.panel.rect().contains(guide.summary.geometry()))
        finally:
            guide.close()

    def test_hidden_art_leaves_only_readable_guide_panel(self):
        from app.config_manager import DEFAULT_CONFIG
        config = dict(DEFAULT_CONFIG, show_character_art=False)
        with patch("app.dungeon_guide.load_config", return_value=(config, None)):
            guide = DungeonGuide(size="full_hd")
        try:
            guide.show()
            self.app.processEvents()
            self.assertTrue(guide.frame.isHidden())
            self.assertEqual(guide.size(), guide.panel.size())
            guide._apply_size("small")
            self.assertTrue(guide.frame.isHidden())
            self.assertEqual(guide.panel.pos().x(), 0)
            guide.details_button.click()
            self.assertTrue(guide.details_scroll.isVisible())
        finally:
            guide.close()

    def test_background_opacity_changes_rendered_eosmon_alpha(self):
        from app.config_manager import DEFAULT_CONFIG
        guide = DungeonGuide(size="full_hd", preferences=dict(DEFAULT_CONFIG))
        try:
            guide.show()
            self.app.processEvents()
            alphas = []
            for opacity in (100, 25, 0):
                guide.apply_display_opacities(opacity, 80)
                self.app.processEvents()
                image = guide.grab().toImage()
                ratio = image.devicePixelRatio()
                color = image.pixelColor(
                    round(guide.width() * ratio / 2), round(80 * ratio)
                )
                alphas.append(color.alpha())
            self.assertGreater(alphas[0], 0)
            self.assertAlmostEqual(alphas[1] / alphas[0], 0.25, delta=0.03)
            self.assertEqual(alphas[2], 0)
            self.assertIn("rgba(238, 238, 238, 204)", guide.styleSheet())
        finally:
            guide.close()

    def test_open_guide_reloads_saved_preferences_after_atomic_write(self):
        from PySide6.QtTest import QTest
        from app.config_manager import DEFAULT_CONFIG, save_config
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            config = dict(DEFAULT_CONFIG, background_opacity=100)
            save_config(config, path)
            with patch("app.dungeon_guide.get_config_path", return_value=path):
                guide = DungeonGuide(size="full_hd")
            try:
                guide.show()
                self.app.processEvents()
                config.update(background_opacity=35, text_opacity=70, opacities_linked=False)
                save_config(config, path)
                for _ in range(20):
                    QTest.qWait(25)
                    if guide.frame.background_opacity == 0.35:
                        break
                self.assertEqual(guide.frame.background_opacity, 0.35)
                self.assertIn("rgba(238, 238, 238, 178)", guide.styleSheet())
                config["show_character_art"] = False
                save_config(config, path)
                for _ in range(20):
                    QTest.qWait(25)
                    if guide.frame.isHidden():
                        break
                self.assertTrue(guide.frame.isHidden())
            finally:
                guide.close()

    def test_details_use_panel_height_and_scroll_to_final_mechanic(self):
        from app.config_manager import DEFAULT_CONFIG
        for show_art in (False, True):
            with self.subTest(show_art=show_art):
                guide = DungeonGuide(
                    size="full_hd",
                    preferences=dict(DEFAULT_CONFIG, show_character_art=show_art)
                )
                try:
                    guide.show()
                    guide.details_button.click()
                    self.app.processEvents()
                    scroll = guide.details_scroll
                    self.assertGreater(
                        scroll.height(), guide.panel.height() * 0.7
                    )
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    self.assertGreater(scroll.verticalScrollBar().maximum(), 0)
                    descriptions = [
                        label for label in scroll.widget().findChildren(QLabel)
                        if label.objectName() == "detailText"
                    ]
                    self.assertEqual(len(descriptions), 7)
                    for label in descriptions:
                        self.assertGreaterEqual(
                            label.height(), label.heightForWidth(label.width())
                        )
                    scroll.verticalScrollBar().setValue(
                        scroll.verticalScrollBar().maximum()
                    )
                    self.app.processEvents()
                    last = descriptions[-1]
                    bottom = last.mapTo(scroll.viewport(), last.rect().bottomRight())
                    self.assertTrue(scroll.viewport().rect().contains(bottom))
                    self.assertIn("2%", last.text())
                    self.assertEqual(guide.details_button.text(), "Voltar ao resumo")
                    guide.details_button.click()
                    self.assertTrue(guide.summary.isVisible())
                finally:
                    guide.close()

    def test_position_is_saved_and_restored_without_overwriting_preferences(self):
        from app.config_manager import load_config, save_config
        guide = DungeonGuide(size="full_hd")
        guide.show()
        self.app.processEvents()
        latest, _ = load_config(self.config_path)
        latest.update(background_opacity=35, text_opacity=75, opacities_linked=False)
        save_config(latest, self.config_path)
        guide.move(80, 90)
        guide._save_position()
        saved, _ = load_config(self.config_path)
        self.assertEqual(saved["neverland_position"], [80, 90])
        self.assertEqual(saved["background_opacity"], 35)
        self.assertEqual(saved["text_opacity"], 75)
        guide.close()
        reopened = DungeonGuide(size="full_hd")
        try:
            self.assertEqual(reopened.pos(), QPoint(80, 90))
        finally:
            reopened.close()

    def test_missing_monitor_restores_position_inside_available_screen(self):
        from app.config_manager import DEFAULT_CONFIG, save_config
        save_config(dict(DEFAULT_CONFIG, neverland_position=[-99999, 99999]), self.config_path)
        screen = Mock()
        screen.availableGeometry.return_value = QRect(0, 0, 1920, 1040)
        with patch("app.dungeon_guide.QGuiApplication.screenAt", return_value=None), patch.object(
            DungeonGuide, "screen", return_value=screen
        ):
            guide = DungeonGuide(size="full_hd")
        try:
            self.assertEqual(guide.pos(), QPoint(0, 1040 - guide.height()))
        finally:
            guide.close()

    def test_preview_does_not_save_position_or_register_global_shortcut(self):
        from app.config_manager import DEFAULT_CONFIG
        original = self.config_path.read_bytes()
        guide = DungeonGuide(size="full_hd", preferences=dict(DEFAULT_CONFIG))
        guide.show()
        self.app.processEvents()
        guide.move(70, 80)
        guide.close()
        self.assertIsNone(guide._hotkey)
        self.assertEqual(self.config_path.read_bytes(), original)

    def test_full_hd_reduces_art_width_and_preserves_readable_panel(self):
        full_hd = DungeonGuide(size="full_hd")
        qhd = DungeonGuide(size="small")
        try:
            self.assertEqual(full_hd.width(), 540)
            self.assertEqual(qhd.width(), 600)
            self.assertEqual(full_hd.panel.size(), qhd.panel.size())
            full_hd.show()
            self.app.processEvents()
            full_hd.details_button.click()
            self.assertTrue(full_hd.details_scroll.isVisible())
            full_hd.details_button.click()
            self.assertTrue(full_hd.summary.isVisible())
        finally:
            full_hd.close()
            qhd.close()
