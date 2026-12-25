"""Local editor identity. Never request document text or send window titles."""

import ctypes as ct
import re
from ctypes import wintypes as wt
from dataclasses import dataclass
from pathlib import Path

import psutil
from comtypes import COMError, client

from . import control, notepad

LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
    ".go": "Go",
    ".rs": "Rust",
    ".html": "HTML",
    ".dart": "Dart",
}


@dataclass(frozen=True)
class Focus:
    app: str
    identity: tuple[int, ...]
    language: str = ""


def language(title: str) -> str:
    name = re.split(r" (?:-|—|–) ", title)[0]
    return LANGUAGES.get(Path(name).suffix.lower(), "")


def is_code_field(kind: int, role: str, label: str) -> bool:
    return kind in (50004, 50030) and (
        "inputarea" in role.split()
        or "native-edit-context" in role.split()
        or label.casefold().startswith(("editor content", "code editor"))
    )


def automation():
    module = client.GetModule("UIAutomationCore.dll")
    return client.CreateObject(module.CUIAutomation, interface=module.IUIAutomation)


def capture(window: int, controls: bool) -> Focus | None:
    if not window:
        return None
    if handle := notepad.editor(window):
        caption = ct.create_unicode_buffer(1024)
        ct.windll.user32.GetWindowTextW(wt.HWND(window), caption, len(caption))
        return Focus("Notepad", (handle, hash(caption.value)), language(caption.value))
    if not controls or control.foreground() != window:
        return None
    api = ct.windll.user32
    pid = wt.DWORD()
    api.GetWindowThreadProcessId(wt.HWND(window), ct.byref(pid))
    try:
        if not pid.value or psutil.Process(pid.value).name().lower() != "code.exe":
            return None
        title = ct.create_unicode_buffer(1024)
        api.GetWindowTextW(wt.HWND(window), title, len(title))
        field = automation().GetFocusedElement()
        if (
            not field
            or field.CurrentProcessId != pid.value
            or field.CurrentIsPassword
            or not field.CurrentHasKeyboardFocus
            or not field.CurrentIsEnabled
        ):
            return None
        if not is_code_field(
            field.CurrentControlType,
            field.CurrentClassName or "",
            field.CurrentName or "",
        ):
            return None
        identity = tuple(field.GetRuntimeId())
        if not identity or control.foreground() != window:
            return None
        return Focus(
            "VS Code", (pid.value, hash(title.value), *identity), language(title.value)
        )
    except (
        psutil.Error,
        COMError,
        OSError,
        ValueError,
        TypeError,
        ImportError,
        AttributeError,
    ):
        return None


def hello(language_name: str) -> str:
    return {
        "JavaScript": 'console.log("Hello, World!");',
        "TypeScript": 'console.log("Hello, World!");',
        "Java": 'class Main { public static void main(String[] args) { System.out.println("Hello, World!"); } }',
        "C#": 'System.Console.WriteLine("Hello, World!");',
        "HTML": "<h1>Hello, World!</h1>",
        "C++": '#include <iostream>\nint main() { std::cout << "Hello, World!"; }',
        "C": '#include <stdio.h>\nint main(void) { puts("Hello, World!"); }',
        "Go": 'package main\nimport "fmt"\nfunc main() { fmt.Println("Hello, World!") }',
        "Rust": 'fn main() { println!("Hello, World!"); }',
        "Dart": 'void main() { print("Hello, World!"); }',
    }.get(language_name, 'print("Hello, World!")')


def draft(text: str, focus: Focus) -> notepad.Draft | None:
    text = re.sub(
        r"^(?:in|inside) (?:vs ?code|visual studio code|the editor)[, ]+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\s+(?:in|into|on) (?:vs ?code|visual studio code|the editor)[.!?]*$",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"^(?:create|generate|make) ", "write ", text, flags=re.IGNORECASE)
    parsed = notepad.parse(text)
    if not parsed:
        return None
    coding = re.search(
        r"\b(?:code|program|script|function|python|javascript|typescript|java|rust|dart|html)\b",
        text,
        re.IGNORECASE,
    )
    if not coding and not (
        focus.app == "VS Code"
        and re.search(r"\bhello[, ]+world\b", text, re.IGNORECASE)
    ):
        return parsed
    text = re.sub(r"\bc plus plus\b", "C++", text, flags=re.IGNORECASE)
    text = re.sub(r"\bc sharp\b", "C#", text, flags=re.IGNORECASE)
    explicit = next(
        (
            lang
            for lang in {*LANGUAGES.values(), "Python"}
            if re.search(
                r"(?<!\w)" + re.escape(lang) + r"(?![\w+#])", text, re.IGNORECASE
            )
        ),
        None,
    )
    lang = explicit or focus.language or "Python"
    if re.search(r"\bhello[, ]+world\b", text, re.IGNORECASE) and not re.search(
        r"\b(?:loop|function|class|times|input|file)\b", text, re.IGNORECASE
    ):
        return notepad.Draft(hello(lang))
    return notepad.Draft(text if explicit else f"Use {lang}. {text}", True)
