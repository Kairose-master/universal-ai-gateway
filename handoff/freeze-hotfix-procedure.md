# 동결 뒤 수정 절차

동결일은 2026-12-09이다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `a4ff42c906a9e6bad19b13581df8ade57e5b05e3`이다. 이 커밋은 그 시점의 `integration/r21`, `feat/r21-multihost`와 같고 `96d01be`의 후손이다. 속성 ID는 (속성 ID 없음)이다.

저장소 루트에서 실행한다. 아래 명령은 2026-12-04에 `/workspace/kakao-gateway/wt-q579`에서 도움말 또는 파일 존재로 확인했다. 확인 중에 문서만 있는 가짜 변경은 만들지 않았다.

## 명령 확인

| 명령 | 확인 | 결과 |
| --- | --- | --- |
| `scripts/ci_gate.sh --help` | 실행 | 종료 코드 0. 사용법의 단계는 `pytest`, `mutants`, `roots`, `gitleaks`, `p23`, `rerecord`, `diffcheck` |
| `scripts/ci_gate.sh --list` | 실행 | 종료 코드 0. 위 단계 이름 7줄을 출력 |
| `scripts/final4.sh` | 파일, `bash -n` | 실행 비트가 있다. `bash -n scripts/final4.sh` 종료 코드 0. `--help` 분기는 없다. `PY` 없이 실행하면 종료 코드 2이고 표준 오류는 `final4.sh: Python interpreter not found` |
| `scripts/ci_scenario_roots.py --help` | 실행 | 종료 코드 0. 런 이름은 `M3` `M4` `M5` `M6` `M7` `M8` `M9` `M8-kakao` `M9-2owner` `B3` `B3-x402` `B3-x402-v1` `B3-x402-sepolia` |
| `scripts/ci_mutants_sharded.py --help` | 실행 | 종료 코드 0. `--shards` 선택지는 `1`, `2`, `3`, `4` |
| `/workspace/kakao-gateway/handoff/hr/mutlock2.sh` | 파일, 인자 없음 | 실행 비트가 있다. 인자가 없으면 종료 코드 64이고 `usage: /workspace/kakao-gateway/handoff/hr/mutlock2.sh <cmd> [args...]`를 출력한다. 작업 사본의 `handoff/hr/mutlock2.sh`는 없고 `git ls-files handoff/hr`는 비어 있다. 작업 사본에서 `ls handoff/hr/mutlock2.sh`의 종료 코드는 2 |

`scripts/final4.sh`는 단계 선택 옵션이 없다. 로그 디렉터리는 `LOGDIR`(기본 `/tmp/r13-verify`)이고 종합 로그는 `$LOGDIR/final4.log`이다. `scripts/ci_scenario_roots.py`는 시드 42로 각 런을 두 번 실행해 두 감사 루트와 `scripts/scenario_roots.json`을 대조한다. 인자가 없으면 등록 런 전체를 돌고, 런 이름 하나를 주면 그 런만 돈다.

## 공통 핀

이 팁에서 `.github/workflows/live-p23.yml`의 `expected_tree`와 `git rev-parse HEAD:gateway`는 `b1c34135d2f88c1aca76efc7c0f693d96062540b`로 같다. `gateway/` 내용이 바뀐 커밋 다음에 그 커밋의 `git rev-parse HEAD:gateway`를 `expected_tree`에 적는다. 워크플로 파일만 있는 커밋은 `gateway` 트리를 바꾸지 않으므로, 방금 적은 해시가 그 다음 커밋에서도 `HEAD:gateway`와 같다. 이어서 `scripts/ci_gate.sh --only p23`를 실행한다.

M1 18단계 핀은 `mesh/fixtures/m1-state.sample.json`이다. 공식 S1~S3 q94 핀은 `scripts/ci_audit_roots.py`의 `EXPECTED`이다. 등록 시나리오 핀은 `scripts/scenario_roots.json`이다. 수정 절차는 이 세 파일을 다시 쓰지 않는다. 측정값이 핀과 다르면 중단하고 차이를 보고서에 적는다.

변이 검사 대상은 `gateway/gateway` 제품 코드가 바뀐 경우이다. 실행은 아래 mutlock2 명령이고 `--shards`는 3이다. 1과 2도 한도 안이다. `scripts/ci_gate.sh`의 `mutants` 단계는 `GATE_MUTANT_SHARDS` 기본값 4로 `--shards`를 넘기므로 수정 절차의 변이 경로로 쓰지 않는다. `gateway/gateway`가 그대로이면 mutlock2를 실행하지 않는다.

