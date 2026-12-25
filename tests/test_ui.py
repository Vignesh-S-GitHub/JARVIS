import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"
from PySide6.QtCore import QObject, QPoint, Qt, QUrl
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jarvis.app import HERE, Host


def test_windows(tmp_path, monkeypatch):
    monkeypatch.setattr("jarvis.app.inactivity", lambda: 0)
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
    assert engine.rootObjects(), errors
    root = engine.rootObjects()[0]
    host.change("size", 112)
    assert host.p.size == 112
    assert root.property("width") == 112
    assert isinstance(root, QQuickWindow)
    QTest.qWait(100)
    pet = root.findChild(QObject, "companion")
    assert pet is not None
    check_pet(host, root, pet)
    with monkeypatch.context() as local:
        calls = []
        local.setattr(host, "record", lambda *args: calls.append("voice"))
        QTest.mouseClick(
            root,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            QPoint(55, 55),
        )
        QTest.qWait(app.doubleClickInterval() + 100)
        assert calls == ["voice"]
        QTest.mouseDClick(
            root,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            QPoint(55, 55),
        )
        QTest.qWait(app.doubleClickInterval() + 100)
        assert calls == ["voice"]
    QTest.qWait(100)
    assert any(w.isVisible() and w.width() > 600 for w in app.allWindows())
    host.ask("Remind me to test in 10 minutes")
    assert host.store.pending()[0]["title"] == "test"
    host.ask("start focus")
    assert len(host.store.pending()) == 2
    host.p.folder = str(tmp_path)
    (tmp_path / "Report.pdf").touch()
    host.start("Transcribing", lambda: "Jarvis, find report.")
    for _ in range(100):
        QTest.qWait(10)
        if not host.busy:
            break
    assert host.results == [tmp_path / "Report.pdf"]
    opened = []
    monkeypatch.setattr(os, "startfile", opened.append)
    host.execute_voice("Open result one.")
    assert opened == host.results
    calls = []

    def gesture(g, target):
        calls.append((g.value, target))
        return "Done."

    monkeypatch.setattr("jarvis.app.control.perform", gesture)
    host.target = 42
    host.execute_voice("click")
    assert not calls
    monkeypatch.setattr(host, "approve", lambda detail: True)
    host.change("controls", True)
    host.target = 42
    host.execute_voice("Jarvis, press tab.")
    host.execute_voice("Click")
    assert calls == [("tab", 42)]
    host.change("controls", False)
    host.action("forget")
    host.dictating = True
    host.target = 42
    host.execute_voice("Jarvis, click.")
    assert calls[-1] == ("Jarvis, click.", 42)
    assert not host.dictating and not host.target
    dash = root.findChild(QQuickWindow, "dashboard")
    assert dash is not None
    dash.showMinimized()
    QTest.qWait(120)
    assert root.isVisible() and root.flags() & Qt.WindowType.WindowStaysOnTopHint
    dash.showNormal()
    assert root.findChild(QObject, "moveSelector").property("count") == 46
    popup = root.findChild(QQuickWindow, "actionBubble")
    assert popup is not None
    monkeypatch.setattr("jarvis.browser.launch", lambda url: "Chrome")
    host.execute_voice("Open Chrome")
    QTest.qWait(90)
    assert popup.isVisible() and popup.property("message") == "Opening Chrome"
    assert popup.y() + popup.height() <= root.y()
    if os.getenv("JARVIS_PREVIEW"):
        assert popup.grabWindow().save("build/Action.png")
    host.move(10, 8)
    QTest.qWait(50)
    assert popup.x() >= root.x() + root.width()
    host.execute_voice("Tell me a story")
    assert popup.property("message").startswith("Unknown action")
    assert not host.busy
    for name in ("Wellness", "Models", "Settings"):
        host.action(name)
        QTest.qWait(120)
        assert root.property("page") == name
        if os.getenv("JARVIS_PREVIEW"):
            win = next(w for w in app.allWindows() if w.isVisible() and w.width() > 600)
            assert isinstance(win, QQuickWindow)
            assert win.grabWindow().save(str(Path("build") / (name + ".png")))
    launches = []
    monkeypatch.setattr("jarvis.agent.launch", launches.append)
    host.execute_voice("Can you launch Visual Studio Code?")
    assert launches == ["vs code"]
    host.configure("OpenAI", "example", "test-token")
    assert "test-token" not in host.p.model_dump_json()
    monkeypatch.setattr(host, "approve", lambda prompt: False)
    host.ask("Open a text editor for me")
    assert not host.busy
    host.busy = "Planning"
    host.finished("open notepad")
    assert launches == ["vs code"]
    host.configure("Local", "", "")
    assert not host.secret
    host.ask("delete the report")
    assert popup.property("message").startswith("Restricted")
    host.p.fullscreen = False
    host.action("test")
    QTest.qWait(80)
    assert host.current
    assert pet.property("activity") == "water"
    bubble = next(w for w in app.allWindows() if w.isVisible() and w.width() == 345)
    assert isinstance(bubble, QQuickWindow)
    if os.getenv("JARVIS_PREVIEW"):
        assert bubble.grabWindow().save("build/Reminder.png")
    if host.current:
        host.resolve("dismissed", 0)
    host.close()
    assert not errors


def check_pet(host: Host, root: QQuickWindow, pet: QObject) -> None:
    host.timer.stop()
    assert pet.property("activity") == "startup"
    first = root.grabWindow()
    QTest.qWait(220)
    assert root.grabWindow() != first
    for x in (22, 78, 25, 80):
        QTest.mouseMove(root, QPoint(x, 38))
        QTest.qWait(20)
    assert pet.property("activity") == "pet"
    QTest.mousePress(
        root, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(45, 55)
    )
    QTest.mouseMove(root, QPoint(64, 55))
    QTest.qWait(100)
    assert pet.property("activity") == "drag"
    QTest.mouseRelease(
        root, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(64, 55)
    )
    assert pet.property("activity") == "land"
    QTest.qWait(510)
    for job, expected in (
        ("Transcribing", "process"),
        ("Searching", "search"),
    ):
        host.busy = job
        host.publish()
        assert pet.property("activity") == expected
    host.busy = ""
    host.publish()
    pet.setProperty("demo", True)
    pet.setProperty("demoIndex", 22)
    assert pet.property("activity") == "water"
    pet.setProperty("demo", False)
    host.change("motion", False)
    QTest.qWait(140)
    start = pet.property("clock")
    QTest.qWait(100)
    assert pet.property("clock") == start
    host.change("motion", True)
    host.change("roam", True)
    assert host.p.roam
    host.change("roam", False)
