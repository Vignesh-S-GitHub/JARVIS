import json

import httpx
import pytest

from jarvis import agent, browser


@pytest.mark.parametrize(
    ("phrase", "name"),
    [
        ("Please open VS Code.", "vs code"),
        ("Can you launch Visual Studio Code?", "vs code"),
        ("Could you please open note pad?", "notepad"),
        ("start calculator", "calculator"),
        ("open cmd", None),
        ("open VS Code --install-extension x", None),
        ("open notepad & whoami", None),
    ],
)
def test_application(phrase, name):
    assert agent.application(agent.normalize(phrase)) == name


@pytest.mark.parametrize(
    "text",
    [
        "open Chrome and search YouTube for A2D",
        "open Chrome and search for YouTube and then search for A2D",
        "open YouTube and search for A2D",
        "search for A2D on YouTube",
    ],
)
def test_chain(text):
    assert browser.browser_action(text) == (
        "https://www.youtube.com/results?search_query=A2D",
        "YouTube · A2D",
    )


def test_context():
    assert browser.browser_action("search on A2D", True) == browser.browser_action(
        "search youtube for A2D"
    )
    assert browser.browser_action("open a new tab") == browser.browser_action(
        "open chrome"
    )
    assert browser.browser_action("search Google for A2D", True) == (
        "https://www.google.com/search?q=A2D",
        "Searching · A2D",
    )


@pytest.mark.parametrize(
    "name",
    [
        "powershell",
        "calc.exe /c",
        "foo.bat",
        "notepad & del",
        "https://evil.invalid",
        "delete file",
    ],
)
def test_rejected(name):
    assert not agent.validate(json.dumps({"action": "open", "query": name}))


def test_schema():
    assert agent.validate('{"action":"open","query":"vs code"}') == "open vs code"
    for value in [
        '{"action":"shell","query":"calc"}',
        '{"action":"open","query":"notepad","args":"bad"}',
        "[]",
    ]:
        with pytest.raises(ValueError):
            agent.validate(value)


def test_remote(monkeypatch):
    def fake(request):
        assert request.url.host == "api.openai.com"
        assert request.headers["Authorization"] == "Bearer test-token"
        assert json.loads(request.content)["messages"][-1] == {
            "role": "user",
            "content": "edit notes",
        }
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": '{"action":"open","query":"notepad"}'}}
                ]
            },
        )

    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: original(transport=httpx.MockTransport(fake), **kwargs),
    )
    assert (
        agent.validate(agent.remote("OpenAI", "example", "test-token", "edit notes"))
        == "open notepad"
    )