`N-E8c` 동치 판정은 `docs/mutation-equivalents.md`의 도달 조건이 바뀌면 다시 검토한다. 조건은 변수 라벨 기록자 추가, 결제 인자 키 확장, 호출 인자와 계획 인자 키 일치 검사 제거, 정책 호출 경로 추가, `EXTERNAL_LOW` 확인 제거이다.

`mesh/rules/*.py`를 추가해도 `mesh/tests/test_rules_registry.py`는 고치지 않는다. 그 시험의 기대 집합은 규칙 파일의 `RULE_ID`로 만들어진다. 공용 키, 접두사, 슬롯은 소문자·숫자·하이픈만 쓰고 완성 키는 `mesh.common.KEY_RE`를 통과해야 한다.

한 수정이 아래 표의 여러 행에 걸치면 해당 행의 명령과 핀 갱신을 모두 한다. 행동 핀 측정이 어긋나면 그 시점에서 중단한다.

```bash
export PY=/home/box/gate-venv-t/bin/python
export GATE_PYTHON="$PY"
FREEZE_LOG=$(mktemp -d)
```

## 변경 종류

| 변경 종류 | 돌릴 명령 | 다시 계산할 핀 | push 전 확인 순서 |
| --- | --- | --- | --- |
| 문서만 | `ci_gate.sh --only pytest,gitleaks,diffcheck`. `final4.sh`, mutlock2, `ci_scenario_roots.py`는 실행하지 않는다. | `gateway/` 밖 문서: 재계산 없음. `gateway/` 안 문서: P23 `expected_tree` | 1. 변경 경로가 문서뿐인지 본다. 2. `gateway/` 안이면 P23을 갱신한다. 3. 왼쪽 명령을 실행한다. 4. M1 픽스처, `scripts/ci_audit_roots.py`, `scripts/scenario_roots.json`의 diff가 비어 있는지 본다. |
| gateway/tests만 | `ci_gate.sh --only pytest,diffcheck`. P23 갱신 뒤 `ci_gate.sh --only p23`. `LOGDIR="$FREEZE_LOG" PY="$PY" scripts/final4.sh`. mutlock2와 `ci_scenario_roots.py`는 실행하지 않는다. | P23 `expected_tree` | 1. 경로가 `gateway/tests`뿐인지 본다. 2. 시험 변경을 커밋한 뒤 P23을 갱신한다. 3. `--only p23`을 실행한다. 4. `--only pytest,diffcheck`를 실행한다. 5. `final4.sh`가 `DONE OVERALL=PASS`인지 본다. 6. 행동 핀 세 파일의 diff가 비어 있는지 본다. |
| gateway/gateway | `ci_gate.sh --skip-mutants`. mutlock2로 `ci_mutants_sharded.py --shards 3`. `ci_scenario_roots.py`. `final4.sh`. M1 시험 2건. | P23 `expected_tree`. M1, S1~S3, 등록 시나리오 루트는 측정만 하고 기록은 유지 | 1. 제품 커밋 뒤 P23을 갱신한다. 2. `--only p23`을 실행한다. 3. `--skip-mutants`를 실행한다. 4. mutlock2 샤드 3을 실행한다. 5. `ci_scenario_roots.py`와 M1 시험 2건을 실행한다. 6. `final4.sh`가 `DONE OVERALL=PASS`인지 본다. 7. 행동 핀 세 파일의 diff가 비어 있는지 본다. 도달 조건이 바뀌었으면 `N-E8c` 판정을 보고서에 남긴다. |
| mesh | `final4.sh`. `ci_scenario_roots.py`. M1 시험 2건. `ci_gate.sh --only gitleaks,diffcheck`. mutlock2는 실행하지 않는다. `ci_gate.sh`의 pytest 단계는 `gateway/` 시험만 실행한다. | 재계산 없음 | 1. `ci_scenario_roots.py`가 등록 런마다 두 결과와 핀이 같다고 출력하는지 본다. 2. M1 시험 2건을 실행한다. 3. `final4.sh`의 mesh, m9 roots, roots가 통과하는지 본다. 4. `--only gitleaks,diffcheck`를 실행한다. 5. 행동 핀 세 파일과 P23 줄의 diff가 비어 있는지 본다. |
| web | `final4.sh`. `ci_gate.sh --only gitleaks,diffcheck`. mutlock2와 `ci_scenario_roots.py`는 실행하지 않는다. | 재계산 없음 | 1. `final4.sh`의 web, web-mesh 로그가 통과인지 본다. 2. `--only gitleaks,diffcheck`를 실행한다. 3. 행동 핀 세 파일과 P23 줄의 diff가 비어 있는지 본다. |
| deploy | `final4.sh`. `ci_gate.sh --only gitleaks,diffcheck`. mutlock2와 `ci_scenario_roots.py`는 실행하지 않는다. | 재계산 없음 | 1. `final4.sh`의 deploy 로그가 통과인지 본다. 2. `--only gitleaks,diffcheck`를 실행한다. 3. 행동 핀 세 파일과 P23 줄의 diff가 비어 있는지 본다. push 이벤트는 `.github/workflows/deploy-smoke.yml`이 `deploy/**`, `docs/builder.md`, 그 워크플로 파일에서 Builder container smoke를 돌린다. |
| 워크플로 | 고친 파일이 호출하는 명령. `gate.yml`은 `ci_gate.sh --skip-mutants`. `live-p23.yml`은 `ci_gate.sh --only p23`. `deploy-smoke.yml`은 워크플로 파일 존재와 `bash -n`. mutlock2, `ci_scenario_roots.py`, `final4.sh`는 실행하지 않는다. | `expected_tree` 줄을 고치면 그 값은 같은 커밋의 `git rev-parse HEAD:gateway`. 트리 해시 계산은 `gateway/`가 바뀐 커밋에서 한다. | 1. `bash -n`으로 고친 워크플로를 검사한다. 2. 그 파일이 호출하는 왼쪽 명령을 실행한다. 3. `live-p23.yml`이면 expected와 actual이 같은지 본다. 4. 행동 핀 세 파일의 diff가 비어 있는지 본다. |

