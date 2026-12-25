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
    Qt,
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
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMenu,
    QMessageBox,
    QSystemTrayIcon,
)

from . import agent, browser, control, editor, hub, notepad
from .core import MESSAGES, Preferences, Store, allowed, parse_reminder, search
from .voice import Engine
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
            httpx.HTTPError,
            AttributeError,
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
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
    completed = Signal(object)
    catalog = Signal(list)
    library = Signal(list)
    progress = Signal(int)

    def __init__(self, app: QApplication, home: Path, smoke: bool = False):
        super().__init__()
        self.app = app
        self.store = Store(home / "jarvis.db")
        self.p = self.store.p
        self.engine = Engine()
        self.models = home / "models"
        self.files: list[hub.ModelFile] = []
        self.secret = ""
        self.suggestion = agent.suggestion()
        self.model_status = ""
        self.youtube_until = 0.0
        self.channel = ""
        self.editor_target: tuple[int, editor.Focus | None] = (0, None)
        self.voice_focus: editor.Focus | None = None
        self.confirming = False
        self.busy = ""
        self.results: list[Path] = []
        self.roots: list[Path] = []
        self.target = 0
        self.message = ""
        self.mic: QAudioSource | None = None
        self.dictating = False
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
        for label, action in [
            ("Show JARVIS", "show"),
            ("Voice command", "Voice"),
            ("Model Manager", "Models"),
            ("Wellness", "Wellness"),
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
            self.action("Wellness")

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
        p.x = max(screen.left(), min(p.x, screen.right() - p.size + 1))
        p.y = max(screen.top(), min(p.y, screen.bottom() - int(p.size * 1.05) - 1))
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
            suggestion=self.suggestion,
            totalRam=round(psutil.virtual_memory().total / 2**30, 1),
            cores=psutil.cpu_count(logical=False) or 1,
            modelStatus=self.model_status,
            modelName=Path(self.p.model).name,
            apiReady=bool(self.secret),
            status=self.message,
            recent=self.store.recent(),
            editorLabel=self.voice_focus.app if self.mic and self.voice_focus else "",
            voiceName=Path(self.p.whisper).name,
            ram=round(psutil.virtual_memory().available / 2**30, 1),
            battery=f"{battery.percent:.0f}%" if battery else "AC",
            focus=f"{focus // 60}:{focus % 60:02}" if focus > 0 else "",
        )
        self.updated.emit(data)

    def tick(self) -> None:
        now = time.time()
        self.idle = inactivity()
        self.covered = not self.p.top and self.p.fullscreen and fullscreen()
        self.load_samples = self.load_samples + 1 if psutil.cpu_percent() > 92 else 0
        self.store.tick(now, self.idle)
        if now - self.last_save > 30:
            self.store.save()
            self.last_save = now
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
            "fast_commands",
            "top",
            "fullscreen",
        ):
            return
        self.p = Preferences.model_validate({**self.p.model_dump(), key: value})
        self.store.p = self.p
        if self.p.top:
            self.covered = False
        if key in MESSAGES:
            self.store.elapsed[key] = 0
            for t in self.store.pending():
                if t["kind"] == key:
                    self.cancel(t["id"])
        self.snap()
        self.store.save()

    @Slot(str)
    def action(self, name: str) -> None:
        now = time.time()
        if self.confirming:
            return
        if name == "Models":
            self.library.emit([p.name for p in hub.local_models(self.models)])
            self.showPage.emit(name)
            return
        if name in ("Voice", "Dictate"):
            if self.hidden > now:
                self.action("show")
            if self.mic:
                self.stop_audio()
            elif self.busy:
                self.reply.emit("Busy")
            else:
                target = control.foreground()
                if name == "Dictate" and not target:
                    self.reply.emit("Focus a field")
                    return
                self.record(name == "Dictate", target)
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
            self.action("Wellness")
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
            if self.mic:
                self._release_mic()
                self.engine.unload()
            self.hidden = now + 3600
        elif name == "pause":
            self.p.paused = 0 if self.p.paused > now else now + 3600
            self.store.save()
        elif name == "focus":
            if not any(t["kind"] == "focus" for t in self.store.pending()):
                self.store.schedule("Focus complete", now + 1500, "focus")
        elif name == "test":
            self.store.schedule("Water break · preview", now, "preview")
            self.tick()
        elif name == "stop":
            self.engine.stop.set()
            self.engine.unload()
        elif name == "forget" and not self.busy:
            self.results.clear()
            self.p.folder = ""
            self.store.save()
        elif name in ("whisper", "folder") and not self.busy and not self.mic:
            if name == "whisper":
                path, _ = QFileDialog.getOpenFileName(
                    None,
                    "Select Whisper voice model",
                    self.p.whisper,
                    "Whisper (*.bin)",
                )
            else:
                path = QFileDialog.getExistingDirectory(
                    None, "Choose a folder to search", self.p.folder
                )
                if path:
                    self.results.clear()
            if path:
                setattr(self.p, name, path)
                self.store.save()
        elif name in ("Settings", "Wellness"):
            self.showPage.emit(name)
        self.publish()

    def approve(self, detail: str) -> bool:
        if self.confirming:
            return False
        self.confirming = True
        try:
            dialog = QMessageBox()
            dialog.setWindowTitle("JARVIS · Review action")
            dialog.setTextFormat(Qt.TextFormat.PlainText)
            dialog.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
            dialog.setText(detail)
            dialog.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            dialog.setDefaultButton(QMessageBox.StandardButton.No)
            return dialog.exec() == QMessageBox.StandardButton.Yes
        finally:
            self.confirming = False

    @Slot(str, str, str)
    def configure(self, provider: str, model: str, key: str) -> None:
        if self.busy or self.mic:
            return
        model = model.strip()
        if provider == "Local":
            if model and model not in [f.name for f in hub.local_models(self.models)]:
                return
            self.p.model = str(self.models / model) if model else ""
            self.secret = ""
            self.p.use_api = False
            self.model_status = (
                "Local agent selected" if model else "Direct actions only"
            )
        elif (
            provider in agent.PROVIDERS
            and re.fullmatch(r"[a-zA-Z0-9_./:-]{1,120}", model)
            and key.strip()
        ):
            self.p.provider = provider
            self.p.api_model = model
            self.secret = key.strip()
            self.p.use_api = True
            self.model_status = "API selected · Key held in memory until exit"
        else:
            self.model_status = "Enter a valid model ID and API key."
        self.store.save()
        self.publish()

    @Slot(str)
    def lookup(self, repo: str) -> None:
        if self.busy or self.mic:
            return
        self.files = []
        self.catalog.emit([])
        self.model_status = "Looking for verified GGUF files…"

        def fetch() -> list[hub.ModelFile] | str:
            try:
                with hub.client() as client:
                    return hub.lookup(repo, client)
            except hub.HubError as exc:
                return str(exc)

        self.start("Finding models", fetch)

    @Slot(str, int)
    def download(self, repo: str, index: int) -> None:
        if self.busy or self.mic or not 0 <= index < len(self.files):
            return
        item = self.files[index]
        if repo.strip() != item.repo:
            return
        if not self.approve(
            f"Download {item.label} from {item.repo} and activate it locally? Only load models from publishers you trust."
        ):
            return
        self.model_status = "Downloading and checking SHA-256…"
        self.progress.emit(0)

        def install() -> Path | str:
            try:
                with hub.client() as client:
                    return hub.install(
                        item,
                        self.models,
                        client,
                        self.engine.stop.is_set,
                        self.progress.emit,
                    )
            except hub.HubError as exc:
                return str(exc)

        self.start("Downloading", install)

    def write_note(
        self, draft: notepad.Draft, target: int, focus: editor.Focus
    ) -> None:
        if editor.capture(target, self.p.controls) != focus:
            self.respond("Editor changed. Nothing typed.")
            return
        self.editor_target = (target, focus)
        if draft.generate:
            request = draft.text
            if not self.p.use_api:
                request = f"Target editor: {focus.app}. {request}"
            self.plan(request, True)
        else:
            self.review_note(draft.text)

    def review_note(self, text: str) -> None:
        target, focus = self.editor_target
        self.editor_target = (0, None)
        text = text.replace("\r\n", "\n")
        if not notepad.safe_text(text):
            self.respond("No usable text. Try a shorter request.")
            return
        if not focus or editor.capture(target, self.p.controls) != focus:
            self.respond("Editor focus changed. Nothing typed.")
            return
        if not self.approve(
            f"Insert into {focus.app}? Selected text may be replaced. Nothing will be saved or run.\n\n"
            + text
        ):
            self.respond("Cancelled")
            return

        def insert() -> None:
            if editor.capture(target, self.p.controls) != focus:
                self.respond("Editor focus changed. Nothing typed.")
                return
            self.respond(
                control.perform(
                    control.Gesture("type", text.replace("\n", "\r")), target
                )
            )

        QTimer.singleShot(180, insert)

    def open_channel(self, url: str) -> None:
        try:
            browser.launch(url)
            self.youtube_until = time.monotonic() + 120
            self.respond(
                "Opening video" if "/watch?" in url else "Opening channel videos"
            )
        except OSError:
            self.respond("Could not open the browser.")

    def plan(self, text: str, draft: bool = False) -> None:
        job = "Drafting" if draft else "Planning"

        def result(raw: str) -> str:
            return raw if draft else agent.validate(raw)

        if self.p.use_api:
            provider, model, key = self.p.provider, self.p.api_model, self.secret
            if not key or provider not in agent.PROVIDERS:
                self.respond("Enter your API key in Model Manager.")
                return
            if not self.approve(
                f"Send this command to {provider} ({model})? Usage charges may apply.\n\n{text}"
            ):
                self.respond("Cancelled")
                return
            self.start(
                job,
                lambda: result(agent.remote(provider, model, key, text, draft)),
            )
        elif self.p.model and Path(self.p.model) in hub.local_models(self.models):
            path = Path(self.p.model)
            self.start(
                job,
                lambda: result(agent.local(path, text, self.engine.stop, draft)),
            )
        else:
            self.respond("Unknown action. Choose a model in Model Manager.")

    def start(self, job: str, fn: Callable) -> None:
        if self.busy:
            return
        self.engine.stop.clear()
        self.busy = job
        self.message = ""
        self.publish()
        QThreadPool.globalInstance().start(Work(fn, self.completed))

    @Slot(object)
    def finished(self, result: object) -> None:
        job = self.busy
        self.failed = result is None
        self.busy = ""
        if job in ("Finding models", "Downloading"):
            if self.engine.stop.is_set():
                self.model_status = "Stopped"
            elif isinstance(result, list):
                self.files = result
                self.catalog.emit([f.label for f in result])
                self.model_status = "Select a file that fits your available memory."
            elif isinstance(result, Path):
                self.library.emit([p.name for p in hub.local_models(self.models)])
                self.configure("Local", result.name, "")
            else:
                self.model_status = (
                    result
                    if isinstance(result, str)
                    else "Check network, disk space and repository access."
                )
        elif self.engine.stop.is_set():
            self.reply.emit("Stopped")
        elif job == "Drafting":
            self.review_note(result if isinstance(result, str) else "")
        elif job == "Finding video":
            self.open_channel(
                result if isinstance(result, str) else browser.videos_url(self.channel)
            )
        elif job == "Planning":
            if not isinstance(result, str) or not result:
                self.respond("No supported action. Check your model or rephrase.")
            elif self.approve("Run this action?\n\n" + result):
                self.dispatch(result, False)
            else:
                self.respond("Cancelled")
        elif result is None:
            self.reply.emit(
                "Check your Whisper model and audio runtime."
                if job == "Transcribing"
                else "Search folder unavailable."
            )
        elif job == "Searching" and isinstance(result, tuple):
            self.results, limited = result
            names = "\n".join(
                f"{i}. {file.name}" for i, file in enumerate(self.results[:3], 1)
            )
            count = len(self.results)
            label = f"{count} match" if count == 1 else f"{count} matches"
            self.respond(
                (label + (" · partial" if limited else "") + "\n" + names).strip()
            )
        elif job == "Transcribing":
            self.execute_voice(str(result))
        self.publish()

    def execute_voice(self, text: str) -> None:
        focus, self.voice_focus = self.voice_focus, None
        target, self.target = self.target, 0
        dictate, self.dictating = self.dictating, False
        text = " ".join(text.split())
        if not text:
            self.reply.emit("No speech")
            return
        if dictate:
            # Literal speech never enters the command parser, including words like "click".
            if not self.approve(
                "Type into the previously focused window? Selected text may be replaced.\n"
                + text
            ):
                self.respond("Cancelled")
                return
            self.message = control.perform(control.Gesture("type", text), target)
            self.reply.emit("Typed" if self.message == "Done." else self.message)
            return
        text = re.sub(
            r"^(?:hey\s+)?jarvis[,.:!]?\s+", "", text.strip(), flags=re.IGNORECASE
        )
        if not text:
            self.reply.emit("No speech detected.")
            return
        text = agent.normalize(text)
        if agent.UNSAFE.search(text):
            self.respond("Restricted action. Nothing was run.")
            return
        if text.lower() in (
            "where am i",
            "what editor am i in",
            "which editor is active",
        ):
            self.respond(
                " · ".join(filter(None, [focus.app, focus.language]))
                if focus
                else "No supported editor focused"
            )
            return
        if re.match(
            r"^(?:(?:in|inside) (?:vs ?code|visual studio code|note ?pad|the editor)[, ]+)?(?:write|insert|create|generate|make|type) ",
            text,
            re.IGNORECASE,
        ):
            explicit = re.search(
                r"\b(note ?pad|vs ?code|visual studio code)\b", text, re.IGNORECASE
            )
            if focus:
                if explicit and (
                    explicit[1].lower().startswith("note") != (focus.app == "Notepad")
                ):
                    self.respond("Focus the requested editor and try again.")
                    return
                draft = editor.draft(text, focus)
                if draft:
                    self.write_note(draft, target, focus)
                    return
            if explicit or not text.lower().startswith("type "):
                self.respond(
                    "Focus the document in Notepad or VS Code. Enable voice controls for VS Code."
                )
                return
        gesture = control.parse(text)
        if gesture:
            position = QCursor.pos()
            if (
                self.p.controls
                and target
                and not self.approve(
                    "Allow input in the previous window? This can change its contents. For clicks or scrolling, use the keyboard to confirm.\n"
                    + text
                )
            ):
                self.respond("Cancelled")
                return
            if gesture.kind in ("click", "scroll") and position != QCursor.pos():
                self.respond("Pointer moved. Retry and confirm with the keyboard.")
                return
            self.message = (
                control.perform(gesture, target)
                if self.p.controls and target
                else "Enable voice controls in Settings and use Ctrl+Alt+F in the target app."
            )
            self.reply.emit(self.message)
            return
        self.ask(text)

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
                self.respond("Opened containing folder")
            else:
                os.startfile(path)
                self.respond("Opened " + path.name)
        except OSError:
            self.respond("Cannot open that result. Search again.")
        self.publish()

    def respond(self, text: str) -> None:
        self.reply.emit(text)
        self.publish()

    @Slot(str)
    def ask(self, text: str) -> None:
        self.dispatch(text, True)

    def dispatch(self, text: str, allow_model: bool) -> None:
        if len(text) > 1000:
            self.respond("Shorten this command to 1,000 characters.")
            return
        if self.busy or self.confirming or self.mic:
            return
        text = agent.normalize(text)
        if agent.UNSAFE.search(text):
            self.respond("Restricted action. Nothing was run.")
            return
        if not text:
            return
        now = time.time()
        cmd = text.lower().rstrip(".?!")
        if allow_model:
            recent = self.channel if time.monotonic() < self.youtube_until else ""
            channel = browser.channel_request(text, recent)
            if channel:
                handle, play = channel
                self.channel = handle
                if play:
                    self.start("Finding video", lambda: browser.first_video(handle))
                else:
                    self.open_channel(browser.videos_url(handle))
                return
        web = (
            browser.browser_action(
                text,
                allow_model
                and (
                    time.monotonic() < self.youtube_until
                    or browser.youtube_active(control.foreground())
                ),
            )
            if not cmd.startswith("search files ")
            else None
        )
        if web:
            url, label = web
            try:
                self.channel = ""
                opened = browser.launch(url)
                self.youtube_until = (
                    time.monotonic() + 120
                    if url.startswith("https://www.youtube.com/")
                    else 0
                )
                self.respond(
                    label if opened == "Chrome" else "Opened in your default browser"
                )
            except OSError:
                self.respond("Could not open the browser.")
            return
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
            r"(?:find|locate|search files(?: for)?) (?:my |the )?(?:files? (?:named |called )?)?(.+)",
            cmd,
        ):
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
            self.respond("Focus timer running · 25 min")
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
        elif name := agent.application(text):
            try:
                agent.launch(name)
                self.youtube_until = 0
                self.respond("Opening " + name)
            except OSError:
                self.respond("Could not locate " + name)
        elif match := re.fullmatch(
            r"(?:set (?:a )?)?timer (?:for )?(\d{1,4}) (seconds?|minutes?|hours?)", cmd
        ):
            seconds = int(match[1]) * {"s": 1, "m": 60, "h": 3600}[match[2][0]]
            self.store.schedule("Timer finished", now + seconds)
            self.respond(f"Timer set for {match[1]} {match[2]}.")
        elif allow_model:
            self.plan(text)
        else:
            self.respond("Unsupported action")

    @Slot()
    def record(self, dictating: bool = False, target: int | None = None) -> None:
        if self.busy or self.mic or self.confirming:
            return
        self.target = 0
        self.dictating = False
        self.message = ""
        if not self.p.whisper:
            self.reply.emit("Select a Whisper model in Settings.")
            self.action("Settings")
            return
        fmt = QAudioFormat()
        fmt.setSampleRate(16000)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        fmt.setChannelCount(1)
        device = QMediaDevices.defaultAudioInput()
        if device.isNull() or not device.isFormatSupported(fmt):
            self.reply.emit("No compatible 16 kHz microphone available.")
            return
        self.target = target if target is not None else control.foreground()
        self.dictating = dictating
        self.voice_focus = None
        self.buffer.setData(b"")
        self.buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self.mic = QAudioSource(device, fmt, self)
        self.mic.start(self.buffer)
        error = self.mic.error()
        if error != QtAudio.Error.NoError:
            self._release_mic()
            self._audio_error(error)
            return
        if not self.smoke:
            try:
                self.engine.prepare(
                    self.p.whisper, self.p.fast_commands and not dictating
                )
            except OSError:
                self._release_mic()
                self.respond("Whisper runtime unavailable.")
                return
        if not dictating:
            self.voice_focus = editor.capture(self.target, self.p.controls)
        self.limit.start(30000)
        self.publish()

    def _audio_error(self, error: QtAudio.Error) -> None:
        self.engine.unload()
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
        if error != QtAudio.Error.NoError:
            self._audio_error(error)
            return
        if len(audio) > 4000:
            self.start(
                "Transcribing", lambda: self.engine.transcribe(self.p.whisper, audio)
            )
        else:
            self.engine.unload()
            self.reply.emit(
                "Hold the microphone while speaking. Check Windows microphone access."
            )
            self.publish()

    def close(self) -> None:
        self.timer.stop()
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
    ct.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "Jarvis.Desktop.Assistant"
    )
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(HERE / "jarvis.ico")))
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
    host.tick()
    app.screenRemoved.connect(host.snap)
    app.aboutToQuit.connect(host.close)
    if smoke:
        if not editor.automation():
            raise RuntimeError("UI Automation unavailable")
        host.action("Wellness")
        QTimer.singleShot(500, app.quit)
    code = app.exec()
    logger.remove()
    lock.unlock()
    return code
