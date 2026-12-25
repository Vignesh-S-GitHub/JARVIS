"""Hands-free speech endpoint detection and local Kokoro sentence playback."""

import re
from collections import deque
from pathlib import Path

import numpy as np
import sherpa_onnx
from loguru import logger
from PySide6.QtCore import (
    QBuffer,
    QIODevice,
    QObject,
    QThreadPool,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices, QtAudio

from .ai import RUNTIME

MODEL = RUNTIME / "kokoro-int8-multi-lang-v1_0"


class Endpoint:
    """20 ms, 16 kHz mono PCM frames. Keep pre-roll for soft initial consonants."""

    def __init__(self) -> None:
        self.offset = 0
        self.start: int | None = None
        self.loud = 0
        self.quiet = 0
        self.floor = 60.0

    def feed(self, pcm: bytes) -> bool:
        for frame in np.frombuffer(pcm, dtype="<i2").reshape(-1, 320):
            self.offset += 640
            rms = float(np.sqrt(np.mean(np.square(frame, dtype=np.float32))))
            if rms > max(210, self.floor * 3):
                self.loud += 1
                self.quiet = 0
                if self.start is None and self.loud >= 5:
                    self.start = max(0, self.offset - 12800)
            else:
                self.quiet += 1
                if self.start is None:
                    self.floor = 0.95 * self.floor + 0.05 * rms
                    self.loud = max(0, self.loud - 1)
                elif self.quiet >= 32:
                    return True
        return False


def sentences(text: str, final: bool) -> tuple[list[str], str]:
    chunks = []
    while text:
        boundary = re.search(r'[.!?]["”]?(?=\s)|\n', text)
        if boundary and boundary.end() <= 200:
            end = boundary.end()
        elif len(text) > 200:
            end = text.rfind(" ", 0, 200)
            if end <= 0:
                end = 200
        elif final:
            end = len(text)
        else:
            break
        line = text[:end].strip()
        text = text[end:]
        if line:
            chunks.append(line)
    return chunks, text


class Kokoro:
    def __init__(self, folder: Path = MODEL):
        config = sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(
                kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                    model=str(folder / "model.int8.onnx"),
                    voices=str(folder / "voices.bin"),
                    tokens=str(folder / "tokens.txt"),
                    lexicon=str(folder / "lexicon-us-en.txt")
                    + ","
                    + str(Path(__file__).with_name("pronunciations.txt")),
                ),
                num_threads=3,
                provider="cpu",
            )
        )
        if not config.validate():
            raise RuntimeError("Invalid Kokoro model")
        self.tts = sherpa_onnx.OfflineTts(config)

    def render(self, text: str) -> tuple[int, bytes]:
        audio = self.tts.generate(text, sid=15, speed=1.04)
        pcm = (np.clip(np.asarray(audio.samples), -1, 1) * 32767).astype("<i2")
        return audio.sample_rate, pcm.tobytes()


class SpeechQueue(QObject):
    ready = Signal(int, int, bytes)
    changed = Signal()
    failed = Signal(str)
    drained = Signal()

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.epoch = 0
        self.model: Kokoro | None = None
        self.sink: QAudioSink | None = None
        self.buffer = QBuffer(self)
        self.queue: deque[tuple[int, bytes]] = deque()
        self.pending = 0
        self.tail = ""
        self.consumed = 0
        self.final = False
        self.ready.connect(self.accept)
        # Windows Qt can expose stateChanged with an unconvertible QAudio::State.
        # Poll the public state only while a sentence is playing.
        self.monitor = QTimer(self)
        self.monitor.setInterval(40)
        self.monitor.timeout.connect(self.check_output)

    def submit(self, full: str, final: bool = False) -> None:
        self.tail += full[self.consumed :]
        self.consumed = len(full)
        # Let the first short phrase start while the model continues a long sentence.
        lead = ""
        if len(self.tail) == len(full) and len(full) > 36:
            pause = re.search(
                r"[,;:]\s|\s(?=(?:and|but|because|during|while|which|when|so|due to)\s)",
                full[:65],
            )
            if (
                pause
                and pause.start() >= 15
                and not re.search(r"[.!?]", full[: pause.start()])
            ):
                lead, self.tail = (
                    full[: pause.start()].strip(),
                    full[pause.start() :].lstrip(",;: "),
                )
        chunks, self.tail = sentences(self.tail, final)
        if lead:
            chunks.insert(0, lead)
        self.final = final
        for chunk in chunks:
            chunk = re.sub(r"https?://\S+|[*#_~\x60]", " ", chunk).strip()
            if not any(c.isalnum() for c in chunk):
                continue
            self.pending += 1
            epoch = self.epoch
            self.pool.start(lambda line=chunk, tag=epoch: self.generate(tag, line))
        self.pump()

    def warm(self) -> None:
        if self.model is None:
            self.pool.start(self._warm)

    def _warm(self) -> None:
        try:
            if self.model is None:
                self.model = Kokoro()
        except (OSError, RuntimeError, ValueError, ImportError) as exc:
            logger.warning("Kokoro warmup failed ({})", type(exc).__name__)

    def generate(self, tag: int, text: str) -> None:
        if tag != self.epoch:
            return
        try:
            if self.model is None:
                self.model = Kokoro()
            rate, data = self.model.render(text)
        except (OSError, ValueError, RuntimeError, TypeError, ImportError) as exc:
            logger.warning("Kokoro synthesis failed ({})", type(exc).__name__)
            rate, data = 0, b""
        self.ready.emit(tag, rate, data)

    @Slot(int, int, bytes)
    def accept(self, tag: int, rate: int, data: bytes) -> None:
        if tag != self.epoch:
            return
        self.pending -= 1
        if not data:
            self.failed.emit("Kokoro could not generate speech. Check the voice model.")
            return
        self.queue.append((rate, data))
        self.pump()

    def pump(self) -> None:
        if self.sink is not None:
            return
        if not self.queue:
            if not self.pending and self.final:
                self.final = False
                self.drained.emit()
            return
        rate, data = self.queue.popleft()
        fmt = QAudioFormat()
        fmt.setSampleRate(rate)
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull() or not device.isFormatSupported(fmt):
            self.failed.emit("Choose an audio output that supports 24 kHz speech.")
            return
        self.buffer.setData(data)
        self.buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        sink = QAudioSink(device, fmt, self)
        self.sink = sink
        self.monitor.start()
        sink.start(self.buffer)
        if sink.error() != QtAudio.Error.NoError:
            self.failed.emit("Could not open the audio output.")
            return
        self.changed.emit()

    def check_output(self) -> None:
        if self.sink is None:
            return
        state = self.sink.state()
        if state == QtAudio.State.IdleState and self.buffer.atEnd():
            self.release()
            self.pump()
            self.changed.emit()
        elif state == QtAudio.State.StoppedState:
            self.failed.emit("Audio output stopped.")

    def release(self) -> None:
        self.monitor.stop()
        sink, self.sink = self.sink, None
        if sink is not None:
            sink.stop()
            sink.deleteLater()
        self.buffer.close()

    def reset(self) -> None:
        self.epoch += 1
        self.pool.clear()
        self.release()
        self.queue.clear()
        self.pending = self.consumed = 0
        self.tail = ""
        self.final = False
