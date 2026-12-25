"""Check Qt capture status and cleanup without opening a microphone."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QObject
from PySide6.QtMultimedia import QtAudio
from PySide6.QtWidgets import QApplication

from jarvis import app as desktop


class InputDevice:
    def isNull(self):
        return False

    def isFormatSupported(self, fmt):
        return fmt.sampleRate() == 16000 and fmt.channelCount() == 1


class SyntheticSource(QObject):
    status = QtAudio.Error.NoError

    def __init__(self, device, fmt, parent):
        super().__init__(parent)

    def start(self, buffer):
        buffer.write(b"\x01\x00" * 4000)

    def stop(self):
        return None

    def error(self):
        return self.status


@pytest.fixture
def host(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    assert isinstance(app, QApplication)
    monkeypatch.setattr(desktop.QMediaDevices, "defaultAudioInput", InputDevice)
    monkeypatch.setattr(desktop, "QAudioSource", SyntheticSource)
    monkeypatch.setattr(desktop.control, "foreground", lambda: 77)
    instance = desktop.Host(app, tmp_path, True)
    instance.timer.stop()
    instance.p.whisper = "synthetic.bin"
    yield instance
    instance.close()


@pytest.mark.parametrize("mode", ["Voice", "Dictate"])
def test_qt_success_reaches_transcription(host, monkeypatch, mode):
    samples = []
    monkeypatch.setattr(
        host.engine, "transcribe", lambda model, data: samples.append(data)
    )
    monkeypatch.setattr(host, "start", lambda job, work: work())
    for _ in range(2):
        host.action(mode)
        assert host.mic is not None and host.limit.isActive()
        assert host.dictating == (mode == "Dictate")
        host.action(mode)
        assert host.mic is None and not host.limit.isActive()
        assert host.buffer.size() == 0
    assert samples == [b"\x01\x00" * 4000] * 2


@pytest.mark.parametrize("at_start", [True, False])
def test_capture_error_discards_input(host, monkeypatch, at_start):
    if at_start:
        monkeypatch.setattr(SyntheticSource, "status", QtAudio.Error.OpenError)
    host.action("Dictate")
    if not at_start:
        monkeypatch.setattr(SyntheticSource, "status", QtAudio.Error.IOError)
        host.stop_audio()
    assert not host.busy and host.mic is None
    assert not host.dictating and not host.target
    assert not host.buffer.isOpen() and not host.buffer.size()
    assert "microphone" in host.message.lower()
    assert ("permissions" in host.message) == at_start


@pytest.mark.parametrize(
    "approve,changed", [(True, False), (False, False), (True, True)]
)
def test_notepad_review(host, monkeypatch, approve, changed):
    from PySide6.QtTest import QTest

    focus = [33]
    typed = []

    def confirm(detail):
        assert 'print("Hello, World!")' in detail
        if changed:
            focus[0] = 22
        return approve

    monkeypatch.setattr(
        desktop.notepad, "editor", lambda target: focus[0] if target == 77 else 0
    )
    monkeypatch.setattr(host, "approve", confirm)
    monkeypatch.setattr(
        desktop.control, "perform", lambda g, t: typed.append((g.value, t)) or "Done."
    )
    host.action("Voice")
    assert host.target == 77
    host._release_mic()
    host.execute_voice("Write a Python code, hello world in Notepad.")
    QTest.qWait(250)
    assert typed == (
        [('print("Hello, World!")', 77)] if approve and not changed else []
    )


def test_notepad_draft_is_only_text(host, monkeypatch):
    from PySide6.QtTest import QTest

    notes = []
    monkeypatch.setattr(desktop.notepad, "editor", lambda target: 22)
    monkeypatch.setattr(host, "approve", lambda detail: True)
    monkeypatch.setattr(
        desktop.control, "perform", lambda g, t: notes.append(g.value) or "Done."
    )
    host.editor_target = (77, desktop.editor.capture(77, False))
    host.busy = "Drafting"
    host.finished("def example():\r\n    return 42")
    QTest.qWait(250)
    assert notes == ["def example():\r    return 42"]
    assert not desktop.notepad.safe_text("bad\x00text")
    literal = desktop.notepad.parse("write the word robot")
    assert literal and literal.text == "robot"


def test_video_followup(host, monkeypatch):
    urls = []
    monkeypatch.setattr(
        desktop.browser, "launch", lambda url: urls.append(url) or "Chrome"
    )
    monkeypatch.setattr(
        desktop.browser,
        "first_video",
        lambda h: "https://www.youtube.com/watch?v=abcdefghijk",
    )
    host.execute_voice("Open YouTube and search for MrBeast channel.")
    assert urls == ["https://www.youtube.com/@mrbeast/videos"]
    from PySide6.QtTest import QTest

    host.execute_voice("Play the latest video.")
    for _ in range(100):
        QTest.qWait(10)
        if not host.busy:
            break
    assert urls[-1] == "https://www.youtube.com/watch?v=abcdefghijk"


@pytest.mark.parametrize("outcome", ["same", "other tab", "terminal", "cancel"])
def test_code_editor(host, monkeypatch, outcome):
    from PySide6.QtTest import QTest

    editor = desktop.editor
    selection: list[desktop.editor.Focus | None] = [
        editor.Focus("VS Code", (1, 2), "JavaScript")
    ]
    host.change("controls", True)
    typed = []

    def confirm(message):
        assert "VS Code" in message
        assert 'console.log("Hello, World!");' in message
        if outcome == "other tab":
            selection[0] = editor.Focus("VS Code", (1, 3), "Python")
        if outcome == "terminal":
            selection[0] = None
        return outcome != "cancel"

    monkeypatch.setattr(
        editor,
        "capture",
        lambda window, enabled: selection[0] if window == 77 and enabled else None,
    )
    monkeypatch.setattr(host, "approve", confirm)
    monkeypatch.setattr(
        host, "plan", lambda *args: pytest.fail("local shortcut should bypass planning")
    )
    monkeypatch.setattr(
        desktop.control, "perform", lambda g, t: typed.append(g.value) or "Done."
    )
    host.action("Voice")
    host._release_mic()
    host.execute_voice("Write a program for hello world.")
    QTest.qWait(250)
    assert typed == (['console.log("Hello, World!");'] if outcome == "same" else [])


def test_editor_languages():
    editor = desktop.editor
    assert editor.language("hello.py - sample - Visual Studio Code") == "Python"
    assert editor.is_code_field(50004, "native-edit-context", "")
    assert not editor.is_code_field(50004, "xterm-helper-textarea", "Terminal input")
    assert not editor.is_code_field(50004, "search", "Search")
    focus = editor.Focus("VS Code", (1,), "JavaScript")
    draft = editor.draft("Write a Python program for hello world", focus)
    assert draft and not draft.generate and draft.text == 'print("Hello, World!")'
    draft = editor.draft("Write a function to add two numbers", focus)
    assert draft and draft.generate and "JavaScript" in draft.text


def test_voice_warmup_modes(host, monkeypatch):
    calls = []
    host.smoke = False
    host.p.motion = False
    monkeypatch.setattr(host.engine, "prepare", lambda model, fast: calls.append(fast))
    for mode in ("Voice", "Dictate", "Voice"):
        host.action(mode)
        host._release_mic()
        if mode == "Dictate":
            host.change("fast_commands", False)
    assert calls == [True, False, False]
    host.smoke = True
