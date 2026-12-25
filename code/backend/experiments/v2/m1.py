"""Run the unchanged direct baseline with the v2 output root."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.v1 import m1
from gemini import REPO_ROOT


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    return m1.main(["--output-dir", str(REPO_ROOT / "output" / "v2"), *args])


if __name__ == "__main__":
    raise SystemExit(main())
