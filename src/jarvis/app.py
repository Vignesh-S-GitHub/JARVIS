"""Windows host for JARVIS."""

import ctypes as ct
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from ctypes import wintypes as wt
from datetime import datetime
from pathlib import Path

import httpx
import psutil
from loguru import logger
from PySide6.QtCore import (
    QBuffer,
    QIODevice,
    QLockFile,
    QObject,
    QPoint,
    QPointF,
    QRunnable,
    QStandardPaths,
    QThreadPool,
    QTimer,
    QUrl,
    Signal,
    SignalInstance,
    Slot,
)
from PySide6.QtGui import QCursor, QIcon
from PySide6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices, QtAudio
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTextToSpeech import QTextToSpeech
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QSystemTrayIcon

from . import control, hub
from .ai import Engine, local_tags
from .core import MESSAGES, Preferences, Store, allowed, parse_reminder, search
from .live import MODEL, Endpoint, SpeechQueue
from .windows import Shortcuts

HERE = Path(__file__).parent
user = ct.windll.user32
user.GetForegroundWindow.restype = wt.HWND
user.GetDesktopWindow.restype = wt.HWND
user.GetShellWindow.restype = wt.HWND


class Input(ct.Structure):
    _fields_ = [("size", wt.UINT), ("tick", wt.DWORD)]


def inactivity() -> float:
    info = Input(ct.sizeof(Input), 0)
    if not user.GetLastInputInfo(ct.byref(info)):
        return 300
    return ((ct.windll.kernel32.GetTickCount() - info.tick) & 0xFFFFFFFF) / 1000


class Monitor(ct.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("rcMonitor", wt.RECT),
        ("work", wt.RECT),
        ("flags", wt.DWORD),
    ]


user.MonitorFromWindow.restype = wt.HANDLE


def fullscreen() -> bool:
    handle = user.GetForegroundWindow()
    rect = wt.RECT()
    if (
        not handle
        or handle in (user.GetDesktopWindow(), user.GetShellWindow())
        or not user.GetWindowRect(wt.HWND(handle), ct.byref(rect))
    ):
        return False
    klass = ct.create_unicode_buffer(128)
    user.GetClassNameW(wt.HWND(handle), klass, 128)
    if klass.value in ("Progman", "WorkerW"):
        return False
    monitor = ct.windll.user32.MonitorFromWindow(wt.HWND(handle), 2)
    info = Monitor()
    info.cbSize = ct.sizeof(info)
    if not user.GetMonitorInfoW(wt.HANDLE(monitor), ct.byref(info)):
        return False
    m = info.rcMonitor
    return (
        rect.left <= m.left
        and rect.top <= m.top
        and rect.right >= m.right
        and rect.bottom >= m.bottom
    )


class Work(QRunnable):
    def __init__(self, fn: Callable, signal: SignalInstance):
        super().__init__()
        self.fn = fn
        self.signal = signal

    def run(self) -> None:
        try:
            value = self.fn()
        except (
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            httpx.HTTPError,
            subprocess.SubprocessError,
        ) as exc:
            logger.warning("Worker failed ({})", type(exc).__name__)
            value = None
        self.signal.emit(value)


