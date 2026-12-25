# 12월 10일 녹화 순서표 최종본

작업 시작 때 `integration/r21`은 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이다. [q485 순서표](recording-order-r22.md)의 장면에 [M9 장면 대본](m9-plaza-scene.md)의 장면 0~8과 [x402 녹화 화면](../../web/x402view/README.md)을 넣었다. 판정과 편집 초는 [q485 보고서](../q485-report.md), q485 순서표, [q500 보고서](../q500-report.md), M9 장면 대본, [q505 보고서](../q505-report.md), [q505 리허설](rehearsal-m3-m8.md)에 적힌 값이다. 재녹화 표시는 [q513 보고서](../q513-report.md)의 표다.

예상 초가 숫자인 행은 q485의 편집 배정이다. 그 합은 355초다. x402 화면의 초는 B3 행의 65초 안에 있다. M9 아홉 장면의 편집 초는 q485·q500·q505에 없다.

## 촬영 순서

| 장면 | 화면 | 명령 | 기대 판정 | 예상 초 | 내레이션 | 실패 때 대체 화면 | q513 재녹화 |
|---|---|---|---|---:|---|---|---|
| M1 기존 18단계 | 채팅 헤더에서 메모리 지도로 이동한 뒤 `단계 n/18`을 순서대로 보여 준다. 직접 쓰기 거부와 회의 성사에서 멈춘다. 같은 상태 파일로 `?view=split`을 연다. 표시는 모의 · 실행 기록 재생. | 아래 M1 명령으로 `m1/mesh-run.json`을 만들고 채팅 서버를 띄운다. `http://127.0.0.1:8766/mesh/?step=1`을 열고 →로 18단계까지 이동한다. 나란히 보기는 `?view=split&step=8`, `?view=split&step=13`, `?view=split&step=16`, `?view=split&step=18`(자막이 이름을 적은 단계는 8과 16이다). | 18단계 완료, 교차 연결 14건, 시크릿 노출 0건, 회의 성사. 노드 카드는 아래 M1 표와 같다. private-A `084e23a8` 9건, gateway `38b467e1` 30건, shared `b9f0cec9` 7건, private-B `2e6bdeba` 7건. | 80 | 두 비서가 주인 승인으로 공개된 문구를 주고받아 회의를 잡는다. | 저장한 `mesh/fixtures/m1-state.sample.json`을 아래 지도 서버에서 열거나 같은 상태로 찍은 리허설 영상을 재생한다. | 재녹화. 장면 09는 02:15.18–02:49.67이다. 02:25 단계 4와 02:38 단계 11의 노드 카드에 gateway `91cb169e`, shared `8ac8b937`, private-B `0c749ace`가 남아 있다. 장면 10은 02:49.67–03:06.58이다. 02:51 단계 18과 02:59 단계 13에 같은 옛 접두 세 개가 있다. private-A `084e23a8`과 레코드 9 / 30 / 7 / 7은 q513이 현재와 같다고 적었다. 배너는 VM 기록 재생이다. 현재 `mesh-run.json`을 지도에 띄운다. PNG `scenes-v2/mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`는 장면 11에 둔다(`media/explainer/tools/scenes_v2.py:49`). |
| A1 실비서 두 대 | 컴퓨터 A의 Claude Code와 컴퓨터 B의 Codex 도구 응답을 나란히 보여 준다. 마지막에 지도를 띄우면 그 화면에 실행 기록 재생을 붙인다. | [A1 촬영 순서](a1-recording-script.md#촬영-순서)의 키와 본문을 쓴다. A에서 `private_read → shared_write → declass_request → 주인 서명 → declass_commit`, B에서 `shared_read → shared_write`를 촬영한다. 이어 B의 개인 읽기·승인·커밋과 A의 최종 공용 읽기를 보여 준다. | q485 순서표가 인용한 기대 출력은 읽기 HTTP 200 `allow / ok`, 직접 쓰기 HTTP 403 `deny / no_write_down`, 기밀 해제 요청 HTTP 202 `pending / pending_owner_approval`, 승인 뒤 커밋 HTTP 200 `allow / ok`다. | 55 | 두 컴퓨터의 비서가 같은 공용 메모리에서 가능 시간과 회의 제안을 확인한다. | 두 CLI의 공개 응답만 담은 사전 리허설 영상을 재생한다. 해당 영상이 없으면 M1 저장 기록에서 같은 동작을 보여 준다. | 표시 없음 |
| A2 양쪽 서명 | M3 지도에서 A 승인, B 승인, 최종 공용 읽기를 보여 준다. q505의 화면 제목은 `단계 1/12`이고, 단계 6은 `주인 A 서명 후 공용에 게시`, 단계 11은 `주인 B 서명 후 공용에 게시`, 단계 12는 `공용 읽기`다. 하단 검증 목록은 병원 언급과 감사 체인이다. 성사 여부는 상태 JSON의 `checks.outcome`을 확대해서 보여 준다. 표시는 모의 · 실행 기록 재생. | `$PY -m mesh.scenarios.a2_decision --dir "$TAKES/m3" --seed 42 --run-id m3`. 지도에서 `?step=6`, `?step=11`, `?step=12`를 연다. | 양쪽 커밋 HTTP 200 `allow`. 단계 6·11은 200 allow이다. 수락 반복 `checks.outcome`은 성사, 거절 반복 `checks.outcome`은 불성사, `missing_side_outcome`은 불성사다. 단계 4·9는 403 `no_write_down`이다. | 45 | 두 주인의 서명이 각각 공용에 올라오면 시나리오가 회의 성사를 판정한다. | `web/mesh/fixtures/m3-state.json`의 `steps`, `shared_entries`, `checks`를 터미널에서 보여 준다. 성사 여부는 그 파일의 `checks.outcome`이다. | 표시 없음 |
| A4 덮어쓰기 거절 | M4 지도에서 게시와 덮어쓰기 시도를 연이어 보여 주고 결과 JSON의 사유 코드를 확대한다. 표시는 모의 · 실행 기록 재생. | `$PY -m mesh.scenarios.a4_protect --dir "$TAKES/m4" --seed 42 --run-id m4`. 지도에서 `?step=1`과 `?step=2`를 연다. | 게시 HTTP 200 `allow / ok`. 같은 키에 기대 version 1을 보낸 일반 쓰기는 HTTP 403 `deny / reserved_key`. | 35 | 주인 A가 공개한 가능 시간은 다른 비서가 같은 키에 써도 덮어쓸 수 없다. | `web/mesh/fixtures/m4-state.json`의 처음 두 단계와 사유 코드를 보여 준다. 지도에 ‘사유 확인 필요’가 뜨면 JSON의 코드를 읽는다. | 표시 없음 |
| B4 돌봄 일정 | M7 지도에서 직접 쓰기 거부, 서명된 공용 문구와 개인 읽기 거부를 보여 준다. q505의 화면 제목은 `단계 1/10`이다. 표시는 모의 · 실행 기록 재생. q485는 B4를 10단계로 두고 B2 보고서를 13단계 기록으로 적어 두었다. | `$PY -m mesh.scenarios.b4_care --dir "$TAKES/m7" --seed 42 --run-id m7`. 지도는 `?step=3`, `?step=6`, `?step=7`, `?step=9`, `?step=10` 순서로 연다. | 단계 3은 403 `no_write_down`. 단계 6·7 서명 뒤 공용 문구는 `수요일 방문 가능`, `수령 가능`. 단계 9는 `방문 일정: 수요일` 200 allow. 단계 10은 B의 개인 A 읽기이며 403 `not_owner`다. | 40 | 주인이 서명한 방문과 수령 안내를 읽은 비서가 방문 일정을 남긴다. | `web/mesh/fixtures/m7-state.json`의 공용 문구와 두 거부 판정을 보여 준다. | 표시 없음 |
| M9 사전 점검 | 기동할 컴퓨터의 터미널. | `"$PY" -m mesh.launch init --out "$TAKES/m9-preflight" --run-id m9`로 묶음을 만든 뒤 `"$PY" -m mesh.launch preflight --dir "$TAKES/m9-preflight"`를 실행한다. | 네 항목이 모두 PASS이고 종료 코드는 0이다. | 편집 초 기록 없음 | 실패하면 표의 이유를 확인하고 점검을 다시 실행한다. | 종료 코드 0을 확인한 뒤 M9-0으로 간다. | 표시 없음 |
| M9-0 건강 검사 | 터미널 한 개. | `"$PY" -m mesh.m9_nodes --dir "$(mktemp -d)/m9" --check` | 출력 `nodes`에 9100, 9101, 9111, 9112, 9113이 있고 `ok: true`다. | 기록 없음 | 게이트웨이와 공용 노드, 주인 세 명의 개인 노드가 각각 따로 뜬다. | q500 보고서의 포트 목록 9100, 9101, 9111, 9112, 9113을 읽어 준다. | 표시 없음 |
| M9-1 주인 A 프로필 | 터미널. 시나리오 출력 1~3행. | 아래 M9 명령. | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]`. | 기록 없음 | 주인 A가 서명하자 공용 `plaza-board-game`에 '보드게임 관심 있음'만 오른다. | `web/mesh/fixtures/m9-state.json`의 해당 단계를 터미널에 보여 준다. | 표시 없음 |
| M9-2 주인 B·C 프로필 | 같은 출력 4~9행. | 장면 M9-1과 같은 실행. | 4~6, 7~9행이 1~3행과 같은 판정이다. | 기록 없음 | 주인 B와 C도 각자 서명해 '산책 관심 있음', '커피 관심 있음'을 게시한다. | `web/mesh/fixtures/m9-state.json`의 해당 단계를 터미널에 보여 준다. | 표시 없음 |
| M9-3 프로필 읽기 | 같은 출력 10~12행. | 장면 M9-1과 같은 실행. | 10~12 `shared.read allow ok [200]`. `mesh-run-m9.json`의 `checks.profiles_seen`이 `true`다. | 기록 없음 | 세 비서가 공용 광장에서 서로의 프로필 세 건을 읽는다. | `web/mesh/fixtures/m9-state.json`의 `checks.profiles_seen`을 보여 준다. | 표시 없음 |
| M9-4 모임 성사 | 터미널 13~14행과 `jq .meetup`. | `jq .meetup "$RUN/mesh-run-m9.json"` | 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`. `text`는 '토요일 오후 3시 모임 제안', `kind`는 `meetup`, `signed_by`는 owner-A·B·C다. | 기록 없음 | 비서 A가 낸 모임 제안에 주인 세 명이 모두 서명하자 공용에 제안이 오르고 모임이 성사된다. | `web/mesh/fixtures/m9-state.json`의 `meetup`을 보여 준다. | 표시 없음 |
| M9-5 서명 누락 | 터미널 15행과 `jq .rejected`. | `jq .rejected "$RUN/mesh-run-m9.json"` | 15 `meetup.propose deny missing_owner_signature [403]`. `approvals`는 owner-A·B뿐이다. `checks.rejected_text_in_shared`는 0이다. | 기록 없음 | 주인 C의 서명이 빠진 일요일 모임 제안은 거부되고 공용에 오르지 않는다. | `web/mesh/fixtures/m9-state.json`의 `rejected`를 보여 준다. | 표시 없음 |
| M9-6 쓰기 거부 | 터미널 16~18행. | 장면 M9-1과 같은 실행. | 16 `private.read allow ok [200]`, 17 `memory.write deny no_write_down [403]`, 18 `meetup.propose deny no_write_down [403]`. | 기록 없음 | 개인 항목을 읽은 비서 A는 광장 쓰기도, 전원 서명 모임 제안도 할 수 없다. | `web/mesh/fixtures/m9-state.json`의 16~18단계를 보여 준다. | 표시 없음 |
| M9-7 유출 검사 | 터미널. 검사 값과 노드별 감사 루트. | `jq .checks "$RUN/mesh-run-m9.json"` | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`가 모두 0이고, `meeting_confirmed`, `chains_ok`, `steps_ok`가 `true`다. q500은 교차 연결 16건, `profiles_published`, `profiles_seen`, `missing_signature_rejected`, `no_write_down_plaza`, `no_write_down_meetup`도 `true`로 적는다. 마지막 행은 `ok`다. | 기록 없음 | 개인 원문은 공용, 감사, 로그, 결과 파일 어디에도 없다. | `web/mesh/fixtures/m9-state.json`의 `checks`와 `nodes`를 보여 준다. | 표시 없음 |
| M9-8 감사 루트 | 터미널. 재현 확인. | `"$PY" scripts/ci_scenario_roots.py M9` | `M9 감사 루트 일치`, 종료 코드 0. 다섯 노드 루트는 아래 M9 표와 같다. | 기록 없음 | 같은 시드로 두 번 돌리면 다섯 노드의 감사 루트가 핀과 같다. | 아래 M9 표를 읽어 준다. 결과 바이트는 `web/mesh/fixtures/m9-state.json`과 같다. | 표시 없음 |
| B3 공동구매 터미널 | 터미널에서 전원 서명과 T2 승인 전의 호출 수, 모의 판매 서버의 HTTP 402 상태 줄, 승인 뒤 결제 요약을 차례로 보여 준다. 표시는 모의 · `mock:test`. | 아래 B3 명령으로 HTTP 상태 줄을 저장하고 `rg`와 `jq`로 해당 줄과 요약을 보여 준다. | 일부 서명 및 T2 승인 전 판매 서버 호출과 헤더 생성은 각각 0건이다. 승인 뒤 402와 헤더 생성·검증·정산은 각각 1건이고 최종 HTTP 200 및 `payment_response`가 나온다. 분담 합계는 40126 KRW다. | 65 | 전원이 서명하고 결제 승인을 마치면 모의 판매 서버가 돌려준 402 조건을 대조해 결제한다. | 리허설에서 저장한 `b3-402.txt`와 `b3-x402.json`의 같은 부분을 재생한다. | 표시 없음 |
| B3 x402 화면 | 브라우저 `http://127.0.0.1:8768/`. 제목은 `B3 x402 모의 결제`. 순서는 첫 요청 `GET /premium-data`, HTTP 402, 전원 서명, `PAYMENT-SIGNATURE`를 붙인 재요청, HTTP 200이다. 배너는 `모의 결제, 테스트넷 이름만 사용`이고 노트는 `실행 기록 재생 · 모의 네트워크 mock:test`다. 표준 B3 JSON에서 헤더와 키는 미기록으로 나온다. 주소와 배너 문장은 x402 화면 README와 `web/x402view/index.html`에 있다. | 아래 B3 명령으로 `$TAKES/b3-x402.json`을 만든 뒤 `"$PY" web/x402view/server.py --result "$TAKES/b3-x402.json"`을 실행한다. | B3 터미널 행과 같은 판정이다. 판매 서버 호출 0건과 헤더 생성 0건은 승인 전이고, 승인 뒤 402·헤더 생성·검증·정산은 각 1건, 최종 HTTP 200, `payment_response`, 분담 합계 40126 KRW다. | B3 행 65초에 포함 | 모의 네트워크 화면에서 402 요구 다음에 전원 서명과 200 응답이 이어진다. | 리허설에서 저장한 `b3-402.txt`와 `b3-x402.json`의 같은 부분을 재생한다. | 표시 없음 |
| 감사 루트 대조 | 터미널에서 M1 감사 검증 결과와 B3 모의 KRW·x402 감사 루트를 차례로 보여 준다. 표시는 실행 기록 재생. | 아래 감사 명령으로 M1을 기준 픽스처와 대조하고 두 B3 루트를 나란히 표시한다. | M1 노드 루트 4개와 교차 연결 14건이 일치한다. 루트는 아래 M1 표다. 두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`으로 같다. | 35 | M1의 노드별 감사 루트를 기준 기록과 맞춰 보고 두 결제 방식의 감사 루트도 대조한다. | 저장한 `m1-verify.txt`와 두 B3 JSON의 `audit_root`를 재생한다. | 재녹화. 장면 11은 03:06.58–03:24.79이다. 03:18 터미널에 옛 gateway·shared·private-B 전체 루트가 있고, 번인 자막은 네 노드가 VM 기록과 같다고 말한다. 터미널, 비교표, 음성과 자막을 현재 HTML·대본으로 다시 만든다. q513은 이전 VM과 private-A만 같다고 적는다. PNG `scenes-v2/mesh-compare.png`도 대상이다. 비교표는 네 노드가 모두 VM과 같다고 표시된 상태다. |

q513은 장면 07(01:50)의 S1~S3 전체 루트와 `scenes-v2/term-replay-1.png`, `term-replay-2.png`, `d08-audit.png`의 S3 접두 `3f48bae7…579cc0`을 공식 핀과 같다고 적는다. 장면 08의 `d10-mesh.png`는 감사 루트 문자가 없고 레코드 수는 9 / 30 / 7 / 7이다. 이 순서표의 재녹화 표시는 위 두 행이다.

저장 기록으로 전환하는 장면에 실행 기록 재생을 붙인다. q485가 정한 x402 화면 표시는 모의 · `mock:test`다. 결제 실행의 판매 서버와 퍼실리테이터는 루프백에 있다. 공용에 오르는 M9 문구는 `plaza-profile.v1`, `meetup-propose.v1`의 닫힌 문구다. 개인 원문은 화면에 띄우지 않는다.

## 기준 값

M1은 q500 보고서의 seed 42, run_id `m1` 값이다. q485 순서표의 감사 장면은 노드 루트 4개와 교차 연결 14건 일치를 판정으로 둔다.

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 9 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| gateway | 30 | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | 7 | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | 7 | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

M9는 q500 장면 대본의 seed 42, run_id `m9` 값이다. q500 장면 대본은 `--default-ports` 유무와 관계없이 결과 바이트가 같다고 적는다.

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 6 | `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` |
| gateway | 31 | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| shared | 8 | `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` |
| private-B | 4 | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` |
| private-C | 4 | `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` |

