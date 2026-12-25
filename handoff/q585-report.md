보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/memory-split/walkthrough-triage.md` | clean-clone 결과 표의 README 54행과 builder-doc-walkthrough 어긋난 값 12행이 표에 있는지 본다. 상태 열은 미해결이다. 필요 행의 수정 파일이 후보 1부터 후보 4까지 겹치지 않는지 본다. 이 커밋은 인용한 문서와 제품 코드를 고치지 않는다. |
| `handoff/q585-report.md` | 기준 SHA, 시험 결과, 변이 검사를 실행하지 않은 이유, 공식 감사 루트를 유지한 근거다. |

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6b38ff3de43fb89989846e89a7013145f89cbcc4`이다. `feat/r21-multihost`도 그 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q585`, 브랜치는 `q585-walkthrough-triage`이다. `git -C /workspace/kakao-gateway/wt-int21 worktree add /workspace/kakao-gateway/wt-q585 -b q585-walkthrough-triage feat/r21-multihost`로 만들었다. push하지 않았다. 동결일은 2026-12-09이다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

재현 확인은 `python deploy/smoke_local.py` 하나다. 종료 코드는 0이다. 시드 42로 시나리오를 반복하고 같은 본문 바이트와 같은 공식 감사 루트를 요구한다. 출력은 S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다. 세 값은 `gateway/scripts/endpoint_watch.py:26-29`의 `EXPECTED_V3`와 같다. 교차 순서 `S1,S2,S3,S1,S3,S2`도 통과했다.

`gateway/gateway` 변경이 없어 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 검증

- 분류 표는 `handoff/memory-split/walkthrough-triage.md`에 있다. 어긋남 행 13개는 R1과 B1부터 B12까지다. `969ac2f` 이후 그 행을 고친 커밋은 없다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이다. 수집은 속성 ID 정의 94건, 설계 문서 참조 23건이다.
- `cd /workspace/kakao-gateway/wt-q585 && GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 GATE_OUT=/tmp/q585-ci scripts/ci_gate.sh --only pytest`는 pytest 1503건 통과, 1건 건너뜀, 실패 0, 오류 0, 38초, OVERALL PASS다.

변경 커밋은 `e90061a9b9a8412a5307d5211ca2da6c3f29bf9c`이다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
