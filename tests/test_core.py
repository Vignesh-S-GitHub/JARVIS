import time
from datetime import datetime
from pathlib import Path

import pytest

from jarvis_mini.core import Store, allowed, parse_reminder, search


@pytest.fixture
def store(tmp_path):
    db = Store(tmp_path / "test.db")
    yield db
    db.db.close()


def test_wellness(store):
    store.p.water = 1
    start = store.last
    for second in range(2, 122, 2):
        store.tick(start + second, 1)
    assert len(store.pending()) == 1
    assert store.seconds == 120
    store.tick(start + 500, 0)
    assert store.elapsed["stretch"] == 0
    assert store.seconds == 120


def test_idle(store):
    store.tick(store.last + 2, 70)
    assert not store.seconds
    store.p.paused = store.last + 600
    store.tick(store.last + 2, 1)
    assert not store.elapsed["water"]


def test_actions(store):
    now = time.time()
    key = store.schedule("water", now, "water")
    store.finish(key, "waiting", now, 10)
    assert store.pending()[0]["due"] == now + 600
    store.finish(key, "dismissed", now)
    assert store.counts() == {}
    store.finish(store.schedule("Water", now, "water"), "done", now)
    assert store.counts() == {"water": 1}
    assert not store.pending()


def test_restore(store, tmp_path):
    store.p.size = 128
    store.schedule("Call", time.time() + 60)
    store.save()
    other = Store(tmp_path / "test.db")
    assert other.p.size == 128
    assert other.pending()[0]["title"] == "Call"
    other.db.close()


@pytest.mark.parametrize(
    "query,delay",
    [
        ("remind me to move in 1 hour", 3600),
        ("Remind me to move at 7 pm", 18000),
        ("remind me to move at 1:30 pm", 84600),
        ("remind me to move in 2 mins", 120),
    ],
)
def test_parse(query, delay):
    now = datetime(2026, 1, 1, 14).timestamp()
    assert parse_reminder(query, now) == ("move", now + delay)


@pytest.mark.parametrize(
    "query",
    [
        "remind me to move at 30 pm",
        "remind me to move in 0 hours",
        "remind me to move at 9:70",
        "remind me to move",
    ],
)
def test_invalid(query):
    assert parse_reminder(query, time.time()) is None


def test_read_only_search(tmp_path: Path):
    root = tmp_path / "selected"
    root.mkdir()
    file = root / "Brief Project.PDF"
    file.write_bytes(b"unread text")
    outside = tmp_path / "brief.pdf"
    outside.touch()
    assert search(root, "brief pdf", lambda: False) == ([file], False)
    assert search(root, "unread", lambda: False) == ([], False)
    assert not allowed(outside, root)
    assert search(root, "brief", lambda: True) == ([], True)