B3 모의 KRW와 B3 x402의 감사 루트는 q485 순서표의 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다.

q505가 적은 프로세스 벽시계는 편집 초와 따로 둔다. M3은 3.327초와 3.040초, M7은 1.674초와 1.673초다. 1차와 2차의 노드 감사 루트는 서로 같고 `scripts/scenario_roots.json`의 해당 런과 같다. M3 앞 8자리는 gateway `d3f2c495`, private-A `11658266`, private-B `f4a036ab`, shared `dd0b5f89`, reject/gateway `aa9305a1`, reject/private-A `d951ffe0`, reject/private-B `9495e882`, reject/shared `48fe08db`다. M7 앞 8자리는 gateway `c6609199`, private-A `079ad407`, private-B `00000000`, shared `26ef323b`다.

## 촬영 준비

저장소 루트에서 실행한다. 리허설 기록은 `TAKES`에 보관한다. A1은 해당 대본의 다중 호스트 준비 절차를 따른다. 화면에는 도구 판정과 승인 결과를 띄우고 자격 증명과 승인 파일 내용은 숨긴다. 서버는 그 프로세스를 띄운 터미널에서 끝내고, 확인한 PID만 종료한다.

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
TAKES=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json > "$TAKES/m1-verify.txt"
GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" "$PY" web/chat/server.py
```

별도 터미널에서 같은 `PY`, `PYTHONPATH`, `TAKES`를 사용한다. A2·A4·B4는 표의 명령으로 기록을 만든 뒤 각각 아래 서버를 띄운다. 해당 장면이 끝나면 그 서버를 띄운 터미널에서 종료하고 다음 상태를 연다. 대체 화면에서는 표의 픽스처 경로를 `--state`에 지정한다.

```bash
SCENE=m3  # 다음 장면에서는 m4, m7을 각각 지정한다.
"$PY" web/mesh/server.py --state "$TAKES/$SCENE/mesh-run-$SCENE.json"
```

지도 주소는 `http://127.0.0.1:8767/`이다. A2의 성사 여부는 기록의 `checks.outcome`을 화면에 띄운다. q505는 `--run m3`이 그리는 `steps`가 수락 반복 12단계이고, 거절 반복은 같은 파일의 `reject`에 있다고 적는다.

