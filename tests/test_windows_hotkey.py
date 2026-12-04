import ctypes
import unittest
from ctypes import wintypes
from unittest.mock import Mock, patch

from app.windows_hotkey import WindowHotkey


class WindowHotkeyTests(unittest.TestCase):
    def test_registers_parses_own_message_and_releases_once(self):
        user32 = Mock()
        user32.RegisterHotKey.return_value = 1
        with patch("app.windows_hotkey.ctypes.WinDLL", return_value=user32):
            hotkey = WindowHotkey(123)
        self.assertTrue(hotkey.registered)
        user32.RegisterHotKey.assert_called_once_with(123, hotkey.key_id, 0x4003, 0x4E)
        message = wintypes.MSG()
        message.message = 0x0312
        message.wParam = hotkey.key_id
        self.assertTrue(hotkey.matches(ctypes.addressof(message)))
        message.wParam += 1
        self.assertFalse(hotkey.matches(ctypes.addressof(message)))
        hotkey.close()
        hotkey.close()
        self.assertFalse(hotkey.registered)
        user32.UnregisterHotKey.assert_called_once_with(123, hotkey.key_id)

    def test_occupied_shortcut_does_not_unregister_another_owner(self):
        user32 = Mock()
        user32.RegisterHotKey.return_value = 0
        with patch("app.windows_hotkey.ctypes.WinDLL", return_value=user32):
            hotkey = WindowHotkey(456)
        self.assertFalse(hotkey.registered)
        self.assertFalse(hotkey.matches(0))
        hotkey.close()
        user32.UnregisterHotKey.assert_not_called()
