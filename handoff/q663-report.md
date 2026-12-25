보안 감사 대상

변경 파일

- `handoff/x402-variants-run.md`
- `handoff/x402-reduction-options-1206.md`
- `handoff/q663-report.md`

감사자가 봐야 할 지점

1. B3-x402, B3-x402-v1, B3-x402-sepolia를 시드 42로 두 번 실행했다. 런마다 감사 루트가 같고 `scripts/scenario_roots.json` 핀과 같다. 앞 16자는 기본 `ef43fa5b12df6e89`, v1·sepolia `9bafb38144f0007f`이다. 전체 값은 `handoff/x402-variants-run.md`에 있다.
2. v1과 sepolia의 결과 JSON은 바이트가 같다. 브라우저 페이지는 기본 런만 연다. 1857바이트, 목록 5항목, 네트워크 `mock:test`, 수취인 `mock-merchant-01`이다. v1과 sepolia의 화면 서버는 종료 코드 2이고 바인드 전에 끝난다.
3. 축소 문서에서 고친 줄은 37·47·52행이다. 대본 v1 장면의 파일 위치를 6~8행에서 14~16행(순서 6~8)으로 바꿨다. 6행은 빈 줄, 7행은 표 머리, 8행은 구분선이다. 장면 수 3은 그대로다. 그 3행의 브라우저 페이지 수는 0이다.
4. 되돌림 절차를 변형별로 적은 줄은 축소 문서에 없다. 순서표 25·26행의 대체 화면은 기본 런 저장 JSON의 재생이고, 선택지 A의 녹화 순서 변화 없음과 맞다. 그 문장은 고치지 않았다.
5. v1·sepolia가 실패하면 브라우저 대체 페이지가 없다. 순서표의 저장 재생은 기본 런 JSON이다. 그 화면의 루트와 수취인은 이 두 런의 기록과 다르다.
6. 제품 코드 `gateway/gateway`, 핀, 시험 기대값, M1 18단계 감사 루트, 공식 S1~S3 핀은 그대로다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다.
7. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 그대로다. 새 시험은 없다. 같은 시드 두 번의 감사 루트 확인은 기존 `scripts/ci_scenario_roots.py` 한 경로다.

기준

작업 사본은 `/workspace/kakao-gateway/wt-q663`, 브랜치는 `q663-x402-variants-run`이다. 부모는 `integration/r21` `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6ad68ed236f487fe52c1823b9ea587c6e5afc7a7`이다. `f10a873`은 이 `integration/r21` 커밋의 조상이다. 동결일은 2026-12-09이다. push하지 않았다.

실행

옵션 값은 `cd gateway && python -m scripts.scenario_b3_copurchase --help`에서 읽었다. `--payment`는 `mock`·`x402`(기본 `mock`), `--x402-version`은 `1`·`2`(기본 `2`), `--x402-network`는 `mock:test`·`eip155:84532`(기본 `mock:test`)이다. HTTP 로그의 호스트는 `127.0.0.1`뿐이고 외부 주소는 0건이다. 기본 화면 서버 PID `2698055`는 확인 뒤 종료했다. 종료 뒤 `kill -0`은 실패했다.

`-m` 벽시계는 기본 1.324초·1.328초, v1 1.357초·1.793초, sepolia 1.289초·1.856초이다. 단계 수는 세 런 모두 12이다. `scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia`는 종료 코드 0, 8.314초, 세 줄 모두 `감사 루트 일치`이다.

시험

| 명령 | 결과 |
| --- | --- |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_sheets_refs.py tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_report_commit_shas.py -q -n 4` | 종료 0. 수집 120건(94+23+2+1) |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q663-run/ci GATE_JOBS=4 scripts/ci_gate.sh --only pytest` | `OVERALL: PASS`. pytest `1597 passed, 0 failed, 1 skipped, 0 errors`, 29 xfailed, 70.31초. 이 실행의 트리는 축소 문서 수정 커밋 `efcc9fd3803afca5d4beb4d52b9d8bd975d6cd87`과 보고서 초안이다. |

커밋

| SHA | 내용 |
| --- | --- |
| `88ac90cbd35155ae266770fcc0561ec9d3d0bd1f` | 보고서 초안 |
| `ca150f61c058da131736a9f3e0e6ba31a35c0e50` | 실행 표 `handoff/x402-variants-run.md` |
| `efcc9fd3803afca5d4beb4d52b9d8bd975d6cd87` | 축소 문서 37·47·52행의 대본 줄 번호 |
| `2bcbbad9c248345021aa0f82dc6197012ce74637` | 보고서 본문. 이 줄을 더한 커밋은 `git log -1 --format=%H`로 확인한다. |
