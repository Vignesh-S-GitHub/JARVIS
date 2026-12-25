"""Only named actions cross the boundary from a model to Windows."""

import os
import re
import subprocess
import threading
from pathlib import Path
from typing import Literal

import httpx
import psutil
from pydantic import BaseModel, ConfigDict, Field

from .voice import RUNTIME

APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "snipping tool": "SnippingTool.exe",
    "character map": "charmap.exe",
    "magnifier": "Magnify.exe",
    "on screen keyboard": "osk.exe",
    "file explorer": "explorer.exe",
    "task manager": "Taskmgr.exe",
    "vs code": "Code.exe",
}
ALIASES = {
    "visual studio code": "vs code",
    "vscode": "vs code",
    "v s code": "vs code",
    "note pad": "notepad",
    "windows explorer": "file explorer",
    "explorer": "file explorer",
    "calc": "calculator",
}
PROVIDERS = {
    "OpenAI": "https://api.openai.com/v1/chat/completions",
    "Groq": "https://api.groq.com/openai/v1/chat/completions",
}
UNSAFE = re.compile(
    r"\b(delete|remove|overwrite|replace|erase|format|wipe|uninstall|shutdown|restart|powershell|cmd|execute|terminal|send|submit|purchase|install|save|upload|download|pay|transfer|disable)\b",
    re.IGNORECASE,
)


def suggestion() -> str:
    ram = psutil.virtual_memory()
    size = "0.6" if ram.available < 3 * 2**30 or ram.total < 8 * 2**30 else "1.7"
    return f"Qwen/Qwen3-{size}B-GGUF"


def normalize(text: str) -> str:
    return re.sub(
        r"^(?:(?:please|can you|could you|would you|i want you to|i need you to|go ahead and) +)+",
        "",
        " ".join(text.split()).rstrip(".!?"),
        flags=re.IGNORECASE,
    )


def application(text: str) -> str | None:
    match = re.fullmatch(
        r"(?:open|launch|start|bring up|run) (?:the )?(.+?)(?: app)?", text.lower()
    )
    if match:
        name = ALIASES.get(match[1], match[1])
        if name in APPS:
            return name
    return None


def launch(name: str) -> None:
    root = Path(os.environ["SystemRoot"])
    paths = [(root if name == "file explorer" else root / "System32") / APPS[name]]
    args = []
    if name == "vs code":
        paths = [
            Path(os.environ["LOCALAPPDATA"]) / "Programs/Microsoft VS Code/Code.exe",
            Path(os.environ["ProgramFiles"]) / "Microsoft VS Code/Code.exe",
        ]
        args = ["--new-window"]
    for path in paths:
        if path.is_file():
            subprocess.Popen([str(path), *args])
            return
    raise FileNotFoundError(name)


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["open", "youtube", "google", "find", "unknown"]
    query: str = Field(max_length=160)

    def command(self) -> str:
        q = self.query.strip()
        if not q or not q.isprintable() or UNSAFE.search(q):
            return ""
        if self.action == "open":
            return (
                "open " + q.lower()
                if q.lower() in {*APPS, "chrome", "youtube", "new tab"}
                else ""
            )
        prefix = {
            "youtube": "search youtube for ",
            "google": "search google for ",
            "find": "find ",
        }.get(self.action)
        return prefix + q if prefix else ""


PROMPT = (
    "Translate a desktop request to exactly one compact JSON object on one line. "
    'Use {"action":"open","query":"notepad"} for launching one of '
    + ", ".join(APPS)
    + ", chrome, youtube, new tab. "
    'For YouTube videos or channels use {"action":"youtube","query":"channel or topic"}. '
    "Use action google for web searches, find for local filenames. Never invent a task. "
    'For unrelated, unsafe or unsupported requests reply {"action":"unknown","query":""}.'
)


DRAFT_PROMPT = (
    "Write only the requested short text or source code as plain text for an editor. "
    "No tools, no Markdown fences or explanations. Keep it under 1000 characters."
)


def local(model: Path, text: str, stop: threading.Event, draft: bool = False) -> str:
    exe = RUNTIME / "llama.cpp" / "llama-cli.exe"
    if not model.is_file() or model.is_symlink() or model.suffix.lower() != ".gguf":
        raise ValueError
    args = [
        str(exe),
        "-m",
        str(model),
        "--single-turn",
        "--offline",
        "--simple-io",
        "--no-display-prompt",
        "--no-warmup",
        "--color",
        "off",
        "--reasoning",
        "off",
        "--log-disable",
        "-c",
        "2048",
        "-n",
        "384" if draft else "96",
        "--temp",
        "0",
        "-p",
        (DRAFT_PROMPT if draft else PROMPT) + " Request: " + text,
    ]
    with subprocess.Popen(
        args,
        cwd=exe.parent,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as proc:
        try:
            for _ in range(180):
                if stop.is_set():
                    raise ValueError
                try:
                    output, _ = proc.communicate(timeout=0.5)
                    if proc.returncode:
                        raise ValueError
                    if draft:
                        body = output.decode().partition(
                            "> " + DRAFT_PROMPT + " Request: " + text
                        )[2]
                        return body.partition("[ Prompt:")[0].strip()
                    lines = [
                        line.strip()
                        for line in output.decode().splitlines()
                        if line.strip().startswith("{")
                    ]
                    if len(lines) != 1:
                        raise ValueError
                    return lines[0]
                except subprocess.TimeoutExpired:
                    continue
            raise ValueError
        finally:
            if proc.poll() is None:
                proc.kill()


def remote(provider: str, model: str, key: str, text: str, draft: bool = False) -> str:
    with httpx.Client(timeout=20, trust_env=False, follow_redirects=False) as client:
        response = client.post(
            PROVIDERS[provider],
            headers={"Authorization": "Bearer " + key},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": DRAFT_PROMPT if draft else PROMPT},
                    {"role": "user", "content": text},
                ],
            },
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


def validate(raw: str) -> str:
    if not isinstance(raw, str) or len(raw) > 1024:
        return ""
    return Proposal.model_validate_json(raw).command()
