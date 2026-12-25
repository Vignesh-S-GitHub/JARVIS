"""Persistent reminders and bounded, read-only filename search."""

import re
import sqlite3
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, Field


class Preferences(BaseModel):
    size: int = Field(96, ge=48, le=256)
    x: int | None = None
    y: int | None = None
    motion: bool = True
    roam: bool = False
    top: bool = True
    locked: bool = False
    controls: bool = False
    fast_commands: bool = True
    fullscreen: bool = True
    water: int = Field(45, ge=0, le=240)
    stretch: int = Field(60, ge=0, le=240)
    eyes: int = Field(0, ge=0, le=240)
    paused: float = 0
    folder: str = ""
    whisper: str = ""
    model: str = ""
    provider: str = "OpenAI"
    api_model: str = ""
    use_api: bool = False


MESSAGES = {"water": "Water break", "stretch": "Take a break", "eyes": "Rest your eyes"}


class Store:
    def __init__(self, path: Path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY,json TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,label TEXT,due REAL,kind TEXT,state TEXT DEFAULT 'waiting',stamp REAL);
        CREATE TABLE IF NOT EXISTS activity(day TEXT PRIMARY KEY,seconds INTEGER);
        """)
        row = self.db.execute("SELECT json FROM preferences WHERE id=1").fetchone()
        self.p = Preferences.model_validate_json(row[0]) if row else Preferences()
        self.elapsed = dict.fromkeys(MESSAGES, 0.0)
        self.today = date.today().isoformat()
        self.seconds = self.total()
        self.last = time.time()

    def save(self) -> None:
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO preferences VALUES(1,?)",
                (self.p.model_dump_json(),),
            )
            self.db.execute(
                "INSERT OR REPLACE INTO activity VALUES(?,?)",
                (self.today, int(self.seconds)),
            )

    def total(self) -> float:
        return self.db.execute(
            "SELECT coalesce(sum(seconds),0) FROM activity WHERE day=?", (self.today,)
        ).fetchone()[0]

    def schedule(self, label: str, due: float, kind: str = "custom") -> int:
        with self.db:
            return (
                self.db.execute(
                    "INSERT INTO tasks(label,due,kind) VALUES(?,?,?)",
                    (label, due, kind),
                ).lastrowid
                or 0
            )

    def finish(self, key: int, state: str, now: float, minutes: int = 0) -> None:
        with self.db:
            self.db.execute(
                "UPDATE tasks SET state=?, stamp=?, due=? WHERE id=? AND state='waiting'",
                ("waiting" if minutes else state, now, now + 60 * minutes, key),
            )
        if state == "done":
            self.elapsed["stretch"] = (
                0 if self.kind(key) == "stretch" else self.elapsed["stretch"]
            )

    def kind(self, key: int) -> str:
        row = self.db.execute("SELECT kind FROM tasks WHERE id=?", (key,)).fetchone()
        return row[0] if row else ""

    def counts(self) -> dict[str, int]:
        start = datetime.combine(date.today(), datetime.min.time()).timestamp()
        return dict(
            self.db.execute(
                "SELECT kind,count(*) FROM tasks WHERE stamp>=? AND state='done' GROUP BY kind",
                (start,),
            )
        )

    def recent(self) -> list[dict[str, str]]:
        rows = self.db.execute(
            "SELECT label,stamp,state FROM tasks WHERE state IN ('dismissed','done','skipped') AND kind!='preview' ORDER BY stamp DESC LIMIT 15"
        )
        return [
            {
                "label": title,
                "stamp": datetime.fromtimestamp(stamp).strftime("%d %b %H:%M"),
                "state": state,
            }
            for title, stamp, state in rows
        ]

    def pending(self) -> list[dict]:
        return [
            {
                "id": i,
                "title": t,
                "due": d,
                "kind": k,
                "clock": datetime.fromtimestamp(d).strftime("%d %b  %H:%M"),
            }
            for i, t, d, k in self.db.execute(
                "SELECT id,label,due,kind FROM tasks WHERE state='waiting' ORDER BY due,id"
            )
        ]

    def tick(self, now: float, idle: float) -> None:
        gap = now - self.last
        self.last = now
        day = datetime.fromtimestamp(now).date().isoformat()
        if day != self.today:
            self.save()
            self.today = day
            self.seconds = self.total()
        if gap > 300 or idle >= 300:
            self.elapsed["stretch"] = self.elapsed["eyes"] = 0
            return
        if gap <= 0 or gap > 12 or idle >= 60:
            return
        self.seconds += gap
        if now < self.p.paused:
            return
        waiting = {item["kind"] for item in self.pending()}
        for key, title in MESSAGES.items():
            minutes = getattr(self.p, key)
            if minutes and key not in waiting:
                self.elapsed[key] += gap
                if self.elapsed[key] >= minutes * 60:
                    self.schedule(title, now, key)
                    self.elapsed[key] = 0


def parse_reminder(text: str, now: float) -> tuple[str, float] | None:
    match = re.fullmatch(
        r"remind me (?:to )?(.+?) in (\d{1,5}) (seconds?|secs?|minutes?|mins?|hours?|hrs?|days?)\.?",
        text,
        re.IGNORECASE,
    )
    if match:
        title, value, unit = match.groups()
        seconds = int(value) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit[0].lower()]
        if 0 < seconds <= 365 * 86400:
            return title, now + seconds
    match = re.fullmatch(
        r"remind me (?:to )?(.+?) at (\d{1,2})(?::(\d\d))?\s*(am|pm)?\.?",
        text,
        re.IGNORECASE,
    )
    if match:
        title, h, m, suffix = match.groups()
        hour = int(h)
        if hour > 23 or int(m or 0) > 59 or (suffix and not 1 <= hour <= 12):
            return None
        if suffix:
            hour = hour % 12 + (12 if suffix.lower() == "pm" else 0)
        target = datetime.fromtimestamp(now).replace(
            hour=hour, minute=int(m or 0), second=0, microsecond=0
        )
        if target.timestamp() <= now:
            target += timedelta(days=1)
        return title, target.timestamp()
    return None


def allowed(path: Path, root: Path) -> bool:
    return (
        path.is_file()
        and path.resolve().is_relative_to(root.resolve())
        and not path.is_symlink()
    )


def search(
    root: Path, query: str, stopped: Callable[[], bool]
) -> tuple[list[Path], bool]:
    if not root.is_dir():
        raise FileNotFoundError
    terms = query.casefold().split()
    results: list[Path] = []
    deadline = time.monotonic() + 20
    for directory, folders, files in root.walk():
        if stopped() or time.monotonic() > deadline:
            return results, True
        folders[:] = [
            f
            for f in folders
            if not f.startswith(".")
            and f not in {"node_modules", "AppData"}
            and not (directory / f).is_junction()
        ]
        for name in files:
            if not name.startswith(".") and all(t in name.casefold() for t in terms):
                path = directory / name
                if allowed(path, root):
                    results.append(path)
                    if len(results) >= 100:
                        return results, True
    return results, False
