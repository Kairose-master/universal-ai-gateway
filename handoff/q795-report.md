보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 확인 지점 |
| --- | --- |
| `scripts/fake_openai_server.py` | 루프백 임시 포트, 오류 모드 `none` `wrong-tool` `delay` `http-500` `truncated`, 인증 토큰을 응답·표준 오류·표준 출력에 넣지 않음, SIGTERM으로 자기 프로세스 종료 |
| `scripts/plaza_live_rehearsal.sh` | `assistant_mode=live` 요청, 키 값 미출력, 404·409에서 재현 실행으로 진행하지 않음, `--fault` `--real` `--list`, 띄운 PID만 종료, 실제 AI 안내와 재현 모드 핀 제목 분리 |
| `handoff/plaza-live-ai-runbook.md` | `omni-coder` 래퍼 안에서 실행, 환경 변수 이름, 실패별 조치, 재현 모드와 실제 AI의 구분, 녹화 주의 |
| `gateway/tests/test_plaza_live_rehearsal.py` | LIVE-P642 오류 모드 응답, `--list`와 잘못된 옵션의 종료 코드, 출력의 키 미포함, 같은 시드의 응답 바이트 |
| `security/properties.md` | LIVE-P642 정의와 시험 노드 네 개 |
| `handoff/q795-report.md` | 기준 SHA, q780 미병합, 실행 표, 변이 검사 해당 없음 |

`gateway/gateway` diff는 없다. 확인 서명, 주인 확인, `no_write_down`, `not_your_confirmation`은 기존 코드의 값이다. `scripts/harness_plaza_pin.json` diff는 없다. push하지 않았다.

## 기준

작업 사본은 `/workspace/kakao-gateway/wt-q795`, 브랜치 `q795-plaza-live-ai-rehearsal`이다. 분기 기준 `integration/r21`은 `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`이고 `f10a873`의 후손이다.

