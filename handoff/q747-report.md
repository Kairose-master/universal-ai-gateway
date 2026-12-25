보안 감사 대상

- `scripts/harness_browser_smoke.py`는 실제 RunStore의 어댑터 꽂기, 주인별 확인, 감사 표시를 브라우저에서 점검한다.
- `gateway/tests/test_harness_browser_smoke.py`와 `security/properties.md`는 LIVE-P595의 실행 조건과 재현성을 점검한다.
- `handoff/q747-report.md`는 실행 결과와 발견 사항을 기록한다.

작업 시작 시 `integration/r21`과 `wt-r21`의 HEAD는 모두 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`이다. 기준 커밋 `f10a873`이 그 이력에 있다.

작업 브랜치는 `q747-harness-browser-smoke`다. 동결일은 2026-12-09다. 추가 속성 ID는 (속성 ID 없음)이다. 이번 시험은 LIVE-P595에 연결한다.

## 브라우저 실행

`wt-r21/handoff/harness-plaza-plan.md`, `web/harness/static/index.html`, `harness.js`, `web/harness/server.py`, `web/harness/api.py`, `deploy/builder_app.py`, `handoff/q719-report.md`를 읽었다. q719는 Chromium에서 로컬 서버의 화면, 자원과 조작을 확인한 결과를 기록했다. 이번 실행은 `/usr/bin/google-chrome`의 헤드리스 Chromium 156.0.8078.47을 사용했다. 파이썬 표준 라이브러리로 DevTools 파이프를 연결했다. Chromium 미설치 경로에서는 명령이 건너뜀 사유와 종료 코드 1을 내고 pytest가 실제 브라우저 시험을 건너뛴다.

서버는 `Server(0, RunStore(...))`로 루프백 빈 포트에서 실행하고 실제 SDK 어댑터 등록을 확인한다. 작업 디렉터리와 브라우저 프로필은 실행마다 분리한다. 기존 Host 검사, API 라우터, 서명·감사 판정을 사용한다. 브라우저 호출은 자체 파이프로 전달한다. 종료 시 서버 스레드를 닫고 실제 실행 객체가 띄운 노드를 정리하며, 브라우저 종료 신호는 이 실행이 띄운 PID에만 보낸다.

```bash
py=/home/box/gate-venv-t/bin/python
"$py" scripts/harness_browser_smoke.py
"$py" scripts/harness_browser_smoke.py --keyboard
"$py" scripts/harness_browser_smoke.py --keyboard --shots /tmp/q747-shots
```

기본 모드는 브라우저의 선택 상자에 값을 적용하고 `change`를 전달한 뒤 CDP 마우스 클릭으로 버튼을 누른다. 키보드 모드는 Tab으로 초점을 찾고 방향키로 선택하며 Enter로 버튼을 누른다. `--shots`를 준 실행에서만 `audit.png`를 저장했으며 PNG 크기는 765×4568이었다. 완료 화면의 감사 행 수, 판정, 교차 연결 수와 표시된 루트를 DOM에서 읽고 API가 낸 루트 접두사를 그대로 함께 출력한다. 감사 표시가 실패하면 관측한 JSON 한 줄을 출력하고 표준 오류에 `감사 표` 단계와 종료 코드 1을 남긴다.

## 시연 순서 확인

| 단계 | 실행에서 관측한 결과 |
| --- | --- |
| H-0 | 실제 빌더 데모 표면에서 `deploy.endpoint_check --surface demo --extra --json` 14개가 통과했다. `/plaza/`와 `/plaza/api/state`는 200이며 초기 상태는 18단계와 `done=false`였다. 허용 목록 밖 Host는 400이었다. MCP 표면 점검 14개가 통과했고 두 광장 경로는 404였다. |
| H-1 | A는 gemini, B는 mcp, C는 openai를 꽂았다. 배지에 각각 `9b32bb3b`, `25b8fbdc`, `b7d80428`이 표시됐다. 두 번째 꽂기까지 실행이 비활성이고 세 번째 꽂은 뒤 실행이 활성화됐다. |
| H-2 | 첫 실행에서 1·2단계가 완료되고 3단계에서 주인 A 확인만 활성화됐다. 첫 확인 직전 공용 저장소의 프로필은 0건이었다. |
| H-3 | 프로필 확인은 A·B·C 순서였다. A의 대기 중에 B 확인을 별도로 실제 API에 요청하자 `not_your_confirmation`을 반환했고 요청 전후 상태 JSON이 같았다. 키보드로도 대기한 주인의 버튼에 도달했다. |
| H-4 | 13단계에서 A·B·C가 순서대로 확인했다. 코어 결과의 `signed_by`는 세 주인을 포함했다. 14단계 공용 조회에 `토요일 오후 3시 모임 제안`이 있었다. |
| H-5 | 15단계는 A·B 확인 뒤 HTTP 403과 `missing_owner_signature`를 기록했다. 감사 표에서 이 사유를 확인했고 공용 저장소 바이트가 같았다. |
| H-6 | 17·18단계는 각각 HTTP 403과 `no_write_down`을 기록했다. 감사 표에 거부 2건이 있었고 두 단계 모두 공용 저장소 바이트가 같았다. |
| H-7 | 18단계가 모두 `done`이었다. 브라우저 감사 표는 49행, 교차 연결 14개, 체인 `fail`, 노드 루트 표시 0개였다. 다섯 노드의 코어 검증은 53행, 교차 연결 16개, `ok=true`였다. 감사 API 행의 필드 목록에서 원문·서명값 필드는 0개였고, 화면·공용 저장소·감사 파일·로그의 합성 개인 원문 일치 건수는 0건이었다. |
| H-8 | `env -u HARNESS_PLAZA_CMD PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh`는 `harness-plaza repro OK`와 종료 코드 0을 냈다. 브라우저 클릭 세 번과 키보드 한 번의 JSON도 각각 일치했다. |

| 실행 | JSON SHA-256 | 종료 코드 |
| --- | --- | --- |
| 클릭 1 | `b77aa909024ddec9d62851d42b01b63191c28e66a9668a3249707a6c5341d1b6` | 1 |
| 클릭 2 | `b77aa909024ddec9d62851d42b01b63191c28e66a9668a3249707a6c5341d1b6` | 1 |
| 클릭 3 | `b77aa909024ddec9d62851d42b01b63191c28e66a9668a3249707a6c5341d1b6` | 1 |
| 키보드 | `b77aa909024ddec9d62851d42b01b63191c28e66a9668a3249707a6c5341d1b6` | 1 |

```json
{"audit_links": 14, "audit_roots": {"gateway": "sha256:5a2a58010", "private-A": "sha256:59f50bcb1", "private-B": "sha256:dff166413", "shared": "sha256:fa06a9254"}, "audit_rows": 49, "chain_verdict": "fail", "displayed_roots": {}}
```

## 결함 재현

1. [감사 자료의 행과 요약](../mesh/harness_audit.py#L55)은 [네 노드 감사 검증](../mesh/verify_audit.py#L16)을 사용한다. 다섯 노드 M9에서 `private-C`의 네 행이 빠지고 `gateway#12: peer_record_hash does not resolve`가 발생한다. 화면의 `fail` 검사 한 곳은 사유를 명시한 `xfail(strict=True)`다.
2. [감사 요약](../mesh/harness_audit.py#L74)은 `sha256:`를 포함한 앞 16자를 전달한다. [화면의 루트 처리](../web/harness/static/harness.js#L89)는 접두사 없는 16진수만 받는다. 실제 응답의 네 루트가 화면에서 모두 빠졌다. 노드 루트 표시 검사 한 곳은 사유를 명시한 `xfail(strict=True)`다.

```bash
py=/home/box/gate-venv-t/bin/python
check_dir=$(mktemp -d /tmp/q747-core.XXXXXX)
"$py" -m mesh.harness_plaza --dir "$check_dir/run" --auto --json > "$check_dir/core.json"
"$py" -m mesh.harness_audit "$check_dir/run" --json
"$py" -m mesh.verify_audit "$check_dir/run"
"$py" scripts/harness_browser_smoke.py
```

위 순서의 종료 코드는 각각 0, 1, 1, 1이다. `core.json` 안에서 다섯 노드 검증 결과를 볼 수 있다. 결함 검사는 다음 명령으로 각각 재현한다.

```bash
cd gateway
/home/box/gate-venv-t/bin/python -m pytest tests/test_harness_browser_smoke.py -k 'chain_verdict or displayed_roots' -q -rx
```

## 접근성

- Chromium 접근성 트리에서 버튼 이름 공백은 0개였다. [주인 열 렌더링](../web/harness/static/harness.js#L171)의 세 `꽂기` 버튼과 세 `어댑터` 선택 상자는 각각 이름이 반복된다. 주인 제목이 있는 영역의 문맥으로 식별할 수 있으며, 버튼 이름만 나열하면 주인을 구분할 수 없다.
- [초점 복원](../web/harness/static/harness.js#L327)은 기다리는 주인의 확인이 바뀔 때 초점을 `처음부터`로 보낸다. Tab으로 다음 활성 확인 버튼과 마지막 `감사 기록 표` 영역에 도달했다.
- 꽂힘, 네 가지 단계 상태, 체인 판정이 모두 텍스트로 표시됐다. 검사한 상태에서 색에만 의존하는 표시는 0개였다.

## 시험과 커밋

| 시험 | 결과 |
| --- | --- |
| `cd gateway && python -m pytest tests/test_harness_browser_smoke.py tests/test_scripts_help.py -q` | 지정 가상환경에서 7개 통과, 기존 제품 결함을 표시한 예상 실패 2개, 종료 0 |
| 위 수용 시험과 문서 속성 시험 두 파일을 `-q -n 4 --dist loadfile -rx`로 실행 | 124개 통과, 예상 실패 2개, 종료 0 |
| 문서 속성 시험 두 파일과 `tests/test_demo_bundle.py::test_m1_recording_roots_repeat` | 118개 통과. 시드 42에서 M1의 18단계와 감사 루트가 기록 핀에 일치했다. |
| `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`, `mesh/tests/test_rules_registry.py`, `web/harness/tests` | 29개 통과 |
| `PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | 공식 S1~S3 q94 핀 3개 일치 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest` | 1,635개 통과, 1개 건너뜀, 예상 실패 31개, 종료 0 |

새 재현 시험은 시드 42에서 클릭 흐름을 두 번 실행해 JSON 바이트와 전체 감사 루트 다섯 개를 비교한다. CLI 출력 키 계약에만 모의 브라우저를 사용한다. 기준 대비 M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값 및 `gateway/gateway` 제품 코드의 변경은 0건이다. 변이 검사는 이 변경에서 필요하지 않다.

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `358068003311604f54187bc9f8989648dda8212a` |
| 브라우저 점검 스크립트 | `be6cbf78fd14bbe52b841df0bbe542fa99f60605` |
| 브라우저 파이프와 서버 정리 | `12190f534aab38535c979fce6ac91f02677c6898` |
| LIVE-P595와 시험 | `d961384048b1ff0e36733b870a7edcd9e19a6ab4` |
| 실행 결과 보고서 본문 | `8524e227ade2b40d2b1ab5c926861bd05e0547e3` |
