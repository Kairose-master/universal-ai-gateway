# q471 mesh MCP 어댑터

- 기준은 원격 `integration/r21`의 `804fc8ca732444b1404a6e72231e7cdb78de2187`이며, 작업 브랜치는 `q471-mesh-mcp-adapter`다.
- 근거는 `handoff/concept-gap-review.md` 1번의 실제 비서 연결 경로 누락이다.

## 구현

- `python -m mesh.mcp_adapter`는 stdio MCP로 `private_read`, `private_write`, `shared_read`, `shared_write`를 제공한다.
- 어댑터는 환경 변수에서 개인·공용·게이트웨이 주소, 실행 ID, 비서 자격 증명 경로를 받는다. 자격 증명 파일에는 비서 소유자 ID, 토큰, Intent 키만 필요하다. HTTPS에는 mesh 실행 CA를 사용한다.
- 네 도구는 `mesh.common.call`을 사용한다. 공용 쓰기는 `mesh.assistant` CLI와 같은 함수로 Intent를 만들고 서명하여 기존 게이트웨이 경로로 제출한다. 노드의 HTTP 상태와 판정을 반환하며 연결 실패는 MCP 도구 오류로 반환한다.
- `mesh/README.md`에 Claude Code와 Codex 등록 예시를 추가했다.

## 재현

```sh
PYTHONPATH=gateway:. python -m pytest -o addopts= -p no:cacheprovider -q mesh/tests/test_mcp_adapter.py
```

게이트웨이, 공용, 개인 A·B 노드를 루프백에서 띄운다. 같은 초기 상태에서 stdio MCP와 직접 HTTP를 각각 실행해 개인 쓰기, 공용 Intent 쓰기, 공용·개인 읽기, 개인 읽기 후의 공용 쓰기 거부를 확인한다. `no_write_down`을 포함한 HTTP 응답 전체와 4개 노드의 감사 레코드 전체(순서, 체인 해시, 피어 레코드 참조 포함)가 일치했다. 테스트는 매 실행에 임시 자격 증명을 생성한다.

전체 `mesh/tests`는 32개가 통과했다.

MCP 접속은 Python MCP SDK 클라이언트로 검증했다. Claude Code와 Codex에서의 실제 등록 및 호출은 검증 범위 밖이다.
