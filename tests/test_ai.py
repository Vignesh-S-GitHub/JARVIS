import httpx
import pytest

from jarvis_mini.ai import Engine, local_tags


def test_ollama_selection():
    def respond(request):
        assert request.url.host == "127.0.0.1"
        return httpx.Response(
            200,
            json={
                "models": [
                    {"name": "tiny", "size": 2000000},
                    {"name": "remote", "size": 2000000, "remote_host": "remote"},
                    {"name": "tiny-cloud", "size": 2000000},
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert local_tags(client) == ["tiny"]


@pytest.mark.parametrize("remote", [False, True])
def test_chat(monkeypatch, remote):
    requests = []

    def respond(request):
        requests.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(
                200, json={"models": [{"name": "local", "size": 2000000}]}
            )
        if request.url.path == "/api/show":
            return httpx.Response(
                200, json={"remote_host": "external"} if remote else {}
            )
        return httpx.Response(
            200, text='{"message":{"content":"Hi"}}\n{"message":{"content":"!"}}\n'
        )

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client)
    engine = Engine()
    updates = []
    if remote:
        with pytest.raises(ValueError, match="Remote model"):
            engine.chat("", "local", [], updates.append)
        assert "/api/chat" not in requests
    else:
        assert engine.chat("", "local", [], updates.append) == "Hi!"
        assert updates == ["Hi", "Hi!"]


def test_gguf_response(monkeypatch):
    engine = Engine()
    engine.url = "http://127.0.0.1:1234"
    monkeypatch.setattr(engine, "load", lambda *args: None)

    def respond(request):
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(
            200,
            text='data: {"choices":[{"delta":{"content":"Ready"}}]}\n\ndata: [DONE]\n',
        )

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client)
    assert engine.chat("model.gguf", "", [], lambda text: None) == "Ready"
