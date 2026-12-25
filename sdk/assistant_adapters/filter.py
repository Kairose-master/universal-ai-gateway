"""모델에게 돌려줄 결과에서 세션 허가 범위 밖의 값을 걸러 낸다."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from gateway.enforce import Outcome, project_outcome
from gateway.projection import project_for_clearance as project_for_clearance
from gateway.types import ConfLevel


def model_json(value: Any) -> str:
    """같은 객체는 같은 바이트열로 직렬화한다."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def verdict_body(outcome: Outcome, *, clearance: ConfLevel) -> dict[str, Any]:
    return project_outcome(outcome, clearance)
