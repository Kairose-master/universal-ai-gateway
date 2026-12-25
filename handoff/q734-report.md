보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/harness_audit.py` | 행은 `n`, `node`, `seq`, `actor`, `op`, `decision`, `reason`, `hash8`, `peer8`만 담는다. `summary`의 `ok`, `links`, 노드별 감사 루트 앞 16자는 `verify_dir` 값을 그대로 옮긴다. `decision`과 `reason_code`를 다시 계산하지 않는다. |
| `mesh/tests/test_harness_audit.py` | 필드 집합, 정렬, 원문·서명값·토큰 부재, 변조 시 종료 코드 1, 두 번 생성의 바이트 일치 |
| `scripts/harness_plaza_repro.sh` | 임시 디렉터리 두 곳의 JSON `cmp`, 종료 코드 0·1·2, `--help`의 `Usage:` |
| `gateway/tests/test_harness_plaza_repro.py` | 모의 실행으로 확인한 종료 코드 0·1·2와 `--help` |
| `security/properties.md` | LIVE-P575 정의와 시험 노드 7개 |
| `handoff/q734-report.md` | 기준 커밋, M9 실측 표, 시험 결과, 커밋 SHA |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `feacb837c156ead829fc312d8df0bb775653a218`이다. 이 보고서를 쓰는 시점의 같은 명령 결과는 `c9b104425034feba49280dba40ca22e459713a04`이고, 시작 SHA는 그 조상이다.

작업 사본은 `/workspace/kakao-gateway/wt-q734`, 브랜치는 `q734-harness-audit-repro`이다. 시작 커밋은 `integration/r21`의 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`은 이 커밋의 조상이다. 동결일은 2026-12-09이다.

추가 속성 ID는 (속성 ID 없음)이다. 새 속성은 LIVE-P575 하나다. 같은 시드로 시나리오를 두 번 돌려 감사 루트를 비교하는 시험은 기존 `mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed` 하나만 둔다. 이번 변경은 그 시험을 더하거나 기대값을 바꾸지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일의 차이는 0줄이다. 두 M9 실행의 노드 감사 루트는 `scripts/scenario_roots.json`의 M9와 같다.

`gateway/gateway` 제품 코드의 차이는 0줄이다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다.

## 감사 기록 형식

`mesh/common.py`의 한 줄은 JCS `{"fields", "record_hash"}`다. `record_hash`는 `chain_hash(fields)`와 같아야 한다. `load_records`가 이 일치를 확인하고 `verify_chain`이 필드 집합, `seq`, 노드 이름, `prev_hash`를 확인한다. 빈 체인의 루트는 `GENESIS_PREV`다.

`AUDIT_FIELDS`는 `seq`, `node`, `run_id`, `op`, `actor`, `decision`, `reason_code`, `key`, `label`, `content_hash`, `peer_record_hash`, `prev_hash`다. `decision`은 `allow`, `deny`, `pending` 중 하나다.

`mesh/verify_audit.py`의 노드 디렉터리는 다음이다.

| 노드 | 경로 |
| --- | --- |
| gateway | `hub/gateway/audit.jsonl` |
| shared | `hub/shared/audit.jsonl` |
| private-A | `machine-A/private-A/audit.jsonl` |
| private-B | `machine-B/private-B/audit.jsonl` |

순서는 `mesh.common.NODE_IDS`다. `verify_dir`는 노드별 `audit_root`와 레코드 수, 교차 연결 수, `ok`를 낸다. 교차 연결은 다른 노드 레코드로 풀리는 `peer_record_hash`다.

`mesh/scenarios/m9_plaza.py`는 위 네 디렉터리와 `machine-C/private-C/audit.jsonl`을 만든다. 시나리오 자신의 `verify_nodes`는 `private-C`를 포함한다. `verify_dir`의 노드 목록에는 `private-C`가 없다.

## 계약 구현

