보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/x402view/index.html` | 상단 카드 네 개의 서버 렌더링과 상세 기록으로 이동하는 프래그먼트 링크를 확인한다. |
| `web/x402view/server.py` | 기록 JSON에서 카드 값을 계산한다. 허용 네트워크 문자열은 HTML에서 이스케이프한다. LIVE-P361의 헤더·키 요약과 HTTP 요청 처리 코드는 기준과 같다. |
| `web/x402view/tests/test_view.py` | 선택 네트워크 필드를 포함하거나 생략한 고정 JSON으로 카드 값, 링크 대상, 두 번 읽은 결과의 바이트 일치를 확인한다. |
| `web/x402view/README.md` | 카드 값의 근거와 이동 동작을 설명한다. |
| `security/properties.md` | LIVE-P521을 정의하고 시험 노드를 연결한다. |
| `handoff/q670-report.md` | 기준과 실측 결과를 기록한다. |

## 기준과 커밋

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `4fee54f0d4d4cfaec2142fcd5118ca56ac18b493`이다.
- 작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`이며 `f10a873`을 포함한다.
- 작업 브랜치는 `q670-x402view-summary-cards`이다. 카드 구현은 `8b11a5841587cb90e373d17c652f7208c62ebaf3`, 시험과 문서는 `2e9118fb7a0c32e4b878887b1c8af7339ed37900`, 최종 화면 배치는 `743e1cc81dd054b700a1eba2c92d8e4c580c34e5`에 들어 있다.

## 실제 HTTP 응답

지정 가상환경에서 `gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --json`을 실행했다. 출력 파일을 `web/x402view/server.py --port 19670 --result /tmp/q670-b3.json`에 입력했다. 서버는 `127.0.0.1:19670`에 바인드했고, 허용 목록을 `127.0.0.1,localhost,[::1]`로 지정했다.

| 메서드와 경로 | Host | 상태 | 본문 |
| --- | --- | ---: | --- |
| `GET /` | `127.0.0.1` | 200 | HTML 3,884바이트 |
| `GET /index.html` | `localhost` | 200 | 같은 HTML 3,884바이트 |
| `GET /` | `[::1]` | 200 | 같은 HTML 3,884바이트 |
| `HEAD /` | `localhost` | 200 | 0바이트 |
| `GET /` | `outside.example` | 400 | `{"error":"invalid_host"}` |
| `GET /` | `localhost:bad` | 400 | `{"error":"invalid_host"}` |
| `GET /missing` | `localhost` | 404 | `Request rejected` |
| `GET /?x=1` | `localhost` | 404 | `Request rejected` |
| `POST /` | `localhost` | 501 | `Request rejected` |

200 GET 응답의 HTML SHA-256은 `8c70538e518228b987e7597629bc1d7839f2ff70d97594499b0c21735787f7de`이다. 측정 서버 PID `2795460`에 SIGTERM을 보내 종료 상태 `-15`를 확인했다.

## 실제 카드 값

| 카드 | 금액 | 네트워크 | 상태 코드 | 감사 단계 | 이동 대상 |
| --- | ---: | --- | --- | ---: | --- |
| 402 요구 | 40,126 KRW | 미기록 | 402 | 11 | `#challenge` |
| 서명 | 40,126 KRW | 미기록 | 미기록 | 7 | `#signature` |
| 재요청 | 40,126 KRW | 미기록 | 미기록 | 11 | `#retry` |
| 응답 | 40,126 KRW | 미기록 | 200 | 11 | `#response` |

감사 단계는 JSON의 `steps`에서 1부터 센 위치다. 마지막 레인 승인인 `b3.confirm_C`가 7번이고 `b3.payment`가 11번이다. `x402.payment_required`의 요구 기록은 프로토콜 코드 402에 대응하고 `x402.status`는 200이다. 네트워크 필드를 생략하는 표준 모의 기록에서는 카드에 미기록을 표시한다. 상세 기록에는 모의 네트워크 기본값을 표시한다.

JavaScript를 끈 Chromium에서 1280×720으로 처음 열었을 때 네 카드가 같은 줄에서 y=132~283px에 놓였고 상세 기록 다섯 줄은 y=299~682px에 표시됐다. 각 카드 클릭 후 URL 프래그먼트와 해당 기록의 CSS `:target` 선택을 확인했다.

## 시험과 감사 루트

| 명령 또는 시험 | 결과 |
| --- | --- |
| `python -m pytest web -q -n 4` | 133건 통과. LIVE-P361, LIVE-P362, LIVE-P450, LIVE-P451, LIVE-P452와 LIVE-P521을 실행했다. |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 두 속성 문서 시험 파일이 종료 코드 0을 반환했다. |
| `scripts/ci_gate.sh --only pytest` | 1,600건 통과, 1건 건너뜀. |
| `python -m pytest mesh/tests/test_conductor.py -q -n 4` | 1건 통과. M1 18단계 실행이 기존 감사 루트 핀과 일치했다. |
| `cd gateway && python ../scripts/ci_audit_roots.py` | 공식 S1~S3 감사 루트 3개가 q94 핀과 일치했다. |

모든 Python 시험은 `/home/box/gate-venv-t/bin/python`을 사용했다. 기존 x402view 시험은 Host 허용 및 거부를 확인한다. x402view 시험에 404·501·질의 문자열 거부 단언이 없어 해당 세 행은 실제 HTTP 요청으로 확인했다. 기존 시험의 기대값과 감사 루트 핀 파일을 유지했다.

변이 검사 필요 여부는 해당 없음이다. 변경 범위에 `gateway/gateway` 제품 코드가 없으며 실행한 CI 단계는 pytest다.

응답과 화면 측정 결과를 기록한 보고서 커밋은 `0cff6a64cebf85a25583b65baf79dd16bc18ffcf`이다.
