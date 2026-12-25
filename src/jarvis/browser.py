"""Launch only known browser actions. Spoken text is always query data."""

import ctypes as ct
import os
import re
import subprocess
import webbrowser
from ctypes import wintypes as wt
from pathlib import Path
from urllib.parse import urlencode

import httpx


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
    text = re.sub(
        r"\b(?:in|using) (?:the )?search bar[, ]+", "", text, flags=re.IGNORECASE
    )
    text = re.sub(
        r"^(?:open )?you ?tube[, ]+(?:and )?(?:then )?search (?:for |on )?",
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


def channel_request(text: str, recent: str = "") -> tuple[str, bool] | None:
    """Resolve an explicit channel or a follow-up about the previous channel."""
    phrase = re.sub(r"[,?!]+", " ", text.lower())
    phrase = re.sub(r"\b(?:in|using) (?:the )?search bar\b", "", phrase)
    phrase = re.sub(r"\b(?:mr\.? beast)\b", "mrbeast", phrase)
    phrase = " ".join(phrase.split()).strip(". ")
    play = bool(re.search(r"\b(?:play|watch|see|show)\b.*\b(?:video|upload)\b", phrase))
    if not (recent or re.search(r"\byou ?tube\b|\bchannel\b", phrase)):
        return None
    if not re.match(
        r"^(?:open|go to|search|find|show|play|watch|i want|youtube)\b", phrase
    ):
        return None
    handle = re.search(
        r"(?:search (?:for |on )?|find |open |go to |by |from |on |for )(?:the )?@?([\w.-]{2,30})(?:'s)? (?:youtube )?channel\b",
        phrase,
        re.ASCII,
    )
    if not handle:
        handle = re.search(r"@([\w.-]{2,30})\b", phrase, re.ASCII)
    if not handle and play:
        handle = re.search(
            r"(?:video|upload) (?:by|from|on) @?([\w.-]{2,30})\b", phrase, re.ASCII
        )
    name = handle[1] if handle else ""
    if name in {"this", "that", "the", "his", "their", "its", "her", "youtube"}:
        name = ""
    if (
        not name
        and recent
        and (play or re.search(r"(?:that|this|the) channel", phrase))
    ):
        name = recent
    if not re.fullmatch(r"[a-z0-9_][a-z0-9_.-]{0,28}[a-z0-9_]", name):
        return None
    return name, play


def videos_url(handle: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,28}[a-zA-Z0-9_]", handle):
        raise ValueError
    return f"https://www.youtube.com/@{handle}/videos"


def first_video(handle: str) -> str:
    """Use the first regular watch link. Never follow links supplied by the page."""
    fallback = videos_url(handle)
    try:
        with httpx.stream(
            "GET", fallback, timeout=8, trust_env=False, follow_redirects=False
        ) as response:
            response.raise_for_status()
            page = bytearray()
            for chunk in response.iter_bytes(65536):
                page.extend(chunk)
                if len(page) > 4 * 1024 * 1024:
                    break
            if f"/@{handle.lower()}".encode() in page.lower():
                match = re.search(rb'"/watch\?v=([a-zA-Z0-9_-]{11})(?:["&\\])', page)
                if match:
                    return "https://www.youtube.com/watch?v=" + match[1].decode("ascii")
    except httpx.HTTPError:
        return fallback
    return fallback
