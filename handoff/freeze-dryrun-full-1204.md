# 2026-12-04 동결 점검 전체 모의 실행

동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `5b03e78718635c438800cd586cceb6ba482e3154`이다. 같은 시각 `integration/r21`도 이 커밋이다. 이 커밋은 `f10a873`의 후손이다.

실행 위치는 `/tmp/q676-clone`이다. 복제본 HEAD와 로컬 브랜치 `integration/r21`, `feat/r21-multihost`를 `5b03e78718635c438800cd586cceb6ba482e3154`에 고정했다. 복제본은 얕은 저장소이고 `git rev-list --count HEAD`는 794이다. `716bcf87af874d5d11192bd011215510dfc3f6b6`은 이 HEAD의 조상이다. `787101640f838e22980512fb78e5495552ef1650:gateway`는 `c1f5ad9aed9646b445789479eb4197bc522cc925`이다.

명령 시각의 라이브 `wt-r21`과 `wt-int21`은 `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`였다. 두 값은 서로 같았다. 그 커밋의 `HEAD:gateway`는 `5235799a44680f231efad4f808af05ac0ac31d3e`이다. 아래 제품 명령의 출력은 고정한 `5b03e78`의 트리이다.

실행 시작은 2026-12-04 09:51:14 +0900이고 종료는 2026-12-04 10:10:02 +0900이다. 코드는 그대로 두었다. 상주 서버는 만들지 않았다. 명령이 띄운 프로세스는 그 명령의 종료와 함께 끝났다. 19000번대에 남긴 리스너는 없다.

판정 `통과`는 기대와 출력이 맞는 경우이다. `수정`은 점검표 문장을 이번 출력으로 고친 경우이다. `실행 안 함`은 외부 네트워크 항목이다.

## 실행 표

