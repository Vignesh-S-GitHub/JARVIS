"""Explicit voice gestures for the foreground Windows application."""

import ctypes as ct
import os
import re
from ctypes import wintypes as wt
from dataclasses import dataclass


@dataclass(frozen=True)
class Gesture:
    kind: str
    value: str
    amount: int = 0


KEYS = {
    "tab": 9,
    "escape": 27,
    "space": 32,
    "left": 37,
    "up": 38,
    "right": 39,
    "down": 40,
    "page up": 33,
    "page down": 34,
    "home": 36,
    "end": 35,
}
SHORTCUTS = {"copy": "C", "paste": "V", "select all": "A", "undo": "Z", "save": "S"}


def parse(text: str) -> Gesture | None:
    cmd = text.lower().rstrip(".!?")
    if cmd in ("click", "left click", "right click", "double click"):
        return Gesture("click", cmd)
    if m := re.fullmatch(
        r"(?:move (?:the )?(?:mouse |cursor )?|scroll )(left|right|up|down)(?: (?:by )?(\d{1,4})(?: pixels?| steps?)?)?",
        cmd,
    ):
        scroll = cmd.startswith("scroll")
        if scroll and m[1] in ("left", "right"):
            return None
        count = int(m[2] or (3 if scroll else 100))
        if 0 < count <= (10 if scroll else 1000):
            return Gesture("scroll" if scroll else "move", m[1], count)
    key = cmd.removeprefix("press ").removesuffix(" key").removesuffix(" arrow")
    if cmd.startswith("press ") and key in KEYS:
        return Gesture("key", key)
    if cmd in SHORTCUTS:
        return Gesture("shortcut", cmd)
    if cmd.startswith("type ") and len(text) <= 505 and text.isprintable():
        return Gesture("type", text[5:])
    return None


class Mouse(ct.Structure):
    _fields_ = [
        ("x", wt.LONG),
        ("y", wt.LONG),
        ("data", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("extra", ct.c_size_t),
    ]


class Keyboard(ct.Structure):
    _fields_ = [
        ("vk", wt.WORD),
        ("scan", wt.WORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("extra", ct.c_size_t),
    ]


class EventData(ct.Union):
    _fields_ = [("mouse", Mouse), ("key", Keyboard)]


class Input(ct.Structure):
    _fields_ = [("kind", wt.DWORD), ("data", EventData)]


def events(g: Gesture) -> list[Input]:
    def key(vk: int, flags: int = 0, scan: int = 0) -> Input:
        return Input(1, EventData(key=Keyboard(vk, scan, flags, 0, 0)))

    def mouse(flags: int, delta: int = 0) -> Input:
        return Input(0, EventData(mouse=Mouse(0, 0, delta, flags, 0, 0)))

    if g.kind == "scroll":
        return [mouse(0x800, g.amount * (120 if g.value == "up" else -120))]
    if g.kind == "click":
        down = 8 if g.value == "right click" else 2
        return [mouse(down), mouse(down * 2)] * (2 if g.value == "double click" else 1)
    if g.kind == "key":
        vk = KEYS[g.value]
        ext = int(vk >= 33)
        return [key(vk, ext), key(vk, ext | 2)]
    if g.kind == "shortcut":
        vk = ord(SHORTCUTS[g.value])
        return [key(17), key(vk), key(vk, 2), key(17, 2)]
    if g.kind == "type":
        return [
            key(0, flag, unit)
            for unit in memoryview(g.value.encode("utf-16-le")).cast("H")
            for flag in (4, 6)
        ]
    raise ValueError("Unsupported input")


def foreground() -> int:
    api = ct.windll.user32
    api.GetForegroundWindow.restype = wt.HWND
    window = api.GetForegroundWindow()
    pid = wt.DWORD()
    if window:
        api.GetWindowThreadProcessId(wt.HWND(window), ct.byref(pid))
    return int(window) if window and pid.value not in (0, os.getpid()) else 0


def perform(g: Gesture, target: int) -> str:
    api = ct.windll.user32
    if not target or foreground() != target:
        return "Focus the target app and use Ctrl+Alt+F again."
    if any(api.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
        return "Release modifier keys and try again."
    point = wt.POINT()
    if not api.GetCursorPos(ct.byref(point)):
        return "Cursor unavailable."
    if g.kind == "move":
        dx = {"right": 1, "left": -1}.get(g.value, 0) * g.amount
        dy = {"down": 1, "up": -1}.get(g.value, 0) * g.amount
        return (
            "Moved."
            if api.SetCursorPos(point.x + dx, point.y + dy)
            else "Move blocked."
        )
    if g.kind in ("click", "scroll"):
        api.WindowFromPoint.restype = wt.HWND
        api.GetAncestor.restype = wt.HWND
        if api.GetAncestor(wt.HWND(api.WindowFromPoint(point)), 2) != target:
            return "Point inside the active window first."
    batch = events(g)
    sent = api.SendInput(len(batch), (Input * len(batch))(*batch), ct.sizeof(Input))
    return "Done." if sent == len(batch) else "Windows blocked some or all input."
