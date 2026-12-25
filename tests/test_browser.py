from jarvis.browser import browser_action


def test_chrome_and_search() -> None:
    assert browser_action("Open Chrome.") == (
        "https://www.google.com/",
        "Opening Chrome",
    )
    assert browser_action("Open Chrome, and then search for YouTube.") == (
        "https://www.youtube.com/",
        "Opening YouTube",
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


def test_long_channel_request():
    from jarvis.browser import channel_request

    text = (
        "Open YouTube and then in the search bar, search for MrBeast channel "
        "and then, and then keep, and then I wanted to see the whole video for that MrBeast channel."
    )
    assert channel_request(text) == ("mrbeast", True)
    assert channel_request("Open the Mr Beast channel") == ("mrbeast", False)
    assert channel_request("Play the latest video", "mrbeast") == ("mrbeast", True)
    assert channel_request("Play the latest video") is None
    assert channel_request("search youtube for Python") is None
    assert browser_action(
        "Open YouTube and then in the search bar, search for Python"
    ) == browser_action("search youtube for Python")


def test_channel_fallback(monkeypatch):
    import httpx

    from jarvis.browser import first_video

    def page(body):
        monkeypatch.setattr(
            httpx,
            "stream",
            lambda *args, **kwargs: httpx.Client(
                transport=httpx.MockTransport(
                    lambda req: httpx.Response(200, content=body)
                )
            ).stream(*args[:2]),
        )

    page(b'"/@sample" "/watch?v=abcdefghijk"')
    assert first_video("sample") == "https://www.youtube.com/watch?v=abcdefghijk"
    page(b'"/@sample" "https://example.com/watch?v=abcdefghijk"')
    assert first_video("sample") == "https://www.youtube.com/@sample/videos"