`rows`는 `NODE_IDS` 순서로 체인을 읽는다. 정렬 키는 체인 순서 번호, 노드 이름, `seq`다. `n`은 `NODE_IDS`에서 1부터 센 번호다. `reason`은 기록의 `reason_code`다. `hash8`과 `peer8`은 `sha256:` 다음 16진수 8자다. `peer_record_hash`가 없으면 `peer8`은 null이다. 행에는 `n`, `node`, `seq`, `actor`, `op`, `decision`, `reason`, `hash8`, `peer8`만 넣는다. `decision`과 `reason`은 기록에 있는 문자열을 그대로 옮긴다. 체인 검증에 실패한 노드는 `verify_dir`와 같이 행에서 빠진다.

`summary`는 `verify_dir`의 `ok`, 노드별 감사 루트 앞 16자, `links`, 행 수를 담는다. CLI `python -m mesh.harness_audit DIR --json`은 `{"rows", "summary"}`를 출력한다. `ok`가 false이면 종료 코드는 1이다.

`scripts/harness_plaza_repro.sh`는 모드 `100755`다. 임시 디렉터리 두 곳에서 `python -m mesh.harness_plaza --dir DIR --auto --json`을 실행하고 표준 출력을 `cmp -s`로 비교한다. 작업 디렉터리도 그 임시 디렉터리다. 같으면 `harness-plaza repro OK`와 종료 코드 0, 다르거나 실행이 실패하면 1이다. 모듈을 불러오지 못하면 `mesh.harness_plaza 모듈을 불러오지 못한다.`와 종료 코드 2다. 환경 변수 `HARNESS_PLAZA_CMD`의 파일이 없으면 `주입한 모의 실행 파일이 없다.`와 종료 코드 2다. `--help`는 `Usage:`로 시작한다.

## M9 실측

명령은 작업 사본에서 다음이다. 시드 42, run id `m9`, 주인 3명이다.

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m mesh.scenarios.m9_plaza --dir /tmp/q734-m9/a --seed 42 --run-id m9 --owners 3 --json`

같은 명령을 `/tmp/q734-m9/b`에 한 번 더 실행했다. 각 디렉터리의 파일은 66개다. 파일 mtime 폭은 a가 16.947초, b가 12.543초다.

두 결과 문서 모두 `m9_plaza.ok`는 true, `seed`는 42, `run_id`는 `m9`, 주인은 `owner-A`, `owner-B`, `owner-C`, 단계는 18이다. `checks.chains_ok`는 true, `private_in_audit`는 0, `secret_leaks`는 0, `cross_links`는 16이다. 다섯 노드의 감사 루트 전체는 `scripts/scenario_roots.json`의 M9와 같다.

`json.dumps(..., ensure_ascii=False)` 기준 바이트다. a와 b가 같고, 같은 디렉터리를 두 번 읽어도 같다.

| 출력 | 바이트 | a와 b | 같은 디렉터리 두 번 |
| --- | --- | --- | --- |
| `rows` | 7876 | 같음 | 같음 |
| `summary` | 176 | 같음 | 같음 |
| `rows` 구분자 `,` `:` | 6995 | 같음 | 같음 |
| `summary` 구분자 `,` `:` | 162 | 같음 | 같음 |
| CLI 표준 출력 | 8076 | 같음 | 같음 |

CLI 본문은 8075바이트이고 끝에 개행이 하나 붙어 8076바이트다. 두 디렉터리의 CLI 종료 코드는 1이고 표준 오류는 비어 있다.

| 항목 | a | b |
| --- | --- | --- |
| 행 수 | 49 | 49 |
| `verify_dir` 레코드 합 | 49 | 49 |
| `summary.rows` | 49 | 49 |
| `summary.links` | 14 | 14 |
| `verify_dir` links | 14 | 14 |
| M9 `cross_links` | 16 | 16 |
| `summary.ok` | false | false |
| `verify_dir` ok | false | false |
| CLI 종료 코드 | 1 | 1 |

노드별 레코드는 gateway 31, shared 8, private-A 6, private-B 4다. private-C 레코드는 4개이고 행에 없다. 49개 행의 키 순서는 `n`, `node`, `seq`, `actor`, `op`, `decision`, `reason`, `hash8`, `peer8`이고 정렬 키는 `n`, `node`, `seq`다.

행에 들어간 `decision`과 `reason` 쌍은 `allow`/`ok`, `deny`/`missing_owner_signature`, `deny`/`no_write_down`, `pending`/`forward_gateway`, `pending`/`pending_owner_approval`, `pending`/`taint_report`다.

요약의 감사 루트 앞 16자는 다음이다.

| 노드 | 앞 16자 |
| --- | --- |
| gateway | `sha256:5a2a58010` |
| shared | `sha256:fa06a9254` |
| private-A | `sha256:59f50bcb1` |
| private-B | `sha256:dff166413` |

`verify_dir` 오류는 한 건이다. 문구는 `gateway#12: peer_record_hash does not resolve`다. gateway seq 12의 `op`는 `declassify`, `decision`은 `allow`, `reason`은 `ok`이고 peer는 private-C seq 2다. private-C seq 3의 `op`는 `declassify.commit`, `decision`은 `allow`, `reason`은 `ok`이고 peer는 gateway seq 13이다. 이 두 연결이 M9 `cross_links` 16과 `verify_dir` links 14의 차이다. `verify_dir`가 private-C를 색인하지 않으므로 gateway seq 12의 peer가 풀리지 않고 `summary.ok`는 false다. CLI 종료 코드는 그 값을 따라 1이다.

