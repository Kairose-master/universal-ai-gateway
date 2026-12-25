보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 확인 지점 |
| --- | --- |
| `sdk/assistant_adapters/live_transport.py`, `sdk/assistant_adapters/plaza_attach.py` | OpenAI 호환 요청, 허용 주소, 리다이렉트 차단, 호출 시 키 조회, 어댑터별 응답 변환 |
| `mesh/harness_plaza_live.py`, `mesh/harness_plaza.py` | 단계별 도구·인수 검증, 잘못된 제안과 선행 작업 누락 거부, 기존 주인 확인·서명 흐름 |
| `web/harness/api.py`, `deploy/builder_app.py` | 실행 모드 선택, 설정 누락 시 409, 상태 상세 조회, 실제 AI의 핀 검증 제외 |
| `web/harness/static/harness.js`, `harness.css`, `index.html` | 단계 이동, 한국어 사유, 공용 메모리, 노드 루트, 심사 안내, 감사 단계 순서 |
| `web/mesh/static/memory_map.js`, `replay.js` | 주인 C 표기와 내용 해시, 철회 사유, 철회 이후 항목 제거 |
| `web/chat/server.py`, `web/chat/static/app.js`, `harness-panel.js`, `verdict.js`, `harness-verdict.css` | 로컬 채팅에서 광장 연결, 릴레이 미설정 시 조회 생략, 결제 대기 카드 |
| `gateway/tests/test_plaza_live_ai.py`, `mesh/tests/test_harness_plaza_live.py`, `security/properties.md` | LIVE-P627과 속성 정의 검사 |
| `scripts/plaza_live_ai_smoke.sh`, `handoff/plaza-live-ai.md`, `handoff/q780-report.md` | 스모크, 운영 방법, 실제 실행과 재현의 검증 범위 |

## 기준과 기존 연결

작업 시작 `integration/r21`은 `8609b2a`다. `f10a873`을 포함한다. `wt-r21` HEAD는 `344f705a07cebe9f242cffe7235921fc64ec7d4f`다.

전송은 `exchange` 규약으로 본문을 교환한다. SDK의 재시도는 연결 실패 및 HTTP 5xx에 적용된다. 채팅의 실제 전송은 HTTPS와 루프백 HTTP를 검증하고 리다이렉트를 차단한다. SDK 광장 연결은 `_create`에서 가짜 응답을 받으며 `propose_for`는 서명 전 모임 의도를 요약한다. 현재 단계기는 연결 기록만 SDK에서 얻고, M9 단계 표에 따라 실제 메시 노드에 고정 인수를 보낸다. 주인 서명은 단계기에서 따로 처리한다. RunStore에는 상태·진행·확인·초기화가 있으며 `/plaza/api/run`은 이번에 추가한다. 핀 검사기는 별도 재현 CLI의 정렬 JSON을 해시한다.

기준에서 `/home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py`를 실행했다. 주인 두 명과 세 명의 핀이 모두 일치했다.

`POST /plaza/api/run`은 빈 본문이나 필드 생략 시 재현으로 시작한다. 재현의 기존 상태 응답 바이트와 새 상태 필드 요구가 함께 있어 `GET /plaza/api/state?mode=details`에서 초기 재현 실행의 상세 상태를 제공한다. 실제 AI 실행은 기본 상태 응답에도 해당 필드와 안내를 싣는다. 화면은 처음부터 상세 상태를 쓴다.

실제 AI 도구 제안에는 단계에 필요한 공개 슬롯과 키만 넣는다. 모델의 도구 이름과 인수를 해당 단계에서 비교한다. 단계 검사를 통과하면 단계기가 기존의 고정된 입력으로 노드 작업을 진행한다. 잘못된 제안과 선행 작업 누락은 단계 기록에서 구분한다. 감사 표에는 노드가 만든 행을 단계와 교차 연결 순으로 배치한다. 같은 단계에서 서로 연결되지 않은 노드 행은 노드 순번으로 표시한다.

## 통합 시연 결과

1440×810 Chromium에서 빌더의 실제 HTTP 라우터와 하네스 광장 모듈을 실행했다. 실제 AI 경로의 응답 서버는 루프백 임시 포트의 OpenAI 호환 시험 서버였다.

