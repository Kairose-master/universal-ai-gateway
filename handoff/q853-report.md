보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/live.py` | 동일한 제안 요청의 전송 횟수와 공개 사유 코드 집계. HTTP 429·502·503·504 및 시간 초과에서 한 번 더 전송한다. 도구 제출은 사용할 수 있는 제안을 받은 뒤 기존 경로로 진행한다. |
| `web/chat/server.py` | 새 대화의 실제 응답과 예시 전환 응답에 공개 시도 요약을 전달하는 경계. |
| `web/chat/static/app.js` | 말풍선의 시도 횟수, 오류 수, 공용 코드와 고정 설명. 오류가 세 건 이상이면 목록을 접고 요약을 표시한다. |
| `web/chat/tests/test_attempt_summary.py`, `security/properties.md` | LIVE-P699 표시 계약과 회귀 시험 노드. |
| `handoff/q853-report.md` | 기준, 재현 방법, 확인 결과. |

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`였고, `wt-r21` HEAD는 `d21f5484c4df18d24967ac9e50a8ba0ba0eb07ca`였다. `f10a873`은 작업 기준의 조상이다.

초안 커밋은 `09e7402c`, 구현은 `a45fb96b`, LIVE-P699와 시험은 `0ccab24d`다. 최종 보고는 이 문서를 변경한 커밋에 있다.

## 표시와 시험

제안 단계의 시도 횟수를 집계한다. 게이트웨이 판정 뒤의 설명 생성은 별도 단계다. 처음 성공하면 `시도 1회 · 오류 0건`과 `오류 없음`을 표시한다. HTTP 503 뒤 성공하면 `시도 2회 · 오류 1건`과 `http_503`의 짧은 설명을 표시한다. 알 수 없는 사유 값은 `unknown`으로 표시한다. 채팅에서 재시도는 한 번으로 제한하고, 긴 목록의 접기 동작은 세 건의 오류 입력으로 시험했다.

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 2` | 140건 통과. LIVE-P699는 실제 채팅 전송 모듈을 루프백 HTTP 제공자에 연결해 성공과 503 후 성공을 실행했다. 재시도 요청 바이트가 일치했다. |
| 390px 다크 Chromium과 채팅 HTTP 서버 | 새 대화의 말풍선 두 건에서 요약, `http_503`, 목록 접기를 확인했다. 제공자 오류 본문은 화면에 표시되지 않았다. |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py gateway/tests/live/test_official_roots.py -q -n 2` | 속성 정의·참조, M1과 공식 S1~S3 감사 루트 확인을 통과했다. |
| `python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py deploy/tests/test_builder_plaza.py -q -n 2 -rx` | 11건 통과, 기존 strict xfail 1건. 실제 하네스 모듈은 루프백 제공자와 실행했다. |
| 실제 빌더 ASGI에서 `/plaza/`, `/plaza/api/run`, `/plaza/api/state?mode=details`, 연결·진행·확인 호출 | HTML 200, 기본 `replay`, `live_ai` 공개 필드, 환경 설정 없는 `live`의 409, `not_your_confirmation` 및 확인 대기 상태 유지를 확인했다. |
| `bash scripts/harness_plaza_repro.sh`, `python scripts/harness_plaza_pin_check.py` | 동일 시드 결과 JSON 바이트 일치. 주인 2명과 3명 핀이 일치했다. |

Python 시험은 지정 가상 환경에서 순차 실행했다. 전체 게이트와 변이 검사는 실행 대상에서 제외했다. `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.

## 광장 통합 확인 범위

설계 메모와 시연 문서의 13개 항목을 검토했다. 작업 기준에 실제 AI 모드와 채팅 결제 요약이 포함돼 있다. 채팅의 광장 링크와 상태 조회 동작은 기존 채팅 시험을 통과했다. 광장 UI 13건 전체 수정과 외부 OmniRoute 3인 실실행은 이번 커밋의 검증 범위 밖이다. 현재 셸에 OmniRoute 실행 환경이 주입되지 않아 실제 제공자 대신 루프백에서 계약을 확인했다. 재현 감사 핀은 재현 모드에서 확인했다.

광장의 진행 응답 최상위 단계 결과에는 `live_ai_attempts`가 있지만 중첩 `state.steps`와 공개 연출 자료에는 누락된다. 하네스 광장 화면의 공개 조회 경로에 영향을 주며 채팅의 `/api/messages` 경로는 별도로 시도 메타데이터를 제공한다. 기존 결함은 `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts -q -n 2 -rx`로 재현된다. 기존 strict xfail의 단언과 사유를 유지했다.
