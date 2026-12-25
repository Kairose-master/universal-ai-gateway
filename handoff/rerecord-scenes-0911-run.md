# 재녹화 장면 09–11 실행 재점검

기준은 작업 시작 때 `integration/r21`의 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 이 커밋은 `f10a873`의 자손이다. 동결은 2026-12-09다. 작업 사본은 `/workspace/kakao-gateway/wt-q652`이다.

준비 문서는 `handoff/rerecord-readiness-0911.md`와 `handoff/rerecord-readiness-recheck.md`다. 후자의 파일 이름은 브리프의 `rerecord-readiness-0911-recheck.md`와 같다. 명령과 화면은 두 문서가 장면 09·10·11에 적은 항목이다. 서버는 `127.0.0.1`의 19009·19010이고 임시 디렉터리는 `/tmp/q652-run`이다. 채팅 서버 PID는 2581546, 2588782이고 화면을 읽은 뒤 그 두 PID만 종료했다. 종료 확인 때 두 프로세스는 없었다. 파이썬은 `/home/box/gate-venv-t/bin/python`이고 지도 명령의 `PYTHONPATH`는 `gateway:.`이다.

M1 노드 루트 네 개와 B3 `audit_root`는 준비 문서의 값과 같다. 공식 S1~S3 핀과 기존 시험 기대값은 바꾸지 않았고, 이번 명령의 출력도 그 핀과 달랐던 값이 없다.

## 장면 표

