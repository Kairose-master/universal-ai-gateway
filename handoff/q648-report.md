보안 감사 대상

- `handoff/x402-decision-inputs-check.md`는 12/6 축소 판단 입력의 명령, 건수, 루트, 포트를 실행 출력과 대조한다. 표는 56행이다.
- `handoff/x402-status-1206.md`와 `handoff/x402-reduction-options-1206.md`는 실행 값과 다른 줄만 고친다.
- 감사자는 기준 커밋, `expected_tree`, x402view 시험 건수, README와 mesh README와 대본의 줄 번호, 대본 바이트, 측정 커밋에 있던 `freeze_check.sh` 도움말 실패를 본다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`이다. 같은 시각의 `integration/r21`도 이 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q648`, 브랜치는 `q648-x402-decision-inputs-run`이다. 동결일은 2026-12-09이다. `f10a873`은 이 커밋의 조상이다.

보고서 작성 시점의 `wt-r21` HEAD는 `999457278dabb89db96491c7f86f48b0e8b5410d`이고, `wt-int21`의 `integration/r21`은 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`이다. 이 작업 사본은 `7a08aa94`에서 갈라진 상태다. `a403576`은 `scripts/freeze_check.sh` 도움말에 `Usage`를 넣는다. 이 브랜치에는 그 커밋이 없다.

속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 그대로다. 새 시험은 없다. 제품 코드 `gateway/gateway`의 변경은 0건이다. `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다. M1 18단계 감사 루트, 공식 S1~S3 핀, `scripts/scenario_roots.json`, 기존 시험 기대값은 그대로다. B3 네 런의 감사 루트는 핀과 같았다.

고친 줄은 상태 3·17·29·33·34·35·39·40·41행과 축소 5·16·17·23·24·35·37·47·52행이다.

- 기준 커밋과 실행 위치는 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`, `/workspace/kakao-gateway/wt-q648`이다. `b2f8c56`은 이 커밋의 조상이다. `6282a0362a9b2b23e5841b12387804359aed6a58`은 `787101640f838e22980512fb78e5495552ef1650`의 조상이다. 그 사이 병합은 q605, q607, q608, q609, q610이다. q606 병합 `506680e`는 `a446cfd`에 있다.
- X402-P5 허용 이름은 `eip155:84532`, `base-sepolia`, `mock:test`이다.
- 상태 명령 1은 시험 32, 통과 31, 건너뜀 1, 실패 0, 오류 0이다. junit 경로는 `/tmp/q648-run/status-junit.xml`과 `/tmp/q648-run/reduction-junit.xml`이다. 축소 확인 명령 1은 `tests=35 failures=0 errors=0 skipped=1`이다.
- `web/x402view/tests`는 `5 passed in 3.95s`이다. 확인 명령 1·2의 합은 40건이고 건너뜀 1건은 명령 1 안에 있다.
- 명령 7은 종료 2, 표준 오류 한 줄, 표준 출력 0바이트이다. 명령 8의 표준 오류는 `usage: server.py [-h] [--port PORT] --result RESULT`와 `server.py: error: 실행 기록, 포트 또는 루프백 바인딩을 확인한다.`이다. 19071과 19072는 바인드 전에 종료 코드 2로 끝났고 남긴 PID는 없다.
- 대본은 데이터 행 8, 접두사 `ef43fa5b`와 `9bafb381`, 바이트 5260이다. v1 장면은 파일 14~16행(순서 6~8)이다.
- `expected_tree`와 `git rev-parse HEAD:gateway`는 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이다.
- `docs/freeze-checklist.md`의 `12개 실행 항목`은 22행(순서 9)이다. 도움말 런은 13개다.
- `README.md`의 해당 줄은 62·68·70행이다. `mesh/README.md`의 x402 문장은 182행이다.

13런 전체 실행은 두 문서의 확인 명령에 없다. 실행한 루트 명령은 B3-x402 계열 3런과 B3를 포함한 4런이다. 도움말 2행의 런 13개와 소스의 시도 2회가 26회를 뒷받침한다.

요구 시험은 `/home/box/gate-venv-t/bin/python -m pytest <대상> -q -n 4`이다.

| 대상 | 결과 |
| --- | --- |
| `web/x402view/tests` | 종료 0. `5 passed in 3.95s` |
| mesh의 x402 관련 시험 | `rg -l x402 mesh/tests` 결과 파일 0건. pytest 대상이 없다 |
| `gateway/tests/test_x402_sheets_refs.py` | 종료 0. `tests=2 failures=0 errors=0 skipped=0`, 1.079초 |
| `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py` | 종료 0. 진행 점 117개 |
| `scripts/ci_gate.sh --only pytest` | 종료 1. `1593 passed, 1 failed, 1 skipped`, 68.80초. 실패는 `gateway/tests/test_scripts_help.py::test_live_p504_scripts_help`. `scripts/freeze_check.sh --help`가 `사용법:`을 출력하고 시험은 `\busage\b`를 찾는다. 이 실패는 측정 커밋에 있던 것이다 |

두 문서에 없는 12/6 사실은 다음이다.

- 선택지 B 뒤에 대본에 남는 장면은 순서 1~5이다. 승인 전, 402 상태 줄, 결제 요약, 감사 루트, 녹화 화면이다. 순서 6~8이 빠진다.
- 선택지 C 뒤에 5분 편집안의 본편에 남는 장면은 M1 65초, A1 45초, A2 35초, A4 30초, B4 30초, 감사 루트 대조 35초이다. 합은 240초이다. 부록에 남는 숫자 초는 M1 15, A1 10, A2 10, A4 5, B4 10이고 합은 50초이다. M9-0~M9-8은 편집 초 기록 없음으로 남는다. 빈 60초의 재배정은 순서표에 없다.
- 이번 실행의 소요이다. x402view pytest는 3.95초이다. 축소 범위 pytest 35건은 상태 pytest 종료 시각 08:20:54부터 08:21:12까지다. 루트 3런은 08:21:20, 루트 4런은 08:21:30에 출력이 닫혔다. 문서 수정 뒤 `ci_gate.sh --only pytest`는 68.80초이고 종료 코드는 1이다.
- 되돌림은 문서만인 이번 변경이면 `git revert`이다. 선택지 B1을 적용한 뒤의 되돌림은 핀 두 키와 `PAYMENT_RUNS` 두 줄을 삭제한 커밋을 `git revert`한다. `gateway/`가 바뀌었으면 `expected_tree`를 그 커밋의 `git rev-parse HEAD:gateway`로 되돌린다. 현재 값은 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이다. B2는 여기에 `gateway/gateway` 되돌림과 `mutlock2.sh`가 더해진다. 선택지 C의 되돌림은 녹화 순서표 커밋의 `git revert`이다. 장면 11(03:06.58–03:24.79)을 이미 다시 찍었다면 순서표와 함께 그 녹화 파일을 이전 판정 문장으로 되돌린다.

## 커밋

대조표와 두 문서 수정을 넣은 커밋은 `120278533d1ac226a8bccdc06b59b460d3effd84`이다. 이 SHA를 보고서에 적는 커밋은 그 다음이다.
