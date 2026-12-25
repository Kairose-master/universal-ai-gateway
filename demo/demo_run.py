#!/usr/bin/env python3
"""Run the scenario demo CLI from any working directory."""

from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parents[1] / "gateway/scripts/demo_run.py"), run_name="__main__")
