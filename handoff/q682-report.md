보안 감사 대상

- `web/x402view/index.html`은 1280×720에 카드 네 개, 감사 단계 목록, 결제 흐름과 헤더·키 요약 표를 배치한다. 고정 폭은 1200px다. 긴 카드 값과 단계 식별자는 화면에서 말줄임 처리한다.
- `web/x402view/server.py`는 Host 검사를 거친 뒤 `/`와 `/index.html`에서 정확히 `?layout=rec`를 허용한다. 녹화 HTML은 감사 단계 식별자를 이스케이프하고 헤더와 키는 기존 길이·해시 요약으로 표시한다.
- `web/x402view/README.md`는 허용하는 경로와 8단계부터 적용하는 생략 규칙을 설명한다.
- `web/x402view/tests/test_view.py`는 7·8·12단계 입력으로 두 서버가 만든 HTML의 바이트 일치, 생략 수와 단계 순서, 두 경로의 질의 허용 범위를 확인한다.
- `security/properties.md`는 LIVE-P530을 정의하고 `test_live_p530_recording_layout`에 연결한다.
- `handoff/q682-report.md`는 HTTP와 브라우저 실측값, 시험 결과를 기록한다.

작업 시작 시점의 `integration/r21` 및 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 값은 `87865ee453875cc7c7924bb0855f91fc6b3374b4`다. `f10a873`은 이 기준의 조상이다. 동결일은 2026-12-09다.

## HTTP와 화면 실측

시드 42의 B3 x402 실행에서 감사 단계 12개를 얻었다. 헤더와 키의 모든 선택 항목에 합성 문자열을 채워 `127.0.0.1:19682`에서 검증했다.

| GET 경로 | HTTP | Content-Type | 본문 바이트 | 본문 확인 |
| --- | --- | --- | --- | --- |
| `/?layout=rec` | 200 | `text/html; charset=utf-8` | 5933 | `+5단계` |
| `/?layout=x` | 404 | `text/plain; charset=utf-8` | 16 | `Request rejected` |
| `/?x=1` | 404 | `text/plain; charset=utf-8` | 16 | `Request rejected` |

녹화 본문의 SHA-256은 `7ba4402ab6b14f4f3aca6d992a554970d407d66f6a6fd880fab3fb1b6534d579`다. 최종 실측 서버 PID 3308046에 SIGTERM을 보내고 종료를 확인했다.

첫 Chromium 측정에서는 페이지 높이가 739px였다. 녹화 배치 간격을 줄인 뒤 헤드리스 Chrome에서 뷰포트와 문서 스크롤 영역이 모두 1280×720임을 확인했다. 카드 줄 아래쪽은 252.48px, 결제 흐름 목록은 579.09px, 감사 목록 영역과 요약 표는 672.09px였다.

## 시험과 커밋

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4` | 137개 통과 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 두 문서 시험 파일 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1609개 통과, 1개 건너뜀, 29개 예상 실패. 게이트 PASS |

기존 시험의 기대값과 M1 18단계 감사 루트 및 공식 S1~S3 핀을 보존했다. 변경 범위는 웹 뷰어와 속성 문서 및 보고서에 한정되므로 변이 검사는 필요하지 않다.

브랜치는 `q682-x402view-print-layout`이다. 구현 커밋은 `84fcee9c9a178239fcbedce332cab88322c363fb`, 화면 간격 조정 커밋은 `1901916c433d65fbf512d5c9710d87cd6e15361a`, 단계 식별자 처리 커밋은 `d1d717a5fdd957cf558567404943d2181aad83a5`다.
