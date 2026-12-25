# Codex 세션 — cedarpy를 pyproject에 명시하고 새 venv에서 pytest

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
이 세션은 아래 파일만 수정한다. 그 밖의 경로는 읽기만 한다. 커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`, 저장소 루트의 `gateway/` 밖은 건드리지 않는다.

병렬 세션이 동시에 다른 파일을 쓴다. 아래 목록 밖은 잠금이다.

## 쓸 수 있는 파일 (이 목록만)

- `pyproject.toml`

## 할 일

`[project.optional-dependencies]`에 Cedar 평가 의존성을 명시한다. 기존 `dev = ["pytest>=8"]`는 유지하고, `cedarpy`를 `dev`에 추가하거나 `cedar = ["cedarpy"]`를 둔 뒤 확인 설치는 `.[dev,cedar]`로 한다. 런타임 의존성 목록(fastapi, uvicorn, cryptography, httpx, pydantic, mcp)은 그대로 둔다.

확인은 **기존 `.venv`를 지우지 않고**, 새 가상환경 `/tmp/kakao-gw-fresh-venv`를 만들어 한다.

```
uv venv /tmp/kakao-gw-fresh-venv
uv pip install --python /tmp/kakao-gw-fresh-venv -e ".[dev]"   # cedar extra를 나눴다면 그것도 포함
/tmp/kakao-gw-fresh-venv/bin/python -m pytest
```

전체 pytest가 통과해야 한다. 테스트 파일은 추가하거나 수정하지 않는다. `/tmp/kakao-gw-fresh-venv`는 커밋 대상이 아니다.

완료 후 통과 수와 `pyproject.toml`에 적은 의존성 한 줄을 표준출력에 적는다.
