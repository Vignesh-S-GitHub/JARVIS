"""Launch only known browser actions. Spoken text is always query data."""

import os
import re
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import urlencode


def browser_action(command: str) -> tuple[str, str] | None:
    text = re.sub(
        r"^please\s+", "", command.strip().rstrip(" .?!"), flags=re.IGNORECASE
    )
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
    if webbrowser.open(url):
        return "default browser"
    raise OSError("Browser unavailable")
