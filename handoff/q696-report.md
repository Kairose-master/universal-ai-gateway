보안 감사 대상

변경 파일

- `handoff/x402-decision-packet-1206.md` — 선택지 A, B1, B2, C의 남는 화면, 사라지는 화면, 되돌림, 실측 소요, 위험과 결정 문장 후보.
- `handoff/x402-status-1206.md` — 재실행 값과 다른 줄.
- `handoff/x402-reduction-options-1206.md` — 재실행 값과 다른 줄.
- `handoff/x402-variants-run.md` — 재실행 값과 다른 줄.
- `handoff/q696-report.md` — 이 보고서.

`handoff/x402-decision-inputs-check.md`는 이번 커밋에 없다.

감사자가 봐야 할 지점

1. 작업 사본은 `/workspace/kakao-gateway/wt-q696`, 브랜치는 `q696-x402-decision-packet-refresh`이다. 부모는 작업 시작 때의 `integration/r21` `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다. 초안에 적은 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다. 이 보고서를 쓸 때 같은 명령의 출력은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. `f10a873`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`의 조상이다. 동결일은 2026-12-09이다. 머지 베이스는 부모 커밋과 같다. push하지 않았다.
2. 측정 위치는 이 작업 사본과 `/tmp/q696-run`이다. 시드는 42이고 파이썬은 `/home/box/gate-venv-t/bin/python`이다. 화면 서버는 `127.0.0.1`의 19081·19082·19083·19084와 `--port 0`이다. PID `3547409`(19081)와 확인용 `3557923`(19085)는 종료 뒤 `kill -0`이 실패한다. 19082·19083·19084와 `--port 0`은 바인드 전에 종료 코드 2로 끝났고 남긴 PID는 없다.
3. 패킷 표의 수치는 칸 안의 파일과 행이 출처다. 기본 런 벽시계는 1.365초·1.269초, v1은 1.289초·1.281초, Sepolia는 1.333초·1.837초이다(`handoff/x402-variants-run.md` 31행·32행·33행). 세 런 루트 대조는 종료 0, 7.895초(23행). `/`와 `/index.html`은 5151바이트, `?layout=rec` 두 경로는 5689바이트이고 `+5단계`가 있다(31행). 상태 pytest는 32건 중 통과 31·건너뜀 1(`handoff/x402-status-1206.md` 33행). 화면 pytest는 `10 passed in 4.01s`(35행). 축소 pytest는 35건·건너뜀 1이고 화면 10건과 합쳐 45건이다(`handoff/x402-reduction-options-1206.md` 23행·24행·35행).
4. 이 작업 사본의 `git rev-parse HEAD:gateway`와 `.github/workflows/live-p23.yml` 20행은 `c12e7acf…331cb0`이다. 보고서 작성 때 wt-r21의 gateway 트리는 `8572265f…f8016d`이다. 패킷의 P23 값은 작업 사본의 값이다.
5. q648 대조 `handoff/x402-decision-inputs-check.md` 3행의 측정 커밋은 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`이다. 그 문서에 남은 당시 값은 화면 pytest `5 passed in 3.95s`(27행·45행·74행), `expected_tree` `91bdd6f3…47f8d9`(42행·87행), 시험 40건(48행), 순서표 25·26·27·119행(50행), `mesh/README.md` 182행(54행), `test_p904_same_seed_repeats_the_audit_root` 153행(18행)이다. 이 작업 사본에서 그 함수는 `gateway/tests/test_x402_binding.py` 225행이고, x402 문장은 `mesh/README.md` 190행이다. 허용된 수정은 패킷과 입력 문서 세 개라 대조 문서는 그대로 두었다.
6. 대본 `handoff/memory-split/x402-demo-script.md` 13행은 화면을 1857바이트, 노트 `실행 기록 재생 · 모의 네트워크 mock:test`로 적는다. 순서표 `handoff/memory-split/recording-order-r22-final.md` 27행의 노트도 `모의 네트워크 mock:test`이다. 재실행 노트는 `실행 기록 재생 · 네트워크 mock:test`이다. 대본과 순서표는 이번 수정 범위 밖에 있다.
7. 제품 코드 `gateway/gateway`의 변경은 0건이다. 핀, M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다. 실행은 하지 않았다. `scripts/ci_gate.sh`는 `--only pytest`로 변이 단계를 빼었다. 통합 담당의 실행 경로는 `handoff/hr/mutlock2.sh --shards 3`이다.
8. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`의 변경은 0건이다. 요약 카드 LIVE-P521과 녹화 배치 LIVE-P530은 617행·618행에 있다. 새 시험은 없다. 같은 시드 두 번의 감사 루트 확인은 기존 `scripts/ci_scenario_roots.py` 한 경로다.
9. 입력 문서에서 고친 내용은 기준 SHA, 화면 바이트와 요약 카드, 벽시계, 순서표 행 번호 26·27·28·120, `mesh/README.md` 190행, `expected_tree`, 화면 pytest 문장, 시험 합 45건, 작업 디렉터리, junit 경로, 서버 PID이다. 핀 해시, 단계 수 12, 상태 pytest 32·31·1, 축소 pytest 35·1, 도움말의 옵션 기본값, HTTP 로그 순서는 재실행과 같아서 그 줄을 유지했다.

시험

| 명령 | 결과 |
| --- | --- |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_x402_sheets_refs.py tests/test_report_headers.py tests/test_report_commit_shas.py tests/test_handoff_links_exist.py -q -n 4` | 종료 0. 보고서 본문을 넣기 전의 실행이다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q696-run/ci GATE_JOBS=4 scripts/ci_gate.sh --only pytest` | `OVERALL: PASS`. pytest 로그의 마지막 요약은 `1609 passed, 1 skipped, 29 xfailed in 61.84s`이다. 게이트 표의 값은 `1609 passed, 0 failed, 1 skipped, 0 errors`이다. |

커밋

| SHA | 내용 |
| --- | --- |
| `8fa124332d1c7498ddbf633b416fbf1fa6e42e23` | 보고서 초안 |
| `f479b983c554b7ba9696e12cd859bfff8c204410` | 입력 문서 세 개의 어긋난 줄 |
| `9f2977a6301ad9533a9c7ac6ae58a42cdaaf3b43` | `handoff/x402-decision-packet-1206.md` |
| 보고서 본문 | 이 표를 포함한 커밋은 `git log -1 --format=%H`로 확인한다. |
