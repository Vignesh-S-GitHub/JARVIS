import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from jarvis.app import run

if __name__ == "__main__":
    if "--check-kokoro" in sys.argv:
        from jarvis.live import Kokoro

        rate, pcm = Kokoro().render("Hello.")
        raise SystemExit(0 if rate == 24000 and len(pcm) > 4000 else 1)
    if "--smoke" in sys.argv:
        with tempfile.TemporaryDirectory() as directory:
            raise SystemExit(run(Path(directory), True))
    raise SystemExit(run(Path(os.environ["LOCALAPPDATA"]) / "Jarvis"))
