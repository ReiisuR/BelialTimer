"""Atalho global da Neverland registrado no HWND da janela."""

import ctypes
from ctypes import wintypes


class WindowHotkey:
    key_id = 0x4E
    message_id = 0x0312  # WM_HOTKEY
    label = "Ctrl+Alt+N"

    def __init__(self, window_id):
        self.window_id = window_id
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.RegisterHotKey.argtypes = (
            wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT
        )
        self._user32.RegisterHotKey.restype = wintypes.BOOL
        self._user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
        self._user32.UnregisterHotKey.restype = wintypes.BOOL
        # MOD_CONTROL | MOD_ALT | MOD_NOREPEAT
        self.registered = bool(
            self._user32.RegisterHotKey(window_id, self.key_id, 0x4003, 0x4E)
        )

    def matches(self, message):
        if not self.registered:
            return False
        native_message = wintypes.MSG.from_address(int(message))
        return (
            native_message.message == self.message_id
            and native_message.wParam == self.key_id
        )

    def close(self):
        if self.registered:
            self._user32.UnregisterHotKey(self.window_id, self.key_id)
            self.registered = False