| 항목 | 명령 | 기대 | 실제 출력 | 판정 |
| --- | --- | --- | --- | --- |
| (a) ci_gate --skip-mutants | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants` | 배치8 기록과 같이 OVERALL PASS. pytest, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean | 종료 0, 110.194초. pytest PASS `1588 passed, 0 failed, 22 skipped, 0 errors`(100초). 단계 로그 마지막 줄은 `1588 passed, 22 skipped, 29 xfailed in 99.36s`. roots PASS `3/3 match`, S1 `27183bff058e6df3`, S2 `5a57d162134cb289`, S3 `3f48bae765900949`, M9=match(8초). gitleaks PASS `history=0 tree=0`, `baseline=32; shallow`(2초). p23 PASS `04a0ad35ae0e41f173fe5b079f23b9f871a99246`. rerecord PASS. diffcheck PASS `clean`. OVERALL PASS | 통과 |
| (a) final4 | `LOGDIR=$(mktemp -d) PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh` | 마지막 줄 `DONE OVERALL=PASS`. 로그는 `$LOGDIR/final4.log` | 종료 0, 867.568초. `LOGDIR=/tmp/q676-final4.S2imzl`. `start HEAD=5b03e78 tree=04a0ad35ae0e41f173fe5b079f23b9f871a99246`. pytest default `1570 passed, 22 skipped, 18 deselected, 29 xfailed in 234.04s` exit=0. pytest tmp 같은 건수 `229.48s` exit=0. web `101 passed` exit=0. sdk `75 passed` exit=0. deploy `56 passed` exit=0. mesh `99 passed in 128.67s` exit=0. web-mesh `24 passed` exit=0. ci_attacks exit=0, collected=1374, passed=1362, failed=0, errors=0, xfail_strict=12. repro exit=0, `7 scenarios 10/10`. roots `ROOTS 3/3 match` exit=0. m9 `M9 감사 루트 일치` exit=0. `P23 expected_tree=04a0ad35ae0e41f173fe5b079f23b9f871a99246 match`. gitleaks git exit=0 dir exit=0. `git diff --check exit=0`. `reverted attacks JSON source_commit rewrite`. 마지막 줄 `DONE OVERALL=PASS`. 실행 뒤 복제본 `git status --porcelain`은 비어 있다 | 통과 |
| (a) final4 --help | `bash scripts/final4.sh --help` | 점검표는 `--help`가 없다고 적었다 | 종료 0, 0.024초. `Usage: bash scripts/final4.sh` 와 `R, PY, LOGDIR 환경 변수로 저장소, Python, 로그 경로를 지정한다.` | 수정 |
| (a) git diff --check HEAD | `git diff --check HEAD` | 출력 없이 통과 | 종료 0, 0.027초. stdout 0바이트 | 통과 |
| (a) git diff --check 범위 | `git diff --check 716bcf8...HEAD` | 출력 없이 통과 | 종료 0, 0.062초. stdout 0바이트 | 통과 |
| (a) 시나리오 루트 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 13개 런이 각각 두 번 실행되어 핀과 일치, 종료 0 | 종료 0, 41.323초. M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia, 각 줄 `감사 루트 일치` | 통과 |
| (a) 시나리오 --help | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help` | 런 13개 나열 | 종료 0, 0.054초. `M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia` | 통과 |
| (a) HEAD:gateway | `git rev-parse HEAD:gateway` | 워크플로 `expected_tree`와 같다 | 종료 0, 0.037초. `04a0ad35ae0e41f173fe5b079f23b9f871a99246` | 통과 |
| (a) 워크플로 핀 | `grep -n expected_tree= .github/workflows/live-p23.yml` | `expected_tree` 한 줄 | 종료 0. 20행 `expected_tree=04a0ad35ae0e41f173fe5b079f23b9f871a99246` | 통과 |
| (a) 요청서 266–267행 | `nl -ba handoff/security-audit-r22-request.md`의 266–267행 | `expected=`와 `actual=`이 HEAD:gateway와 같다 | `expected=04a0ad35ae0e41f173fe5b079f23b9f871a99246`, `actual=04a0ad35ae0e41f173fe5b079f23b9f871a99246` | 통과 |
| (a) ci_gate --only p23 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23` | p23 PASS, expected와 actual이 같다 | 종료 0, 0.078초. p23 PASS `04a0ad35ae0e41f173fe5b079f23b9f871a99246`. OVERALL PASS | 통과 |
| (b) 복제본 브랜치 | `git rev-parse integration/r21 feat/r21-multihost` | 두 줄이 같으면 배치1이 적은 상태 | 종료 0, 0.032초. 두 줄 모두 `5b03e78718635c438800cd586cceb6ba482e3154` | 통과 |
| (b) wt-r21 | `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` | 작업 사본 HEAD | 종료 0, 0.036초. `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`. 상태 `feat/r21-multihost...origin/feat/r21-multihost [ahead 224]` | 통과 |
| (b) wt-int21 | `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` | 작업 사본 HEAD | 종료 0, 0.035초. `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`. 상태 `integration/r21...origin/integration/r21 [ahead 224]` | 통과 |
| (b) 일반 push | 원격 push | 배치4·배치5는 같은 커밋으로 일반 push한다고 적는다 | 실행하지 않음 | 실행 안 함 |
| (c) 12/6 저녁 | `grep -n "12/6 저녁" handoff/r22-batch6-report.md`와 배치8의 q597 행 | 배치6은 x402 축소와 12/7 24:00 M9 축소를 한 줄에 적고 q565, q583, q580을 가리킨다. 배치8은 상태표를 q597로 적는다 | 배치6 42행 `12/6 저녁 x402 축소 판단과 12/7 24:00 M9 축소: q565 핀은 준비됨, 값 반영은 q583, 판단 시트는 q580`. 배치8 33행 `12/6 저녁 x402 판단: 상태표 q597, 12/7 24:00 M9 축소 시트 q589` | 통과 |
| (c) 12/7 24:00 | `grep -n "2026-12-07 24:00" handoff/q500-report.md` | q500은 그 시각까지 3명 런이 없으면 주인 A·B와 9111/9112만 남긴다고 적는다 | q500 118행. 주인 2명, 포트 9111/9112, `PROFILE_SLOTS`와 `OWNERS`에서 C를 빼고, 서명 누락은 주인 B, 핀과 픽스처를 다시 만든다. 순서표 `handoff/memory-split/recording-order-r22-final.md` 127행 이하에 2명 장면과 네 노드 구성이 있다 | 통과 |
| (c) 보안 요청서 첫 줄 | `head -1 handoff/security-audit-r22-request.md` | `초안, 발송 전 사용자 확인 필요` | `초안, 발송 전 사용자 확인 필요` | 통과 |
| (d) 장면 09–11 | 촬영 지시서의 시각 | 09는 02:15.18–02:49.67, 10은 02:49.67–03:06.58, 11은 03:06.58–03:24.79 | `handoff/memory-split/rerecord-shotlist.md` 13–15행에 세 시각, 시작 파일, 명령, 화면 접두, 자막, 길이가 있다 | 통과 |
| (d) 기획서 표시 | `python scripts/proposal_marks.py`, `LIVE-P495` | 네 표시의 파일별 집계와 정의 행 | 종료 0. README.md 0/0/0/0, `proposal/00_toc.md` 34/13/2/13, `01_problem.md` 34/1/0/33, `02_impl_status.md` 15/26/55/61, `03_scenario_matrix.md` 0/0/0/1. `security/properties.md` 702행이 LIVE-P495이다. q598 보고서는 기획서 두 파일의 시험 수와 기준 커밋 갱신을 적는다 | 통과 |
| (d) 빌더 문서 | `grep docs/builder.md gateway/docs/deploy.md` | 포트·시간 제한, 절차서, deploy 링크, 컨테이너 MCP 단계가 트리에 있다 | `gateway/docs/deploy.md` 32행이 `docs/builder.md`로 연결된다. `deploy/BUILDER.md`는 포트 8765와 HEALTHCHECK 시간, 본문 상한을 적는다. `docs/builder-endpoint-runbook.md`는 복사와 오류 JSON을 적는다 | 통과 |
| (e) 누수 3회 | `cd gateway && for i in 1 2 3; do python -m pytest tests/test_c11_leak_bits.py::test_p76_leak_bits -q -n 4; done` | 세 번 통과 | 종료 0, 12.721초. ROUND 1, 2, 3 모두 진행 100% | 통과 |
| (e) README 명령 | `cd gateway && python -m pytest tests/test_readme_commands_exist.py -q -n 4` | 통과. `timeout=60`, `d039061` | 종료 0, 7.936초. 진행 100%. `gateway/tests/test_readme_commands_exist.py` 64행 `timeout=60`. `d039061 Raise the README import probe timeout to 60 seconds` | 통과 |
| (f) 1 속성 중복 | `docs/freeze-checklist.md` 순서 1의 `python -c`를 저장소 루트에서 실행 | 중복 0건 | 종료 0, 0.044초. `중복 {}`. 공백 구간 LIVE-P 29개, P 5개, 합 34개 | 통과 |
| (f) 2 속성 참조 시험 | `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과 | 종료 0, 2.889초. 진행 100% | 통과 |
| (f) 3 예약 키 | `docs/freeze-checklist.md` 순서 3의 `python -c` | `KEY_RE` 통과, 접두사 출력 | 종료 0, 0.097초. `('care-', 'deal-', 'decision-', 'reply-', 'meetup-', 'plaza-', 'avail-', 'team-', 'handoff-')` | 통과 |
| (f) 4 RULES 시험 | `python -m pytest mesh/tests/test_rules_registry.py -q -n 4` | 통과 | 종료 0, 1.359초. `4 passed in 1.09s` | 통과 |
| (f) 5 제품 코드, q531 기준 | `FREEZE_BASE=a7c24fa4e024c438f91a59334acb2e8505cf83e5 git diff --name-only "$FREEZE_BASE" HEAD -- gateway/gateway`와 `git status --porcelain -- gateway/gateway` | docs 기록은 경로 없음. 1209는 경로가 있으면 변이 검사가 필요하다고 적는다 | 종료 0, 0.027초. `gateway/gateway/demo.py` 한 경로. porcelain 비어 있음. diff는 `__main__`의 `--help` 분기 4줄이다 | 통과 |
| (f) 5 고정 트리 | `git diff --name-only HEAD -- gateway/gateway`와 porcelain | 고정 HEAD의 작업 트리는 비어 있다 | 종료 0, 0.025초. 경로 없음. porcelain 비어 있음 | 통과 |
| (f) 7 M1 | `python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged -q -n 4` | 2건 통과. 핀이 다르면 중단 | 종료 0, 4.534초. `2 passed in 4.27s` | 통과 |
| (f) 8 roots | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only roots` | S1~S3 3/3, M9 일치 | 종료 0, 7.682초. `3/3 match`, S1 `27183bff058e6df3`, S2 `5a57d162134cb289`, S3 `3f48bae765900949`, M9=match. 이 앞 16자는 `security/live-regression/test_generic_path_p0.py`의 S1~S3와 같다 | 통과 |
| (f) 9 시나리오 | (a) 시나리오 루트와 같은 실행 | docs는 12개로 적는다. 1209는 13개로 적는다 | 13줄 일치, 종료 0. docs 22행은 여전히 `12개`와 경과 52.794초를 적는다 | 통과 |
| (f) 10 gitleaks | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only gitleaks` | 이력 0, 트리 0 | 종료 0, 2.577초. `history=0 tree=0`, `baseline=32; shallow`. OVERALL PASS | 통과 |
| (f) 11 pytest | `scripts/ci_gate.sh --list` 다음 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `--list` 7단계. pytest 통과 | `--list` 종료 0, 0.025초. `pytest mutants roots gitleaks p23 rerecord diffcheck`. pytest 종료 0, 66.078초. `1588 passed, 0 failed, 22 skipped, 0 errors`. 단계 로그 마지막 줄 `1588 passed, 22 skipped, 29 xfailed in 65.01s`. OVERALL PASS | 통과 |
| (f) 6 P23 | (a)의 `--only p23`와 같은 실행 | docs는 `7c31661…`을 적는다 | 이번 값은 `04a0ad35ae0e41f173fe5b079f23b9f871a99246`. docs 19행은 `7c3166131f6b5b6043075a6f5cf0b16b59702662`를 유지한다 | 수정 |
| (f) 13 rerecord | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord` | PASS | 종료 0, 0.074초. rerecord PASS. OVERALL PASS | 통과 |
| (f) final4 단계 표 | (a) final4의 단계 줄 | docs의 단계 이름과 로그가 대응한다 | pytest default, pytest tmp, web, sdk, deploy, mesh, web-mesh, ci_attacks, repro, roots, m9 roots, P23, gitleaks, git diff --check가 모두 exit 0 | 통과 |
| freeze_check.sh | `bash scripts/freeze_check.sh` | OVERALL PASS | 종료 0, 0.095초. PASS a 작업 트리. PASS b 두 브랜치 `5b03e7871863`. PASS c P23 `04a0ad35ae0e`. PASS d expected와 actual. PASS e `716bcf8..HEAD`. PASS f `--list` 7단계. `OVERALL: PASS` | 통과 |

`python`으로 적은 자리는 `/home/box/gate-venv-t/bin/python`이다. (f) 1과 3의 `python -c` 문자열은 `docs/freeze-checklist.md` 15행과 17행과 같고, 저장소 루트에서 그 문자열을 실행했다.

## 외부 네트워크

| 항목 | 이유 |
| --- | --- |
| (b) 일반 push | 원격 저장소로 커밋을 보낸다. 이 모의 실행은 push를 하지 않는다. |

`B3-x402-sepolia`는 로컬 시나리오 실행으로 `감사 루트 일치`가 나왔다. 외부 네트워크 항목으로 빼지 않았다.

## 서버

점검 명령은 수신 포트를 인자로 받지 않는다. pytest와 시나리오가 출력한 `bringing up nodes`는 그 프로세스 안에서 끝났고, 명령 종료 뒤에 복제본 경로를 작업 디렉터리로 둔 프로세스는 없었다. 19000번대 루프백에 남긴 PID는 없다.

## 점검표에서 고친 줄

`handoff/freeze-checklist-1209.md`에서 두 곳만 고쳤다.

- final4 행. `--help`가 없다는 문장을, `bash scripts/final4.sh --help`가 사용법 두 줄을 출력하고 종료 코드 0이라는 문장으로 바꿨다. `DONE OVERALL=PASS`는 이번 실행의 마지막 줄과 같아서 두었다.
- 마지막 문단. `현재 값`으로 적혀 있던 `c1f5ad9…`를 q613 기준 값으로 남기고, 고정 커밋 `5b03e78`의 `HEAD:gateway`와 `expected_tree` `04a0ad35ae0e41f173fe5b079f23b9f871a99246`를 적었다.

docs 점검표의 12개, `7c31661…`, 1,480건은 그 파일의 기록으로 남아 있다. `gateway/tests/test_doc_commands_dryrun.py`가 그 파일의 명령 문자열을 검사하므로 이 모의 실행은 docs 파일을 고치지 않았다.

## 12/9 당일 순서

후보 커밋을 정한 저장소 루트에서 아래로 진행한다. 분 칸은 이번 측정 초를 분으로 올린 값이다. 짧은 명령 여럿은 한 칸에 묶었다. 묶음의 분 합은 27분이고, 이어서 실행한 이번 벽시계는 18분 48초이다. final4가 15분이다.

| 순서 | 할 일 | 측정 | 분 |
| --- | --- | --- | --- |
| 1 | `git rev-parse integration/r21 feat/r21-multihost`, `git -C` 두 작업 사본, `bash scripts/freeze_check.sh` | 0.2초 | 1 |
| 2 | `git diff --check HEAD`, `git diff --check 716bcf8...HEAD` | 0.1초 | 1 |
| 3 | `git rev-parse HEAD:gateway`, 워크플로 `expected_tree`, 요청서 266–267행, `scripts/ci_gate.sh --only p23` | 0.2초 | 1 |
| 4 | 속성 중복 `python -c`, 속성 참조 pytest, 예약 키 `python -c`, `mesh/tests/test_rules_registry.py`, 제품 경로 `git diff` | 5초 | 1 |
| 5 | M1 pytest 2건, `scripts/ci_gate.sh --only roots` | 13초 | 1 |
| 6 | `scripts/ci_scenario_roots.py` | 42초 | 1 |
| 7 | `scripts/ci_gate.sh --only gitleaks`, `--only rerecord`, `--list` | 3초 | 1 |
| 8 | `test_p76_leak_bits` 3회, `test_readme_commands_exist.py` | 21초 | 1 |
| 9 | `scripts/ci_gate.sh --only pytest` | 67초 | 2 |
| 10 | `GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants` | 111초 | 2 |
| 11 | `LOGDIR=$(mktemp -d) PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh` 후 `$LOGDIR/final4.log`의 `DONE OVERALL=PASS` | 868초 | 15 |

인터프리터는 `GATE_PYTHON`과 `PY`에 `/home/box/gate-venv-t/bin/python`을 넣는다. 두 브랜치 줄이 다르면 동결 후보를 다시 맞춘 뒤에 제품 명령을 돌린다. `git diff --name-only`에 `gateway/gateway` 경로가 나오면 변이 검사는 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 돌린다. 이번 q531 기준에서는 `gateway/gateway/demo.py` 한 경로가 나왔고, 고정 커밋의 작업 트리에서는 경로가 없었다. 일반 push는 위 판정이 끝난 뒤에 담당자가 한다. M1 시험이나 S1~S3, 등록 시나리오 루트가 어긋나면 그 자리에서 멈춘다.