| 장면 | 항목 | 문서의 상태 | 실제 실행 결과 | 판정 |
| --- | --- | --- | --- | --- |
| 09 | 입력 `mesh/fixtures/m1-state.sample.json` | 대조 기준. `test -e` 통과. 시드 42, run_id m1. | 파일 있음. 시드 42, run_id m1, 단계 18. 노드 루트 private-A `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` 9건, gateway `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` 30건, shared `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` 7건, private-B `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` 7건. | 일치 |
| 09 | 입력 `mesh/run_demo.py` | `test -e` 통과. | 파일 있음. | 일치 |
| 09 | 명령 `mesh.run_demo --help` | 종료 코드 0. 인자는 `--dir`, `--json`, `--seed`, `--run-id`. | 종료 코드 0. 도움말에 `--dir`, `--json`, `--seed`, `--run-id`가 있다. | 일치 |
| 09 | 명령 `"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1` | 출력 `$TAKES/m1/mesh-run.json`. 지시서 09 블록 `bash -n` 통과. | `bash -n` 종료 코드 0. 실행 디렉터리는 `/tmp/q652-run/s09/m1`. 종료 코드 0. 8행은 `private.read deny not_owner`, 16행은 `declassify.commit allow ok`. `mesh-run.json`은 샘플 픽스처와 바이트가 같다. | 일치 |
| 09 | 명령 `web/chat/server.py` | `--help`는 인자를 읽지 않고 서버를 띄운다. 포트 기본값은 `web/chat/server.py:531`의 8766. 첫 줄은 `모드: 예시(not_configured)`. | `CHAT_HOST=127.0.0.1` `CHAT_PORT=19009`로 `web/chat/server.py --help`를 실행했다. PID 2581546. 첫 줄 `모드: 예시(not_configured)`, 둘째 줄 `http://127.0.0.1:19009`. `:531`은 `listen_port(..., 8766)`이다. `:516-535`는 `make_server`와 `serve_forever`이다. 8766은 열지 않았다. | 일치 |
| 09 | 화면 `http://127.0.0.1:8766/mesh/?step=1`부터 18단계 | 카드 접두 084e23a8e2c7, 38b467e19b1d, b9f0cec95a7c, 2e6bdebad953. 감사 9·30·7·7건. 단계 1·4·11 제목은 지시서와 같다. | 같은 경로를 19009에서 열었다. 18단계 모두 HTTP 200. 헤드리스 크롬이 그린 제목은 1 개인 일정 2건 저장, 2 개인 일정 읽기 owner-A taint L3, 3 읽은 일정을 공용에 그대로 쓰기 시도, 4 기밀 해제 요청: 화요일 오후, 5 주인 A 승인 → 공용에 '화요일 오후 가능', 6 공용 읽기 '화요일 오후 가능'만 보임, 7 회의 제안 공용 쓰기, 8 비서 B가 개인 A 읽기 시도, 9 토큰 없이 개인 A 읽기, 10 7단계 Intent 재전송, 11 공용 노드에 직접 커밋, 12 개인 일정 저장 화요일 15:00–16:00 비어 있음, 13 개인 일정 읽기 owner-B taint L3, 14 회의 수락을 공용에 직접 쓰기 시도, 15 기밀 해제 요청 회의 답, 16 주인 B 승인 → 공용에 '화요일 오후 3시 수락', 17 공용 읽기 회의 성사, 18 비서 A가 개인 B 읽기 시도. 18단계의 `.node-root`와 감사 건수는 문서의 네 값과 같다. 사유 코드는 3 `no_write_down`, 8 `not_owner`, 9 `no_token`, 10 `replay`, 11 `not_gateway`, 14 `no_write_down`, 18 `not_owner`. `GET /api/state`는 단계 18이다. | 일치 |
| 09 | 화면 파일 `web/mesh/static/index.html`, `memory_map.js` | `test -e` 통과. | 두 파일 있음. | 일치 |
| 09 | 화면 클립 `scenes_v2.py:38` | `("clip", "mesh", 0, 73)`. 재점검 문서는 `None`까지 적는다. | 저장소 밖 `/workspace/kakao-gateway/media/explainer/tools/scenes_v2.py:38`은 `("clip", "mesh", 0, 73, None)`. 작업 사본의 같은 경로는 없다. | 일치 |
| 09 | 화면 기존 프레임 `rec21/mesh` | 준비 문서는 PNG 프레임 109개. 재점검 문서는 파일 109개, PNG 107개, `.json` 1개, `.txt` 1개, 수정 시각 2026-12-03. | 파일 109개, PNG 107개, `.json` 1개, `.txt` 1개. 디렉터리 수정 시각 2026-12-03 19:26:32. | 준비 문서 어긋남. 재점검 문서 일치 |
| 09 | 기존 녹화 URL | `rec21/rec-result-mesh.json`의 `url_after_click`은 `http://127.0.0.1:18861/mesh/`. 지시서는 8766. | 키는 `mesh.url_after_click`이고 값은 `http://127.0.0.1:18861/mesh/`. | 일치 |
| 09 | 자막 `rerecord-subtitle-draft.md:13-22` | 10줄. | 13행부터 22행까지 10줄이고 장면은 09 메모리 지도다. | 일치 |
| 10 | 입력 `$TAKES/m1/mesh-run.json` | 09와 같은 상태 파일. 샘플과 바이트가 같다. | `/tmp/q652-run/s10/m1`에 시드 42, run_id m1로 다시 실행했다. 종료 코드 0. s09 상태 파일, s10 상태 파일, 샘플 픽스처의 바이트가 같다. | 일치 |
| 10 | 화면 `?view=split&step=8`, `13`, `16`, `18` | 지시서와 재점검 문서의 초안은 네 단계 또는 8·16. 준비 문서와 재점검 문서는 순서표 `:11` 명령 칸이 `step=13`, `step=18`만 적는다고 한다. | 19010에서 네 주소 모두 HTTP 200. 제목은 8 비서 B가 개인 A 읽기 시도, 13 개인 일정 읽기 owner-B taint L3, 16 주인 B 승인 → 공용에 '화요일 오후 3시 수락', 18 비서 A가 개인 B 읽기 시도. 열 제목은 컴퓨터 A 시점, 공유 메모리 지도, 컴퓨터 B 시점. 카드 접두와 감사 건수는 09와 같다. 사유 코드는 8 `not_owner`, 13 `ok`, 16 `ok`, 18 `not_owner`. 순서표 `:11` 명령 칸에는 `step=1`, `step=8`, `step=13`, `step=16`, `step=18`이 있다. | 화면 일치. 순서표 설명은 어긋남 |
| 10 | 코드 `memory_map.js:39` | `view=split`을 읽는다. `:178`, `:329`는 열 순서. | `:39`는 `get("view") === "split"`. `:178`은 분할 때 `컴퓨터 ${machine} 시점`. `:329`는 컴퓨터 A, 지도, 컴퓨터 B 순서로 붙인다. | 일치 |
| 10 | 화면 클립 `scenes_v2.py:45` | `("clip", "mesh", 73, 106)`. 재점검 문서는 `None`까지 적는다. | 저장소 밖 `:45`는 `("clip", "mesh", 73, 106, None)`. | 일치 |
| 10 | 자막 `:23-28` | 6줄. `:25`는 `?view=split&step=8`, `:26`은 `?view=split&step=16`. | 23행부터 28행까지 6줄. `:25`와 `:26`에 그 주소가 있다. | 일치 |
| 11 | 명령 `run_demo` 두 번, `verify_audit`, `cmp` | 종료 코드 0. `cmp` 출력 `same`. 두 JSON의 루트는 위 M1 값. `links` 14, `errors` 빈 배열. 샘플과 바이트가 같다. | `/tmp/q652-run/s11a`와 `s11b`에 `--seed 42 --run-id m1 --json`. 두 `run_demo`와 두 `verify_audit`의 종료 코드는 0. 두 stdout JSON은 같다. `ok` true, `links` 14, `errors` []. `cmp` 종료 코드 0. 두 `mesh-run.json`과 샘플의 바이트가 같다. | 일치 |
| 11 | 명령 `mesh.verify_audit --help` | 종료 코드 0. 인자는 `dir`, `--expect`. | 종료 코드 0. 위치 인자 `dir`, 옵션 `--expect`. | 일치 |
| 11 | 명령 지시서 11 블록, term-1 블록, 순서표 bash 블록 5개 | `bash -n` 종료 코드 0. 줄 범위는 지시서 `:41-50`·`:54-60`, 순서표 `:62-69`·`:73-76`·`:82-85`·`:89-99`·`:103-106`. | 여덟 블록 모두 `bash -n` 종료 코드 0. 서버를 띄우는 블록은 문법 검사만 했다. | 일치 |
| 11 | 입력 `runs/kmesh-vm-20261203/mesh-run.json` | 시드 42, run_id m1. private-A만 루트가 같고 레코드 수는 네 노드 모두 같다. | 파일 있음. 시드 42, run_id m1, 단계 18. private-A `root_eq` true `records_eq` true `sha256:084e23a8…eff088`. gateway·shared·private-B는 `root_eq` false, `records_eq` true. 짧은 표기는 `sha256:38b467e1…24d849`, `sha256:b9f0cec9…c5bdd3`, `sha256:2e6bdeba…209ffa`. | 일치 |
| 11 | 화면 HTML·PNG `mesh-term-0`~`3`, `mesh-compare` | 작업 사본과 `/workspace/kakao-gateway/media/explainer/scenes-v2/` 양쪽에 `.html`과 `.png` 10개가 있다. | 10개 경로가 양쪽에 있다. PNG 10개는 1920×1080. 작업 사본 `mesh-term-2.html`은 `mesh-term-1.html`과 바이트가 같다. 작업 사본 term-1·term-3 HTML에 gateway `38b467e1…24d849`가 있고 term-3에 `same`이 있다. 저장소 밖 term-1·term-2·term-3·mesh-compare HTML에는 옛 gateway `91cb169e`가 있고 현재 `38b467e1`은 없다. 저장소 밖 `mesh-compare.html`은 네 노드를 같음으로 그린다. 작업 사본 `mesh-compare.html`은 private-A 같음, gateway·shared·private-B 다름이다. 헤드리스 크롬으로 작업 사본 HTML 다섯 개를 열었고 종료 코드는 0이다. | 존재는 일치. 양쪽 바이트는 문서가 같은 파일이라고 적지 않았다 |
| 11 | 화면 조립 `scenes_v2.py:49` | 부품은 `mesh-term-0.png` 2.0초, `mesh-term-1.png` 3.0초, `mesh-term-3.png`, `mesh-compare.png`. 작업 사본에는 `media/explainer/tools/scenes_v2.py`가 없다. | 작업 사본 경로 `test -e` 실패. 저장소 밖 `:49`의 부품은 문서와 같다. `mesh-term-2.png`는 그 목록에 없다. | 일치 |
| 11 | 자막 장면 11과 mesh-compare 줄 범위 | 준비 문서는 `:29-35` 7줄, mesh-compare `:36-41` 6줄. 재점검 문서는 `:29-36` 8줄, mesh-compare `:37-42` 6줄. | 29행부터 36행까지 8줄이 장면 11이고, 37행부터 42행까지 6줄이 mesh-compare다. `:35`는 두 B3 루트 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. | 준비 문서 어긋남. 재점검 문서 일치 |
| 11 | 명령 B3 리허설과 `scripts/ci_scenario_roots.py B3 B3-x402` | 두 `audit_root`는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`. 출력은 `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`. `scenario_b3_copurchase --help` 인자는 `--json`, `--seed`, `--payment {mock,x402}`, `--x402-version`, `--x402-network`. | 저장소 루트에서 순서표 `:90-92`를 `/tmp/q652-run/b3-mock.json`, `b3-x402.json`에 실행했다. 종료 코드 0. 두 `audit_root`는 그 값이다. `PYTHONPATH` 없이 `scripts/ci_scenario_roots.py B3 B3-x402`는 각 런을 두 번 실행하고 종료 코드 0, 두 줄 모두 `감사 루트 일치`. `gateway/`에서 `PYTHONPATH` 없이 `--help` 종료 코드 0. 인자는 문서와 같다. | 일치 |
| 11 | 입력 `scripts/scenario_roots.json`의 B3 핀 | `:43-48`의 `B3`, `B3-x402` gateway 핀이 위 해시. | 실행 루트와 핀이 같다. 이번 범위에서 그 파일의 diff는 없다. | 일치 |
| 09–11 | `handoff/proposal-marks-priority.md` | 준비 문서는 기준 `18bf70b`에 이 파일이 없고, 장면 09~11 항목도 없다고 한다. | `18bf70b`에는 이 경로가 없다. 현재 `a403576`에는 `6b62689`의 파일이 있다. 본문에 장면 09·10·11 항목은 없다. | 일치 |

## 게이트와 시험

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`의 종료 코드는 0이다. 출력은 `rerecord | PASS`, pytest·mutants·roots·gitleaks·p23·diffcheck는 `SKIP`, `OVERALL: PASS`다. 로그는 `/tmp/q652-run/ci-rerecord.log`다.

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rerecord_step_numbers.py -q -n 4`의 종료 코드는 0이다. 1개 통과. 로그는 `/tmp/q652-run/pytest-rerecord.log`다. 순서표 `:11`에 자막의 `step=8`, `step=16`이 있어 이 시험의 부분집합 검사가 통과한다.

새 시험은 넣지 않았다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 바꾸지 않았다. `gateway/gateway` 제품 코드를 바꾸지 않아 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다.

## 인용 커밋 이후 변경

비교 끝은 작업 시작 때의 `integration/r21`인 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`이다. 이 브랜치의 보고서 커밋은 넣지 않았다.

