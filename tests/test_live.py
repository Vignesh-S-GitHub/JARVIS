import numpy as np
from PySide6.QtCore import QObject

from jarvis import live


def test_pause_and_leading_silence():
    detector = live.Endpoint()
    silence = bytes(640)
    speech = np.full(320, 2000, dtype="<i2").tobytes()
    assert not detector.feed(silence * 60 + speech * 2 + silence * 32)
    assert detector.start is None
    assert not detector.feed(speech * 10 + silence * 20)
    assert detector.start is not None
    assert not detector.feed(speech * 2 + silence * 31)
    assert detector.feed(silence)


def test_sentence_boundaries():
    assert live.sentences("It is 3.5. One", False) == (["It is 3.5."], " One")
    assert live.sentences("Last sentence", True) == (["Last sentence"], "")
    chunks, tail = live.sentences("word " * 90, False)
    assert max(map(len, chunks)) <= 200
    assert tail.strip()


def test_repeated_stream_does_not_duplicate_speech(monkeypatch):
    parent = QObject()
    speaker = live.SpeechQueue(parent)
    queued = []
    monkeypatch.setattr(speaker.pool, "start", lambda fn: fn())
    monkeypatch.setattr(speaker, "generate", lambda epoch, line: queued.append(line))
    speaker.submit("Hello")
    speaker.submit("Hello there. How")
    assert queued == ["Hello there."]
    speaker.submit("Hello there. How are you?")
    speaker.submit("Hello there. How are you?", final=True)
    assert queued == ["Hello there.", "How are you?"]
    old = speaker.epoch
    speaker.reset()
    speaker.accept(old, 24000, b"old speech")
    assert speaker.pending == 0 and speaker.sink is None and not speaker.queue
