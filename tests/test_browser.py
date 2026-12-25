from jarvis.browser import browser_action


def test_chrome_and_search() -> None:
    assert browser_action("Open Chrome.") == (
        "https://www.google.com/",
        "Opening Chrome",
    )
    assert browser_action("Open Chrome, and then search for YouTube.") == (
        "https://www.google.com/search?q=YouTube",
        "Searching · YouTube",
    )


def test_youtube() -> None:
    assert browser_action("Open YouTube") == (
        "https://www.youtube.com/",
        "Opening YouTube",
    )
    for command in ("Search YouTube for C++ & Qt", "search for C++ & Qt on YouTube"):
        assert browser_action(command) == (
            "https://www.youtube.com/results?search_query=C%2B%2B+%26+Qt",
            "YouTube · C++ & Qt",
        )


def test_unknown_commands() -> None:
    assert browser_action("Open Chrome --remote-debugging-port=1234") is None
    assert browser_action("tell me a joke") is None
