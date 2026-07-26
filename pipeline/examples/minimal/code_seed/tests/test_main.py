from __future__ import annotations

import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from main import compute


def main() -> None:
    assert compute(0.0) == 1.0
    assert compute(4.0) == 9.0
    print("2 assertions passed")


if __name__ == "__main__":
    main()

