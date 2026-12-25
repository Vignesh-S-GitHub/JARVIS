"""Launch only known browser actions. Spoken text is always query data."""

import ctypes as ct
import os
import re
import subprocess
import webbrowser
from ctypes import wintypes as wt
from pathlib import Path
from urllib.parse import urlencode


def youtube_active(window: int) -> bool:
    if not window:
        return False
    title = ct.create_unicode_buffer(512)
    ct.windll.user32.GetWindowTextW(wt.HWND(window), title, len(title))
    return bool(
        re.search(
            r"\bYouTube (?:-|—) (?:Google Chrome|Microsoft Edge|Mozilla Firefox|Brave)",
            title.value,
            re.IGNORECASE,
        )
    )


def browser_action(command: str, youtube: bool = False) -> tuple[str, str] | None:
    text = re.sub(
        r"^please\s+", "", command.strip().rstrip(" .?!"), flags=re.IGNORECASE
    )
    text = re.sub(
        r"^open (?:google )?chrome[, .]+(?:and )?(?:then )?(?=(?:open )?(?:a )?new tab|search (?:for )?you ?tube (?:and |then ))",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^(?:open |launch )?(?:a )?new tab(?: in chrome)?(?:,? (?:and |then )?)?$",
        "open chrome",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^(?:open )?(?:a )?new tab(?: in chrome)?[,. ]+(?:and )?(?:then )?(?=search )",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^(?:open |go to )?(?:google )?chrome[,. ]+(?:and )?(?:then )?(?=(?:open |go to )?you ?tube)",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^(?:open |go to |search for )?you ?tube[,. ]+(?:and )?(?:then )?search (?:for |on )?",
        "search youtube for ",
        text,
        flags=re.IGNORECASE,
    )
    if youtube and not re.search(
        r"\b(google|chrome|the web|you ?tube)\b", text, re.IGNORECASE
    ):
        text = re.sub(
            r"^search (?:on |for )?", "search youtube for ", text, flags=re.IGNORECASE
        )
    if re.fullmatch(
        r"(?:open )?(?:google )?chrome[, .]+(?:and )?(?:then )?search (?:for )?you ?tube",
        text,
        re.IGNORECASE,
    ):
        return "https://www.youtube.com/", "Opening YouTube"
    chrome = re.match(
        r"^(?:open|launch|start) (?:google )?chrome\b", text, re.IGNORECASE
    )
    if chrome:
        text = re.sub(
            r"^[,.\s]*(?:and )?(?:then )?",
            "",
            text[chrome.end() :],
            flags=re.IGNORECASE,
        )
        if not text:
            return "https://www.google.com/", "Opening Chrome"
    if re.fullmatch(
        r"(?:(?:open|launch|go to) )?you ?tube(?: in chrome)?", text, re.IGNORECASE
    ):
        return "https://www.youtube.com/", "Opening YouTube"
    if m := re.fullmatch(
        r"(?:search (?:on )?you ?tube (?:for )?(.+)|search (?:for )?(.+?) on you ?tube)",
        text,
        re.IGNORECASE,
    ):
        query = (m[1] or m[2]).strip()
        if query:
            return "https://www.youtube.com/results?" + urlencode(
                {"search_query": query}
            ), "YouTube · " + query
    if m := re.fullmatch(
        r"(?:google|search(?: (?:google|the web))?(?: for)?) (.+)", text, re.IGNORECASE
    ):
        query = m[1].strip()
        return "https://www.google.com/search?" + urlencode(
            {"q": query}
        ), "Searching · " + query
    return None


def launch(url: str) -> str:
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if folder := os.getenv(variable):
            chrome = Path(folder) / "Google/Chrome/Application/chrome.exe"
            if chrome.is_file():
                subprocess.Popen([str(chrome), url])
                return "Chrome"
    if webbrowser.open_new_tab(url):
        return "default browser"
    raise OSError("Browser unavailable")
