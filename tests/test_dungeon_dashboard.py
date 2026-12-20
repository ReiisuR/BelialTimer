import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImage, QImageReader, QPixmap
from PySide6.QtWidgets import QApplication, QScrollArea
from app.dungeon_dashboard import BANNER_DIR, BANNER_FILES, DungeonDashboard


class DungeonDashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def test_original_banners_are_webp_and_display_in_the_dashboard(self):
        dashboard = DungeonDashboard()
        self.addCleanup(dashboard.close)
        dashboard.show()
        self.application.processEvents()
        self.assertEqual(len(dashboard.cards), 6)
        for card in dashboard.cards:
            with self.subTest(dungeon=card.dungeon["id"]):
                path = BANNER_DIR / BANNER_FILES[card.dungeon["id"]]
                self.assertTrue(path.is_file(), path)
                reader = QImageReader(str(path))
                self.assertEqual(bytes(reader.format()), b"webp", path)
                decoded = reader.read()
                self.assertFalse(decoded.isNull(), reader.errorString())
                self.assertEqual(card.banner.source.toImage(), QPixmap.fromImage(decoded).toImage())
                self.assertTrue(card.banner.isVisible())
                self.assertEqual(card.banner.pixmap().size(), card.banner.size())

    def test_all_cards_load_their_webp_and_render_after_resizing(self):
        banners = {
            "pesadelo": ("belial.webp", "#e49c27"),
            "imperador": ("imperador.webp", "#905bd0"),
            "base-imperador": ("base_imperador.webp", "#227bbe"),
            "sdg": ("sdg.webp", "#ad3856"),
            "darkweb": ("darkweb.webp", "#36845b"),
            "never": ("never.webp", "#a1b32d"),
        }
        self.assertIn(b"webp", QImageReader.supportedImageFormats())
        with TemporaryDirectory() as directory:
            banner_dir = Path(directory)
            for filename, color in banners.values():
                path = str(banner_dir / filename)
                image = QImage(240, 120, QImage.Format.Format_RGB32)
                image.fill(QColor(color))
                for y in range(image.height()):
                    for x in range(40):
                        image.setPixelColor(x, y, QColor("black"))
                        image.setPixelColor(image.width() - 1 - x, y, QColor("black"))
                self.assertTrue(image.save(path, "WEBP", 100), filename)
                reader = QImageReader(path)
                self.assertEqual(bytes(reader.format()), b"webp", filename)
                decoded = reader.read()
                reader.setFileName("")
                self.assertEqual(decoded, image, filename)
                self.assertEqual(QPixmap(path).toImage(), QPixmap.fromImage(image).toImage(), filename)

            with patch("app.dungeon_dashboard.BANNER_DIR", banner_dir):
                dashboard = DungeonDashboard()
            self.addCleanup(dashboard.close)
            self.assertEqual({card.dungeon["id"] for card in dashboard.cards}, banners.keys())
            dashboard.show()
            self.application.processEvents()

            for card in dashboard.cards:
                dungeon_id = card.dungeon["id"]
                with self.subTest(dungeon=dungeon_id):
                    banner = card.banner
                    self.assertEqual(banner.source.width(), 240)
                    self.assertEqual(banner.source.height(), 120)
                    banner.resize(240, 120)
                    self.assertEqual(banner.pixmap().toImage().pixelColor(0, 60), QColor("black"))
                    banner.resize(120, 120)
                    displayed = banner.pixmap().toImage()
                    self.assertEqual(displayed.size(), banner.size())
                    self.assertEqual(displayed.pixelColor(0, 60), QColor(banners[dungeon_id][1]))
                    self.assertEqual(displayed.pixelColor(119, 60), QColor(banners[dungeon_id][1]))

    def test_missing_and_invalid_webp_keep_the_text_fallback(self):
        with TemporaryDirectory() as directory:
            banner_dir = Path(directory)
            (banner_dir / "belial.webp").write_bytes(b"invalid image")
            with patch("app.dungeon_dashboard.BANNER_DIR", banner_dir):
                with self.assertLogs("app.dungeon_dashboard", level="DEBUG") as logs:
                    dashboard = DungeonDashboard()
            self.addCleanup(dashboard.close)
            self.assertIn("belial.webp", "\n".join(logs.output))
            self.assertIn("imperador.webp", "\n".join(logs.output))
            for card in dashboard.cards:
                self.assertTrue(card.banner.source.isNull())
                self.assertTrue(card.banner.text().startswith("◆"))

    def test_belial_card_emits_open_signal(self):
        dashboard = DungeonDashboard()
        calls = []
        dashboard.belial_requested.connect(lambda: calls.append(True))
        dashboard.open_belial_button.click()
        self.assertEqual(calls, [True])
        dashboard.close()

    def test_settings_navigation_emits_signal(self):
        dashboard = DungeonDashboard()
        calls = []
        dashboard.settings_requested.connect(lambda: calls.append(True))
        dashboard.settings_button.click()
        self.assertEqual(calls, [True])
        dashboard.close()

    def test_search_filters_cards_by_npc(self):
        dashboard = DungeonDashboard()
        dashboard.search_input.setText("Izzy")
        self.assertEqual(len(dashboard.cards), 2)
        self.assertEqual({card.dungeon["id"] for card in dashboard.cards}, {"darkweb", "never"})
        dashboard.close()

    def test_difficulty_filter_shows_only_matching_dungeons(self):
        dashboard = DungeonDashboard()
        dashboard.set_difficulty("Difícil")
        self.assertEqual([card.dungeon["id"] for card in dashboard.cards], ["pesadelo"])
        dashboard.close()

    def test_neverland_card_opens_guide_and_reuses_it_after_returning(self):
        from app.config_manager import DEFAULT_CONFIG, save_config
        from app.dungeon_guide import DungeonGuide
        from PySide6.QtWidgets import QLabel, QPushButton

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            save_config(DEFAULT_CONFIG, path)
            with patch("app.dungeon_guide.get_config_path", return_value=path):
                dashboard = DungeonDashboard()
                try:
                    dashboard.show()
                    dashboard.search_input.setText("Neverland")
                    self.assertEqual([card.dungeon["id"] for card in dashboard.cards], ["never"])
                    card = dashboard.cards[0]
                    self.assertFalse(card.banner.source.isNull())
                    card.action_button.click()
                    guide = dashboard.findChild(DungeonGuide)
                    self.assertTrue(guide.isVisible())
                    self.assertTrue(guide.summary.isVisible())
                    guide.details_button.click()
                    self.assertTrue(guide.details_scroll.isVisible())
                    descriptions = guide.details_scroll.findChildren(QLabel, "detailText")
                    self.assertEqual(len(descriptions), 7)
                    self.assertIn("2%", descriptions[-1].text())
                    central = next(button for button in guide.findChildren(QPushButton)
                                   if button.text() == "Central")
                    central.click()
                    self.assertFalse(guide.isVisible())
                    card.action_button.click()
                    self.assertEqual(dashboard.findChildren(DungeonGuide), [guide])
                    self.assertTrue(guide.isVisible())
                finally:
                    dashboard.close()
                self.assertFalse(guide.isVisible())

    def test_card_actions_describe_what_each_dungeon_opens(self):
        dashboard = DungeonDashboard()
        self.addCleanup(dashboard.close)
        actions = {card.dungeon["id"]: card.action_button.text() for card in dashboard.cards}
        self.assertEqual(actions.pop("pesadelo"), "ABRIR TIMER")
        self.assertEqual(actions.pop("never"), "ABRIR GUIA")
        self.assertEqual(set(actions.values()), {"VER ACESSO"})

    def test_sidebar_and_card_grid_fit_at_minimum_window_size(self):
        dashboard = DungeonDashboard()
        self.addCleanup(dashboard.close)
        dashboard.resize(dashboard.minimumSize())
        dashboard.show()
        self.application.processEvents()
        settings = dashboard.settings_button
        self.assertEqual(dashboard.size(), dashboard.minimumSize())
        self.assertGreaterEqual(settings.width(), settings.sizeHint().width())
        self.assertTrue(settings.parentWidget().rect().contains(settings.geometry()))
        scroll = dashboard.findChild(QScrollArea)
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
        self.assertGreater(scroll.verticalScrollBar().maximum(), 0)

    def test_grid_reflows_without_recreating_cards(self):
        dashboard = DungeonDashboard()
        self.addCleanup(dashboard.close)
        dashboard.resize(1160, 850)
        dashboard.show()
        self.application.processEvents()
        self.assertEqual(dashboard._columns, 3)
        initial = tuple(dashboard.cards)
        self.assertEqual([card.dungeon["id"] for card in initial[:2]], ["pesadelo", "never"])
        dashboard.resize(650, 470)
        self.application.processEvents()
        self.assertEqual(dashboard._columns, 2)
        self.assertEqual(tuple(dashboard.cards), initial)
        dashboard.search_input.setText("sem resultados")
        self.assertEqual(dashboard.results_count.text(), "0 DGs")
        self.assertEqual(dashboard.cards, [])
        dashboard.search_input.clear()
        self.assertEqual(len(dashboard.cards), 6)

    def test_dashboard_is_not_always_on_top(self):
        dashboard = DungeonDashboard()
        self.assertEqual(dashboard.windowTitle(), "BelialTimer | Central de DGs")
        self.assertTrue(dashboard.open_belial_button.isEnabled())
        dashboard.close()


if __name__ == "__main__":
    unittest.main()
