보안 감사 대상

| 변경 파일 | 감사자가 볼 지점 |
| --- | --- |
| `docs/freeze-checklist.md` | 재녹화 감사 루트 대조 명령, 실행 시각, 실측 시간 |
| `handoff/q549-report.md` | 게이트 요약, 장면별 시작 명령 실행 결과, 변경 커밋 |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 출력은 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`였다. `feat/r21-multihost`의 같은 커밋에서 `q549-merge-q533-q539-follow`를 만들었다. 동결일은 2026-12-09다. 속성 ID는 (속성 ID 없음)이다.

| 점검 | 결과 | 명령 출력과 근거 |
| --- | --- | --- |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --skip-mutants` | 종료 0, 게이트 스크립트 수정 불필요 | 요약에 `rerecord \| PASS \| - \| -`와 `OVERALL: PASS`가 나왔다. 2026-12-04 03:17:10~03:18:04 KST에 실행했다. |
| pytest | 통과 | `1487 passed, 1 skipped, 29 xfailed in 42.76s` |
| `scripts/ci_gate.sh --only pytest` | 종료 0 | 같은 파이썬으로 다시 실행했다. `1487 passed, 0 failed, 1 skipped, 0 errors`, `OVERALL: PASS`, 게이트 경과 56초가 나왔다. |
| 공식 S1~S3 q94 루트와 M9 | 통과 | `3/3 match`, `S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match` |
| gitleaks, P23, 공백 | 통과 | `history=0 tree=0` (얕은 복제, 기준 32건), P23 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`, `clean` |
| 점검표의 `scripts/ci_gate.sh --only rerecord` | 통과, 명령 행 추가 | 같은 파이썬으로 2026-12-04 03:17:37 KST에 단독 실행했다. `rerecord PASS (0s)`, `OVERALL: PASS`, `real 0m0.100s`가 나왔다. 스캐너 출력은 비어 있었다. |
| 속성 ID 문서 참조와 M1 18단계 핀 | 통과 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged -q -n 4` 종료 0, `[100%]` |
| 변이 검사 | 불필요 | 기준 대비 `gateway/gateway` 변경 경로가 없다. 게이트는 `mutants \| SKIP`을 출력했다. |

| 장면 | 시작 명령 점검 | 출력 |
| --- | --- | --- |
| 09 메모리 지도 | 시드 42, 실행 ID `m1`로 생성하고 채팅 서버를 띄웠다. | `ok`, 상태 파일과 M1 픽스처 바이트 일치, `/mesh/?step=1`과 `/api/mesh/state`가 HTTP 200, 상태 응답에 `084e23a8e2c7` 포함 |
| 10 나란히 보기 | 09와 같은 서버와 상태 파일로 단계 8, 13, 16, 18을 열었다. | 네 URL 모두 HTTP 200 |
| 11 루프백 비교 | 두 번 실행하고 핀을 대조한 뒤 상태 파일을 비교했다. | 종료 0, `ok=true links=14 errors=[]`, `same` |
| `mesh-term-1.png` | 한 번 실행하고 핀을 대조했다. | 종료 0, `ok=true links=14 errors=[]` |
| `mesh-term-2.png` | term-1 명령을 다시 실행했다. | 종료 0, `ok=true links=14 errors=[]` |
| `mesh-term-3.png` | 11 명령을 다시 실행했다. | 종료 0, `ok=true links=14 errors=[]`, `same` |
| `mesh-compare.png` | 11 명령의 첫 실행과 `verify_audit`까지 실행했다. | 종료 0, `ok=true links=14 errors=[]` |

채팅 서버는 임시 루프백 포트에서 예시 모드로 실행하고 직접 띄운 프로세스만 종료했다. 첫 점검에서 페이지 HTML에 루트 접두사가 있을 것으로 보고 검사했으나 루트는 상태 API에서 확인했다. 다시 실행해 페이지 응답과 상태 API를 확인했다. PNG 네 장의 HTML 경로를 확인했다. 검증 범위는 시작 명령과 응답까지다. 모든 시작 명령이 통과해 `handoff/memory-split/rerecord-shotlist.md`의 명령을 그대로 사용했다.

점검표 변경과 보고서 초안 커밋은 `602c490c2d6d67900ffe4fb17701836d8ecb42c0`이다. 이 SHA와 pytest 단독 실행 결과는 후속 보고서 커밋에 기록했다.
