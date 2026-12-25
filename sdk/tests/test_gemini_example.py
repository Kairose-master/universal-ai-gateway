"""LIVE-P86의 Gemini 예제 출력 계약."""

import subprocess
import sys
from pathlib import Path

from sdk.examples.gemini_fake import SYNTHETIC_API_KEY


def test_live_p86_gemini_example_exits_without_printing_synthetic_key():
    example = Path(__file__).resolve().parents[1] / "examples" / "gemini_fake.py"
    result = subprocess.run(
        [sys.executable, str(example)],
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode == 0
    assert SYNTHETIC_API_KEY not in result.stdout
    assert SYNTHETIC_API_KEY not in result.stderr
