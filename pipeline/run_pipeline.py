#!/usr/bin/env python3
"""Repository-local entry point for the minimal modeling delivery pipeline."""

from __future__ import annotations

import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mm_pipeline.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())

