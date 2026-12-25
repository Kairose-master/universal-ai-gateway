"""UI 테스트 입력: 같은 앱의 `POST /demo/run` 응답 본문(S1~S3, seed 42)."""

from __future__ import annotations

import json
from functools import lru_cache

from fastapi.testclient import TestClient

SCENARIOS = ("S1", "S2", "S3")


@lru_cache(maxsize=1)
def _bodies() -> dict[str, bytes]:
    from gateway.api import create_app

    with TestClient(create_app(warmup=False)) as client:
        out = {}
        for name in SCENARIOS:
            response = client.post("/demo/run", json={"scenario": name, "seed": 42})
            assert response.status_code == 200
            out[name] = response.content
        return out


def responses() -> dict[str, dict]:
    """매번 새 dict를 돌려준다(테스트가 값을 바꿔도 다른 테스트에 번지지 않는다)."""
    return {name: json.loads(body) for name, body in _bodies().items()}
