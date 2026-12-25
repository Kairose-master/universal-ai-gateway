보안 감사 대상

- `web/x402view/server.py`의 실행 기록 검증은 소켓 바인딩 전에 `x402.network`를 검사한다. 명시된 값은 `mock:test`와 `eip155:84532`만 허용한다. 거부 경로는 입력값을 출력하지 않고 종료 코드 2와 표준 오류 안내 한 줄을 반환한다.
- `web/x402view/tests/test_host_network.py`에서 LIVE-P452의 엄격한 예상 실패 표시를 제거했다. 기존 시험 본문과 기대값을 유지했다.
- `security/properties.md`에서 LIVE-P452의 허용 목록, 필드 생략 처리, 종료 조건을 명시했다.
- `handoff/q568-report.md`에 검증 결과를 기록했다.

## 기준과 커밋

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`였다. `integration/r21`과 `feat/r21-multihost`는 같은 커밋을 가리켰다.
- 작업 브랜치는 `q568-x402view-mainnet-refuse`다.
- 구현 커밋 SHA는 `a35ecbfba6a538ae768638b14e44fb9e02ebf0a9`다.

## 검증 결과

- `/home/box/gate-venv-t/bin/python -m pytest web/x402view -q`는 3개 통과, 예상 실패 0개였다. 같은 대상을 `-n 4`로 실행해도 3개 통과, 예상 실패 0개였다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 `-n 4`로 총 117개 통과했다.
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 통과했다. 1,501개 통과, 1개 건너뜀, 실패와 오류는 각각 0개였다.
- `handoff/memory-split/rehearsal-m9-x402.md`의 v2 명령인 `/home/box/gate-venv-t/bin/python web/x402view/server.py --result /tmp/q521-takes/b3-x402-v2.json --port 8768`을 그대로 실행했다. `GET http://127.0.0.1:8768/`은 HTTP 200, `text/html; charset=utf-8`, 본문 1,857바이트를 반환했다. 제목, 모의 네트워크, 요구 금액과 수취인을 확인한 뒤 이 검증에서 띄운 프로세스를 종료했다.
- 리허설 v2 기록에는 `x402.network`가 생략되어 있어 `mock:test` 기본값을 적용했다. 기록의 감사 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이었다. 같은 기록에 두 허용 이름을 각각 명시해 기동했을 때 v2 응답 본문과 바이트 단위로 같았다.
- `eip155:1`, `base-mainnet`, `unknown:test`, JSON `null`과 배열을 각각 넣은 임시 기록으로 CLI를 실행했다. 모든 실행이 코드 2로 끝났으며 표준 출력은 비어 있었고 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.` 한 줄이었다.
- 변이 검사는 `gateway/gateway` 제품 코드 변경이 없어 적용 대상에서 제외했다.