장면 명령·화면·입력에 해당하는 경로만 추리면 다음과 같다.

| 기준 | 경로 | 장면에 주는 영향 |
| --- | --- | --- |
| `18bf70b`와 `f636ece` 공통 | `handoff/memory-split/recording-order-r22-final.md` 2줄 | 영향 있음. `0967cf2`가 `:11` 명령 칸에 `step=8`·`step=16`을 넣고, PNG 문장을 `mesh-term-0.png`·`mesh-term-1.png`·`mesh-term-3.png`는 장면 11에 둔다고 고쳤다. 실행 루트와 화면 코드는 그대로다. |
| `18bf70b`만 | `handoff/memory-split/rerecord-subtitle-draft.md` | 영향 있음. 장면 10 `:25`·`:26` 근거에 주소가 붙고, 장면 11에 B3 루트 한 줄이 생겨 mesh-compare가 `:37`로 밀린다. `f636ece` 이후에는 이 파일의 diff가 없다. |
| `18bf70b`와 `f636ece` 공통 | `scripts/ci_scenario_roots.py` 2줄 | 영향 없음. `--help`의 첫 단어가 `Usage`로 바뀌었고, B3를 두 번 실행해 핀과 대조하는 동작은 같다. |
| `f636ece` 이후 | `gateway/tests/test_rerecord_step_numbers.py` | 영향 없음. 장면 화면을 바꾸지 않고 문서의 `step=` 번호를 검사한다. 이번 실행에서 1개 통과. |
| `f636ece` 이후 | `handoff/memory-split/x402-demo-script.md` | 영향 없음. 결제 요약의 기대 문장에서 수취인·통화 표기가 빠졌고, 감사 루트 `ef43fa5b`는 같다. |
| `f636ece` 이후 | `mesh/README.md`, `web/mesh/README.md`, `web/chat/README.md` | 영향 없음. 장면 09가 쓰는 `web/chat/server.py`와 `memory_map.js`, 포트 8766 기본값은 diff가 없다. |
| 두 기준 모두 | `mesh/run_demo.py`, `mesh/verify_audit.py`, `mesh/fixtures/m1-state.sample.json`, `web/chat/server.py`, `web/mesh/static/`, `gateway/scripts/scenario_b3_copurchase.py`, `scripts/scenario_roots.json`, `media/explainer`, `rerecord-shotlist.md` | diff 없음. 장면 09–11의 실행 루트와 지도 화면은 이 범위에서 바뀌지 않았다. |

