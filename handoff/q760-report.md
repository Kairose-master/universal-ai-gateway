보안 감사 대상

- `scripts/harness_audit_report.py` — 감사 필드 선별, HTML 이스케이프, 출력 파일 덮어쓰기 거부를 확인한다.
- `gateway/tests/test_harness_audit_report.py` — 재현성과 공개 범위 및 종료 코드를 확인한다.
- `security/properties.md` — LIVE-P608과 시험 연결을 확인한다.
- `handoff/harness-audit-report.md` — 실행 방법을 확인한다.
- `handoff/q760-report.md` — 실제 실행 결과, 재현 명령과 게이트 내역을 확인한다.

작업 시작 시 `integration/r21`은 `c3ca77112b3c73e4a6104cef6a1326e24adbe532`이며 `f10a873`을 포함한다. `wt-r21`의 HEAD는 `59f4c0554854aaaf0fa8914bca57aa7d6930f938`이다. 동결일은 2026-12-09다.

## 내보내기 계약

`web/harness/api.py`의 `GET /plaza/api/export`는 HTTP 200과 UTF-8 JSON 첨부 파일 `harness-plaza-run.json`을 반환한다. 최상위 키는 `audit`, `seed`, `state`다. `audit.rows`와 `audit.summary`는 실제 RunStore가 감사 디렉터리에서 읽는다.

`mesh/harness_audit.py`는 체인 순서 번호, 노드, 레코드 순번으로 정렬한 행을 생성한다. 화면의 열 순서는 `n`, `node`, `seq`, `actor`, `op`, `decision`, `reason`, `hash8`, `peer8`이다. `reason`은 기록의 사유 코드다. 두 해시 열에는 8자 접두사가 들어가며 교차 연결이 없는 행의 `peer8`은 null이다.

`summary`는 검증 판정 `ok`, 노드별 루트 앞 16자를 담은 `nodes`, 교차 연결 수 `links`, 행 수 `rows`를 제공한다. 보고서는 이 값을 표시하고 행 순서를 유지한다.

## 실제 RunStore 전체 실행

기존 `web/harness/tests/test_export.py`의 `_run`으로 별도 작업 디렉터리에서 시드 42의 3주인 실행을 두 번 완료했다. 실제 `RunStore`와 `handle`이 openai, anthropic, mcp 어댑터의 연결, 주인별 확인, 내보내기를 처리했다. 두 실행은 18단계를 완료했고 `missing_owner_signature`와 `no_write_down`이 판정 사유에 포함됐다.

| 확인 항목 | 실행 결과 |
| --- | --- |
| 완료 여부 및 체인 판정 | `done=true`, `ok=true` |
| 감사 행과 교차 연결 | 53행, 16개 |
| 내보내기 JSON 바이트 | 두 파일이 일치했다. 각 10,640바이트, SHA-256 `609d2516f145bb86bd90944d5e2bfced2cfeecb004fe5853acbfc892daa9035a` |
| 변환된 HTML 바이트 | 두 파일이 일치했다. 각 9,093바이트, SHA-256 `6c66fd3b9e6c8aa5c59ebff24e9902f33ee647052394a73432e226f44fc6ef2e` |
| HTML의 대소문자 무시 검색 | `<script` 0건, `http` 0건 |

| 노드 | 내보내기의 감사 루트 앞 16자 |
| --- | --- |
| gateway | `sha256:5a2a58010` |
| private-A | `sha256:59f50bcb1` |
| private-B | `sha256:dff166413` |
| private-C | `sha256:f33bd93fc` |
| shared | `sha256:fa06a9254` |

저장소 루트에서 아래 명령으로 재현한다.

```bash
/home/box/gate-venv-t/bin/python - <<'PY'
import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

run = runpy.run_path("web/harness/tests/test_export.py")["_run"]
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    first = run(root / "first")
    second = run(root / "second")
    assert first == second
    export = json.loads(first[1])
    print(export["state"]["done"], len(export["state"]["steps"]))
    print(json.dumps(export["audit"]["summary"], sort_keys=True))
    print(sorted({step["reason_code"] for step in first[2]}))
    print("JSON", len(first[1]), hashlib.sha256(first[1]).hexdigest())

    reports = []
    for index, result in enumerate((first, second)):
        source = root / f"{index}.json"
        output = root / f"{index}.html"
        source.write_bytes(result[1])
        subprocess.run(
            [sys.executable, "scripts/harness_audit_report.py", "--in", source, "--out", output],
            check=True,
        )
        reports.append(output.read_bytes())
    assert reports[0] == reports[1]
    for needle in (b"<script", b"http"):
        count = reports[0].lower().count(needle)
        print(needle.decode(), count)
        assert count == 0
    print("HTML", len(reports[0]), hashlib.sha256(reports[0]).hexdigest())
PY
```

