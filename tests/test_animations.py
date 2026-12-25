import hashlib
import re
from pathlib import Path

from PySide6.QtGui import QImageReader


def test_full_motion_library() -> None:
    root = Path(__file__).resolve().parents[1]
    entries = (root / "art" / "clips.txt").read_text().splitlines()
    assert len(entries) == 46
    catalog = (root / "src/jarvis_mini/Robot.js").read_text(encoding="utf-8")
    clips = re.findall(r'\["(\w+)", "[^"]+", (\d+)\]', catalog)
    assert entries == [f"{name} {count}" for name, count in clips]
    unique = set()
    for entry in entries:
        name, count = entry.split()
        clip = root / "src" / "jarvis_mini" / "clips" / f"{name}.webp"
        unique.add(hashlib.sha256(clip.read_bytes()).digest())
        reader = QImageReader(str(clip))
        assert reader.supportsAnimation() and reader.imageCount() > 10, name
        first = reader.read()
        assert first.width() == first.height() == 256 and first.hasAlphaChannel()
        assert first.pixelColor(0, 0).alpha() == 0
        duration = reader.nextImageDelay()
        changed = False
        for _ in range(reader.imageCount() - 1):
            image = reader.read()
            assert not image.isNull(), name
            duration += reader.nextImageDelay()
            changed |= image != first
        assert changed, name
        assert abs(duration - 1000 * int(count) / 24) < 15, (name, duration)
    assert len(unique) == len(entries)