개인 원문 A·B·C, `approval_sig` 값, `token`·`sign_key`·`intent_key`·`approval_key` 값이 두 디렉터리의 행과 요약 JSON에 나온 횟수는 모두 0이다. 비밀 값 후보는 a 디렉터리에서 18개였다.

a를 복사한 `/tmp/q734-m9/tamper`에서 `hub/gateway/audit.jsonl`의 첫 `sha256:` 다음 16진수 한 자리를 바꿨다. `summary.ok`는 false, CLI 종료 코드는 1, 행은 18, `links`는 0이다. 요약 노드는 shared, private-A, private-B다. gateway 31건은 행에서 빠진다. `verify_dir` 오류 8건은 다음이다.

| 순번 | 오류 |
| --- | --- |
| 1 | `gateway: record_hash mismatch at seq 0` |
| 2 | `shared#0: peer_record_hash does not resolve` |
| 3 | `shared#1: peer_record_hash does not resolve` |
| 4 | `shared#2: peer_record_hash does not resolve` |
| 5 | `shared#6: peer_record_hash does not resolve` |
| 6 | `private-A#3: peer_record_hash does not resolve` |
| 7 | `private-A#5: peer_record_hash does not resolve` |
| 8 | `private-B#3: peer_record_hash does not resolve` |

## 재현 스크립트

인자 없이 `bash scripts/harness_plaza_repro.sh`를 실행했다. 종료 코드는 2, 표준 출력은 비어 있고, 표준 오류는 `mesh.harness_plaza 모듈을 불러오지 못한다.`이다. `--help`의 종료 코드는 0이고 첫 줄은 `Usage: harness_plaza_repro.sh [--help]`이다.

## 시험

| 실행 | 결과 |
| --- | --- |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_audit.py -q -n 4` | 3개 통과, 0.81초, 종료 코드 0 |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_harness_plaza_repro.py tests/test_scripts_help.py -q -n 4` | 5개 통과, 36.94초, 종료 코드 0 |
| `GATE_VENV=/home/box/gate-venv-t GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `2026-12-04T13:03:27+09:00 pytest PASS (83s)`. pytest는 1615개 통과, 0개 실패, 1개 건너뜀, 0개 오류. mutants, roots, gitleaks, p23, rerecord, diffcheck는 SKIP. `OVERALL: PASS` |

게이트는 코드 커밋 `88586196062f75d4dd75b81eb309734042c6c05e` 시점에 돌렸다. 그 뒤 제품 코드는 바꾸지 않았다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `ce283539a2136164956ad646939b351ad5cfc620` |
| 감사 행과 요약 | `9384b6e5107de6680d66ebb9c4b20ab6966e85b0` |
| 재현 스크립트 | `1647830c3764aed070db478843a3fb0b0cd1b757` |
| LIVE-P575 시험과 속성 정의 | `88586196062f75d4dd75b81eb309734042c6c05e` |

측정 결과를 적은 커밋은 `df753db47427431e86517a753456dfc6637c2248`이다.
