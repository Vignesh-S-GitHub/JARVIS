import ctypes as ct
from ctypes import wintypes as wt

from PySide6.QtCore import QByteArray

from jarvis.windows import Shortcuts


class NativePointer(int):
    def __bool__(self) -> bool:
        return False


def test_both_qt_windows_message_routes(monkeypatch):
    monkeypatch.setattr(ct.windll.user32, "RegisterHotKey", lambda *args: 1)
    monkeypatch.setattr(ct.windll.user32, "UnregisterHotKey", lambda *args: 1)
    monkeypatch.setattr("jarvis.windows.QTimer.singleShot", lambda _, fn: fn())
    received = []
    keys = Shortcuts(received.append)
    try:
        for event, key in [
            (b"windows_generic_MSG", "F"),
            (b"windows_dispatcher_MSG", "T"),
        ]:
            msg = wt.MSG()
            msg.message = 0x0312
            msg.wParam = ord(key)
            # Shiboken's native message pointer can have length zero even at a valid address.
            address = NativePointer(ct.addressof(msg))
            assert keys.nativeEventFilter(QByteArray(event), address)
        assert received == ["Voice", "Dictate"]
    finally:
        keys.close()
