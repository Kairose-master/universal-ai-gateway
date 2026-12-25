보안 감사 대상

## 변경 파일과 감사 지점

- `web/chat/server.py`의 `Handler.parse_request`에서 Host 거절 응답에 `gateway.host_check.INVALID_HOST_BODY`를 사용한다. HTTP 400과 연결 종료 처리를 유지한다. 표준 HTTP 파싱, Host 검사, 지도 경로의 메서드 검사가 기존 순서로 이어진다.
- `web/chat/tests/test_host_body_same.py`의 LIVE-P370은 같은 허용 목록 밖 Host로 게이트웨이 ASGI, 채팅, 지도에 GET을 보내고 각 응답의 상태 코드와 원시 본문을 `(400, b'{"error":"invalid_host"}')`와 대조한다. 기준 트리의 채팅 시험에는 교체할 Host 거절 기대값이 없다.
- `security/properties.md`에 LIVE-P370 정의를 등록했다.
- `handoff/q509-report.md`에 기준과 검증 결과를 기록했다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`의 결과는 `ad92f5a80781da73b04e2deac4e961f146a32e7e`이다. 같은 커밋의 `integration/r21`에서 `q509-chat-host-body` 작업 사본을 만들었다.

## 검증

새 시험의 첫 수집에서 게이트웨이 기동용 토큰 표가 필요했다. 시험 안에서 합성 토큰 표와 임시 SQLite 경로를 설정한 뒤 ASGI 진입점을 가져오도록 수정했다. LIVE-P370 단독 실행은 1건 통과했다.

공식 S1~S3 감사 루트는 `scripts/ci_gate.sh --only pytest,roots`에서 q94 핀 3건과 일치했다.

`gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh` 변이 검사는 필요하지 않았다.

지정 가상환경의 `python -m pytest ... -q -n 4`로 `web/chat/tests`, `web/mesh/tests`, `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `mesh/tests/test_conductor.py`, `mesh/tests/test_demo.py`를 실행해 모두 통과했다. M1 18단계 감사 루트는 기존 핀과 일치했고 기존 LIVE-P116 시험의 같은 시드 두 실행 결과도 일치했다.

지정 가상환경으로 `scripts/ci_gate.sh --only pytest`를 실행했다. 앞선 두 실행에서는 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`가 서명 프로세스의 종료를 20초 안에 확인하지 못했다. 기준 커밋에서 같은 시험을 단독 실행했을 때는 통과했다. 전체 게이트의 마지막 실행은 1476건 통과, 1건 건너뜀, 29건 예상 실패였다.

## 커밋

구현과 보고서 본문 커밋은 `bf910aa38d93230091ab43c97a703fd9c924dd77`이다. 이 SHA는 후속 보고서 커밋에 기록했다.
