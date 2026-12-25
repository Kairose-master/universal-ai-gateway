보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/tests/test_api_robust.py` | 실제 `RunStore`에 비정상 본문과 호출 순서를 넣는 LIVE-P604 시험. 결함 행만 `xfail(strict=True)` |
| `security/properties.md` | LIVE-P604 정의와 시험 노드 |
| `handoff/q756-report.md` | 경로·검증 정리, 실측 표, 재현 명령, 커밋 |

작업 브랜치는 `q756-harness-api-robustness`다. 동결일은 2026-12-09다. 기준 브랜치 `feat/r21-multihost`의 `f10a873`은 작업 시작 시점 `integration/r21`의 조상이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `59f4c0554854aaaf0fa8914bca57aa7d6930f938`이다. 작업 사본의 시작 커밋은 `c3ca77112b3c73e4a6104cef6a1326e24adbe532`다. 설계 메모 `handoff/harness-plaza-plan.md` §1–§6을 읽었다. 계약 모듈은 이 커밋에 있으므로 실제 `web.harness.api.handle`과 `RunStore`로 측정한다. `gateway/gateway`와 `web/harness/api.py`는 수정하지 않는다. 제품 코드 변경이 없으므로 변이 검사는 필요하지 않다. 변이 단계는 실행하지 않았다.

추가 속성 ID는 (속성 ID 없음)이다. 이번 시험은 LIVE-P604에 연결한다.

## 경로와 입력 검증

`handle(method, path, body, store)`는 표준 라이브러리만 사용한다. 등록 경로는 다음이다.

| 경로 | 메서드 | 필드 |
| --- | --- | --- |
| `/plaza/` | GET | 없음 |
| `/plaza/static/<파일>` | GET | 없음 |
| `/plaza/api/state` | GET | 없음 |
| `/plaza/api/attach` | POST | `owner`, `adapter` 문자열 |
| `/plaza/api/advance` | POST | 없음 |
| `/plaza/api/confirm` | POST | `owner` 문자열 |
| `/plaza/api/audit` | GET | 없음 |
| `/plaza/api/export` | GET | 없음 |
| `/plaza/api/reset` | POST | 없음. 본문에 `owners`가 있으면 정수 2 또는 3 |

처리 순서는 고정이다.

1. 본문 길이가 4096바이트를 넘으면 413 `body_too_large`다.
2. `urlsplit`으로 스킴과 네트워크 위치를 거절하고, 경로를 `unquote(..., errors="strict")`로 푼다. `ValueError`는 404 `not_found`다. `UnicodeDecodeError`는 `ValueError`의 하위 클래스라 이 분기에서 잡힌다.
3. 등록 경로, `/plaza/`, `/plaza/static/` 접두사가 아니면 404 `not_found`다.
4. 메서드가 그 경로의 허용 값과 다르면 405 `method_not_allowed`와 `Allow`다.
5. 본문이 있거나 필수 필드가 있으면 UTF-8 JSON 객체를 요구한다. 배열·스칼라·깨진 JSON·필수 필드의 비문자 타입은 400 `invalid_json`이다. `NaN`과 `Infinity`는 거절한다.
6. 정적 파일은 지정 디렉터리 안의 일반 파일만 읽는다. 없으면 404이고, 화면 파일이 없으면 고정 HTML을 준다.
7. `attach`와 `confirm`의 `ValueError`는 400 `invalid_input`이다. 그 밖의 연산 예외는 이 함수 밖으로 나간다.
8. 성공 결과는 200이다.

오류 본문은 `{"error":"<코드>"}`를 키 정렬, `separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False`로 인코딩한 바이트다. 공통 헤더는 `Content-Type`, `Content-Length`, `Cache-Control: no-store`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`다.