보고서 초안 시점의 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `eef1b500f8a3f27c30d8375fca43cd6f94166da8`이다. 결과 기록 시점의 같은 명령은 `270ba1599af4b8046b885539b4837a2168cd66c2`이다. 같은 시점의 `integration/r21`은 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`이다. 이 브랜치는 분기 기준에 머문다.

q780 브랜치 `q780-plaza-live-ai-transport`의 HEAD는 `2358aff4fcb420a5606c437b54934bf6ed866101`이다. 이 커밋은 `feat/r21-multihost`의 조상이다. 이 작업 사본의 조상은 아니다. `sdk/assistant_adapters/live_transport.py`, `mesh/harness_plaza_live.py`, `POST /plaza/api/run`은 없다. q780 작업 트리는 읽기만 했다.

`/workspace/kakao-gateway/media/harness-plaza/script.md`의 UI 문제 목록 13건과 바꿔 넣은 장면을 읽었다. 화면 수정은 이 브리프의 파일 범위 밖이다.

## 계약

`POST /plaza/api/run` 본문의 `assistant_mode`는 `replay`가 기본이고 `live`를 받는다. `live`인데 `OMNIROUTE_API_KEY`, `GATEWAY_LLM_BASE_URL`, `GATEWAY_LLM_MODEL`로 구성을 만들지 못하면 HTTP 409와 `{"error":"live ai unavailable"}`이다. 재현 모드로 진행하지 않는다. 상태 JSON에는 `assistant_mode`와 `live_ai: {enabled, model}`이 들어가고 키는 들어가지 않는다. 실제 AI 출력에는 `실제 AI: 재현 보장 없음`을 적고, 재현 모드 핀 문장은 `재현 모드 핀` 제목 아래에만 둔다.

도구 호출은 제안이다. 허용, 확인 대기, 거부는 기존 단계기와 게이트웨이 코드가 판정한다. 틀린 도구 이름은 `invalid_ai_proposal`이고 실행은 다음 단계로 이동한다. 전송 실패는 `live_ai_unavailable`이고 실행은 다음 단계로 이동한다. 선행 단계가 거부되면 `missing_step_prerequisite`다.

환경 변수 이름은 `OMNIROUTE_API_KEY`, `GATEWAY_LLM_BASE_URL`, `GATEWAY_LLM_MODEL`이다. 값은 코드, 로그, 예외, 응답, 보고서, 시험에 쓰지 않는다. `/workspace/omniroute`와 `/workspace/kakao-gateway-secrets`는 읽지 않는다.

## 구현 커밋

| SHA | 내용 |
| --- | --- |
| `d9fedcb1a3d2a585161ed563ec155ddabbd73505` | 보고서 초안과 계약 |
| `5e963a162d4f359e91191d01e8ac406a56805b7a` | `scripts/fake_openai_server.py` |
| `2167792f6268bd2be398710be1f8b25875b4c395` | `scripts/plaza_live_rehearsal.sh` |
| `40edd9e9b2f9b0998950c094a699af33f9b688ca` | `handoff/plaza-live-ai-runbook.md` |
| `3b136b01cbea1868d6475000d5768d36fb3b2ecd` | 시험과 `security/properties.md`의 LIVE-P642 |

## 실행 결과

시각은 2026-12-04 17:11 KST 전후이다. 디렉터리는 `/workspace/kakao-gateway/wt-q795`이다. 인터프리터는 `/home/box/gate-venv-t/bin/python`이다. `OMNIROUTE_API_KEY`, `GATEWAY_LLM_BASE_URL`, `GATEWAY_LLM_MODEL`은 비어 있었다. 값은 출력하지 않았다.

오류 모드 실행과 기본 실행의 공통 값이다. 구간 `실제 AI`. 안내 `실제 AI: 재현 보장 없음`. 하네스 HTTP 404. 하네스 한국어 오류 `요청한 경로가 없다.`. 이번 실행의 단계 진행 `아니오`. 현재 단계 수 18. 허용 0. 확인 대기 0. 거부 0. 응답 키 문자열 0. 감사 키 문자열 0. 감사 출처 `기동 시 초기 상태`. `assistant_mode`는 빈 칸. `live_ai.enabled`는 빈 칸. `live_ai.model`은 `없음`. 표준 오류는 비어 있다.

| 실행 | 종료 | 초 | 관측 HTTP | 복구 HTTP | 한국어 오류 | 단계 사유 문구 | 계약상 단계 계속 | 재현 모드 핀 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 기본 | 0 | 21 | 200 | 빈 칸 | 없음 | 없음 | 예 | `harness-plaza pin OK owners3 owners2` |
| `--fault none` 1회 | 0 | 2 | 200 | 빈 칸 | 없음 | 없음 | 예 | 생략 |
| `--fault none` 2회 | 0 | 3 | 200 | 빈 칸 | 없음 | 없음 | 예 | 생략 |
| `--fault wrong-tool` | 0 | 4 | 200 | 빈 칸 | 실제 AI 제안이 이 단계의 도구 또는 인수와 맞지 않는다 | 실제 AI 제안이 이 단계의 도구 또는 인수와 맞지 않는다 | 예 | 생략 |
| `--fault delay` | 0 | 4 | 시간 초과 | 200 | 요청 시간이 초과됐다. 서버 상태와 전송 계층의 시간 제한 설정을 확인한다. | 실제 AI 응답을 받을 수 없다 | 예 | 생략 |
| `--fault http-500` | 0 | 2 | 500,500 | 빈 칸 | 2회 시도 후 서버 오류가 발생했다(HTTP 500). 서버 상태를 확인한다. | 실제 AI 응답을 받을 수 없다 | 예 | 생략 |
| `--fault truncated` | 0 | 3 | 200 | 빈 칸 | 서버 응답을 JSON으로 읽을 수 없다. 서버 응답 본문의 JSON 형식과 인코딩을 확인한다. | 실제 AI 응답을 받을 수 없다 | 예 | 생략 |

`--fault none` 두 출력은 바이트가 같다. 1회 출력은 직전 실행 출력과도 같다.

| 실행 | 종료 | 초 | 표준 출력 |
| --- | --- | --- | --- |
| `--real` (세 이름 비움) | 0 | 0 | `실제 AI 예행 연습 건너뜀` |
| `--list` | 0 | 0 | `faults:` 다음 `none` `wrong-tool` `delay` `http-500` `truncated` |
| `--no-such` | 2 | 0 | 표준 오류에 Usage와 `MODE: none wrong-tool delay http-500 truncated` |

키 패턴 `sk-`, `Bearer `, `API_KEY=`, `BEGIN CERTIFICATE`, `PRIVATE KEY`는 위 실행의 표준 출력과 표준 오류에서 0건이다.

같은 시드 시험은 가짜 서버 응답 바이트를 비교한다. 이 브랜치에는 `POST /plaza/api/run`이 없어 실제 AI 감사 루트를 재현 대상으로 기록하지 않는다. 시험은 `gateway/tests/test_plaza_live_rehearsal.py::test_live_p642_same_seed_same_response` 하나다.

경로 없음 재현 명령은 `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/plaza_live_rehearsal.sh --fault none`이다. 하네스 HTTP 404, 단계 진행 `아니오`, 허용·확인 대기·거부 0이다. 재현 실행으로 단계를 진행하지 않는다. 가짜 서버 시험은 통과하므로 xfail을 달지 않았다.

| 명령 | 종료 | 결과 | 초 |
| --- | --- | --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_live_rehearsal.py -q -n 4` | 0 | 진행 4칸 100% | 11 |
| 같은 인터프리터로 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4` | 0 | 진행 117칸 100% | 8 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q795-gate bash scripts/ci_gate.sh --only pytest` | 0 | pytest PASS `1717 passed, 0 failed, 1 skipped, 0 errors`. 로그 마지막 줄 `1717 passed, 1 skipped, 34 xfailed in 259.01s`. mutants 단계는 SKIP. OVERALL PASS | 262 |

## 변이 검사

`gateway/gateway` 제품 코드 diff는 없다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당 명령은 `handoff/hr/mutlock2.sh --shards 3`이다.

## 결과 커밋

실행 결과를 적은 커밋은 `f518562469271987b603fcffbafea5a0388754f0`이다.
