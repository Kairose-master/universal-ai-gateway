보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/memory-split/rerecord-shotlist.md` | 재녹화 장면 09, 10, 11과 PNG 네 장의 시작 상태 파일, 저장소 루트 명령, 화면 접두사, 자막 문장, 길이를 한 표에 둔다. 접두사는 각 시작 명령을 한 번 실행해 화면에서 읽은 값이다. 지도 카드는 12자 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`이다. 터미널과 비교표의 앞 8자는 gateway `38b467e1`, shared `b9f0cec9`, private-A `084e23a8`, private-B `2e6bdeba`다. 생성한 `mesh-run.json`은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다. 채팅 서버 PID 1460415와 1461870만 종료했다. 대본, 자막, PNG, 코드, 시험은 그대로다. |
| `handoff/q533-report.md` | 이 보고서다. |

기준은 작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` = `a7c24fa4e024c438f91a59334acb2e8505cf83e5`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q533`, 브랜치는 `q533-rerecord-shotlist`이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드로 두 번 돌린 장면 11의 감사 루트는 서로 같았고, 그 재현 시험은 기존 `gateway/tests/test_doc_roots_are_pinned.py`의 LIVE-P270 한 건이 맡는다. 시나리오 시험을 새로 두지 않았다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 기준 커밋 그대로다. 이번 `run_demo`의 `mesh-run.json`은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4`는 종료 코드 0이다. 수집은 속성 ID 정의 91건, 설계 문서 참조 23건, 문서 핀 1건으로 115건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q533-ci scripts/ci_gate.sh --only pytest`는 1478건 통과, 1건 건너뜀, 29건 기대 실패, pytest 32.38초, 게이트 요약 33초, OVERALL PASS다. 로그는 `/tmp/q533-ci`다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

변경 커밋은 `11465b36629bb6fe8bda38f3ce480c0f60537098`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
