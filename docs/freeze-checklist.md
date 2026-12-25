# q531 12/9 동결 점검표

동결일은 2026-12-09다. 기준은 r22 묶음 3 통합 커밋 `89f9662`을 포함한 `integration/r21`이다. 2026-12-04에 작업 사본 `/workspace/kakao-gateway/wt-q531`의 기준 커밋 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`에서 표의 명령을 실행했다. 시간은 명령 시작부터 종료까지의 경과 시간이다. 속성 ID는 (속성 ID 없음)이다.

동결 후보 작업 사본의 저장소 루트에서 실행한다. `FREEZE_BASE`에는 변경 비교 기준 커밋을 넣는다. 변이 검사 필요 여부를 판단할 때는 마지막 변이 검사를 통과한 제품 코드 기준을 사용한다. 아래 값은 q531 작업 범위를 비교한 기준이다.

```bash
export FREEZE_BASE=a7c24fa4e024c438f91a59334acb2e8505cf83e5
FREEZE_LOG=$(mktemp -d)
```

| 순서 | 점검 | 실행 명령 | 실행 결과 | 경과(초) |
| ---: | --- | --- | --- | ---: |
| 1 | 속성 ID 중복·번호 건너뜀 | ``/home/box/gate-venv-t/bin/python -c 'import re, sys; from collections import Counter, defaultdict; from pathlib import Path; lines = Path("security/properties.md").read_text().splitlines(); cells = [line.split(chr(124), 2)[1].strip().strip("`*") for line in lines if line.startswith(chr(124))] + re.findall(r"^\*\*([^*]+)\*\*", "\n".join(lines), re.M); pattern = re.compile(r"((?:[A-Z][A-Z0-9]*-)*P)([0-9]+)[a-z]?(?:-lite)?"); matches = [(label, pattern.fullmatch(label)) for cell in cells for label in cell.split("/")]; counts = Counter(label for label, match in matches if match); groups = defaultdict(set); [groups[match[1]].add(int(match[2])) for _, match in matches if match]; duplicates = {label: count for label, count in sorted(counts.items()) if count > 1}; gaps = {prefix: [(a + 1, b - 1) for a, b in zip(values, values[1:]) if b - a > 1] for prefix, nums in sorted(groups.items()) if (values := sorted(nums)) and values[-1] - values[0] + 1 != len(values)}; print("중복", duplicates, "\n건너뜀", gaps); sys.exit(bool(duplicates))'`` | 통과. 중복 0건, 기존 공백 구간 25개 | 0.020 |
| 2 | 속성 ID 문서 참조 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과 | 2.437 |
| 3 | 예약 접두사·슬롯·완성 키 | `/home/box/gate-venv-t/bin/python -c 'from mesh.common import KEY_RE, RULES, rule_key; from mesh.shared_node import RESERVED_PREFIXES; assert RESERVED_PREFIXES == tuple(rule["key_prefix"] for rule in RULES.values()); assert all(KEY_RE.fullmatch(prefix) for prefix in RESERVED_PREFIXES); assert all(KEY_RE.fullmatch(slot) and KEY_RE.fullmatch(rule_key(name, slot)) for name, rule in RULES.items() for slot in rule["slots"]); print(RESERVED_PREFIXES)'` | 통과. 예약 접두사 9개 일치 | 0.157 |
| 4 | RULES 등록 집합과 예약 접두사 시험 | `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py -q -n 4` | 통과. 4건 | 2.175 |
| 5 | 제품 코드 변경 확인 | `git diff --name-only "${FREEZE_BASE:?}" HEAD -- gateway/gateway && git status --porcelain -- gateway/gateway` | 통과. 경로 출력 없음 | 0.004 |
| 6 | LIVE-P23 트리 핀 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23` | 통과. `7c3166131f6b5b6043075a6f5cf0b16b59702662` 일치 | 0.039 |
| 7 | M1 18단계 감사 루트 | `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged -q -n 4` | 통과. 2건 | 4.543 |
| 8 | 공식 S1~S3 q94 핀과 M9 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only roots` | 통과. S1~S3 3/3, M9 일치 | 12.093 |
| 9 | 등록 시나리오 루트 핀 전체 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 통과. 12개 실행 항목의 두 결과와 핀 일치 | 52.794 |
| 10 | gitleaks 이력·작업 트리 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only gitleaks` | 통과. 이력 0건, 트리 0건 | 1.917 |
| 11 | ci_gate pytest. `scripts/ci_gate.sh --list`의 출력이 기준이다. | `scripts/ci_gate.sh --list`<br>`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 통과. 1,480건 통과, 1건 건너뜀 | 32.300 |
| 12 | final4 릴리스 게이트 | `LOGDIR="$FREEZE_LOG" PY=/home/box/gate-venv-t/bin/python scripts/final4.sh` | 통과. `DONE OVERALL=PASS` | 551.792 |
| 13 | 재녹화 자료의 감사 루트 대조 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord` | q549 통과. 2026-12-04 03:17:37 KST, 기준 `45f2ddf` | 0.100 |
| 14 | 공백 오류 | `git diff --check HEAD` | 통과 | 0.003 |

현재 `scripts/ci_gate.sh --list` 출력은 다음과 같다.

```text
pytest
mutants
roots
gitleaks
p23
rerecord
diffcheck
```

## final4 단계

명령 표의 12번을 실행하고 `$FREEZE_LOG/final4.log`에서 각 단계의 결과를 확인한다.

| 로그 단계 | 실행 항목 |
| --- | --- |
| **pytest default** | `TMPDIR=/home/box/tmp-rev`에서 게이트웨이 시험 |
| **pytest tmp** | `TMPDIR=/tmp`에서 게이트웨이 시험 |
| **web** | `web/chat/tests` |
| **sdk** | `sdk/tests`, `sdk/conformance` |
| **deploy** | `deploy/tests` |
| **mesh** | `mesh/tests` |
| **web-mesh** | `web/mesh/tests` |
| **ci_attacks** | `scripts/ci_attacks.py` |
| **repro** | `demo/repro.sh` |
| **roots** | `scripts/ci_audit_roots.py` |
| **m9 roots** | `scripts/ci_scenario_roots.py M9` |
| **P23** | 게이트웨이 트리와 `expected_tree` 대조 |
| **gitleaks** | 이력과 작업 트리 검사 |
| **git diff --check** | `git diff --check HEAD` |

## 판정 기준

번호 건너뜀은 접두사별 첫 번호와 마지막 번호 사이에서 찾는다. 문자 접미어가 있는 ID는 중복 비교에서 별개로 세고 번호 비교에서 같은 번호로 센다. 범위의 양 끝을 출력한다. 기준 작업 사본에서 `LIVE-P`에 20개, 접두어 없는 `P`에 5개 공백 구간이 있었다. 동결 후보를 비교할 때 새 공백의 이유를 확인한다.

M1의 18단계 핀은 `mesh/fixtures/m1-state.sample.json`에 있다. 같은 시드 42와 실행 ID `m1`의 두 실행에서 노드별 감사 루트와 레코드 수를 대조한다. 핀 또는 기존 시험 기대값에 차이가 생기면 동결 판정을 중단하고 차이와 원인을 보고서에 남긴다.

변이 검사 대상은 `gateway/gateway` 제품 코드가 바뀐 경우다. 변경 경로가 출력되면 `handoff/hr/mutlock2.sh`를 경유하고 실행기에 `--shards 3` 또는 그 이하를 지정한다. q531에서는 경로 출력이 없어서 변이 검사가 필요하지 않았다.

`ci_gate`의 gitleaks는 이력에 기존 기준 파일을 적용하고 작업 트리에서는 탐지 건수를 그대로 확인한다. q531의 이력 검사는 얕은 복제에서 실행했다. 동결 판정의 이력 검사 범위는 후보 사본의 이력 범위와 함께 기록한다. `final4`의 단계별 결과는 `$FREEZE_LOG/final4.log`에 남는다.

## 동결 뒤 변경 기준

| 구분 | 변경 |
| --- | --- |
| 허용 | 문서 오탈자·문장·링크 수정과 기존 핀을 재계산할 필요가 없는 변경을 허용한다. |
| 금지 | LIVE-P23의 `expected_tree`, M1 18단계 감사 루트, 공식 S1~S3 q94 루트 또는 등록된 시나리오 핀을 바꾸거나 재계산해야 하는 변경을 금지한다. 제품 동작, 감사 입력이나 출력, 공용 규칙과 예약 접두사, 기존 시험 기대값을 바꾸는 변경도 금지한다. |
