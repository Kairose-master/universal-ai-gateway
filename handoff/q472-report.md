# q472 MCP shared_write에 expected_version 추가

## 기준 브랜치

- `git fetch` 후 `git rev-parse origin/integration/r21` 결과는 `804fc8ca732444b1404a6e72231e7cdb78de2187`이었다.
- 원격 추적 브랜치보다 9커밋 앞선 로컬 `integration/r21`의 `70d0f1e`에 q468~q471이 모두 병합돼 있었다. 요청한 병합 이후 상태를 기준으로 `q472-mcp-expected-version`을 만들었다.

## 변경

- `shared_write`에 선택 입력 `expected_version`(0 이상의 정수)을 추가했다. 입력이 있으면 값을 그대로 서명 대상에 포함하고, 생략하면 `key`와 `text`로 서명한다. 쓰기 판정과 응답은 기존 노드 경로를 따른다.
- 도구 설명과 `mesh/README.md`에 기존 항목 수정 시 `shared_read` 결과의 `version`을 쓰도록 안내했다.
- 기존 MCP·직접 HTTP 재현성 테스트에 같은 소유자의 덮어쓰기 시나리오를 추가했다. `expected_version=1`로 덮어쓰면 200이고 저장된 버전은 2다. 뒤이어 같은 기대 버전으로 보내면 409 `version_conflict`이고, 두 경로의 전체 응답과 노드별 감사 레코드가 일치한다.

## 검증

- `/tmp/q462-venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q mesh/tests`에서 35개 테스트가 통과했다.
- q472 커밋은 어댑터, README, 기존 MCP 테스트, 이 보고서를 포함한다. 노드와 게이트웨이 보안 코드는 기준 커밋과 동일하다. 커밋은 로컬 브랜치에만 있다.
