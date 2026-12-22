import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.widgets.compact_window import CompactWindow
from app.widgets.settings_dialog import SettingsDialog
from app.widgets.vespra import ASSETS, COLUMNS, FRAMES, SIZE


class VespraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = CompactWindow(lambda: None, lambda: None, lambda: None)
        self.addCleanup(self.window.close)
        self.window.set_character_art("vespra")
        self.window.show()
        self.pet = self.window.vespra

    def finish(self, expected):
        self.assertEqual(self.pet.clip, expected)
        for _ in range(FRAMES[expected] - self.pet.frame):
            self.pet.advance()

    def test_sheets_fit_all_clips(self):
        for name, count in FRAMES.items():
            sheet = QImage(str(ASSETS / (name + ".webp")))
            self.assertTrue(sheet.hasAlphaChannel(), name)
            self.assertEqual(sheet.width(), COLUMNS * SIZE)
            self.assertEqual(sheet.height(), ((count + COLUMNS - 1) // COLUMNS) * SIZE)

    def test_art_switch_and_hide_stop_playback(self):
        self.assertTrue(self.pet.clock.isActive())
        self.assertFalse(self.window.character_art.isVisible())
        self.assertFalse(self.pet.geometry().intersects(self.window.content_panel.geometry()))
        self.window.set_character_art("deitada")
        self.assertTrue(self.window.character_art.isVisible())
        self.assertFalse(self.pet.clock.isActive())
        self.window.set_character_art("vespra")
        self.assertTrue(self.pet.clock.isActive())
        self.window.hide()
        self.assertFalse(self.pet.clock.isActive())
        self.assertFalse(self.pet.rest.isActive())

    def test_wake_alert_priority_and_reset(self):
        self.pet.rest.timeout.emit()
        self.finish("adormecer")
        self.finish("descansando")
        self.pet.set_countdown(8, True)
        self.finish("acordar")
        self.finish("perceber")
        self.assertEqual(self.pet.clip, "atenta")
        self.pet.set_countdown(3, False)
        self.assertEqual(self.pet.clip, "atenta")
        self.pet.set_countdown(3, True)
        self.finish("abrir")
        self.pet.set_countdown(2, True)
        QTest.mouseClick(self.pet, Qt.MouseButton.RightButton)
        self.finish("alerta")
        self.pet.set_countdown(10, True)
        self.finish("recolher")
        self.assertEqual(self.pet.clip, "atenta")
        self.pet.reset()
        self.assertEqual(self.pet.clip, "idle")
        self.assertTrue(self.pet.rest.isActive())

    def test_click_reactions_return_to_idle(self):
        for button, name in [(Qt.MouseButton.LeftButton, "comemorar"),
                             (Qt.MouseButton.RightButton, "irritada")]:
            QTest.mouseClick(self.pet, button)
            self.finish("perceber")
            self.finish(name)
            self.finish("relaxar")
            self.assertEqual(self.pet.clip, "idle")

    def test_settings_preview(self):
        dialog = SettingsDialog(True, True, False, compact_art="vespra")
        self.addCleanup(dialog.close)
        dialog.tabs.setCurrentIndex(1)
        dialog.show()
        self.assertTrue(dialog.vespra_preview.clock.isActive())
        dialog.compact_art_combo.setCurrentIndex(0)
        self.assertFalse(dialog.vespra_preview.clock.isActive())
        self.assertFalse(dialog.compact_art_preview.pixmap().isNull())
