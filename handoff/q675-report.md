보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `sdk/assistant_adapters/transport.py` | 예외 유형과 HTTP 상태 코드로 실패를 분류한다. 고정 문구를 쓰고 원본 예외를 체인에서 제외한다. |
| `sdk/assistant_adapters/openai_adapter.py`, `sdk/assistant_adapters/anthropic_adapter.py`, `sdk/assistant_adapters/gemini_adapter.py` | 각 `run()`에서 공통 전송 경로를 사용한다. 기존 일반 오류 문구를 유지한다. |
| `sdk/tests/test_transport_errors.py` | 세 어댑터에서 네 실패를 두 번씩 유발하고 예외 클래스, 원인, 조치, 메시지 일치, 토큰과 원본 예외 체인의 비노출을 확인한다. |
| `security/properties.md` | LIVE-P526을 정의하고 시험 노드를 연결한다. |
| `sdk/README.md`, `handoff/q675-report.md` | 실패별 조치와 재현 결과를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 모두 `5b03e78718635c438800cd586cceb6ba482e3154`였다. 이 커밋은 `f10a873`을 포함한다.

## 로컬 재현

SDK는 호스트가 주입한 전송 객체를 사용한다. 표준 라이브러리의 `urllib`과 `json`을 쓰는 전송 객체를 세 어댑터의 `run()`에 넣었다. 루프백의 19675~19686번 포트에서 소켓을 열어 수신 대기 전 상태, HTTP 401, 응답을 보내지 않는 연결, 잘못된 JSON을 담은 HTTP 200을 만들었다. 각 기준·수정 버전에서 어댑터별로 각 실패를 두 번 실행했다. 전후의 예외 클래스는 모두 `RuntimeError`였으며 버전별 두 번의 메시지는 일치했다.

| 실패 | 수정 전 OpenAI | 수정 전 Anthropic | 수정 전 Gemini | 수정 후 세 어댑터 |
| --- | --- | --- | --- | --- |
| 연결 거부 | `OpenAI transport exchange failed` | `Anthropic Messages transport failed` | `Gemini generateContent transport failed` | 서버 연결에 실패했다. 서버 주소와 포트가 맞고 서버가 실행 중인지 확인한다. |
| HTTP 401 | `OpenAI transport exchange failed` | `Anthropic Messages transport failed` | `Gemini generateContent transport failed` | 서버가 인증을 거부했다(HTTP 401). 연결 토큰 설정과 서버의 토큰 표 경로를 확인한다. |
| 시간 초과 | `OpenAI transport exchange failed` | `Anthropic Messages transport failed` | `Gemini generateContent transport failed` | 요청 시간이 초과됐다. 서버 상태와 전송 계층의 시간 제한 설정을 확인한다. |
| 잘못된 JSON | `OpenAI transport exchange failed` | `Anthropic Messages transport failed` | `Gemini generateContent transport failed` | 서버 응답을 JSON으로 읽을 수 없다. 서버 응답 본문의 JSON 형식과 인코딩을 확인한다. |

분류 범위는 표준 라이브러리 전송 및 디코딩 예외다. 호스트가 그 밖의 전송 예외를 내면 어댑터별 기존 일반 메시지를 사용한다. 게이트웨이 자체 연결의 토큰 표는 `GATEWAY_CONNECTION_TOKEN` 환경 변수에 있다.

## 시험 및 커밋

- `/home/box/gate-venv-t/bin/python -m pytest sdk -q -n 4`는 87개 통과했다.
- 같은 인터프리터로 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 117개 통과했다.
- 변이 검사 대상인 `gateway/gateway`의 변경은 없다. 변이 검사는 필요하지 않다.
- 구현 커밋은 `31556676a5f836c64fc81c7a3cf412f9f7a37fab`이다. 시험·속성·README 커밋은 `3f3e33829829d8a3230869816a60192909b70d42`이며 시험의 Gemini 가져오기 경로를 고친 커밋은 `7dbb9829e1c3ce62513130a1c8155b96cf306df9`이다.
- 첫 전체 게이트에서 `test_live_p502_properties_nodes_exist`의 속성 표 경로 검사에 SDK 시험 경로가 걸렸다. 이 검사는 `sdk/tests/`를 허용하지 않는다. 기존 본문형 속성 정의 방식을 적용해 SDK 시험 노드를 연결했다. 수정 커밋은 `deeccae3fc7bf90aa9ddad56f0332394cfe08add`이다.
- 본문형 정의 적용 후 속성 정의·노드·보고서 문구 검사와 공식 S1~S3 핀 시험이 합계 123개 통과했다. M1의 기존 감사 루트·단계 재현 시험도 통과했다. 공식 핀, 시나리오 및 기존 시험의 기대값은 변경하지 않았다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` 재실행에서 1,609개 통과, 1개 건너뜀, 29개 예상 실패로 게이트가 통과했다.
