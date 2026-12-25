"""Overlap local Whisper startup with capture. Audio stays in memory."""

import io
import os
import subprocess
import sys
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
    def __init__(self) -> None:
        self.voice: subprocess.Popen[bytes] | None = None
        self.stop = threading.Event()
        self.model = ""

    def unload(self) -> None:
        proc, self.voice = self.voice, None
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)

    def prepare(self, model: str, fast: bool) -> None:
        self.unload()
        exe = RUNTIME / "whisper.cpp" / "Release" / "whisper-cli.exe"
        args = [
            str(exe),
            "-m",
            model,
            "-f",
            "-",
            "-otxt",
            "-of",
            "-",
            "-nt",
            "-np",
            "-l",
            "en" if fast else "auto",
        ]
        if fast:
            args += [
                "-bs",
                "1",
                "-bo",
                "1",
                "-nf",
                "-t",
                str(min(8, os.cpu_count() or 4)),
            ]
        self.model = model
        self.voice = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            cwd=exe.parent,
        )

    def transcribe(self, model: str, audio: bytes) -> str:
        if self.voice is None or self.model != model:
            self.prepare(model, False)
        proc = self.voice
        if proc is None or self.stop.is_set():
            raise RuntimeError("Cancelled")
        data = io.BytesIO()
        with wave.open(data, "wb") as writer:
            writer.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            writer.writeframes(audio)
        try:
            with proc:
                try:
                    output, _ = proc.communicate(data.getvalue(), timeout=90)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    raise
                if proc.returncode:
                    raise RuntimeError("Speech recognition failed")
                return output.decode("utf8").strip()
        finally:
            if self.voice is proc:
                self.voice = None
