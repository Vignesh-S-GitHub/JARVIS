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