`sdk/` 변경은 web 행과 같은 명령과 핀을 쓴다. `final4.sh` 로그에서 볼 단계는 sdk이다.

## 명령

P23 갱신:

```bash
git rev-parse HEAD:gateway
```

출력 40자를 `.github/workflows/live-p23.yml`의 `expected_tree=` 뒤에 적고 워크플로만 커밋한 뒤 다음을 실행한다.

```bash
GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23
```

문서만, 그리고 gateway/tests의 게이트 시험:

```bash
GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest,gitleaks,diffcheck
GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest,diffcheck
```

`gateway/gateway`와 `gate.yml`:

```bash
GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --skip-mutants
```

gitleaks와 공백 검사만 필요한 행:

```bash
GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only gitleaks,diffcheck
```

`final4.sh`:

```bash
LOGDIR="$FREEZE_LOG" PY=/home/box/gate-venv-t/bin/python scripts/final4.sh
```

`$FREEZE_LOG/final4.log`에서 행이 지정한 단계를 본다. 단계 이름은 pytest default, pytest tmp, web, sdk, deploy, mesh, web-mesh, ci_attacks, repro, roots, m9 roots, P23, gitleaks, git diff --check이다. 마지막 줄은 `DONE OVERALL=PASS`이다.

등록 시나리오 전체와 M9만:

```bash
/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py
/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9
```

M1 18단계와 공식 S1~S3를 같은 시험에서 보는 기존 항목:

```bash
/home/box/gate-venv-t/bin/python -m pytest \
  mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin \
  mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged \
  -q -n 4
```

변이. `--shards`는 3으로 둔다.

```bash
ROOT=$(pwd)
WORK=$(mktemp -d)
/workspace/kakao-gateway/handoff/hr/mutlock2.sh \
  /home/box/gate-venv-t/bin/python scripts/ci_mutants_sharded.py \
  --runner "$ROOT/security/live-regression/mutants/run_mutants.py" \
  --src "$ROOT/gateway" \
  --work "$WORK" \
  --python /home/box/gate-venv-t/bin/python \
  --shards 3
```

통과 기록은 `killed`와 `total`, 생존 ID를 보고서에 적는다. 동치 목록에 있는 생존은 `security/live-regression/mutants/equivalent_mutants.json`의 ID와 맞는지 본다.
