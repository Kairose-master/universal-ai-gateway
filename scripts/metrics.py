#!/usr/bin/env python3
"""Run the C11 metrics CLI from the repository root."""

from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parents[1] / "gateway/scripts/metrics.py"), run_name="__main__")
