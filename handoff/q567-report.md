보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/memory-split/builder-doc-walkthrough.md` | `docs/builder.md`, `docs/builder-endpoint-runbook.md`, `deploy/BUILDER.md`의 절차 단계마다 명령, 종료 코드, 문서 기대와 관찰이 있는지 본다. 어긋난 값 표의 파일:줄이 그 세 문서와 코드를 가리키는지 본다. 세 문서와 제품 코드는 이 커밋에서 바뀌지 않는다. |
| `handoff/q567-report.md` | 작업 시작 시 기준 SHA, 시험 결과, 변이 검사를 실행하지 않은 이유, 공식 감사 루트를 유지한 근거다. |

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`였다. `feat/r21-multihost`도 그 커밋이었고 `c14071c`를 포함한다. 작업 브랜치는 `q567-builder-doc-walkthrough`다. push하지 않았다. 동결일은 2026-12-09이다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. `python deploy/smoke_local.py`의 종료 코드는 0이고 출력한 S1~S3 감사 루트는 `gateway/scripts/endpoint_watch.py:26-28`과 같다.

재현 확인은 그 스모크 하나다. 시드 42로 시나리오를 반복하고 같은 본문 바이트와 같은 공식 감사 루트를 요구한다. 교차 순서 `S1,S2,S3,S1,S3,S2`도 통과했다.

## 검증

- 절차 실행과 어긋난 값은 `handoff/memory-split/builder-doc-walkthrough.md`에 있다. 리스너는 `127.0.0.1:8772`, 토큰 표는 합성 파일이고, 외부 망은 쓰지 않았다. 띄운 PID만 종료했다.
- `/home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_app.py::test_fixed_demo_interleaved_replays deploy/tests/test_builder_app.py::test_demo_state_reads_do_not_change_runs deploy/tests/test_builder_app.py::test_mcp_sessions_repeat_tool_results -q -n 4`는 3건 통과, 2.42초, 종료 코드 0이다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이다. 수집은 속성 ID 정의 94건, 설계 문서 참조 23건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 GATE_OUT=/tmp/q567-ci scripts/ci_gate.sh --only pytest`는 pytest 1501건 통과, 1건 건너뜀, 29건 기대 실패, 40.72초, 게이트 요약 실패 0, 오류 0, OVERALL PASS다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

변경 커밋은 `45af8c9956fdfa5de3cca21bab2b7404daace34f`이다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
