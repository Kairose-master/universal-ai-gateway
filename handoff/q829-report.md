보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/static/plaza_game_logic.js` | 실제 AI의 시도 횟수와 제안 결과를 고정 문구로 표시 |
| `web/harness/static/plaza_game.js`, `web/harness/static/plaza_game.css` | 말풍선과 상태줄의 보조 정보 및 서버 판정 배지 |
| `web/harness/tests/test_plaza_game_live_bubbles.py`, `security/properties.md` | LIVE-P676과 재현성 시험 |
| `handoff/ux-refs/after/q829-*.png`, `handoff/q829-report.md` | 화면 비교와 실행 결과 |

작업 시작 시 `integration/r21`과 `wt-r21` HEAD는 모두 `cf42352905677055b44f25bbf110544fb8d7f45c`다.

`f10a873`이 시작 기준의 조상임을 확인했다. 초안은 `ef8aba1`, 구현과 시험은 `2eb510d`, `84a14a8`, `0d3bc88`, `6b0b4a3`, 최종 화면은 `d9e4b42`에 있다. `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.

## 공개 상태 계약 결함

`POST /plaza/api/advance`와 `POST /plaza/api/confirm`의 최상위 `steps`에는 `live_ai_attempts`가 있다. 같은 응답의 중첩 `state.steps`와 `GET /plaza/api/presentation`의 `decisions`에는 시도 횟수가 없다. `harness.js`의 `syncPlaza(view.state)`는 중첩 상태만 전달한다. 일반 브라우저 경로에서 이 상태로 확인 가능한 불일치 거부는 공개 판정으로 표시한다. 제안 일치와 횟수를 표시하려면 공개 상태 또는 공개 단계 결과에 해당 필드가 필요하다. 일반 브라우저 경로의 시도 횟수 연결은 미완료다.

재현 명령은 `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts -q -rx`다. 루프백 제공자와 실제 `RunStore`·`handle`을 거쳐 불일치 거부를 읽는다. 공개 투영에서 횟수까지 나오는지 검사하는 단언 하나를 strict xfail로 표시했다. 관련 API와 하네스 연결 파일은 지정된 수정 범위 밖이다.

## 화면 비교

| 레퍼런스 | 실행 화면에서 확인한 공통점 | 실행 화면에서 확인한 차이 |
| --- | --- | --- |
| `omp/omp-tui-run.png`, `omp/readme-advisor-poster.png` | 다크 화면의 테두리 있는 카드와 모노스페이스 상태 정보 | 제안 횟수는 아바타의 말풍선과 카드 내부 상태줄에 표시한다. 판정은 색과 한국어 배지가 함께 표시한다. |
| `chatgpt/openai-canvas-hero.png`, `chatgpt/assistant-ui-chatgpt-clone-light.png` | 데스크톱 라이트 화면의 왼쪽 레일, 가운데 콘텐츠, 둥근 말풍선 | 광장에서는 비서 정보가 지도 위에서 아바타를 따라간다. 390px 화면에는 접힌 메뉴와 단일 열 카드가 보인다. |
| `current/plaza-mesh-split-step5-1440.png`, `current/chat-W2-390.png` | 주인 표기가 광장의 주체를 구분하며 작은 화면에서 주요 콘텐츠가 한 열로 배치된다. | 아바타 카드에 실행 단계, 서버 판정 배지, AI 제안 요약을 같이 표시한다. |

공통 규격의 다크·라이트 토큰과 배지 어휘를 사용했다. 시연 문제 2·3의 아바타 표시를 확인했다. 19단계 불일치 장면은 `✕ 거부`와 `제안 불일치로 거부`를 표시하고, 1단계 일치 장면은 `✓ 허용`과 `제안 일치`를 표시한다. 단계표와 감사표, 다른 화면의 항목은 각 화면의 담당 범위다.

캡처는 실제 하네스 서버의 완료 상태를 열고 실제 실행 응답의 단계 한 건을 `PlazaGame.update`에 넣어 연출을 고정했다. 다크 두 장은 불일치, 라이트 두 장은 일치를 캡처했다. Chromium에서 `실제 AI: 재현 보장 없음` 배너, 1회 표시, 말풍선 가시성, 판정 배지와 가로 넘침 여부를 확인했다. 화면은 1440×810과 390×810이며 다크 데스크톱 파일에 `-hero`를 붙였다.

## 검증 결과

| 실행 | 결과 |
| --- | --- |
| `python -m pytest web/harness -q -n 4` | 131건 통과, xfail 7건. 신규 xfail 1건은 공개 조회의 시도 횟수 누락이다. |
| `python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py -q -n 4` | 2건 통과, strict xfail 1건. 정상·불일치 제안, 확인 대기, 실제 실행의 공개 투영, 동일 시드의 재현 연출과 감사 루트를 확인했다. |
| 루프백 하네스의 일반 `/plaza/?freeze=1000` 로드 | 브라우저에서 `✕ 거부`와 `실제 AI · 제안 불일치로 거부`를 확인했다. 실행 결과를 주입하지 않은 경로다. |
| `python scripts/ui_xss_lint.py` | 종료 코드 0. |
| 속성 정의·참조·시험 노드·표 형식 | 지정 시험의 종료 코드 0. |
| `bash scripts/harness_plaza_repro.sh` 및 `python scripts/harness_plaza_pin_check.py` | 재현 JSON 바이트 일치. 주인 두 명과 세 명의 핀 일치. |
| `gateway/tests/live/test_official_roots.py` | 공식 S1~S3 q94 감사 루트 3건 통과. |
| `python -m mesh.run_demo --dir DIR --seed 42 --json` | 기준 작업 사본과 q829의 M1 18단계 출력이 `cmp`에서 일치했다. 출력 SHA-256은 `a5b0a1c34251083961369640eb4e9f37ce4fbc78d77d20bcb9caf91abe84fd94`다. |
| `GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest` | 1,847건 통과, 1건 건너뜀, xfail 35건, 실패·오류 0건. |

첫 신규 시험 실행 중 노드 기동 대기 초과가 한 번 발생했고 재실행에서 통과했다. 불일치 응답에 요청 주체가 생략된 단계는 광장 중앙에 말풍선을 표시하며, 단계 라벨에서 기존 방식으로 요청 비서를 확인할 수 있는 19단계는 주인 B 아바타에 표시한다.

최종 게이트는 `72a76129544a954db8d5e5f51133b2c636f006f3`에서 시작했다. 속성 표 제목을 정리한 산출물 커밋은 `17ee695d5cb1dab4dd7fc90d72845af7977303d8`이며, 해당 커밋에서 속성 문서 시험을 다시 통과했다.
