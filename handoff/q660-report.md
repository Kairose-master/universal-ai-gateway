보안 감사 대상

- `gateway/tests/test_workflows_paths_exist.py`에서 워크플로의 경로 토큰과 트리거 필터를 검사한다.
- `security/properties.md`에서 LIVE-P514 정의와 시험 노드의 연결을 확인한다.
- `handoff/q660-report.md`에 시험 실행 결과를 기록한다.

작업 시작 시 `integration/r21`은 `999457278dabb89db96491c7f86f48b0e8b5410d`였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `6ad68ed236f487fe52c1823b9ea587c6e5afc7a7`였다. 작업 기준에 `f10a873`이 포함되어 있다. 동결일은 2026-12-09다.

워크플로 3개에서 정적 경로 토큰 5개와 `paths` 필터 6개를 검사했다. 하한은 각각 5개와 6개다. 경로 토큰 검사에서 주석, 표현식이 포함된 토큰, 와일드카드를 제외한다. 필터 검사는 현재 워크플로에 쓰인 블록 목록과 한 줄 목록을 읽고 Python 파일 글로브를 적용한다. 기준에 어긋난 경로는 0개였으며 워크플로 변경은 없다.

| 확인 | 실행 결과 |
| --- | --- |
| 새 경로 시험, 속성 ID 문서 시험 2개, 속성 노드 연결 시험 | 지정 가상환경에서 pytest 작업자 4개로 실행했다. 119개 통과했다. |
| 정적 경로 오타 | `deploy-smoke.yml` 27행의 `deploy/Dockerfile`을 `deploy/q660-missing-Dockerfile`로 한 번 바꿨다. 새 시험이 해당 행과 토큰을 출력하고 코드 1로 종료했다. 실행 직후 원복했다. |
| 파일에 매칭되지 않는 필터 | `deploy-smoke.yml`의 push 필터에서 `docs/builder.md`를 `docs/q660-missing-*.md`로 한 번 바꿨다. 새 시험이 6행의 `paths:`와 해당 패턴을 출력하고 코드 1로 종료했다. 실행 직후 원복했다. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`가 코드 0으로 종료했다. 1598개 통과, 1개 건너뜀, 29개 예상 실패다. |
| 공식 감사 루트 | `scripts/ci_gate.sh --only roots`에서 공식 S1~S3 루트 3개와 M9 루트가 모두 일치했다. M1 18단계 감사 루트 파일, 공식 S1~S3 핀, 기존 시험의 기대값 변경은 없다. |
| P23 트리 게이트 | `scripts/ci_gate.sh --only p23`에서 트리 불일치로 실패했다. 고정 SHA는 `475774cd866cba4cc6060c06be20cf675dd7d64e`이고 새 시험을 포함한 `gateway` 트리는 `2a0a0968b643a7e3fa984d21457be44e73b299e9`다. P23 핀 줄은 기준과 동일하다. |
| 제품 코드 변이 검사 | 기준 대비 변경 목록을 확인했다. `gateway/gateway` 변경이 없어 `mutlock2.sh` 실행 대상이 없다. |
| 변경 범위와 공백 | 기준 대비 워크플로 차이가 없고 `git diff --check`가 통과했다. |

`q660-workflows-paths-test`에서 보고서 초안은 `4373634`에, 시험과 속성 정의는 `9eb3473af84e8119be2b80c5ea8cdde5ca84579c`에 커밋했다.
