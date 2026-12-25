"""Prepare text for a verified foreground Notepad editor."""

import ctypes as ct
import re
from ctypes import wintypes as wt
from dataclasses import dataclass

import psutil

from . import control


class GuiThread(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD),
        ("flags", wt.DWORD),
        ("active", wt.HWND),
        ("focus", wt.HWND),
        ("capture", wt.HWND),
        ("menu", wt.HWND),
        ("move", wt.HWND),
        ("caret", wt.HWND),
        ("rect", wt.RECT),
    ]


def editor(target: int) -> int:
    if not target or target != control.foreground():
        return 0
    api = ct.windll.user32
    pid = wt.DWORD()
    thread = api.GetWindowThreadProcessId(wt.HWND(target), ct.byref(pid))
    info = GuiThread()
    info.size = ct.sizeof(info)
    if not thread or not api.GetGUIThreadInfo(thread, ct.byref(info)) or not info.focus:
        return 0
    name = ct.create_unicode_buffer(128)
    api.GetClassNameW(wt.HWND(info.focus), name, len(name))
    if name.value.lower() not in {"edit", "richeditd2dpt", "richedit50w"}:
        return 0
    api.GetClassNameW(wt.HWND(target), name, len(name))
    if name.value.lower() != "notepad":
        return 0
    try:
        if psutil.Process(pid.value).name().lower() != "notepad.exe":
            return 0
    except psutil.Error:
        return 0
    return int(info.focus)


@dataclass(frozen=True)
class Draft:
    text: str
    generate: bool = False


def parse(text: str) -> Draft | None:
    text = re.sub(
        r"^(?:in|inside) (?:the )?note ?pad[, ]+", "", text, flags=re.IGNORECASE
    )
    text = re.sub(
        r"\s+(?:in|into|on) (?:the )?note ?pad[.!?]*$", "", text, flags=re.IGNORECASE
    )
    m = re.fullmatch(r"(?:write|insert|type) (.+)", text, re.IGNORECASE)
    if not m:
        return None
    body = m[1].strip()
    if re.search(r"\bpython\b", body, re.IGNORECASE) and re.search(
        r"\bhello[, ]+world\b", body, re.IGNORECASE
    ):
        return Draft('print("Hello, World!")')
    if re.search(
        r"\b(?:python|code|program|script|function|poem|paragraph|essay|letter)\b",
        body,
        re.IGNORECASE,
    ):
        return Draft(body, True)
    return Draft(
        re.sub(
            r"^(?:(?:a|the) )?(?:word|words|text|sentence)[: ]+",
            "",
            body,
            flags=re.IGNORECASE,
        ).strip('"')
    )


def safe_text(text: str) -> bool:
    return (
        bool(text.strip())
        and len(text) <= 1500
        and all(c.isprintable() or c in "\n\t" for c in text)
    )
