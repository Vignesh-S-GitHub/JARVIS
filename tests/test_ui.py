import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"
from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jarvis_mini.app import HERE, Host


def test_windows(tmp_path, monkeypatch):
    monkeypatch.setattr("jarvis_mini.app.inactivity", lambda: 0)
    app = QApplication.instance() or QApplication([])
    assert isinstance(app, QApplication)
    for font in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf"):
        assert (
            QFontDatabase.addApplicationFont(
                str(Path(os.environ["WINDIR"]) / "Fonts" / font)
            )
            >= 0
        )
    host = Host(app, tmp_path, True)
    engine = QQmlApplicationEngine()
    errors = []
    engine.warnings.connect(lambda items: errors.extend(e.toString() for e in items))
    engine.rootContext().setContextProperty("host", host)
    engine.load(QUrl.fromLocalFile(str(HERE / "Main.qml")))
    host.publish()
    root = engine.rootObjects()[0]
    host.change("size", 112)
    assert host.p.size == 112
    assert root.property("width") == 112
    assert isinstance(root, QQuickWindow)
    QTest.qWait(100)
    QTest.mouseClick(
        root, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(55, 55)
    )
    QTest.qWait(350)
    assert any(w.isVisible() and w.width() > 600 for w in app.allWindows())
    host.ask("Remind me to test in 10 minutes")
    assert host.store.pending()[0]["title"] == "test"
    host.ask("start focus")
    assert len(host.store.pending()) == 2
    host.p.folder = str(tmp_path)
    (tmp_path / "Report.pdf").touch()
    host.find("Report")
    for _ in range(100):
        QTest.qWait(10)
        if not host.busy:
            break
    assert len(host.results) == 1
    for name in ("Chat", "Wellness", "Files", "Models", "Settings"):
        host.action(name)
        QTest.qWait(120)
        assert root.property("page") == name
        if os.getenv("JARVIS_PREVIEW"):
            win = next(w for w in app.allWindows() if w.isVisible() and w.width() > 600)
            assert isinstance(win, QQuickWindow)
            assert win.grabWindow().save(str(Path("build") / (name + ".png")))
    host.p.fullscreen = False
    host.action("test")
    QTest.qWait(80)
    assert host.current
    bubble = next(w for w in app.allWindows() if w.isVisible() and w.width() == 345)
    assert isinstance(bubble, QQuickWindow)
    if os.getenv("JARVIS_PREVIEW"):
        assert bubble.grabWindow().save("build/Reminder.png")
    if host.current:
        host.resolve("dismissed", 0)
    host.close()
    assert not errors