## 수용 시험과 커밋

| 확인 항목 | 결과 |
| --- | --- |
| `cd gateway && python -m pytest tests/test_harness_audit_report.py tests/test_scripts_help.py -q` | 7개 통과. 종료 코드 0 |
| 같은 두 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 함께 `-q -n 4`로 실행 | 통과. 종료 코드 0 |
| `web/harness/tests/test_export.py`, `deploy/tests/test_builder_plaza.py`, `deploy/tests/test_plaza_e2e.py`, `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`를 `-q -n 4`로 실행 | 20개 통과. M1 18단계와 공식 S1~S3 q94 루트 핀 일치 |
| 실제 루프백 빌더의 `GET /plaza/api/export` | demo 표면에서 실행 완료 뒤 HTTP 200, JSON 10,640바이트, 첨부 파일 이름 `harness-plaza-run.json`. mcp 표면에서 HTTP 404 |

감사 HTML 변환과 실제 RunStore 경로에서 계약 모듈 결함은 관찰되지 않아 새 xfail은 0개다. 변경 범위에 `gateway/gateway` 제품 코드가 없어 변이 검사는 필요하지 않다.

브랜치는 `q760-harness-audit-static-report`다.

| 변경 | 커밋 |
| --- | --- |
| q760 감사 보고서 초안 작성 | `e1e5ca49d2e9cb50bd82c79c274f6fb57ac4a827` |
| q760 감사 내보내기 계약 기록 | `356764772d074bba9cd9d38e7ad5609ca513c4cf` |
| 하네스 감사 내보내기를 단일 HTML로 변환 | `a803bfb1e14cd1a656436b1c82ff76bd97a53b21` |
| LIVE-P608 HTML 변환 시험 추가 | `58a1c52c199b469e90ad1d5c50b8620a098cdbad` |
| 노드 루트 오류에서 입력 값을 생략 | `bd795f93a2a6ea200c93d0efb91623d132479e91` |
| LIVE-P608 감사 HTML 보관 속성 정의 | `022243a1c2e26d8d9969a61544255e7d8a2b09e6` |
| 하네스 감사 HTML 보관 방법 기록 | `06c6c340f6efd0488f3d20402b165c0ff8bce110` |
| 도움말의 Usage 표기 적용 | `ce44a24436a00cd4f2d9cfe408d3f5f3abe6ca7a` |
| 실제 RunStore 내보내기와 HTML 재현 결과 기록 | `fc9ee91b09b36265e04b0cd5750dc4de762ec8fa` |

## 전체 pytest 게이트

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`의 첫 실행은 통과 1,645개, 실패 1개, 건너뜀 1개, 기존 xfail 29개로 종료 코드 1을 반환했다. `tests/test_rec_day_check.py::test_live_p554_occupied_port`의 포트 준비 코드가 루프백 19171~19190 범위에서 소켓을 바인딩하지 못해 예외를 냈다. 기준 커밋과 작업 브랜치에서 아래 명령으로 해당 시험을 따로 다시 실행했고 두 번 모두 통과했다.

```bash
cd gateway
DEMO_MODE=1 PYTHONDONTWRITEBYTECODE=1 /home/box/gate-venv-t/bin/python -m pytest tests/test_rec_day_check.py::test_live_p554_occupied_port -q -n 4
```

같은 4개 워커 게이트를 작업 브랜치에서 다시 실행했을 때도 같은 시험의 포트 준비에서 실패했다. 집계는 통과 1,645개, 실패 1개, 건너뜀 1개, 기존 xfail 29개였다. 임시 작업 사본에서 기준 커밋의 전체 게이트를 실행한 결과는 통과 1,619개, 실패 0개, 건너뜀 22개, 기존 xfail 29개였다.

`GATE_JOBS=1`로 다시 실행한 결과는 통과 1,644개, 실패 2개, 건너뜀 1개, 기존 xfail 29개였다. 기존 `test_live_p554_occupied_port`에서 동일한 포트 준비 예외가 발생했다. `test_live_p554_json_items`에서는 포트 19161을 지정한 녹화 당일 점검 명령이 다섯 항목 중 한 항목 실패와 종료 코드 1을 반환했다. 이후 `tests/test_rec_day_check.py`만 `-q -n 4`로 실행한 결과는 4개 통과였다.

수용 시험 기록 커밋은 `85daa7f6321492ad14c69fa23b57fde3d1df9cae`다. 전체 게이트 비교 기록은 `c108b34e9245765de337f9d0d4562137fafa0a88`과 `2aeec7dc85196e4aff7ec8ac4fbcf73ad0fae8f5`에 있다.
