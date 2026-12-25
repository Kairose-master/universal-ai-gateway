보안 감사 대상

## 변경 파일

- `deploy/endpoint_check.py`에 배포 직후 HTTP 점검 명령을 추가했다.
- `deploy/tests/test_endpoint_check.py`에 루프백 빌더 시험을 추가했다.
- `deploy/BUILDER.md`에 실행 명령을 추가했다.
- `security/properties.md`에 LIVE-P390~P395를 정의했다.
- `handoff/q512-report.md`에 감사 지점과 시험 결과를 기록했다.

## 감사 지점

- GET·HEAD `/healthz`는 상태 코드, Content-Type, Content-Length를 확인한다. GET은 고정 JSON을 확인하고 HEAD는 빈 본문을 확인한다.
- MCP 표면은 `/health`와 무인증 POST `/mcp`를 점검한다. `/mcp`는 401, Bearer 인증 요구 헤더, JSON-RPC 오류 본문을 확인한다.
- 데모 표면은 `/demo/run`, `/demo/state`, `/demo/health`, `/demo/approval`을 점검한다. `/demo/run`에는 S1과 seed 42를 보내고 `X-Demo-Read-Only: 1`로 마지막 실행 상태를 보존한다.
- 반대 표면 경로와 `/admin`, `/docs`는 404와 경계의 `not_found` 본문을 확인한다. 같은 목적지에 Host만 `builder-endpoint-check.invalid`로 바꿔 한 번 보내고 400을 확인한다.
- 기본 주소는 `http://127.0.0.1:8765`, 기본 표면은 `mcp`다. `--base`는 HTTP 또는 HTTPS의 호스트와 포트로 받는다. 환경 프록시를 사용하지 않고 리디렉션을 따르지 않는다. 점검기는 연결 토큰과 비밀 파일을 읽지 않는다. 루프백 시험은 별도로 생성한 합성 토큰 표를 빌더 기동에 사용한다.
- 결과는 JSON 한 줄이다. 점검별 요청 경로, 기대 상태, 실제 상태, 본문 길이, 통과 여부를 기록한다. 응답 본문은 출력하지 않는다. 모든 점검이 통과하면 0, 실패가 있으면 1로 끝난다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`와 `integration/r21`은 모두 `ad92f5a80781da73b04e2deac4e961f146a32e7e`였다. 작업 브랜치는 `q512-builder-endpoint-check`다.

## 시험

- 지정 Python으로 배포 시험, 문서 속성 ID 시험 두 파일, M1 및 S1~S3 루트 시험을 `-q -n 4`로 실행했다. 163개가 통과했다.
- 새 시험은 두 표면의 종료 코드 0, 데모에서 `/demo/health`를 뺐을 때 종료 코드 1, S1을 seed 42로 두 번 요청했을 때의 감사 루트 일치를 확인했다. 공식 S1~S3 핀(q94), M1 18단계 감사 루트, 기존 시험 기대값은 변경하지 않았다.
- 수동 점검은 로컬 서버의 307을 실패로 기록하고 리디렉션 대상 서버에 요청이 0건임을 확인했다.
- 첫 `scripts/ci_gate.sh --only pytest`는 LIVE-P19의 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`에서 서명자 프로세스의 종료 대기가 20초를 넘겨 실패했다. 1475개 통과, 1개 실패, 1개 건너뜀, 29개 예상 실패였다.
- 전체 게이트를 같은 명령으로 다시 실행해 통과했다. 1476개 통과, 1개 건너뜀, 29개 예상 실패였다.
- `gateway/gateway` 제품 코드 변경이 없어 변이 검사 `handoff/hr/mutlock2.sh`는 필요하지 않았다.

## 커밋

구현, 시험, 문서, 보고서 본문은 `667549bf406dbebe78d4907173fef625e3bf9946`에 있다. 이 절은 후속 커밋에 기록했다. 원격으로 푸시하지 않았다.
