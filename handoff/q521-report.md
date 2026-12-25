보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-m9-x402.md`
- `handoff/q521-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`은 그대로다.

## 감사 지점

작업 시작 때 `integration/r21` HEAD는 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q521`, 브랜치는 `q521-rehearsal-m9-x402`이다. push하지 않았다.

[리허설 기록](memory-split/rehearsal-m9-x402.md)은 저장소 루트에서 M9를 시드 42, 런 ID `m9`로 두 번 실행한 결과다. 1차 3.940초, 2차 4.155초, 종료 코드 0, stderr는 비어 있다. 노드 감사 루트는 서로 같고 `scripts/scenario_roots.json`의 M9와 같다. 앞 8자리는 private-A `59f50bcb`, gateway `5a2a5801`, shared `fa06a925`, private-B `dff16641`, private-C `f33bd93f`다. `mesh-run-m9.json` 바이트는 1차, 2차, `web/mesh/fixtures/m9-state.json`이 같다. 성사 단계는 13 `meetup.propose allow ok [200]`이고 `checks.meeting_confirmed`는 참이다. 서명 생략 거절 단계는 15 `meetup.propose deny missing_owner_signature [403]`이고 서명은 owner-A·B, 빠진 주인은 owner-C다. `checks.missing_signature_rejected`는 참이고 `rejected_text_in_shared`는 0이다.

B3 `--payment x402`는 1.623초, 종료 코드 0이다. 게이트웨이 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이고 B3, B3-x402 핀과 같다. 일부 서명 단계의 판매 서버 호출과 헤더 생성은 0이고, 승인 뒤 `payment_required`, `headers_built`, `verify`, `settle`은 1, 최종 상태는 200, `payment_response`는 참, 금액은 40126 KRW다.

`--payment x402 --x402-version 1`은 기본 네트워크 `mock:test`에서 0.941초, 종료 코드 2다. `--x402-network eip155:84532`를 붙인 실행은 1.937초, 종료 코드 0, 루트 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. 이 값은 q506의 `eip155:84532` 기록과 같다. 핀 파일의 B3-x402는 `ef43fa5b`인 채로 두었다.

v2 결과로 `web/x402view/server.py --port 8768`을 띄웠다. PID `1365995`의 `GET /`는 200, HTML 1857바이트다. 머리글은 `모의 결제, 테스트넷 이름만 사용`이고 네트워크 표기는 `mock:test`다. 확인 뒤 그 PID만 종료했다. v1 결과로 같은 서버를 띄우면 PID `1366026`가 종료 코드 2로 끝나고 HTTP 상태는 없다. `render`는 수취인이 `mock-merchant-01`인 기록만 페이지로 만든다. v1 결과의 수취인은 eip155 픽스처 주소라 `완료된 B3 x402 실행 기록이 필요하다.`가 난다.

빌더는 PID `1370047`이다. `DEMO_MODE=1`, `BUILDER_SURFACE=demo`, 포트 8765, 합성 토큰 표로 기동했고 `/healthz` 200까지 0.827초였다. `deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`는 0.143초, 종료 코드 0, 점검 11건이 참이다. 확인 뒤 그 PID만 종료했다. 시크릿 디렉터리는 읽지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 두 번 실행의 감사 루트 일치는 M9 두 번으로 확인했다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 코드·시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

리허설 기록 커밋은 `d0d707c84a0016ee378b7630a6d9b6441ad40941`이다.