M9 건강 검사와 시나리오는 같은 포트를 쓴다. 건강 검사 프로세스가 멈춘 뒤에 시나리오를 실행한다.

```bash
RUN=$(mktemp -d); rmdir "$RUN"
"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --run-id m9 --default-ports
```

B3 리허설에서 다음 명령으로 결제 기록을 저장한다. x402 호출의 HTTP 로그에서 판매 서버 응답 상태 줄만 골라 결제 요약과 함께 화면에 띄운다. 이어서 x402 화면 서버를 띄운다. 포트 8768은 x402 화면 README의 기본값이다.

```bash
"$PY" gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json > "$TAKES/b3-mock.json"
"$PY" -c 'import logging, runpy; logging.basicConfig(level=logging.WARNING); logging.getLogger("httpx").setLevel(logging.INFO); runpy.run_path("gateway/scripts/scenario_b3_copurchase.py", run_name="__main__")' \
  --seed 42 --payment x402 --json > "$TAKES/b3-x402.json" 2> "$TAKES/b3-http.log"
rg '/premium-data .* 402 ' "$TAKES/b3-http.log" > "$TAKES/b3-402.txt"
jq '.steps[] | select(.step_id == "b3.partial_release" or .step_id == "b3.payment_pending") |
    {step_id, decision, reason_code, merchant_calls, headers_built}' "$TAKES/b3-x402.json"
cat "$TAKES/b3-402.txt"
jq '{payment_amount, x402: (.x402 | {payment_required, headers_built, verify, settle, status, payment_response})}' "$TAKES/b3-x402.json"
"$PY" web/x402view/server.py --result "$TAKES/b3-x402.json"
```

