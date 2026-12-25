import hashlib
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from jarvis_mini import hub

BODY = b"GGUF" + b"\0" * 300000
REVISION = "ab" * 20
DIGEST = hashlib.sha256(BODY).hexdigest()
ITEM = hub.ModelFile("team/repo", REVISION, "files/test.gguf", len(BODY), DIGEST)


def client(response: httpx.Response) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda _: response))


def test_catalog():
    def sample(path):
        return {"rfilename": path, "size": len(BODY), "lfs": {"sha256": DIGEST}}

    data = {
        "sha": REVISION,
        "siblings": [
            sample(path)
            for path in [
                "notes.md",
                "mmproj-Q5.gguf",
                "x-00001-of-00002.gguf",
                "sub/../bad.gguf",
                "Q8.gguf",
                "sub/model Q4_K_M.gguf",
                "tokenizer.gguf",
            ]
        ]
        + [{"rfilename": "nohash.gguf"}],
    }
    with client(httpx.Response(200, json=data)) as session:
        options = hub.lookup("team/repo", session)
    assert [file.path for file in options] == ["sub/model Q4_K_M.gguf", "Q8.gguf"]
    assert (
        options[0].url
        == f"https://huggingface.co/team/repo/resolve/{REVISION}/sub/model%20Q4_K_M.gguf"
    )
    assert "MB" in options[0].label


@pytest.mark.parametrize(
    "repo",
    [".", "https://example.com/a", "a/../x", "a/b?token=test", "a/b/c", "a/b#main"],
)
def test_invalid_id(repo):
    with (
        client(httpx.Response(200)) as session,
        pytest.raises(hub.HubError, match="Enter"),
    ):
        hub.lookup(repo, session)


@pytest.mark.parametrize(
    "code,message",
    [(401, "manual"), (403, "manual"), (404, "not found"), (429, "rate limit")],
)
def test_unavailable(code, message):
    with (
        client(httpx.Response(code)) as session,
        pytest.raises(hub.HubError, match=message),
    ):
        hub.lookup("a/b", session)


@pytest.mark.parametrize(
    "url",
    [
        "https://huggingface.co.other.com/file",
        "http://huggingface.co/",
        "https://127.0.0.1/",
    ],
)
def test_bad_redirect(url):
    with pytest.raises(hub.HubError):
        hub.validate_url(httpx.Request("GET", url))


def test_download_and_reuse(tmp_path: Path):
    progress = []
    with client(httpx.Response(200, content=BODY)) as session:
        path = hub.install(ITEM, tmp_path, session, lambda: False, progress.append)
    assert progress[-1] == 100
    assert path.read_bytes() == BODY
    assert hub.local_models(tmp_path) == [path]
    with client(httpx.Response(500)) as session:
        assert (
            hub.install(ITEM, tmp_path, session, lambda: False, progress.append) == path
        )
        path.write_bytes(b"previous")
        with pytest.raises(hub.HubError, match="different"):
            hub.install(ITEM, tmp_path, session, lambda: False, progress.append)
        assert path.read_bytes() == b"previous"


@pytest.mark.parametrize(
    "content,stop",
    [
        (b"invalid", False),
        (BODY[:-1], False),
        (BODY + b"x", False),
        (BODY[:-1] + b"x", False),
        (BODY, True),
    ],
)
def test_no_partial_install(tmp_path, content, stop):
    progress = []
    with (
        client(httpx.Response(200, content=content)) as session,
        pytest.raises(hub.HubError),
    ):
        hub.install(
            ITEM, tmp_path, session, lambda: stop and bool(progress), progress.append
        )
    assert not list(tmp_path.iterdir())


def test_no_disk_space(tmp_path):
    with (
        client(httpx.Response(200)) as session,
        pytest.raises(hub.HubError, match="space"),
    ):
        hub.install(
            replace(ITEM, size=10**18), tmp_path, session, lambda: False, lambda _: None
        )