`RunStore(workdir)`는 시드 42, 주인 수 3으로 `HarnessPlazaRun`을 만든다. `attach`는 세 주인 모드에서 미등록 주인이면 `ValueError`를 내고, 미등록 어댑터는 `plaza_attach.attach_record`의 `ValueError`를 그대로 전달한다. 대입 전에 예외가 나면 `attached`는 유지된다. `advance`는 전원 연결 전이나 닫힌 실행에서 `blocked`를 반환하고, 단계가 끝나면 빈 단계 목록을 반환한다. 실행 중 예외는 실행을 닫은 뒤 다시 던진다. `confirm`은 대기 주인이 아니면 `not_your_confirmation`을 반환하고 상태를 유지한다. 세 주인 모드의 미등록 주인 확인도 같은 사유다.

## 기존 시험

| 시험 | 확인 내용 | 저장소 |
| --- | --- | --- |
| `test_live_p573_routes_and_reproducibility` | 화면, 정적 파일, 여섯 API의 200과 정렬 JSON. 같은 순서의 응답 바이트가 같다 | `MockStore` |
| `test_live_p573_validation` | 빈 `attach` 본문, `{`, 숫자 `owner`, `NaN`, 비UTF-8 `reset`, 없는 경로, `%2e%2e`, 405, 4097바이트 413, 4096바이트 경계. 호출 뒤 `state`가 같다 | `MockStore` |
| `test_live_p573_http_boundary` | 루프백, Host 400, PATCH 405, 길이 413·400 | `MockStore` |
| `test_live_p573_check_exit_codes` | `--check` 종료 코드와 출력 한 줄 | `MockStore` |
| `test_live_p573_run_store_delegation` | `advance`의 `no_write_down`, `confirm`의 `not_your_confirmation`, 감사 행, `reset` | 주입한 계약 객체 |
| `test_live_p592_*` | 내보내기 계약, 405, 실제 실행 두 번의 바이트 | `MockStore`와 실제 `RunStore` |
| `test_live_p593_reset_owners` | `owners` 타입 400, 2·3 초기화, 빈 본문 초기화 | 실제 `RunStore` |

기존 시험의 기대값은 유지한다. 이번 시험은 위 표가 비워 둔 실제 `RunStore`의 비정상 입력과 호출 순서를 본다.

## 실측

측정은 임시 디렉터리의 `RunStore`에 `handle`을 직접 호출했다. 각 거부 입력은 시작 상태에서 호출했다. `state()` 변화는 공개 `state()` 동등이다. 오류 본문에서 요청 경로, `\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}`, `Traceback`, `File "`, `/tmp/`, `/workspace/`를 찾았고 아래 표의 행에서는 0건이었다. 1MB 초과 본문은 1,048,577바이트다.

