보안 감사 대상

## 변경 파일

- `gateway/scripts/scenario_b5_team_notice.py`
- `mesh/scenarios/b5_notice.py`
- `mesh/tests/test_scenario_m8.py`의 기존 69~71행
- `mesh/tests/test_scenario_m8_kakao.py`
- `security/properties.md`의 LIVE-P340~LIVE-P345 정의 행
- `handoff/q504-report.md`

## 감사 지점

- 게이트웨이 시나리오는 `--channel mock-kakao`에서 모의 카카오 모듈을 지연 import한다. 기존 서버의 바인드 검증을 거쳐 127.0.0.1의 포트 0에 바인드한다. 매 실행에서 생성한 토큰으로 발신과 수신 조회를 인증한다. 서버는 시나리오가 종료할 때 정리한다.
- 방 허용 목록, 본문 일치, 주인 확인을 기존 순서로 실행한다. 각 차단 단계 직후 서버 수신 목록을 조회해 0건을 확인한다. 승인된 `gw.message.send`가 성공한 뒤에만 공용 문구를 한 건 POST한다.
- M8은 공용 저장소에서 읽고 검증한 `team-status-ok`의 본문을 넘긴다. 모의 카카오 수신 목록은 `mesh-run-m8-kakao.json`에 기록한다. 모의 카카오로 기본 웹 fixture 경로를 지정하면 실행 전에 거절한다.
- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`와 `integration/r21`은 모두 `01c106b22a286ce7468aa23ea50fb05c5d60d570`이었다. 작업 브랜치는 `q504-b5-mock-kakao-retry`다.

## 검증

- 지정 Python과 pytest 작업자 4개로 M8, M8 모의 카카오, M9 및 속성 ID 문서 시험을 실행했다. 132건 통과했다.
- 기본 CLI의 `mesh-run-m8.json`, `--state-out` 파일, 표준 출력이 기존 `web/mesh/fixtures/m8-state.json`과 바이트 단위로 일치했다. fixture의 SHA-256은 `d5975ce260723095cc83edaaacead9e97311bbc16685765f14ac83e6f181143a`다.
- 모의 카카오 CLI의 수신 본문은 공용 문구인 “오늘 일정대로 진행합니다”였고 수신은 1건이었다. 시험에서 차단 단계별 수신 0건, 루프백 외 바인드의 시작 전 거절, 외부 연결 0건을 확인했다. 같은 시드 두 실행에서 노드별 감사 루트와 게이트웨이 감사 루트가 일치했다. 게이트웨이 감사 루트는 `sha256:36e02b946c6804c8ad8c39a0fe03a0f10d654738b3f9ac0a4f52e5141d5b7d7c`다.
- M1 18단계 감사 루트는 기존 핀과 일치했다. `scripts/ci_audit_roots.py`에서 공식 S1~S3 q94 핀과 3건 모두 일치했다.
- `scripts/ci_gate.sh --only pytest` 결과는 1472건 통과, 1건 건너뜀, 29건 예상 실패다. `gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

## 커밋

구현과 시험을 담은 커밋은 `7882094e2bbf0f68d0501ad75e8c2dacf86c4d93`이다.
