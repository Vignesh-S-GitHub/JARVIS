import ctypes as ct

import pytest

from jarvis import control
from jarvis.control import Gesture, events, parse


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("Move the mouse left 120 pixels.", Gesture("move", "left", 120)),
        ("Move right", Gesture("move", "right", 100)),
        ("Scroll down 4", Gesture("scroll", "down", 4)),
        ("Press tab.", Gesture("key", "tab")),
        ("Press left arrow", Gesture("key", "left")),
        ("Double click.", Gesture("click", "double click")),
        ("Copy", Gesture("shortcut", "copy")),
        ("Type Hello JARVIS!", Gesture("type", "Hello JARVIS!")),
        ("Scroll down 200", None),
        ("Move left 9999", None),
        ("Press Enter", None),
        ("Click then delete", None),
        ("Type hello\nexit", None),
        ("Do not click", None),
    ],
)
def test_parse(words, expected):
    assert parse(words) == expected


def test_windows_input_layout_and_pairs():
    assert ct.sizeof(control.Input) == (40 if ct.sizeof(ct.c_void_p) == 8 else 28)
    assert [e.data.mouse.flags for e in events(Gesture("click", "double click"))] == [
        2,
        4,
        2,
        4,
    ]
    assert [e.data.key.vk for e in events(Gesture("shortcut", "copy"))] == [
        17,
        67,
        67,
        17,
    ]
    assert [e.data.key.flags for e in events(Gesture("key", "left"))] == [1, 3]
    assert [e.data.key.flags for e in events(Gesture("type", "A🖐"))] == [4, 6] * 3
    assert events(Gesture("scroll", "down", 2))[0].data.mouse.data == 2**32 - 240


def test_changed_target_stops_input(monkeypatch):
    monkeypatch.setattr(control, "foreground", lambda: 2)
    assert "Focus" in control.perform(Gesture("click", "click"), 1)
