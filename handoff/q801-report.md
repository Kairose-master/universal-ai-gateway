보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `sdk/assistant_adapters/live_transport.py` | 오류 분류, 대기 상한, 인증 정보 차단 |
| `mesh/harness_plaza_live.py` | 시도 예산, 모델 전환, 거부 뒤 단계 진행 |
| `gateway/tests/test_plaza_live_retry.py` | 루프백 서버로 실제 전송 경로 검증 |
| `security/properties.md` | LIVE-P648 정의와 시험 연결 |
| `handoff/plaza-live-ai.md` | 운영 환경 변수와 단계 기록 |
| `handoff/q801-report.md` | 기준, 실패 처리, 검증 결과 |

작업 시작 시 `integration/r21`은 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`다. `wt-r21`의 HEAD는 `270ba1599af4b8046b885539b4837a2168cd66c2`다. 시연 스크립트의 UI 문제 13건과 생략·대체 장면, 하네스 통합 설계 메모를 확인했다. q801은 지정된 전송·실행·시험·문서 파일을 다룬다.

| 기존 실패 | 코드 경로와 처리 |
| --- | --- |
| HTTP 5xx, 연결 실패 | 공용 `_exchange`가 0.25초 뒤 한 번 재시도한다. |
| HTTP 429, 기타 4xx | 재시도 없이 `live_ai_unavailable`로 기록한다. |
| 시간 초과 | 공용 재시도 분류에서 제외되어 `live_ai_unavailable`로 기록한다. |
| 도구 이름·인수 불일치 | 변환 결과가 비어 `invalid_ai_proposal`로 기록한다. |
| 모델 전환과 시도 기록 | 단일 모델을 쓰며 단계 JSON에 시도 기록이 없다. |
| 12/4 OmniRoute 스모크 | 제공자 503과 함께 14~18단계가 `live_ai_unavailable`로 기록됐다. |

`handoff/plaza-live-ai-smoke-1204.md`는 `wt-r21`의 HEAD에서 확인했다. 변이 검사는 필요 없다. `gateway/gateway` 제품 코드를 수정하지 않는다.

## 구현과 검증

변경 커밋은 `e70a0f8`(초안), `a3c6ca0`(전송 정책과 단계 JSON), `b7cc695`(LIVE-P648과 시험), `871781f`(운영 문서와 시험 경로), `d2e87af`(대기와 시험 진단), `d2afb00`(연결·시간 초과 시험)이다.

첫 모델은 단계당 최대 세 번 호출한다. 일시 오류가 계속되면 `GATEWAY_LLM_MODELS`의 대체 모델을 순서대로 한 번씩 호출한다. 단계마다 첫 모델로 시작한다. 대기는 1초와 2초를 기본으로 하고 `Retry-After`의 상한은 5초다. 변환 검증과 비일시 오류에서 해당 단계의 전송을 끝낸다. 완료 단계의 `live_ai_attempts`는 총 시도 수와 오류 코드 배열을 담는다. 실제 실행의 단계 기록 경로에서만 필드를 붙인다.

| 실행 항목 | 확인 결과 |
| --- | --- |
| 503 두 번 뒤 성공 | 첫 모델 세 번 호출, 대기 1초·2초에 배율 적용, 오류 두 건 기록 |
| 503 세 번 실패 | 세 번 호출 뒤 `live_ai_unavailable`, 다음 단계 전송 확인 |
| 연결 끊김·시간 초과 | 각각 한 번 재시도하고 정상 응답 처리 |
| 429와 Retry-After | 5초 상한과 배율을 적용한 대기 확인 |
| 401·500 | 한 번 호출 후 거부. 대체 모델 호출 없음 |
| 모델 전환 | 첫 모델 세 번, 첫 대체 모델 한 번 실패, 둘째 대체 모델 한 번 성공 |
| 도구와 인수 불일치 | 각각 한 번 호출 후 `invalid_ai_proposal` |
| 제공자 본문과 인증 정보 | 단계 JSON·캡처 로그·공개 예외에서 부재 확인 |
| 수용 시험 | 요청된 파일 세 개에서 16건 통과 |
| 문서와 통합 모듈 | 속성 정의·참조와 광장 단계기·감사·빌더 라우팅·SDK·하네스 UI 시험 163건 통과 |
| 재현 핀 | 공식 S1~S3 q94 루트와 광장 재현 실행의 핀 일치 |
| M1 18단계 | 같은 입력 두 번의 감사 루트 일치. 기준 작업 사본과 이 브랜치의 시드 42 CLI JSON도 `cmp` 일치 |

M1 비교는 두 작업 사본에서 각각 `/home/box/gate-venv-t/bin/python -m mesh.run_demo --dir DIR --seed 42 --json`으로 실행했다. 두 출력의 SHA-256은 `a5b0a1c34251083961369640eb4e9f37ce4fbc78d77d20bcb9caf91abe84fd94`다.

초기 시험에서 모델 전환 시 길이 0의 대기 호출과 시험의 예상 호출 수가 달랐다. 실제 대기가 있는 경우만 호출하도록 정리했다. 당시 pytest 실패 진단은 일회용 시험 인증 표식을 표시했다. 이후 시험 자료의 표시와 누출 실패 메시지를 제한했다. 실제 OmniRoute 스모크 행은 12/4 기존 실행 기록을 인용했다. 변경 후의 제공자 시험은 로컬 서버로 실행했다.

루프백 빌더 종단 간 시험 `deploy/tests/test_plaza_e2e.py`는 1건 통과했다. 메모리 지도와 채팅 화면 관련 기존 시험 `web/mesh/tests/test_mesh_overhaul.py`, `web/chat/tests/test_demo_polish.py`, `web/chat/tests/test_harness_panel.py`는 8건 통과했다. 시연 UI 13건을 브라우저에서 개별 재검증하거나 UI 파일을 수정하는 작업은 q801의 지정 변경 범위 밖이다.

최종 전체 검사는 `GATE_VENV=/home/box/gate-venv-t bash scripts/ci_gate.sh --only pytest`로 실행했다. 1,740건 통과, 실패·오류 0건, 건너뜀 1건, 기존 xfail 34건으로 게이트를 통과했다. 첫 전체 검사에서 수정 전 대기 호출 시험 한 건이 실패했고, 최종 재실행에서 통과했다. 최종 게이트는 코드와 시험 커밋 `d2afb00`에서 시작했으며, 이후 커밋은 이 보고서만 갱신했다.
