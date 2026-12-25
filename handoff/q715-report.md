보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `sdk/assistant_adapters/base.py`, `sdk/assistant_adapters/transport.py` | 시간 제한 전달, 재시도 분류와 대기, 소진 오류의 정보 노출 |
| `sdk/assistant_adapters/openai_adapter.py`, `sdk/assistant_adapters/anthropic_adapter.py`, `sdk/assistant_adapters/gemini_adapter.py` | 공통 전송 경로와 모델별 기존 오류 문구 |
| `sdk/assistant_adapters/__init__.py` | 공개 오류 클래스와 시간 제한 전송 계약 |
| `sdk/tests/test_retry_policy.py` | 루프백 시도 횟수와 결과 |
| `security/properties.md` | LIVE-P556 정의와 시험 노드 |
| `handoff/sdk-retry-policy.md` | 설정과 오류 처리 |
| `handoff/q715-report.md` | 기준과 실행 증거 |

작업 시작 시 `integration/r21` 및 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`다. 이 커밋은 `f10a873`을 포함한다.

## 변경 전 전송과 오류

| 경로 | 시간 제한 | 재시도 | 오류 |
| --- | --- | --- | --- |
| OpenAI, Anthropic, Gemini의 `run` | 주입된 `Transport.exchange(request)` 구현이 결정한다. SDK 설정은 없다. | SDK는 한 번 호출한다. | HTTP 401, 시간 초과, 연결 실패, JSON·인코딩 오류를 고정 문구의 `RuntimeError`로 변환한다. 기타 상태와 예외는 모델별 기본 문구를 사용한다. 원본 예외는 연결하지 않는다. |
| `BaseAdapter.run`과 MCP의 상속 경로 | 주입 전송이 결정한다. | SDK는 한 번 호출한다. | 전송 예외가 그대로 전파된다. 전송 미설정 시 `RuntimeError`다. |
| `FakeTransport`와 `LiveGatewayPort` | 각각 메모리 복사와 인프로세스 게이트웨이 호출이다. | SDK 재시도가 없다. | 후자는 게이트웨이의 `AuthenticationError`와 판정 계약을 따른다. |
| 웹훅 수신, 어댑터 등록, API 키 환경 변수 조회 | 전송 설정을 적용하는 경로가 아니다. | 해당 없음 | 웹훅은 `WebhookVerificationError`와 `WebhookPayloadError`를 사용한다. 레지스트리는 `UnknownAdapterError`와 `DuplicateAdapterError`를 사용한다. 키 환경 변수가 비어 있으면 `RuntimeError`다. |

클라이언트 전송·변환 코드와 기존 `sdk/tests` 전체를 읽었다. 기존 전송 오류 시험은 루프백 전송 대역에서 0.5초 제한을 직접 적용한다. 토큰 비기록, 어댑터 계약, 모듈과 예제 계약은 기존 시험에서 확인한다.

## 루프백 실측

`sdk`에서 `python -m pytest tests/test_retry_policy.py -q -s`를 실행했다. OpenAI·Anthropic·Gemini 어댑터에 같은 응답 순서를 반복 적용했다. 표의 값은 세 어댑터에서 모두 같았다. 연결 거부는 포트를 확보하고 수신 대기를 시작하지 않은 소켓을 사용했다. 느린 응답은 서버가 요청을 받은 뒤 클라이언트의 0.25초 전송 제한까지 응답을 보류하는 방식으로 재현했다. 주입한 대기 함수는 초 인자만 기록했다.

| 입력 | 1차 시도와 결과 | 2차 시도와 결과 | 양쪽 대기 인자(초) | 일치 |
| --- | --- | --- | --- | --- |
| 연결 거부 | 3회, `RetryExhaustedError`, 연결 실패 | 3회, 같은 오류 | 0.25, 0.5 | 예 |
| 503 → 200 | 2회, 성공, 도구 응답 `[]` | 2회, 성공, 도구 응답 `[]` | 0.25 | 예 |
| 500 → 502 → 503 | 3회, `RetryExhaustedError`, 마지막 상태 503 | 3회, 같은 오류와 상태 | 0.25, 0.5 | 예 |
| 401 | 1회, `RuntimeError`, 인증 거부 | 1회, 같은 오류 | 호출 0회 | 예 |
| 느린 응답 | 1회, `RuntimeError`, 시간 초과 | 1회, 같은 오류 | 호출 0회 | 예 |

오류 응답의 상태 문구와 본문에는 합성 키를 넣었다. 시험은 예외 문자열 표현과 traceback에 키 값이 없고, 원본 예외의 연결이 없음을 확인했다. 기본 설정 시험은 키워드 인자를 받지 않는 전송에서 503이 한 번만 반환되고 기존 모델별 오류 문구가 유지됨을 확인했다.

## 정책 선택과 검증 범위

느린 응답에 대한 시간 초과는 추가 전송 없이 처리한다. 시간 제한은 주입된 전송이 적용한다. 소진 오류에는 마지막 HTTP 상태 또는 연결 실패 원인을 남긴다. SDK 전송의 루프백 재실행은 감사 이벤트를 생성하지 않는다. M1 18단계 감사 루트, 공식 S1–S3 핀과 기존 시험 기대값 파일에는 변경이 없다.

변이 검사 필요 없음. 변경은 SDK와 문서 및 SDK 시험에 있으며 `gateway/gateway` 제품 코드 변경은 없다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `47423600ebeb399e0d9dee85317eb69328039f84` |
| 기존 동작 조사 | `795e46ac8483d034587ec6cf1530b4bd1024850c` |
| SDK 구현 | `3abee8eda39829add99ee4c3b9984b4c3093b967` |
| 시험과 LIVE-P556 | `13e3960e6af773d2c2b78ee0ffe26175a4c90cb5` |
| SDK 사용 문서 | `ba1cf45bd35d4fbc433aedef6989c0a7fc9ab892` |

## 시험 결과

- SDK 디렉터리에서 `PATH=/home/box/gate-venv-t/bin:$PATH PYTHONPATH=.. python -m pytest tests -q`가 종료 코드 0으로 통과했다. 저장소 루트를 경로에 추가하지 않으면 기존 `tests/test_gemini_example.py`의 `sdk.examples` 임포트가 수집 단계에서 실패한다. 작업 시작 기준 `6e4bccb`에서도 같은 수집 오류를 재현했다.
- 지정 가상환경의 `-q -n 4` 실행으로 SDK 전체와 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`가 통과했다.
- `test_live_p325_m1_twice_matches_pin`, `test_live_p339_m1_and_s_pins_unchanged`, `test_s1_p19_q94_roots_unchanged_by_c16`가 통과했다. 기존 시험으로 M1을 시드 42로 두 번 실행해 같은 루트를 확인했고, 공식 S1–S3 실행 루트와 q94 핀도 일치했다.
- 구현과 실측을 담은 보고서 커밋은 `e1fd39b0a60b4039ef1563f9b89f2b9a5f51b12f`이다.
- SDK와 감사 루트 검증을 기록한 커밋은 `5395cd5cea995439524eeb5fa5c672cefa901981`이다.
- `scripts/ci_gate.sh --only pytest`는 PASS다. 1611건 통과, 1건 건너뜀, 실패와 오류 0건이다.
