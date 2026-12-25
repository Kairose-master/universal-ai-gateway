보안 감사 대상

- `web/chat/server.py`의 실행 결과 기반 단계 링크와 제목 이스케이프를 확인한다.
- `web/chat/static/m1.html`, `web/chat/static/m1.css`, `web/chat/static/m1.js`의 단계 막대 배치, 카드 이동과 선택 강조를 확인한다.
- `web/chat/tests/test_step_jump.py`와 `security/properties.md`의 단계 막대 재현성 검증을 확인한다.
- `web/chat/README.md`의 단계 막대 사용법을 확인한다.

작업 시작 시 integration/r21과 wt-r21 HEAD는 `5b03e78718635c438800cd586cceb6ba482e3154`다.

작업 사본은 `/workspace/kakao-gateway/wt-q673`, 브랜치는 `q673-chat-step-jump`다. 동결일은 2026-12-09다. 시작 커밋은 `f10a873`을 조상으로 포함한다.

기준 채팅에는 M1 카드가 없어 `/?scenario=M1`에 실행 결과의 카드와 단계 막대를 함께 표시한다. `/index.html?scenario=M1`도 같은 화면을 반환한다. 다른 시나리오는 기존 채팅 경로를 사용한다.

## M1 화면 실행

`mesh.run_demo --seed 42 --json`으로 생성한 `mesh-run.json`을 `GATEWAY_MESH_STATE`에 지정하고 `127.0.0.1:19673`에서 채팅 서버를 실행했다.

| 확인 | 실제 결과 |
| --- | --- |
| M1 실행 결과 | 시드 42, 단계 18개. `cmp` 종료 코드 0이며 생성한 JSON 전체가 M1 기준 파일과 일치했다. |
| `GET /?scenario=M1` | HTTP 200, 단계 링크 18개, 응답 4,707바이트. 두 응답 바이트와 실행 결과의 제목 18개가 일치했다. |
| `GET /index.html?scenario=M1` | HTTP 200, 위 경로와 응답 바이트가 일치했다. |
| Chromium 1280×720 | 단계 링크 18개가 한 줄에 놓였다. 막대의 표시 폭과 스크롤 폭은 1,248px로 같았다. 넘치거나 잘린 링크는 0개였다. |
| 단계 선택 | 18단계와 7단계 선택 후 각각 카드 전체가 화면에 들어왔고, 선택 링크의 `aria-current`는 `step`이었다. 뒤로 가기 후 18단계가 다시 강조됐다. |
| 스크립트 비활성화 | 링크 18개와 HTML 제목을 읽고 18번 링크를 눌러 마지막 카드로 이동했다. 막대의 선택 강조 갱신에는 스크립트를 사용한다. |
| 기존 `?scenario=W2` | 제목에 `W2 · 견적 조회·보증·결제·알림`이 표시됐다. |
| 허용 Host | `localhost:19673`과 `127.0.0.1:19673`에서 각각 HTTP 200이었다. |
| 목록 밖 Host | `unlisted.example`에서 HTTP 400과 `{"error":"invalid_host"}`를 반환했다. |
| 서버 종료 | 실행한 채팅 PID 3017061과 3033596을 각 확인 직후 종료했다. 두 `wait` 종료 코드는 143이며 두 PID 모두 종료를 확인했다. |

## 시험
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`다. pytest 단계는 1,609건 통과, 1건 건너뜀, 실패와 오류 0건이다.

- `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`는 132건 통과했다.
- 두 문서 속성 ID 시험, 공식 S1~S3 q94 핀 시험, 시드 42로 M1을 두 번 실행해 감사 루트를 비교하는 기존 시험을 같은 가상환경에서 `-q -n 4`로 실행했다. 종료 코드는 0이다.
- 신규 속성은 LIVE-P524다. 시험은 같은 실행 결과를 두 번 요청해 응답 바이트를 비교하고, 단계 번호와 제목을 HTML 텍스트로 읽어 카드 링크와 대조한다.
- M1 감사 루트, S1~S3 q94 핀 및 기존 시험의 기대값은 유지했다. 변이 검사 대상인 `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다.

## 커밋

- `4e419401185c2fc17aee9ca1d93c9523ce877ca1`에 보고서 초안을 남겼다.
- `fc962619476eb52e4113e79f9c4e6a473d446615`에 단계 막대와 카드, 시험, 속성 정의 및 README를 반영했다.
- `b2e54793078db051fcaab60864753980c4aad5d1`에 HTTP와 Chromium 실측 결과를 기록했다.
