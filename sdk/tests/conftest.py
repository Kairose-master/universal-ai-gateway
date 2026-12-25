"""pytest가 sdk 테스트를 저장소 루트와 gateway 패키지에서 불러오게 한다."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT / "sdk", ROOT / "gateway"):
    text = str(entry)
    if text not in sys.path:
        sys.path.insert(0, text)
