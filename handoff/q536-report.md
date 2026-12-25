보안 감사 대상

## 변경 파일과 감사 지점

- `web/x402view/tests/test_host_network.py`는 임시 녹화 파일과 `127.0.0.1`의 임의 포트를 사용한다. 세 허용 Host의 HTTP 200 및 `mock:test` 표기와 목록 밖·잘못된 포트 형식 Host의 HTTP 400 및 고정 JSON 본문을 확인한다.
- `security/properties.md`에 LIVE-P450~P452의 정의와 시험 경로를 등록했다.
- `handoff/q536-report.md`에 기준, 결함, 검증 결과를 기록한다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 결과는 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q536`이고 브랜치는 `q536-x402view-host-tests`다.
- `[::1]`은 `X402VIEW_ALLOWED_HOSTS`에 명시한다. 연결 주소는 IPv4 루프백이다. Host 시험은 외부 DNS나 외부 서버에 접속하지 않는다.
- 시드 42를 두 번 실행해 감사 루트를 비교하는 B3 시험은 기존 `test_view.py` 한 곳에 있다. 새 시험은 합성 녹화 입력을 쓴다.
- 제품 코드 변경이 없어 변이 검사 대상에서 제외했다.

## 결함

- `x402.network`에 `base-mainnet`을 넣은 녹화 파일로 기동하면 서버가 루프백 URL을 출력하고 `mock:test` 화면을 준비한다. `render()`의 입력 검증은 `x402.network`를 읽지 않으며 HTML의 네트워크 이름은 고정돼 있다.
- LIVE-P452는 기동 거부와 표준 오류의 실행 기록 안내를 요구한다. 현재 동작은 엄격한 예상 실패로 표시했다. 이 시험은 시작 경로에서 요청 대기만 생략한다.

## 검증

- x402view, 두 문서 속성 ID 검사, M9 시험의 대상 실행은 통과했다. LIVE-P452는 예상 실패다. M1 18단계 감사 루트와 공식 S1~S3 핀의 고정값 검사도 통과했다.
- 시스템 Python으로 실행한 게이트는 의존성을 불러오지 못해 지정 가상환경의 Python으로 다시 실행했다.
- 대상 시험 결과는 122개 통과, 예상 실패 1개다.
- `scripts/ci_gate.sh --only pytest`는 1,478개 통과, 건너뜀 1개, 예상 실패 29개로 완료했다. 로그는 `/tmp/tmp.KPQpDoLZPM/pytest.log`다.
- `scripts/ci_gate.sh --only roots`에서 공식 S1~S3 핀 3개와 M9 감사 루트가 일치했다. 로그는 `/tmp/tmp.pUV8Y6VtUX/roots.log`다.

## 커밋

시험과 속성 정의를 추가한 커밋은 `67f0f2e86fcd773945204a35885158f02b548b58`다.