| 행 | 실행 | 결과 |
| --- | --- | --- |
| H-0 | `python -m deploy.endpoint_check --base URL --surface demo --extra --plaza` | 18/18 통과 |
| H-1 | 두 모드에서 주인 A·B·C 연결 | 3개 연결 배지 |
| H-2 | 실행 클릭 | 3단계 주인 A 대기, 공용 메모리 0건 |
| H-3 | 대기 중 다른 주인으로 API 확인 후 화면에서 순서대로 확인 | `not_your_confirmation`, 주인별 확인 진행 |
| H-4 | 모임의 주인 A·B·C 확인 | `signed_by`의 세 주인과 공용 모임 문구 확인 |
| H-5 | 서명 누락 단계 완료 | 15단계 거부, `missing_owner_signature` |
| H-6 | 개인 항목 읽기 뒤 공용 쓰기 시도 | 17·18단계 거부, `no_write_down` |
| H-7 | 감사 표와 노드 체인 요약 | 두 모드 각각 53행, 체인 검증 통과, 교차 연결 16 |
| H-8 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK` |

| UI | 확인 |
| --- | --- |
| 1 | 250픽셀 이상 단계 목록과 현재 단계 자동 스크롤 |
| 2–3 | 세 거부 단계의 한국어 배지, 감사 표의 판정과 사유 |
| 4 | 확인 전 공용 메모리 0건, 확인 뒤 공용 프로필과 모임 문구 |
| 5 | 기록이 없는 노드에 ‘기록 없음’ 표시 |
| 6–7 | 주인 표기와 심사 안내 띠 |
| 8 | 단계 열, 노드 순번, 감사 교차 연결의 선행 순서 |
| 9 | 실행한 M9 상태에서 주인 C 표기와 내용 해시 확인 |
| 10–11 | 실행한 M4 4단계 철회 거부 설명과 5단계 공용 항목 1건 → 0건 확인 |
| 12 | 결제 대기 카드에서 금액과 수신처를 펼치지 않고 확인 |
| 13 | 채팅 광장 탭의 실제 하네스 연결과 릴레이 미설정 때 반복 요청 0건 확인 |

고정 단계 표와 `gateway/gateway`의 기준 대비 diff는 0이다. 남의 항목 철회 거부는 M4 재생 화면에서 확인했다. 게이트웨이 변이 검사 대상 제품 파일 diff는 0이므로 변이 검사는 해당 없음으로 판정했다.

## 시험 기록

- 처음 세 모듈 시험, 하네스 API·화면, 데모 빌더, 속성 정의·참조 시험은 같은 실행에서 통과했다.
- M9의 M1 핀 확인, 공식 S1~S3 핀, 채팅 결제 카드와 릴레이 시험은 21개가 통과했다. M1과 공식 시나리오 핀 파일도 기준과 일치했다.
- 실제 채팅 HTTP 경로에는 루프백 모델이 견적과 결제를 제안했다. 기존 게이트웨이는 각각 허용과 확인 대기로 판정했고, Chromium의 결제 카드에 금액과 수신처가 보였다.
- 현재 셸에서 스모크는 실제 키 미설정으로 건너뛰고 0을 반환했다. 래퍼에 셸 명령을 인자로 넣는 호출은 셸 실행 모드가 아니어서 해당 프로세스를 종료했다. 실제 OmniRoute 제공자까지의 스모크 결과는 미확인이다.

초안 SHA는 `dcdff58`이다. 첫 시연 보고 SHA는 `03c5cd73f39367507cbcb03e164b38d02a4b7247`이다. 제품·시험 최종 SHA는 `2e384f78a0d583e94528a5a8cb7210e7fa01f978`이다.

최종 수용 명령은 `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_live_ai.py mesh/tests/test_harness_plaza_live.py mesh/tests/test_harness_plaza.py -q -n 4`다. 7개가 통과했다. 두 주인과 세 주인의 재현 핀은 `scripts/harness_plaza_pin_check.py`에서 모두 일치했다.

최종 `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1715개 통과, 1개 건너뜀, 예상된 실패 34개로 끝났다. 로그는 `/tmp/tmp.DRbwui4m1e/pytest.log`에 있다. 직전 전체 실행에서는 `tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener`가 서명기 종료를 30초 기다리다가 실패했고, `tests/test_rec_day_check.py::test_live_p554_json_items`가 실패했다. 해당 두 노드와 `tests/test_rec_day_check.py::test_live_p554_json_repeat`를 묶어 다시 실행했을 때 3개 모두 통과했다. 기존 기대값을 사용했다.

보고서 보강 SHA는 `61cf329`이다. 전체 CI 결과를 담은 이 커밋이 그 뒤에 이어진다.
