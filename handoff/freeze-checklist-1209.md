# 2026-12-09 동결 점검표

동결일은 2026-12-09이다. 이 점검표를 만든 기준 커밋은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`가 이 값을 출력했다. 속성 ID는 (속성 ID 없음)이다. q613은 기준 `787101640f838e22980512fb78e5495552ef1650`에서 이 점검표를 `docs/freeze-checklist.md`와 대조하고 고쳤다. 대조 표는 `handoff/freeze-checklist-diff.md`이다. 명령은 저장소 루트에서 실행한다. 근거: `handoff/r22-batch8-report.md`, `handoff/freeze-hotfix-procedure.md`.

## (a) 게이트 명령

`716bcf8`는 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 근거: `handoff/r22-batch3-report.md`.

| 항목 | 명령 | 통과로 기록된 결과 | 근거 |
| --- | --- | --- | --- |
| ci_gate --skip-mutants | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants` | 배치8은 OVERALL PASS를 기록한다. pytest, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean이 그 기록에 있다. | `handoff/r22-batch8-report.md`, `handoff/freeze-hotfix-procedure.md`, `scripts/ci_gate.sh` |
| final4 PY= | `LOGDIR="$(mktemp -d)" PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh` | `PY`는 이 인터프리터다. `LOGDIR`를 주지 않으면 기본값 `/tmp/r13-verify`를 다른 실행과 함께 쓴다. 그래서 명령은 `LOGDIR`를 새 임시 디렉터리로 준다. 종합 로그는 `$LOGDIR/final4.log`이다. `bash scripts/final4.sh --help`는 사용법 두 줄을 출력하고 종료 코드 0이다. 인자 없이 전체 단계를 실행한다. 통과 마지막 줄로 기록된 문구는 `DONE OVERALL=PASS`이다. | `handoff/r22-batch3-report.md`, `handoff/q552-report.md`, `handoff/freeze-hotfix-procedure.md`, `scripts/final4.sh` |
| git diff --check | `git diff --check HEAD`<br>`git diff --check 716bcf8...HEAD` | 첫 줄은 커밋하지 않은 변경, 둘째 줄은 기준 이후 커밋을 검사한다. `ci_gate.sh`의 diffcheck 단계는 `GATE_DIFF_BASE`가 있을 때 두 검사를 모두 하고, `final4.sh`는 첫 줄만 한다. 배치8은 통과를 기록한다. | `handoff/r22-batch8-report.md`, `scripts/ci_gate.sh`, `scripts/final4.sh` |
| ci_scenario_roots | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 시드 42로 등록 런을 각각 두 번 실행해 두 감사 루트와 `scripts/scenario_roots.json`을 대조한다. 배치8은 13/13 일치, rc=0을 기록한다. `--help`가 나열하는 런은 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia이다. | `handoff/r22-batch8-report.md`, `scripts/ci_scenario_roots.py`, `handoff/freeze-hotfix-procedure.md` |
| P23 핀 재계산 | `git rev-parse HEAD:gateway` | 출력 40자를 아래 두 위치에 적는다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 워크플로 줄을 읽고 두 번째 사본을 두지 않는다. 워크플로만 커밋한 뒤 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23`를 실행한다. | `handoff/pins-inventory.md`, `handoff/freeze-hotfix-procedure.md`, `handoff/r22-batch8-report.md` |

P23 기록 위치 두 곳.

1. `.github/workflows/live-p23.yml`의 `expected_tree=`이다. q613 기준 `7871016`에서 그 값과 `git rev-parse HEAD:gateway`는 `c1f5ad9aed9646b445789479eb4197bc522cc925`이다. `gateway/` 아래가 바뀌면 이 값도 바뀌므로 동결 날에는 `ci_gate.sh --only p23`의 `expected=`·`actual=` 출력으로 확인한다. 근거: `handoff/pins-inventory.md`, `.github/workflows/live-p23.yml`, `handoff/security-audit-r22-request.md`.
2. `handoff/security-audit-r22-request.md` 266행 `expected=`와 267행 `actual=`이다. 배치8은 요청서 P23 값 266~267행을 핀과 같이 갱신한다고 적는다. 근거: `handoff/r22-batch8-report.md`, `handoff/security-audit-r22-request.md`.

## (b) 브랜치 상태

일치 확인 명령.

```bash
git rev-parse integration/r21 feat/r21-multihost
```

두 줄이 같으면 배치1이 적은 `feat/r21-multihost = integration/r21` 상태다. 근거: `handoff/r22-batch1-report.md`.

작업 사본 경로가 있을 때의 확인 명령.

```bash
git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD
git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD
```

`wt-r21`은 `feat/r21-multihost`이고 `wt-int21`은 `integration/r21`이다. 근거: `handoff/proposal-numbers-check.md`, `handoff/q586-report.md`.

올리는 방법은 일반 push다. 배치4와 배치5는 `feat/r21-multihost`와 같은 커밋으로 push한다고 적는다. 근거: `handoff/r22-batch4-report.md`, `handoff/r22-batch5-report.md`.

## (c) 결정 일정

| 시각 | 기록 | 근거 |
| --- | --- | --- |
| 2026-12-06 저녁 | x402 축소 판단이다. 배치6은 이 시각의 판단과 12/7 24:00 M9 축소를 한 줄에 적고, q565 핀과 q583 값 반영, 판단 시트 q580을 가리킨다. 배치8은 12/6 저녁 x402 판단의 상태표를 q597로 적는다. 이 트리에 있는 범위 기록은 배치3의 x402 진행과 축소 판단 시트의 x402 완료 범위 행이다. | `handoff/r22-batch6-report.md`, `handoff/r22-batch8-report.md`, `handoff/r22-batch3-report.md`, `handoff/m9-fallback-decision.md` |
| 2026-12-07 24:00 (Asia/Seoul) | M9 주인 2명 대체안이다. q500은 이 시각까지 3명 런이 integration/r21에 없으면 주인 A·B와 포트 9111/9112만 남기고, `PROFILE_SLOTS`와 `OWNERS`에서 C를 빼고, 서명 누락을 주인 B로 바꾸며, 핀과 픽스처를 다시 만든다고 적는다. 순서표 축소 절은 그 2명 구성의 장면 값과 네 노드 감사 루트를 적는다. 배치8은 12/7 24:00 M9 축소 시트를 q589로 남긴다. | `handoff/q500-report.md`, `handoff/memory-split/recording-order-r22-final.md`, `handoff/r22-batch8-report.md`, `handoff/m9-fallback-decision.md` |
| 2026-12-07 | 보안 검증 요청서의 경로는 `handoff/security-audit-r22-request.md`이다. 파일 첫 줄은 `초안, 발송 전 사용자 확인 필요`이다. 발송 여부는 이 점검표가 정하지 않는다. | `handoff/security-audit-r22-request.md`, `handoff/r22-batch8-report.md` |

## (d) 남은 작업

재녹화 장면 09~11. 배치8은 대본·자막 수정이 q586으로 반영됐고 저장소 밖 장면 09~11 재촬영이 남았다고 적는다. 장면 09는 02:15.18–02:49.67, 장면 10은 02:49.67–03:06.58, 장면 11은 03:06.58–03:24.79이다. 촬영 지시서에 시작 파일, 명령, 화면 접두사, 자막, 길이가 있다. 근거: `handoff/r22-batch8-report.md`, `handoff/q513-report.md`, `handoff/memory-split/rerecord-shotlist.md`.

기획서 표시. 배치8은 근거 표시 우선순위를 다음 통합으로 남긴다. 네 표시의 파일별 집계는 `scripts/proposal_marks.py`이고 정의 행은 LIVE-P495이다. 숫자 불일치 반영은 q598 보고서가 기획서 두 파일의 시험 수와 기준 커밋을 갱신했다고 적는다. 근거: `handoff/r22-batch8-report.md`, `handoff/q584-report.md`, `scripts/proposal_marks.py`, `security/properties.md`, `handoff/q598-report.md`.

빌더 문서. 배치8은 빌더 문서 어긋남 정리 q592~q595와 컨테이너 안 mcp 표면 점검 q596을 동결 전 남은 일로 적는다. 이 트리의 후속 기록은 `deploy/BUILDER.md`의 포트·시간 제한, 점검 절차서의 복사 목록·데모 포트·오류 JSON, `gateway/docs/deploy.md`의 `docs/builder.md` 링크, 컨테이너 스모크의 MCP 표면 단계다. 어긋남 분류 표는 워크스루 분류에 있다. 근거: `handoff/r22-batch8-report.md`, `handoff/q594-report.md`, `handoff/q601-report.md`, `handoff/q602-report.md`, `handoff/q596-report.md`, `handoff/memory-split/walkthrough-triage.md`, `deploy/BUILDER.md`, `docs/builder-endpoint-runbook.md`, `docs/builder.md`, `gateway/docs/deploy.md`.

## (e) 알려진 부하 실패

`tests/test_c11_leak_bits.py::test_p76_leak_bits` 한 건. 배치8의 final4(`LOGDIR=/tmp/r22b8-verify`)에서 기본 pytest 1회가 하위 프로세스 SIGTERM(신호 15)으로 실패했다. 배치8은 박스 공용 부하의 환경 플레이크로 기록하고, 같은 시험의 단독 3/3 통과와 같은 final4의 tmp 판 pytest 1489 passed를 적는다. 근거: `handoff/r22-batch8-report.md`, `gateway/tests/test_c11_leak_bits.py`.

단독 재실행은 그 노드만 세 번 돌린다. 이 인터프리터에는 `pytest-repeat`가 없어서 셸 반복으로 세 번 실행한다.

```bash
cd gateway && for i in 1 2 3; do /home/box/gate-venv-t/bin/python -m pytest tests/test_c11_leak_bits.py::test_p76_leak_bits -q -n 4 || break; done
```

pytest 호출 형태는 요청서의 `cd gateway` 행과 같다. 근거: `handoff/security-audit-r22-request.md`, `handoff/r22-batch8-report.md`.

`test_readme_commands_exist`의 import 시간 초과. `gateway/tests/test_readme_commands_exist.py`의 import 프로브가 `timeout`을 넘기면 실패 문구는 `import 시간 초과`이다. 현재 `timeout`은 60초이다. 커밋 `d039061`은 이 값을 60초로 올렸다. 근거: `gateway/tests/test_readme_commands_exist.py`.

단독 재실행.

```bash
cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_readme_commands_exist.py -q -n 4
```

근거: `handoff/security-audit-r22-request.md`, `gateway/tests/test_readme_commands_exist.py`.

## (f) docs 점검표에만 있는 항목

아래 항목은 `docs/freeze-checklist.md`의 명령 표에만 있다. 명령은 그 문서의 해당 순서 번호를 그대로 쓴다. 이 점검표는 명령을 다시 적지 않는다. `gateway/tests/test_doc_commands_dryrun.py`가 그 문서의 명령 문자열을 검사하므로 그 문서가 원본이다.

| docs 순서 | 점검 | 비고 |
| ---: | --- | --- |
| 1 | 속성 ID 중복·번호 건너뜀 | 중복 0건이 통과 조건이다. |
| 2 | 속성 ID 문서 참조 시험 | |
| 3 | 예약 접두사·슬롯·완성 키 | `mesh.common.KEY_RE`로 검사한다. |
| 4 | `mesh/tests/test_rules_registry.py` | |
| 5 | 제품 코드 변경 확인 | 경로가 출력되면 변이 검사가 필요하다. 래퍼는 저장소 밖 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`에 있다. 작업 사본 루트 기준 `handoff/hr/mutlock2.sh`에는 파일이 없다. |
| 7 | M1 18단계 감사 루트 | |
| 8 | `ci_gate.sh --only roots` | S1~S3 q94 핀과 M9를 대조한다. |
| 10 | `ci_gate.sh --only gitleaks` | |
| 11 | `ci_gate.sh --only pytest` | |
| 13 | `ci_gate.sh --only rerecord` | |
| - | final4 단계 표, 동결 뒤 변경 기준 | |