class Host(QObject):
    updated = Signal("QVariantMap")  # ty: ignore[invalid-argument-type]  # Qt named map signal
    showPage = Signal(str)
    notice = Signal(str)
    reply = Signal(str)
    partial = Signal(str)
    transcript = Signal(str)
    choices = Signal(list)
    libraryChanged = Signal(list)
    hubStatus = Signal(str)
    percent = Signal(int)
    completed = Signal(object)

    def __init__(self, app: QApplication, home: Path, smoke: bool = False):
        super().__init__()
        self.app = app
        self.store = Store(home / "jarvis.db")
        self.p = self.store.p
        self.engine = Engine()
        self.model_folder = home / "models"
        self.catalog: list[hub.ModelFile] = []
        self.library: list[Path] = []
        self.busy = ""
        self.history: list[dict] = []
        self.results: list[Path] = []
        self.roots: list[Path] = []
        self.target = 0
        self.file_status = ""
        self.tags: list[str] = []
        self.message = ""
        self.utterance: QTextToSpeech | None = None
        self.mic: QAudioSource | None = None
        self.dictating = False
        self.live = False
        self.speaker = SpeechQueue(self)
        self.speaker.changed.connect(self.publish)
        self.speaker.failed.connect(self.end_live)
        self.speaker.drained.connect(self.resume_after_speech)
        self.partial.connect(self.speak_partial)
        self.endpoint = Endpoint()
        self.listen_timer = QTimer(self)
        self.listen_timer.setInterval(80)
        self.listen_timer.timeout.connect(self.detect_pause)
        self.resume = QTimer(self)
        self.resume.setSingleShot(True)
        self.resume.timeout.connect(self.listen)
        self.load_samples = 0
        self.buffer = QBuffer(self)
        self.current = 0
        self.failed = False
        self.hidden = 0.0
        self.click_through = False
        self.shortcuts = None
        self.covered = False
        self.idle = 0.0
        self.smoke = smoke
        self.last_save = time.time()
        self.completed.connect(self.finished)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(2000)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(lambda: self.resolve("dismissed", 0))
        self.limit = QTimer(self)
        self.limit.setSingleShot(True)
        self.limit.timeout.connect(self.stop_audio)
        self.tray = QSystemTrayIcon(app.windowIcon(), self)
        self.menu = QMenu()
        self.live_menu = self.menu.addAction("Start live conversation")
        self.live_menu.triggered.connect(lambda: self.action("Live"))
        for label, action in [
            ("Show buddy", "show"),
            ("Commands", "Commands"),
            ("Wellness", "Wellness"),
            ("Model manager", "Models"),
            ("Settings", "Settings"),
            ("Start focus", "focus"),
            ("Pause / resume reminders", "pause"),
            ("Toggle click-through", "passthrough"),
            ("Hide for 1 hour", "hide"),
            ("Quit JARVIS", "quit"),
        ]:
            self.menu.addAction(label).triggered.connect(
                lambda checked=False, a=action: self.action(a)
            )
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip("JARVIS")
        self.tray.activated.connect(self.tray_click)
        if not smoke:
            self.tray.show()
            self.shortcuts = Shortcuts(self.action)
            app.installNativeEventFilter(self.shortcuts)
        self.snap()

    def tray_click(self, why: QSystemTrayIcon.ActivationReason) -> None:
        if why == QSystemTrayIcon.ActivationReason.Trigger:
            self.action("show")
            self.action("Commands")

    @Slot()
    def snap(self) -> None:
        p = self.p
        rects = [s.availableGeometry() for s in self.app.screens()]
        if (
            p.x is None
            or p.y is None
            or not any(
                r.contains(QPoint(p.x + p.size // 2, p.y + p.size // 2)) for r in rects
            )
        ):
            r = self.app.primaryScreen().availableGeometry()
            p.x, p.y = r.right() - p.size - 36, r.bottom() - p.size - 44
        screen = next(
            (
                rect
                for rect in rects
                if rect.contains(QPoint(p.x + p.size // 2, p.y + p.size // 2))
            ),
            rects[0],
        )
        p.x = max(screen.left(), min(p.x, screen.right() - max(100, p.size) + 1))
        p.y = max(screen.top(), min(p.y, screen.bottom() - int(p.size * 1.05) - 58))
        self.publish()

    @Slot(int, int)
    def move(self, x: int, y: int) -> None:
        self.p.x, self.p.y = x, y
        self.snap()
        self.store.save()

    @Slot(result=QPointF)
    def lookOffset(self) -> QPointF:
        # Read only the current pointer direction near the pet. No input history.
        if self.p.x is None or self.p.y is None:
            return QPointF()
        delta = QCursor.pos() - QPoint(
            self.p.x + self.p.size // 2, self.p.y + self.p.size // 3
        )
        if delta.manhattanLength() > self.p.size * 4:
            return QPointF()
        return QPointF(
            max(-1, min(1, delta.x() / self.p.size)),
            max(-1, min(1, delta.y() / self.p.size)),
        )

    @Slot()
    def publish(self) -> None:
        now = time.time()
        p = self.p.model_dump()
        battery = psutil.sensors_battery()
        tasks = self.store.pending()
        focus = next((int(t["due"] - now) for t in tasks if t["kind"] == "focus"), 0)
        self.live_menu.setText(
            "End live conversation" if self.live else "Start live conversation"
        )
        data = dict(
            **p,
            seconds=int(self.store.seconds),
            counts=self.store.counts(),
            tasks=tasks,
            active=self.current,
            quiet=self.p.paused > now,
            passthrough=self.click_through,
            hotkeys=" · ".join(
                chr(k) + " " + v for k, v in self.shortcuts.registered.items()
            )
            if self.shortcuts
            else "",
            visible=self.hidden <= now and not self.covered,
            sleeping=self.idle >= 300,
            failed=self.failed,
            live=self.live,
            speaking=self.speaker.sink is not None
            or bool(
                self.utterance
                and self.utterance.state() == QTextToSpeech.State.Speaking
            ),
            job=self.busy,
            recording=self.mic is not None,
            dictating=self.dictating,
            charging=bool(battery and battery.power_plugged),
            low=bool(battery and not battery.power_plugged and battery.percent <= 20),
            highLoad=self.load_samples >= 3,
            countdown=any(
                t["title"] == "Timer finished" and 0 < t["due"] - now <= 10
                for t in tasks
            ),
            loading=self.busy == "Thinking"
            and bool(self.p.model)
            and not self.engine.loaded,
            results=[
                {"name": f.name, "folderName": str(f.parent)} for f in self.results
            ],
            status=self.message,
            fileStatus=self.file_status,
            recent=self.store.recent(),
            tags=self.tags,
            modelName=self.p.ollama or Path(self.p.model).name,
            voiceName=Path(self.p.whisper).name,
            loaded=bool(self.engine.loaded),
            ram=round(psutil.virtual_memory().available / 2**30, 1),
            battery=f"{battery.percent:.0f}%" if battery else "AC",
            focus=f"{focus // 60}:{focus % 60:02}" if focus > 0 else "",
        )
        self.updated.emit(data)

    def tick(self) -> None:
        now = time.time()
        self.idle = inactivity()
        self.covered = (
            not self.live and not self.p.top and self.p.fullscreen and fullscreen()
        )
        self.load_samples = self.load_samples + 1 if psutil.cpu_percent() > 92 else 0
        self.store.tick(now, self.idle)
        if now - self.last_save > 30:
            self.store.save()
            self.last_save = now
        if (
            self.engine.loaded
            and not self.busy
            and time.monotonic() - self.engine.last > self.p.unload * 60
        ):
            self.engine.unload()
        if (
            not self.current
            and self.hidden <= now
            and not self.covered
            and now >= self.p.paused
            and self.idle < 300
        ):
            pending = self.store.pending()
            focusing = any(t["kind"] == "focus" and t["due"] > now for t in pending)
            for t in pending:
                if t["due"] <= now and not (focusing and t["kind"] in MESSAGES):
                    self.current = t["id"]
                    self.notice.emit(t["title"])
                    self.timeout.start(15000)
                    break
        self.publish()

    @Slot(str, int)
    def resolve(self, state: str, minutes: int) -> None:
        self.timeout.stop()
        if self.current:
            self.store.finish(self.current, state, time.time(), minutes)
            self.current = 0
        self.publish()

    @Slot(int)
    def cancel(self, key: int) -> None:
        self.store.finish(key, "cancelled", time.time())
        if key == self.current:
            self.current = 0
            self.timeout.stop()
        self.publish()

    @Slot(str, "QVariant")
    def change(self, key: str, value: object) -> None:
        if key not in (
            "water",
            "eyes",
            "stretch",
            "motion",
            "roam",
            "size",
            "locked",
            "controls",
            "speech",
            "top",
            "fullscreen",
            "unload",
            "ollama",
        ):
            return
        if key == "ollama" and self.live:
            return
        if key == "ollama" and value not in self.tags:
            return
        if key == "ollama":
            if self.busy:
                return
            self.engine.unload()
            self.p.model = ""
        self.p = Preferences.model_validate({**self.p.model_dump(), key: value})
        self.store.p = self.p
        if self.p.top:
            self.covered = False
        if key in MESSAGES:
            self.store.elapsed[key] = 0
            for t in self.store.pending():
                if t["kind"] == key:
                    self.cancel(t["id"])
        if key == "speech" and not self.p.speech and self.utterance:
            self.utterance.stop()
        self.snap()
        self.store.save()

    def begin_live(self) -> None:
        if self.busy or self.mic:
            self.reply.emit("Busy")
            return
        if not (
            Path(self.p.whisper).is_file()
            and (self.p.ollama or Path(self.p.model).is_file())
        ):
            self.action("Models")
            self.message = "Select Whisper and a local chat model for Live."
            self.publish()
            return
        if not (MODEL / "model.int8.onnx").is_file():
            self.reply.emit("Kokoro is missing. Install the JARVIS voice package.")
            self.action("Commands")
            return
        self.live = True
        self.hidden = 0
        self.covered = False
        self.click_through = False
        self.listen()
        if self.live:
            self.speaker.warm()

    def listen(self) -> None:
        if not self.live:
            return
        self.speaker.reset()
        self.endpoint = Endpoint()
        self._capture()
        if self.mic:
            self.limit.start(31000)
            self.listen_timer.start()
        elif self.live:
            self.end_live("Cannot start live input. Check your microphone.")

    def detect_pause(self) -> None:
        if not self.live or not self.mic:
            return
        if self.mic.error() != QtAudio.Error.NoError:
            self.end_live("Microphone input stopped.")
            return
        pos = self.endpoint.offset
        size = (self.buffer.size() - pos) // 640 * 640
        if size < 640:
            return
        ready = self.endpoint.feed(bytes(self.buffer.data().mid(pos, size).data()))
        if ready or self.endpoint.offset >= 30 * 32000:
            self.stop_audio()

    @Slot(str)
    def speak_partial(self, text: str) -> None:
        if self.live and self.busy == "Thinking":
            self.speaker.submit(text)

    def resume_after_speech(self) -> None:
        if self.live:
            self.resume.start(320)

    def end_live(self, reason: str = "") -> None:
        if not self.live:
            return
        self.live = False
        self.resume.stop()
        self.listen_timer.stop()
        self.speaker.reset()
        if self.mic:
            self._release_mic()
        if self.busy in ("Thinking", "Transcribing"):
            self.engine.stop.set()
            self.engine.unload()
        if reason:
            self.message = reason
            self.reply.emit(reason)
        self.publish()

    def live_question(self, text: str) -> None:
        text = " ".join(text.split())
        if not text or text.startswith(("[", "(")):
            self.resume_after_speech()
            return
        if text.casefold().strip(".!?") in {
            "end live",
            "stop listening",
            "end conversation",
        }:
            self.end_live()
            return
        self.transcript.emit(text)
        # Continuous conversations cannot invoke desktop automation.
        self.chat(text, live=True)

    @Slot(str)
    def action(self, name: str) -> None:
        now = time.time()
        if name == "Live":
            if self.live:
                self.end_live()
            else:
                self.begin_live()
            return
        if self.live and name in (
            "Voice",
            "Dictate",
            "stop",
            "hide",
            "toggle",
            "quit",
            "passthrough",
            "unload",
            "model",
            "whisper",
        ):
            self.end_live()
            if name in ("Voice", "Dictate", "stop"):
                return
        if name == "Models":
            self.refresh_models()
        if name in ("Voice", "Dictate"):
            if self.mic:
                self.stop_audio()
            elif self.busy:
                self.reply.emit("Busy")
            else:
                target = control.foreground()
                if name == "Dictate" and not target:
                    self.reply.emit("Focus a field")
                    return
                self.record()
                if self.mic:
                    self.dictating = name == "Dictate"
                    if self.dictating or self.p.controls:
                        self.target = target
                    self.publish()
            return
        if name == "quit":
            if self.p.motion and self.hidden <= now and not self.smoke:
                self.showPage.emit("Goodbye")
                QTimer.singleShot(1000, self.app.quit)
            else:
                self.app.quit()
            return
        if name == "summon":
            self.action("show")
            self.action("Commands")
            return
        if name == "toggle":
            name = "show" if self.hidden > now else "hide"
        if name == "passthrough":
            self.click_through = not self.click_through
        elif name == "menu":
            self.menu.popup(QCursor.pos())
        elif name == "show":
            self.hidden = 0
            self.covered = False
            self.click_through = False
            self.snap()
        elif name == "hide":
            self.hidden = now + 3600
        elif name == "pause":
            self.p.paused = 0 if self.p.paused > now else now + 3600
            self.store.save()
        elif name == "focus":
            if not any(t["kind"] == "focus" for t in self.store.pending()):
                self.store.schedule("Focus complete", now + 1500, "focus")
            self.showPage.emit("Wellness")
        elif name == "test":
            self.store.schedule("Water break · preview", now, "preview")
            self.tick()
        elif name == "stop":
            self.engine.stop.set()
            if self.busy in ("Thinking", "Transcribing"):
                self.engine.unload()
            if self.utterance:
                self.utterance.stop()
        elif name == "clear" and not self.busy:
            self.history.clear()
        elif name == "unload" and not self.busy:
            self.engine.unload()
        elif name == "ollama":
            self.start("Checking Ollama", self.list_tags)
        elif name == "forget" and not self.busy:
            self.results.clear()
            self.p.folder = ""
            self.file_status = ""
            self.store.save()
        elif name in ("folder", "model", "whisper") and not self.busy:
            if name == "folder":
                path = QFileDialog.getExistingDirectory(
                    None, "Choose a folder to search"
                )
            else:
                path = QFileDialog.getOpenFileName(
                    None,
                    "Choose a trusted local model",
                    "",
                    "GGUF (*.gguf)" if name == "model" else "Whisper (*.bin)",
                )[0]
            if path:
                if name == "folder":
                    self.file_status = ""
                    self.results.clear()
                if name == "model":
                    self.engine.unload()
                    self.p.ollama = ""
                setattr(self.p, name, path)
                self.store.save()
                self.message = ""
        else:
            self.showPage.emit(name)
        self.publish()

    def refresh_models(self) -> None:
        self.library = hub.local_models(self.model_folder)
        self.libraryChanged.emit([p.name for p in self.library])

    @Slot()
    def open_models(self) -> None:
        try:
            self.model_folder.mkdir(parents=True, exist_ok=True)
            os.startfile(self.model_folder)
            self.refresh_models()
        except OSError:
            self.hubStatus.emit("Could not open your local models folder.")

    @Slot(int)
    def choose_model(self, index: int) -> None:
        if self.live or self.busy or not 0 <= index < len(self.library):
            return
        path = self.library[index]
        if path.is_symlink() or not path.is_file():
            self.refresh_models()
            self.hubStatus.emit("That file is no longer available.")
            return
        self.engine.unload()
        self.p.ollama = ""
        self.p.model = str(path)
        self.store.save()
        self.hubStatus.emit("Selected for your next chat.")
        self.publish()

    @Slot(str)
    def lookup(self, repo: str) -> None:
        if self.busy:
            return
        self.catalog = []
        self.choices.emit([])
        self.hubStatus.emit("Looking up public GGUF files…")
        self.start("Finding models", lambda: self.hub_request(repo, None))

    @Slot(str, int)
    def download(self, repo: str, index: int) -> None:
        if self.busy or not 0 <= index < len(self.catalog):
            return
        item = self.catalog[index]
        if item.repo != repo.strip():
            self.hubStatus.emit("The repository changed. Find files again.")
            return
        self.percent.emit(0)
        self.hubStatus.emit("Downloading and verifying…")
        self.start("Downloading", lambda: self.hub_request(repo, item))

    def hub_request(
        self, repo: str, item: hub.ModelFile | None
    ) -> list[hub.ModelFile] | Path | str:
        try:
            with hub.client() as client:
                if item is None:
                    return hub.lookup(repo, client)
                return hub.install(
                    item,
                    self.model_folder,
                    client,
                    self.engine.stop.is_set,
                    self.percent.emit,
                )
        except hub.HubError as exc:
            return str(exc)
        except httpx.HTTPError:
            return "Hugging Face is unavailable. Check the connection and retry."
        except OSError:
            return "Cannot save the file. Check free space and folder permissions."

    def list_tags(self) -> list[str]:
        with httpx.Client(trust_env=False) as client:
            return local_tags(client)

    def start(self, job: str, fn: Callable) -> None:
        if self.busy or (self.live and job not in ("Thinking", "Transcribing")):
            return
        self.engine.stop.clear()
        self.busy = job
        if job == "Searching":
            self.file_status = "Searching…"
        self.message = ""
        self.publish()
        QThreadPool.globalInstance().start(Work(fn, self.completed))

    @Slot(object)
    def finished(self, result: object) -> None:
        job = self.busy
        self.failed = (
            result is None
            or self.engine.stop.is_set()
            or (job in ("Finding models", "Downloading") and isinstance(result, str))
        )
        self.busy = ""
        if self.live and self.failed:
            self.end_live("Live stopped. Check the local chat and Whisper models.")
            return
        if job == "Transcribing" and self.failed:
            self.target = 0
            self.dictating = False
        if self.engine.stop.is_set():
            self.message = "Stopped."
            if job in ("Finding models", "Downloading"):
                self.message = ""
                self.refresh_models()
                self.hubStatus.emit("Stopped. Partial downloads are discarded.")
            if job == "Searching":
                self.file_status, self.message = self.message, ""
            if job in ("Thinking", "Transcribing", "Searching"):
                self.reply.emit(self.message or self.file_status)
        elif job in ("Finding models", "Downloading"):
            if isinstance(result, str):
                self.hubStatus.emit(result)
            elif isinstance(result, list):
                self.catalog = result
                self.choices.emit([item.label for item in self.catalog])
                self.hubStatus.emit(
                    f"{len(result)} single-file GGUF options. Check size and hardware before downloading."
                )
            elif isinstance(result, Path):
                self.refresh_models()
                self.choose_model(self.library.index(result))
                self.hubStatus.emit("Verified and selected for your next chat.")
            else:
                self.hubStatus.emit("Request failed. Try again.")
        elif result is None:
            self.message = {
                "Thinking": "Could not load or query this model. Check the file and available memory.",
                "Checking Ollama": "No local Ollama service found.",
                "Searching": "Folder unavailable. Choose another folder.",
                "Transcribing": "Check the Whisper model and runtime.",
            }.get(job, "Try again.")
            if job == "Searching":
                self.file_status, self.message = self.message, ""
            if job in ("Thinking", "Transcribing", "Searching"):
                self.reply.emit(self.message or self.file_status)
        elif job == "Searching" and isinstance(result, tuple):
            self.results, limited = result
            self.file_status = (
                "1 match" if len(self.results) == 1 else f"{len(self.results)} matches"
            ) + (" · Partial results" if limited else "")
            names = " · ".join(
                f"{i}. {file.name}" for i, file in enumerate(self.results[:5], 1)
            )
            self.respond(f"{self.file_status}  {names}".strip())
        elif job == "Checking Ollama" and isinstance(result, list):
            self.tags = result
            self.message = (
                "Select a local model" if result else "No local models found."
            )
        elif job == "Transcribing":
            if self.live:
                self.live_question(str(result))
            else:
                self.execute_voice(str(result))
        elif job == "Thinking":
            self.history.append({"role": "assistant", "content": str(result)})
            self.history = self.history[-6:]
            self.respond(str(result))
        self.publish()

    def execute_voice(self, text: str) -> None:
        target, self.target = self.target, 0
        dictate, self.dictating = self.dictating, False
        text = " ".join(text.split())
        if not text:
            self.reply.emit("No speech")
            return
        if dictate:
            # Literal speech never enters the command parser, including words like "click".
            self.message = control.perform(control.Gesture("type", text), target)
            self.reply.emit("Typed" if self.message == "Done." else self.message)
            return
        text = re.sub(
            r"^(?:hey\s+)?jarvis[,.:!]?\s+", "", text.strip(), flags=re.IGNORECASE
        )
        if not text:
            self.message = "No speech detected."
            return
        gesture = control.parse(text)
        if gesture:
            self.message = (
                control.perform(gesture, target)
                if self.p.controls and target
                else "Enable voice controls in Settings and use Ctrl+Alt+F in the target app."
            )
            self.reply.emit(self.message)
            if self.message not in ("Done.", "Moved."):
                self.showPage.emit("Commands")
            return
        self.transcript.emit(text)
        self.ask(text)
        if self.busy == "Thinking":
            self.showPage.emit("Commands")

    def find(self, query: str) -> None:
        if self.busy or not query.strip():
            return
        locations = QStandardPaths.StandardLocation
        self.roots = (
            [Path(self.p.folder)]
            if self.p.folder
            else list(
                dict.fromkeys(
                    Path(path)
                    for kind in (
                        locations.DocumentsLocation,
                        locations.DownloadLocation,
                        locations.DesktopLocation,
                    )
                    if (path := QStandardPaths.writableLocation(kind))
                    and Path(path).is_dir()
                )
            )
        )
        self.results.clear()
        roots = self.roots

        def lookup() -> tuple[list[Path], bool]:
            if not roots:
                raise FileNotFoundError
            hits: list[Path] = []
            deadline = time.monotonic() + 20

            def stopped() -> bool:
                return self.engine.stop.is_set() or time.monotonic() > deadline

            for folder in roots:
                found, limited = search(folder, query.strip(), stopped)
                hits = list(dict.fromkeys(hits + found))
                if limited or len(hits) >= 100:
                    return hits[:100], True
            return hits, False

        self.start("Searching", lookup)

    @Slot(int, bool)
    def open_result(self, index: int, folder: bool) -> None:
        if not 0 <= index < len(self.results):
            self.respond("Choose a numbered match from the last search.")
            return
        path = self.results[index]
        try:
            if not any(allowed(path, root) for root in self.roots):
                raise FileNotFoundError
            if folder or path.suffix.lower() not in {
                ".txt",
                ".pdf",
                ".png",
                ".jpg",
                ".jpeg",
                ".webp",
                ".docx",
                ".xlsx",
                ".pptx",
            }:
                os.startfile(path.parent)
                if not folder:
                    self.file_status = "Opened folder for this file type."
            else:
                os.startfile(path)
        except OSError:
            self.file_status = "Cannot open that result. Search again."
            self.respond(self.file_status)
        self.publish()

    def respond(self, text: str) -> None:
        self.reply.emit(text)
        if self.live:
            self.speaker.submit(text, final=True)
        elif self.p.speech:
            if not self.utterance:
                self.utterance = QTextToSpeech(self)
                self.utterance.stateChanged.connect(self.publish)
            self.utterance.say(text[:800])
        self.publish()

    @Slot(str)
    def ask(self, text: str) -> None:
        text = text.strip()[:2000]
        if self.live or self.busy or not text:
            return
        now = time.time()
        cmd = text.lower().rstrip(".?!")
        task = parse_reminder(text, now)
        if task:
            self.store.schedule(*task)
            self.respond(
                f"Reminder saved for {datetime.fromtimestamp(task[1]):%d %b at %H:%M:%S} · {task[0]}"
            )
        elif cmd.startswith("remind"):
            self.respond(
                "Try “Remind me to stretch in 20 minutes” or “Remind me to call at 7 pm”."
            )
        elif m := re.fullmatch(
            r"(?:find|locate|search(?: for)?) (?:my |the )?(?:files? (?:named |called )?)?(.+)",
            cmd,
        ):
            self.showPage.emit("Commands")
            self.find(m[1])
        elif m := re.fullmatch(
            r"(open|show folder)(?: (?:result|number|file))? (\d{1,3}|one|two|three|four|five|first|second|third|fourth|fifth)",
            cmd,
        ):
            numbers: tuple[str, ...] = (
                "one",
                "two",
                "three",
                "four",
                "five",
                "first",
                "second",
                "third",
                "fourth",
                "fifth",
            )
            n = int(m[2]) if m[2].isdigit() else numbers.index(m[2]) % 5 + 1
            self.open_result(n - 1, m[1] == "show folder")
        elif cmd in ("start focus", "start focus mode", "focus"):
            self.action("focus")
            self.respond("Your focus session is on the Wellness page.")
        elif cmd in (
            "battery",
            "status",
            "battery status",
            "what is my battery percentage",
        ):
            b = psutil.sensors_battery()
            self.respond(
                (f"Battery {b.percent:.0f}% · " if b else "")
                + f"{psutil.virtual_memory().available / 2**30:.1f} GB RAM available."
            )
        elif cmd in ("open calculator", "open notepad"):
            try:
                subprocess.Popen(
                    [
                        str(
                            Path(os.environ["SystemRoot"])
                            / "System32"
                            / (
                                "calc.exe"
                                if cmd.endswith("calculator")
                                else "notepad.exe"
                            )
                        )
                    ]
                )
                self.respond("Opening " + cmd[5:] + ".")
            except OSError:
                self.respond("I couldn’t launch that application.")
        elif match := re.fullmatch(
            r"(?:set (?:a )?)?timer (?:for )?(\d{1,4}) (seconds?|minutes?|hours?)", cmd
        ):
            seconds = int(match[1]) * {"s": 1, "m": 60, "h": 3600}[match[2][0]]
            self.store.schedule("Timer finished", now + seconds)
            self.respond(f"Timer set for {match[1]} {match[2]}.")
        elif not (self.p.model or self.p.ollama) or cmd == "help":
            self.respond(
                "Try “timer 5 minutes”, “find budget”, “status” or “start focus”. Select a local model in Models for general chat."
            )
        else:
            self.chat(text)

    def chat(self, text: str, *, live: bool = False) -> None:
        if (
            self.p.model
            and Path(self.p.model).is_file()
            and not self.engine.loaded
            and psutil.virtual_memory().available
            < Path(self.p.model).stat().st_size + 1200 * 1024**2
        ):
            self.respond(
                "Low available memory. Close other apps or choose a smaller model."
            )
            return
        self.history.append({"role": "user", "content": text})
        self.start(
            "Thinking",
            lambda: self.engine.chat(
                self.p.model, self.p.ollama, self.history, self.partial.emit, live=live
            ),
        )

    @Slot()
    def record(self) -> None:
        if not self.live:
            self._capture()

    def _capture(self) -> None:
        if self.busy or self.mic:
            return
        self.target = 0
        self.dictating = False
        self.message = ""
        if self.utterance:
            self.utterance.stop()
        if not self.p.whisper:
            self.message = "Choose a Whisper model to use voice."
            self.action("Models")
            return
        fmt = QAudioFormat()
        fmt.setSampleRate(16000)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        fmt.setChannelCount(1)
        device = QMediaDevices.defaultAudioInput()
        if device.isNull() or not device.isFormatSupported(fmt):
            self.reply.emit("No compatible 16 kHz microphone available.")
            return
        self.buffer.setData(b"")
        self.buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self.mic = QAudioSource(device, fmt, self)
        self.mic.start(self.buffer)
        error = self.mic.error()
        if error != QtAudio.Error.NoError:
            self._release_mic()
            self._audio_error(error)
            return
        self.limit.start(30000)
        self.publish()

    def _audio_error(self, error: QtAudio.Error) -> None:
        self.target = 0
        self.dictating = False
        self.message = (
            "Could not open the microphone. Check the default Windows input device and desktop app microphone permissions."
            if error == QtAudio.Error.OpenError
            else "Microphone input stopped. Reconnect the device or choose another Windows input and retry."
        )
        self.reply.emit(self.message)
        self.publish()

    def _release_mic(self) -> bytes:
        if not self.mic:
            return b""
        self.limit.stop()
        self.mic.stop()
        self.mic.deleteLater()
        self.mic = None
        self.buffer.close()
        audio = bytes(self.buffer.data().data())
        self.buffer.setData(b"")
        return audio

    @Slot()
    def stop_audio(self) -> None:
        if not self.mic:
            return
        error = self.mic.error()
        # Stop before copying so the audio backend can finish its last write.
        audio = self._release_mic()
        if self.live:
            self.listen_timer.stop()
            if not audio:
                self.end_live("No microphone audio received.")
                return
            if error != QtAudio.Error.NoError:
                self.end_live("Microphone input stopped.")
                return
            if self.endpoint.start is None:
                self.resume_after_speech()
                return
            audio = audio[self.endpoint.start : self.endpoint.offset]
        if error != QtAudio.Error.NoError:
            self._audio_error(error)
            return
        if len(audio) > 4000:
            self.start(
                "Transcribing", lambda: self.engine.transcribe(self.p.whisper, audio)
            )
        else:
            self.reply.emit(
                "Hold the microphone while speaking. Check Windows microphone access."
            )
            self.publish()

    def close(self) -> None:
        self.end_live()
        self.timer.stop()
        self.speaker.pool.waitForDone()
        if self.shortcuts:
            self.app.removeNativeEventFilter(self.shortcuts)
            self.shortcuts.close()
        if self.mic:
            self.mic.stop()
        self.tray.hide()
        self.engine.stop.set()
        self.engine.unload()
        QThreadPool.globalInstance().waitForDone(3000)
        self.engine.unload()
        self.store.save()
        self.store.db.close()


def run(home: Path, smoke: bool = False) -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(HERE / "buddy.png")))
    app.setApplicationName("JARVIS")
    home.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(home / "instance.lock"))
    if not lock.tryLock(50):
        return 0
    logger.remove()
    logger.add(home / "jarvis.log", rotation="1 MB", retention=2, diagnose=False)
    host = Host(app, home, smoke)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("host", host)
    engine.load(QUrl.fromLocalFile(str(HERE / "Main.qml")))
    if not engine.rootObjects():
        host.close()
        lock.unlock()
        logger.remove()
        return 1
    host.refresh_models()
    host.tick()
    app.screenRemoved.connect(host.snap)
    app.aboutToQuit.connect(host.close)
    if smoke:
        host.action("Wellness")
        QTimer.singleShot(500, app.quit)
    code = app.exec()
    logger.remove()
    lock.unlock()
    return code
