"""Global shortcuts registered with Windows, without keyboard hooks."""

import ctypes as ct
from collections.abc import Callable
from ctypes import wintypes as wt

from PySide6.QtCore import QAbstractNativeEventFilter, QByteArray, QTimer


class Shortcuts(QAbstractNativeEventFilter):
    def __init__(self, action: Callable[[str], None]):
        super().__init__()
        self.action = action
        self.registered: dict[int, str] = {}
        for key, name in {
            "J": "summon",
            "F": "Files",
            "H": "toggle",
            "D": "pause",
        }.items():
            if ct.windll.user32.RegisterHotKey(None, ord(key), 0x4003, ord(key)):
                self.registered[ord(key)] = name

    def nativeEventFilter(
        self, eventType: QByteArray | bytes | bytearray | memoryview, message: int, /
    ) -> object:
        if eventType == b"windows_dispatcher_MSG" and message:
            msg = wt.MSG.from_address(int(message))
            if msg.message == 0x0312 and msg.wParam in self.registered:
                action = self.registered[msg.wParam]
                QTimer.singleShot(0, lambda: self.action(action))
                return True
        return False

    def close(self) -> None:
        for key in self.registered:
            ct.windll.user32.UnregisterHotKey(None, key)
        self.registered.clear()