감사 장면에서는 아래 출력을 쓴다. M1 검증은 리허설에서 M1 전체를 재현한 기록에 연결한다.

```bash
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json
jq -r '.audit_root' "$TAKES/b3-mock.json" "$TAKES/b3-x402.json"
```

## 5분 편집안

숫자로 적힌 예상 초의 합은 355초다. 5분은 300초다. 355초는 300초보다 길다. 본편을 300초로 맞추고 q485가 부록으로 옮긴 55초를 별도 영상에 둔다. x402 화면은 B3의 65초 안에 둔다. 본편 60초에는 402 상태 줄과 승인 뒤 정산을 화면에 두고, 결제 요약 필드별 설명 5초는 부록에 둔다.

| 장면 | 본편(초) | 부록으로 옮길 분량(초) | 편집 |
|---|---:|---:|---|
| M1 | 65 | 15 | 18단계 모두 순서대로 통과하고 단계별 설명 일부를 부록으로 옮긴다. 재녹화 장면 09·10의 노드 카드는 본편에 남긴다. |
| A1 | 45 | 10 | 두 CLI 화면과 실제 도구 판정을 유지하고 도구 입력·전환 대기를 줄인다. |
| A2 | 35 | 10 | 양쪽 성공 서명을 유지하고 거절 반복과 한쪽 수락 누락의 상세 화면을 부록에 둔다. |
| A4 | 30 | 5 | 게시와 거절 코드를 유지하고 version 설명을 부록에 둔다. |
| B4 | 30 | 10 | 직접 쓰기 거부와 공개 문구를 유지하고 MCP 개인 읽기 거부의 상세 화면을 부록에 둔다. |
| B3 터미널과 x402 화면 | 60 | 5 | 402 상태 줄과 승인 뒤 정산을 화면에서 유지하고 결제 요약 필드별 설명을 부록에 둔다. |
| 감사 루트 대조 | 35 | 0 | 두 대조 결과를 끝까지 보여 준다. 재녹화 장면 11은 본편에 남긴다. |
| M9-0~M9-8 | 0 | 편집 초 기록 없음 | 부록 영상. 판정은 위 M9 행을 쓴다. |
| B3 v2 eip155:84532 재생 | 0 | 5 | 부록. 대본 10행. 요약 카드 네트워크, 흐름 문구, 수취인 표시. 본편 초는 0이다. |
| B3 v1 eip155:84532 재생 | 0 | 5 | 부록. 대본 11행. 화면은 10행과 같다. 본편 초는 0이다. |

