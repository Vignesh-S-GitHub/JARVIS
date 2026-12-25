"""Run local Whisper only for requested voice input."""

import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

BASE = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2]
)
RUNTIME = BASE / "runtime"


class Engine:
    def __init__(self):
        self.voice: subprocess.Popen | None = None
        self.stop = threading.Event()

    def unload(self) -> None:
        if self.voice and self.voice.poll() is None:
            self.voice.kill()
            self.voice.wait(timeout=5)
        self.voice = None

    def transcribe(self, model: str, audio: bytes) -> str:
        exe = RUNTIME / "whisper.cpp" / "Release" / "whisper-cli.exe"
        with tempfile.TemporaryDirectory() as folder:
            wav = Path(folder) / "input.wav"
            with wave.open(str(wav), "wb") as writer:
                writer.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                writer.writeframes(audio)
            self.voice = subprocess.Popen(
                [str(exe), "-m", model, "-f", str(wav), "-l", "auto", "-otxt", "-nt"],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=exe.parent,
            )
            try:
                if self.voice.wait(timeout=90):
                    raise RuntimeError("Speech recognition failed")
            except subprocess.TimeoutExpired:
                self.voice.kill()
                self.voice.wait()
                raise
            return Path(str(wav) + ".txt").read_text(encoding="utf8").strip()