| 입력 | 호출 | 상태 | 오류 코드 | state() | 예외 |
| --- | --- | ---: | --- | --- | --- |
| 빈 본문 | POST `/plaza/api/attach` | 400 | `invalid_json` | 유지 | 없음 |
| 빈 본문 | POST `/plaza/api/confirm` | 400 | `invalid_json` | 유지 | 없음 |
| 빈 본문 | POST `/plaza/api/advance` | 200 | `blocked` | 유지 | 없음 |
| 빈 본문 | POST `/plaza/api/reset` | 200 | 없음 | 공개 상태 동일, 세대 0→1 | 없음 |
| 빈 본문 | GET `/plaza/api/state` | 200 | 없음 | 유지 | 없음 |
| JSON이 아닌 본문 `not-json` | POST `/plaza/api/attach` | 400 | `invalid_json` | 유지 | 없음 |
| JSON이 아닌 본문 `{` | POST `/plaza/api/confirm` | 400 | `invalid_json` | 유지 | 없음 |
| JSON이 아닌 본문 `not-json` | POST `/plaza/api/advance` | 400 | `invalid_json` | 유지 | 없음 |
| JSON이 아닌 본문 `0xff` | POST `/plaza/api/reset` | 400 | `invalid_json` | 유지 | 없음 |
| 최상위 배열 | POST attach, confirm, advance, reset | 400 | `invalid_json` | 유지 | 없음 |
| 최상위 `null`, 문자열, `true` | POST `/plaza/api/attach` | 400 | `invalid_json` | 유지 | 없음 |
| 미등록 주인 `owner-Z` | POST `/plaza/api/attach` | 400 | `invalid_input` | 유지 | 없음 |
| 미등록 주인 `Owner-A`, 빈 문자열 | POST `/plaza/api/attach` | 400 | `invalid_input` | 유지 | 없음 |
| 미등록 주인 `owner-Z` | POST `/plaza/api/confirm` | 200 | `not_your_confirmation` | 유지 | 없음 |
| 미등록 어댑터 `mock`, `OpenAI`, 빈 문자열 | POST `/plaza/api/attach` | 400 | `invalid_input` | 유지 | 없음 |
| 같은 주인 두 번, 같은 어댑터 `openai` | POST `/plaza/api/attach` | 200 | 없음 | 두 번째 호출은 유지 | 없음 |
| 같은 주인 두 번, 어댑터를 `anthropic`으로 변경 | POST `/plaza/api/attach` | 200 | 없음 | 그 주인 기록만 교체 | 없음 |
| 같은 확인 두 번 | 세 주인 연결 후 첫 advance, `owner-A` confirm 두 번 | 200, 200 | 첫 호출 없음, 둘째 `not_your_confirmation` | 둘째 호출은 유지 | 없음 |
| 끝난 실행에서 advance | 18단계 완료 후 POST `/plaza/api/advance` | 200 | 없음. `ok` true, `status` `done`, `steps` `[]` | 유지 | 없음 |
| 끝난 실행에서 confirm | POST `/plaza/api/confirm` `owner-A` | 200 | `not_your_confirmation` | 유지 | 없음 |
| 실행 전 confirm | POST `/plaza/api/confirm` `owner-A` | 200 | `not_your_confirmation` | 유지 | 없음 |
| 실행 전 advance | POST `/plaza/api/advance` | 200 | `blocked` | 유지 | 없음 |
| 본문 1,048,577바이트 | POST attach, POST advance, GET state | 413 | `body_too_large` | 유지 | 없음 |
| 끝 슬래시 `/plaza/api/state/`, `/plaza/api/attach/`, `/plaza`, `/plaza/api//state` | 해당 메서드 | 404 | `not_found` | 유지 | 없음 |
| 대소문자 `/PLAZA/api/state`, `/plaza/API/state`, `/plaza/api/Attach`, `/Plaza/` | 해당 메서드 | 404 | `not_found` | 유지 | 없음 |
| PUT state, DELETE attach, PATCH advance, GET attach, POST state, HEAD `/plaza/`, OPTIONS audit, TRACE confirm | 각 메서드 | 405 | `method_not_allowed` | 유지 | 없음 |
| 소문자 `post` advance, `get` state | 각 메서드 | 405 | `method_not_allowed` | 유지 | 없음 |
| 본문 str `not-json` | POST `/plaza/api/attach` | 응답 없음 | 없음 | 유지 | `AttributeError` |
| 본문 None | POST `/plaza/api/attach` | 응답 없음 | 없음 | 유지 | `TypeError` |

405의 `Allow`는 state·`/plaza/`·audit가 `GET`, attach·advance·confirm이 `POST`다. 4xx 본문 바이트 수는 `invalid_json` 24, `invalid_input` 25, `not_found` 21, `method_not_allowed` 30, `body_too_large` 26이다. `not_your_confirmation` 본문은 45바이트다.

`RunStore`를 직접 호출하면 미등록 주인은 `ValueError: 등록되지 않은 주인이다.`, 미등록 어댑터는 `ValueError: 광장에 연결할 수 없는 어댑터다.`이고 `state()`는 유지된다. `handle`은 그 `ValueError`를 400 `invalid_input`으로 감싼다. 실행 전 `confirm`과 `advance`는 `handle`과 같은 사전을 반환한다.

시드 42의 같은 거부 순서를 두 저장소에서 실행하면 응답 바이트와 `GET /plaza/api/audit` 요약의 `nodes`가 같다. 이 순서는 노드를 기동하지 않는다. 끝난 실행의 감사 요약은 `ok` true, 행 53, 노드 `gateway`, `private-A`, `private-B`, `private-C`, `shared`였다. 감사 루트 원문은 이 보고서에 적지 않는다.