`git diff --stat f636ece6986b3b2cb1f847db8da4d032dd4a32e7..a40357668cd85292c306d88dce1e2ea9ef6c84d9`

```text
 .github/workflows/live-p23.yml                     |   2 +-
 README.md                                          |   7 +
 deploy/env_check.py                                |   5 +
 deploy/smoke_local.py                              |   5 +
 deploy/startup_check.py                            |   6 +
 deploy/tests/test_dockerfile_copy_imports.py       |  76 +++
 deploy/tests/test_startup_check.py                 |  65 +-
 docs/README.md                                     |   9 +-
 docs/builder.md                                    |  10 +-
 gateway/gateway/demo.py                            |   4 +
 gateway/scripts/endpoint_watch.py                  |   5 +
 gateway/scripts/eval_cedar.py                      |   5 +
 gateway/scripts/metrics.py                         |   5 +
 gateway/scripts/record_demo.py                     |   5 +
 gateway/scripts/replay_audit_root.py               |   5 +
 gateway/scripts/resign_fixtures.py                 |   5 +
 gateway/scripts/verify_ir_signatures.py            |   5 +
 gateway/tests/test_ci_gate_stages.py               | 134 +++++
 gateway/tests/test_freeze_check_script.py          |  89 +++
 gateway/tests/test_properties_nodes_exist.py       |  82 +++
 gateway/tests/test_recording_order_commands.py     | 122 ++++
 gateway/tests/test_report_commit_shas.py           |   2 +
 gateway/tests/test_rerecord_step_numbers.py        |  34 ++
 .../tests/test_scenario_roots_env_independence.py  |  77 +++
 gateway/tests/test_scripts_help.py                 | 121 ++++
 handoff/clean-clone-repro-1204.md                  | 150 +++++
 handoff/decision-packet-1206-1207.md               | 165 ++++++
 handoff/doc-commands-audit.md                      |  77 +++
 handoff/freeze-timeline-1204-1209.md               | 324 ++++++++++
 handoff/memory-split/recording-order-r22-final.md  |   2 +-
 handoff/memory-split/x402-demo-script.md           |   2 +-
 handoff/proposal-refs-audit.md                     | 653 +++++++++++++++++++++
 handoff/q621-report.md                             |  56 ++
 handoff/q627-report.md                             |  18 +
 handoff/q628-report.md                             |  35 ++
 handoff/q629-report.md                             |  19 +
 handoff/q630-report.md                             |  71 +++
 handoff/q631-report.md                             |  10 +
 handoff/q632-report.md                             |  11 +
 handoff/q633-report.md                             |  62 ++
 handoff/q634-report.md                             |  27 +
 handoff/q635-report.md                             |  81 +++
 handoff/q636-report.md                             |  42 ++
 handoff/q637-report.md                             |  29 +
 handoff/q638-report.md                             | 134 +++++
 handoff/q641-report.md                             |  44 ++
 handoff/q643-report.md                             |  54 ++
 handoff/q645-report.md                             |  45 ++
 handoff/q647-report.md                             |  24 +
 handoff/queue-runner-143-proposal.md               |  52 +-
 handoff/r22-batch9-report.md                       |  15 +
 handoff/rerecord-readiness-recheck.md              |  35 ++
 handoff/security-audit-r22-request.md              |   4 +-
 handoff/web-surfaces-check.md                      | 210 +++++++
 handoff/x402-demo-script-check.md                  |  25 +
 mesh/README.md                                     |   9 +-
 proposal/00_toc.md                                 |  14 +-
 proposal/01_problem.md                             |   2 +-
 proposal/02_impl_status.md                         |  98 ++--
 proposal/03_scenario_matrix.md                     |   2 +-
 scripts/ci_scenario_roots.py                       |   2 +-
 scripts/final4.sh                                  |   7 +
 scripts/freeze_check.sh                            | 105 ++++
 scripts/metrics_leak_bits.py                       |   5 +
 security/properties.md                             |  30 +
 web/chat/README.md                                 |  18 +-
 web/mesh/README.md                                 |   8 +-
 web/x402view/README.md                             |   1 +
 68 files changed, 3545 insertions(+), 117 deletions(-)
```

`git diff --stat 18bf70bc26e07624a5915b2942e4fc91f40e3593..a40357668cd85292c306d88dce1e2ea9ef6c84d9`의 합계는 `115 files changed, 6576 insertions(+), 163 deletions(-)`이다. 장면 파일만의 합계는 위 표의 네 경로, `48 insertions, 4 deletions`이다.