docs 점검표 9번의 `ci_scenario_roots.py` 실행 항목 수 12개와 6번의 P23 값 `7c31661…`은 q613 기준 저장소와 다르다. q613 기준의 실행 항목은 13개이고 P23 값은 `c1f5ad9aed9646b445789479eb4197bc522cc925`이다. 2026-12-04 모의 실행이 고정한 `5b03e78718635c438800cd586cceb6ba482e3154`에서 `git rev-parse HEAD:gateway`와 워크플로 `expected_tree`는 `04a0ad35ae0e41f173fe5b079f23b9f871a99246`이다. 근거: `handoff/freeze-checklist-diff.md`, `handoff/freeze-dryrun-full-1204.md`.

## (g) UI·재녹화 도구

q825가 추가한 절이다. 대상은 이번 통합에 병합된 UI 개편(q785·q786·q793·q812·q813·q815·q817), 아바타 광장(q790·q803·q811·q814), 재녹화 상태 고정 도구(q805), 실제 AI 스모크(q806), UI 점검 도구(q794·q797·q800·q808·q819)다. 실행 결과 열과 소요 시간은 기준 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`에서 2026-12-04 19:56 KST에 저장소 루트에서 실행한 값이다. 실제 AI 행은 `OMNIROUTE_API_KEY`를 뺀 환경에서 실행했다. 소요 시간은 그 실행의 벽시계 시간이고 박스 부하에 따라 달라진다. 이 절의 스크립트 경로와 `--help`는 LIVE-P672 시험 `gateway/tests/test_freeze_checklist_ui_tools.py`가 확인한다. 근거: `handoff/q825-report.md`, `handoff/ui-overhaul-summary.md`, `handoff/rerecord-state-freeze.md`.

| 항목 | 확인 명령 | 기대 결과 | 실행 결과 | 소요 시간 | 실패 시 대처 |
| --- | --- | --- | --- | --- | --- |
| UI 개편 시험 | `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui_overhaul.py web/harness/tests/test_harness_declutter.py web/harness/tests/test_audit_view_declutter.py web/chat/tests/test_shell_overhaul.py web/chat/tests/test_composer_overhaul.py web/mesh/tests/test_mesh_overhaul.py gateway/tests/test_ui_overhaul_summary.py -q -n 4` | 종료 코드 0, 25건 통과 | 25건 통과, 종료 코드 0이다. | 16.7초 | 실패 노드만 단독으로 다시 실행한다. 단독 실행도 실패하면 `handoff/ui-overhaul-summary.md`의 해당 화면 변경 브리프 담당에게 넘긴다. |
| UI 비교 이미지 경로 | `/home/box/gate-venv-t/bin/python scripts/ui_compare.py --check` | 종료 코드 0, `경로 확인 10쌍, 예정 0쌍` | 기대와 같다. | 0.1초 | `media/ui-compare/pairs.json`의 경로와 실제 PNG 파일 이름을 대조한다. |
| 화면 스크린샷 기동 | `/home/box/gate-venv-t/bin/python scripts/ui_shots.py --check` | 종료 코드 0, Chromium과 세 서버 확인 문구 한 줄 | 기대와 같다. | 2.7초 | Chromium 경로와 루프백 포트 점유를 확인한다. 이 도구가 띄운 프로세스만 종료한다. |
| 아바타 광장 시험 | `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game.py web/harness/tests/test_plaza_game_polish.py web/harness/tests/test_plaza_game_two_owners.py -q -n 4` | 종료 코드 0, 10건 통과와 예상 실패 1건 | 기대와 같다. 예상 실패는 `test_live_p650_step_19_public_actor`이다(19단계 공개 감사 행에 요청자 대신 gateway가 기록된다). | 15.3초 | 예상 실패가 통과로 바뀌면 strict 표시 때문에 실패한다. 원인 수정 브리프를 확인하고 표시를 지운다. |
| 빌더 광장 Chromium 종단 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_ui_e2e.py -q -n 4` | 종료 코드 0, 3건 통과와 예상 실패 1건 | 기대와 같다. 예상 실패는 `test_live_p669_live`이다(실제 AI 실행 버튼이 단계를 전진시키지 않고 실행을 초기화한다). | 12.1초 | 재현 실행의 노드별 루트가 다르면 녹화를 멈추고 `scripts/harness_plaza_pin_check.py` 결과를 함께 보고한다. |
| 재녹화 단계 목록 | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --list-steps` | 종료 코드 0, 0~19단계 이름 20줄, 서버를 띄우지 않음 | 기대와 같다. | 0.7초 | `mesh/harness_plaza.py`의 단계 이름 변경 여부를 확인한다. |
| 재녹화 상태 고정(주인 3) | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --check --step 3` | 종료 코드 0, 네 줄. 같은 입력이면 같은 값 | `단계 3`, `확인 대기 예`, `감사 4`, `루트 916972288`. 두 번 실행해 같았다. | 1.8초 | 루트가 바뀌면 재녹화를 멈추고 시드 42 재현 루트 변경 원인을 찾는다. |
| 재녹화 상태 고정(주인 2) | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --check --step 3 --owners 2` | 종료 코드 0, 네 줄 | `단계 3`, `확인 대기 예`, `감사 4`, `루트 aec9e2e61` | 1.8초 | 주인 2명 대체안을 쓰는 경우에만 녹화 기준으로 삼는다. |
| 재녹화 마지막 단계 | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --check --step 19 --json` | 종료 코드 0, JSON 한 줄, 주소 없음 | `audit_rows` 53, `root9` `5a2a58010`, `screen_step` 19, `waiting_confirm` false. 두 번 실행해 같았다. | 4.5초 | 19단계는 화면에서 실행을 한 번 눌러야 `not_owner` 결과가 나온다. 출력 형식이 다르면 `handoff/rerecord-state-freeze.md`와 대조한다. |
| 재녹화 없는 단계 거부 | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --check --step 7 --owners 2` | 종료 코드 2, `옵션이 올바르지 않다.` | 기대와 같다. | 0.7초 | 종료 코드 0이면 주인 2명 구성에서 없는 단계가 열린 것이다. 녹화에 쓰지 않고 보고한다. |
| 재녹화 도구 시험 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rerecord_state.py gateway/tests/test_rerecord_step_numbers.py -q -n 4` | 종료 코드 0, 5건 통과 | 기대와 같다. | 14.4초 | 실패 노드를 단독으로 다시 실행하고 결과를 보고서에 적는다. |
| 실제 AI 전체 스모크(키 없음) | `env -u OMNIROUTE_API_KEY /home/box/gate-venv-t/bin/python scripts/plaza_live_full_smoke.py` | 종료 코드 3, 표준 오류 `실제 AI 환경 설정을 사용할 수 없다.` | 기대와 같다. | 0.7초 | 키가 없는데 0이나 1이면 키 판정 경로가 바뀐 것이다. 실제 AI 장면을 빼고 재현 모드로 녹화한다. |
| 실제 AI 스모크 래퍼(키 없음) | `env -u OMNIROUTE_API_KEY bash scripts/plaza_live_ai_smoke.sh` | 종료 코드 0, `실제 AI 스모크 건너뜀` | 기대와 같다. | 0.1초 미만 | 키가 있는 운영 셸에서만 실제 실행한다. 키 값은 명령줄과 로그에 적지 않는다. |
| 실제 AI 스모크 시험 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_live_full_smoke.py -q -n 4` | 종료 코드 0, 6건 통과 | 기대와 같다. | 11.0초 | 실패하면 실제 AI 장면을 빼고 재현 모드로 녹화한다. |
| 화면 규격 점검 | `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0, FAIL 행 없음 | 기대와 같다. | 0.2초 | FAIL 행의 화면과 항목을 `--screen`으로 다시 실행해 위치를 확인한다. |
| 문자열 삽입 점검 | `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0, 모든 행이 ALLOW | 기대와 같다. ALLOW 행은 `scripts/ui_xss_allow.json`의 사유와 같다. | 0.1초 | 허용 목록에 없는 삽입이 나오면 그 화면 파일의 병합을 되돌릴지 담당과 판단한다. 허용 목록을 늘려 통과시키지 않는다. |
| 접근성 점검(하네스) | `/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py --screen harness` | 종료 코드 0 | 기대와 같다. | 0.1초 | FAIL 행의 파일과 줄을 하네스 화면 담당에게 넘긴다. |
| 접근성 점검(메시 지도) | `/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py --screen mesh` | 종료 코드 0 | 기대와 같다. | 0.1초 | FAIL 행의 파일과 줄을 메시 지도 담당에게 넘긴다. |
| 접근성 점검(전체) | `/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py` | 알려진 FAIL 2건으로 종료 코드 1 | 종료 코드 1. 채팅 `index.html:33`의 `첫 제목 → h2`(q808 기록)와 `index.html:78`의 `#jump-latest 이름 누락`(q813 이후)이다. 하네스와 메시 지도는 FAIL이 없다. | 0.1초 | FAIL이 이 2건 밖으로 늘면 새로 병합된 화면을 확인한다. 두 건의 판단은 `handoff/q825-report.md`에 있다. |
| 접근성 점검(Chromium) | `/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py --browser` | 정적 FAIL 2건으로 종료 코드 1 | 종료 코드 1. 정적 FAIL은 위 2건과 같다. | 7.5초 | 가로 넘침이나 Tab 대상 FAIL이 새로 나오면 해당 폭과 테마를 보고서에 적는다. |
| 테마 일관성 점검 | `/home/box/gate-venv-t/bin/python scripts/ui_theme_check.py` | 알려진 위반으로 종료 코드 1 | 종료 코드 1. 하드코딩 색 51행, 변수 누락 13행이다. 파일은 `web/chat/static/app.css`, `m1.css`, `web/harness/static/harness.css`, `plaza_game.css`, `web/status/index.html`, `web/x402view/index.html`이다. | 0.1초 | q819가 종료 코드 1을 기록했다. 행 수가 늘면 새로 병합된 CSS를 확인한다. |
| 테마 일관성 점검(Chromium) | `/home/box/gate-venv-t/bin/python scripts/ui_theme_check.py --browser --out "$(mktemp -d)"` | 알려진 위반으로 종료 코드 1 | 종료 코드 1. x402와 status 화면의 라이트 행이 `반대 테마 배경`이다. | 18.0초 | 스크린샷은 임시 디렉터리에 둔다. 저장소에 넣지 않는다. |
| UI 점검 도구 시험 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_spec_check.py gateway/tests/test_ui_xss_lint.py gateway/tests/test_ui_a11y_check.py gateway/tests/test_ui_theme_check.py -q -n 4` | 종료 코드 0, 21건 통과 | 기대와 같다. | 7.9초 | 실패 노드를 단독으로 다시 실행하고 결과를 보고서에 적는다. |
| 이 절의 도구 확인(LIVE-P672) | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_freeze_checklist_ui_tools.py -q -n 4` | 종료 코드 0, 11건 통과 | 기대와 같다. 절 내용 1건, 스크립트 9개의 `--help` 9건, 같은 시드 감사 루트 1건이다. | 9.1초 | 실패한 스크립트의 `--help`를 직접 실행해 종료 코드와 출력을 확인한다. |