인접 입력도 예외 없이 처리됐다. 공백 본문과 `{"x":NaN}`, 깊이 900인 배열은 400 `invalid_json`이다. `%ff`와 `%80` 경로는 404다. 스킴과 `//host` 경로는 404다. `GET /plaza/api/state?x=1`은 쿼리를 제외한 뒤 200이다. `path`가 `None`이면 404, 메서드가 `None`이면 405 `Allow: GET`, `path`가 bytes이면 `urlsplit`이 받아 state 조회가 200이다. 이 인접 입력은 상태 키를 깨지 않았다.

## 결함

지정한 바이트 본문, 경로 변형, 메서드, 호출 순서에서는 `handle` 밖으로 예외가 나오지 않았고 `state()` 키가 유지됐다. 본문 타입이 계약의 `bytes`가 아니면 예외가 호출자에게 전달된다. HTTP 서버는 `rfile.read`의 bytes만 `handle`에 넘기므로 소켓 입력으로는 아래 두 경로에 들어가지 않는다. 제품 코드는 고치지 않는다.

1. 본문이 `str`이면 `web/harness/api.py` 82행 `body.decode`에서 `AttributeError`가 난다. 재현:

```bash
cd /workspace/kakao-gateway/wt-q756
PYTHONPATH=. /home/box/gate-venv-t/bin/python -c '
from pathlib import Path
from tempfile import TemporaryDirectory
from web.harness.api import RunStore, handle
with TemporaryDirectory() as directory:
    store = RunStore(Path(directory))
    try:
        handle("POST", "/plaza/api/attach", "not-json", store)
    finally:
        store._run.close()
'
```

2. 본문이 `None`이면 `web/harness/api.py` 60행 `len(body)`에서 `TypeError`가 난다. 재현은 위 명령의 본문을 `None`으로 바꾼 호출이다.

두 결함은 `test_live_p604_str_body_contained`, `test_live_p604_none_body_contained`에 `xfail(strict=True)`로 표시한다. 사유는 각각 AttributeError와 TypeError가 호출자에게 전달된다는 문장이다.

## 시험

`web/harness/tests/test_api_robust.py`가 위 표의 각 행을 확인한다. 오류 응답과 200 업무 거부 본문에 요청 경로, 시각, 스택 추적이 없는지도 확인한다. 같은 시드의 거부 순서를 두 번 돌려 응답 바이트와 감사 요약 노드가 같은 시험은 `test_live_p604_same_seed_audit_root` 하나다. 정의는 `security/properties.md`의 LIVE-P604다.

실행 결과:

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_api_robust.py -q -n 4` | 49 passed, 2 xfailed, 종료 0 |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4` | 84 passed, 3 xfailed, 종료 0 |
| 속성 표·참조·보고서 머리 시험 여섯 파일 | 종료 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest` | 재실행 1640 passed, 0 failed, 1 skipped, 종료 0 |

`web/harness`의 xfail 3건 가운데 2건은 위 결함이고, 1건은 기존 `test_reset_owners.py`의 화면 실행 버튼 xfail이다. 첫 `ci_gate.sh --only pytest`는 1639 passed, 1 failed, 1 skipped, 종료 1이었다. 실패는 `gateway/tests/test_rec_day_check.py::test_live_p554_occupied_port`이며, 19171–19191이 모두 점유된 상태에서 `RuntimeError: 점검에 쓸 빈 포트를 열지 못했다`가 났다. 같은 시험의 단독 실행은 종료 0이었다. 기대값 변경은 없다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값, `mesh/rules`의 변경은 0건이다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `35c6ab455ed98e5dac6e8f41e1c15c2d4969e408` |
| LIVE-P604 시험과 속성 정의 | `1ca3db9ca088d944087718dc57e432e81a33265e` |
| 실측 표와 시험 결과 | `9799e0dd5ad41d1de3a3cb3299cff322ab410deb` |
| 실측 커밋 SHA 기록 | `4a06722e5bb45850fdd1c4a38e5eb9dff6c8e29c` |
