"""Local-only model adapters. Model replies are always plain text."""

import json
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import wave
from collections.abc import Callable
from pathlib import Path

import httpx

BASE = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2]
)
RUNTIME = BASE / "runtime"
OLLAMA = "http://127.0.0.1:11434"
SYSTEM = "You are JARVIS. Answer briefly and kindly. You are chat only. You cannot access files or perform actions. Never claim you performed an action."


def local_tags(client: httpx.Client) -> list[str]:
    response = client.get(OLLAMA + "/api/tags", timeout=4)
    response.raise_for_status()
    return [
        m["name"]
        for m in response.json()["models"]
        if not m.get("remote_host")
        and not m.get("remote_model")
        and "cloud" not in m["name"].lower()
        and m.get("size", 0) > 1000000
    ]


class Engine:
    def __init__(self):
        self.process: subprocess.Popen | None = None
        self.voice: subprocess.Popen | None = None
        self.url = ""
        self.token = ""
        self.loaded = ""
        self.last = 0.0
        self.stop = threading.Event()

    def unload(self) -> None:
        for proc in [self.process, self.voice]:
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        self.process = None
        self.loaded = ""

    def load(self, model: str, client: httpx.Client) -> None:
        if self.loaded == model and self.process and self.process.poll() is None:
            return
        self.unload()
        exe = RUNTIME / "llama.cpp" / "llama-server.exe"
        if not exe.exists() or not Path(model).is_file():
            raise FileNotFoundError
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.token = secrets.token_hex(32)
        with tempfile.TemporaryDirectory() as temp:
            key = Path(temp) / "key"
            key.write_text(self.token + "\n", encoding="ascii")
            self.process = subprocess.Popen(
                [
                    str(exe),
                    "-m",
                    model,
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--api-key-file",
                    str(key),
                    "--no-webui",
                    "--offline",
                    "--reasoning",
                    "off",
                    "-c",
                    "4096",
                    "-np",
                    "1",
                    "-t",
                    "6",
                    "-ngl",
                    "0",
                ],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=exe.parent,
            )
            for _ in range(180):
                if (
                    self.stop.wait(0.5)
                    or not self.process
                    or self.process.poll() is not None
                ):
                    break
                try:
                    if client.get(self.url + "/health", timeout=2).is_success:
                        self.loaded = model
                        return
                except httpx.HTTPError:
                    continue
        self.unload()
        raise RuntimeError("Model did not start")

    def chat(
        self,
        model: str,
        tag: str,
        history: list[dict],
        emit: Callable[[str], None],
        *,
        live: bool = False,
    ) -> str:
        with httpx.Client(trust_env=False, timeout=90) as client:
            instruction = SYSTEM
            if live:
                instruction += " This is a spoken conversation. Answer naturally in one or two short English sentences. Start with a short sentence. No markdown, lists or URLs."
            messages = [{"role": "system", "content": instruction}, *history[-6:]]
            headers = {}
            if tag:
                if tag not in local_tags(client):
                    raise ValueError("Model unavailable")
                details = (
                    client.post(OLLAMA + "/api/show", json={"model": tag})
                    .raise_for_status()
                    .json()
                )
                if details.get("remote_host") or details.get("remote_model"):
                    raise ValueError("Remote model")
                endpoint = OLLAMA + "/api/chat"
                body = {
                    "model": tag,
                    "messages": messages,
                    "stream": True,
                    "keep_alive": "5m" if live else 0,
                    "options": {"num_predict": 96 if live else 512, "num_ctx": 4096},
                }
            else:
                self.load(model, client)
                endpoint = self.url + "/v1/chat/completions"
                headers = {"Authorization": "Bearer " + self.token}
                body = {
                    "messages": messages,
                    "stream": True,
                    "max_tokens": 96 if live else 512,
                    "temperature": 0.6,
                }
            output = ""
            with client.stream("POST", endpoint, json=body, headers=headers) as stream:
                stream.raise_for_status()
                for line in stream.iter_lines():
                    if self.stop.is_set():
                        return "Stopped."
                    if not line or line == "data: [DONE]":
                        continue
                    data = json.loads(line.removeprefix("data: "))
                    delta = data["message"] if tag else data["choices"][0]["delta"]
                    output += delta.get("content") or ""
                    emit(output)
            self.last = time.monotonic()
            return output.strip() or "No text returned. Try a shorter question."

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