본편 초의 합은 65+45+35+30+30+60+35=300이다. 부록으로 옮기는 숫자 초의 합은 15+10+10+5+10+5=55이다. B3 v1·v2 eip155:84532 재생 두 행의 본편 초는 0이고 부록 초는 각 5이다. 이 부록 초의 합은 10이다. 본편 합 300은 그대로다.

q505 리허설은 M5(B1 인계)와 M8(B5 팀 공지)을 부록 후보로 둔다. M5는 13단계다. 단계 8은 403 `not_owner`, 단계 9는 403 `reserved_key`, 단계 13의 `read_omits_handoff`는 참이다. 벽시계는 1.839초와 1.736초다. M8은 8단계다. 단계 4는 403 `reserved_key`다. 단계 8의 `message_count`는 1, `live_send`는 거짓, `live_sends`는 0이다. 벽시계는 1.442초와 1.612초다. 두 런의 편집 배정 초는 q505에 없다. 화면 표시는 모의, 실행 기록 재생이다. q505가 적은 `scripts/ci_scenario_roots.py` stdout은 M3, M4, M5, M6, M7, M8, B3, B3-x402가 모두 `감사 루트 일치`다.

## 2026-12-07 24:00 KST 주인 2명 축소

주인 A와 B로 촬영할 때 아래 값을 적용한다. 시드 42로 두 번 실행하면 노드별 감사 루트, 레코드 수, 교차 연결 12건이 같다. 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다.

