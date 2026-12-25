import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from jarvis_mini.app import run

if __name__ == "__main__":
    if "--smoke" in sys.argv:
        with tempfile.TemporaryDirectory() as directory:
            raise SystemExit(run(Path(directory), True))
    raise SystemExit(run(Path(os.environ["LOCALAPPDATA"]) / "JarvisMini"))