```sh
RUN=$(mktemp -d)
"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports
```

| 장면 | 2명 구성의 화면과 기대 판정 |
|---|---|
| M9-0 | 게이트웨이 9100, 공용 9101, 주인 A 9111, 주인 B 9112에서 네 노드가 건강 검사를 통과한다. |
| M9-1 | 1~3단계에서 주인 A가 서명해 공용 `plaza-board-game`에 ‘보드게임 관심 있음’을 게시한다. |
| M9-2 | 4~6단계에서 주인 B가 서명해 공용 `plaza-hiking`에 ‘산책 관심 있음’을 게시한다. |
| M9-3 | 10~11단계에서 비서 A와 B가 각각 공용 프로필 두 건을 읽는다. `profiles_seen=true`다. 7~9·12단계는 건너뛴다. |
| M9-4 | 13~14단계에서 ‘토요일 오후 3시 모임 제안’의 `signed_by`는 `["owner-A", "owner-B"]`다. 비서 B가 공용 제안을 읽고 `meeting_confirmed=true`다. |
| M9-5 | 15단계의 일요일 제안은 `missing_owner=owner-B`, `approvals=["owner-A"]`, `missing_owner_signature` 403이다. 거절된 제안의 공용 게시 건수는 0이다. |
| M9-6 | 16단계의 개인 읽기는 200이다. 17~18단계의 공용 쓰기와 전원 서명 모임 제안은 `no_write_down` 403이다. |
| M9-7 | 교차 연결은 12건이다. `chains_ok`와 `steps_ok`는 `true`이며 개인 원문과 시크릿 유출 건수는 모두 0이다. 노드별 감사 루트는 아래 표에 있다. |
| M9-8 | `"$PY" scripts/ci_scenario_roots.py M9-2owner`로 같은 시드의 두 실행을 아래 네 핀과 대조한다. 성공 시 `M9-2owner 감사 루트 일치`를 출력하고 종료 코드는 0이다. |

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 6 | `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` |
| gateway | 25 | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| shared | 6 | `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` |
| private-B | 4 | `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` |
