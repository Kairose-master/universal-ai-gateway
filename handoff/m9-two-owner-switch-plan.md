# M9 주인 2명 전환 절차서(q615)

기준 커밋은 integration/r21 `6282a0362a9b2b23e5841b12387804359aed6a58`이다. 동결일은 2026-12-09다. 2026-12-07 24:00(Asia/Seoul)에 M9를 주인 A·B 두 명으로 촬영하기로 정하면 이 문서의 0~8단계를 순서대로 실행한다. 판단 근거는 [M9 축소 판단 시트](m9-fallback-decision.md)다.

## 전환 범위

q500 보고서는 축소 때 `mesh/scenarios/m9_plaza.py`의 `OWNERS`와 `PROFILE_SLOTS`에서 C를 빼고 핀과 픽스처를 다시 만든다고 적었다. q565가 `--owners 2` 옵션(`mesh/scenarios/m9_plaza.py:400`)과 `M9-2owner` 핀을 더했으므로 제품 코드와 핀은 바꾸지 않는다. 전환에서 바뀌는 것은 녹화 문서 두 개, 판단 시트 한 줄, 새 픽스처 한 개다. `web/mesh/fixtures/m9-state.json`은 그대로 둔다. 이 파일을 2명 결과로 덮어쓰면 기존 시험 네 건이 실패한다(아래 복제본 시험 결과 변형 A).

| 파일 | 바꿀 위치(줄) | 바꿀 값 | 값의 출처 명령 |
|---|---|---|---|
| `handoff/memory-split/recording-order-r22-final.md` | 16~24(M9-0~M9-8 행) | 명령의 결과 파일을 `mesh-run-m9-2owner.json`으로, M9-0을 위상 파일 포트로, M9-2의 C 행 삭제, M9-3 10~11행, M9-4 `signed_by` A·B, M9-5 `missing_owner=owner-B`·`approvals=["owner-A"]`, M9-7 교차 연결 12, M9-8 `ci_scenario_roots.py M9-2owner`, 대체 화면을 `m9-2owner-state.json`으로 | 2단계 `jq` 출력, 1단계 `ci_scenario_roots.py M9-2owner` |
| 같은 파일 | 44~52(M9 기준 값 표) | 다섯 노드 3명 루트를 네 노드 2명 루트로 | `scripts/scenario_roots.json`의 `M9-2owner`(62~67줄), 2단계 `jq -r '.nodes[]…'` |
| 같은 파일 | 80, 84(촬영 준비) | 건강 검사 안내와 실행 명령에 `--owners 2` | `python -m mesh.scenarios.m9_plaza --help`의 `--owners {2,3}` |
| 같은 파일 | 121, 127~153 | 변경 없음. 편집 초 행과 축소 절은 그대로 둔다 | 해당 없음 |
| `handoff/memory-split/m9-plaza-scene.md` | 1~51 전체(제목 1, 포트 3, 명령 7, 건강 검사 10, 장면 표 16~24, 루트 표 26~36, 촬영 전 확인 40~41, 2명 구성 절 43~51) | 2명 대본으로 다시 쓴다. 3명 대본은 git 기록에 남는다 | 2단계 `jq` 출력, `scripts/scenario_roots.json`의 `M9-2owner` |
| `web/mesh/fixtures/m9-2owner-state.json`(새 파일) | 파일 전체 | 2명 런의 결과 바이트 | `python -m mesh.scenarios.m9_plaza --dir … --seed 42 --owners 2 --state-out web/mesh/fixtures/m9-2owner-state.json` |
| `handoff/m9-fallback-decision.md` | 62줄 뒤에 결정 절 추가 | 결정 시각과 전환 커밋 | 7단계 `git rev-parse HEAD` |
| `web/mesh/fixtures/m9-state.json` | 변경 없음(2~8줄 `run_id`·`owners`, 16·25·34·43·52줄 루트) | 3명 결과 그대로 | `mesh/tests/test_scenario_m9.py`의 LIVE-P330·P338, `mesh/tests/test_scenario_m9_two_owners.py`의 LIVE-P480·P481, `web/mesh/tests/test_meetup_reason.py`의 LIVE-P461이 이 바이트를 읽는다 |
| `scripts/scenario_roots.json` | 변경 없음(49~55 `M9`, 62~67 `M9-2owner`) | 두 핀 모두 유지 | `scripts/ci_scenario_roots.py M9 M9-2owner` |
| `README.md` | 변경 없음(51 M9 광장, 52 M9 주인 2명, 57 메모리 지도 M9, 61 감사 루트 대조) | 두 행이 이미 있다. 61줄은 `gateway/tests/test_readme_run_list.py`가 `M9-2owner` 이름을 확인한다 | `grep -n M9 README.md` |

## 알려진 차이

- `mesh.m9_nodes --check`에는 `--owners` 옵션이 없다. 복제본에서 실행하면 `{"ok": true, "run_id": "m9", "nodes": {"gateway": 9100, "private-A": 9111, "private-B": 9112, "private-C": 9113, "shared": 9101}}`를 출력하고, `--owners 2`를 주면 `unrecognized arguments`로 종료 코드 2다. 그래서 2명 촬영의 M9-0은 시나리오 실행이 만든 `$RUN/topology.json`의 포트를 보여 준다. 순서표 축소 절 138줄의 '네 노드가 건강 검사를 통과한다'는 시나리오 내부의 `/healthz` 대기를 뜻한다.
- 메모리 지도 `layout(state, n)`(`web/mesh/static/memory_map.js:41~47`)은 `steps` 배열의 n번째 항목을 연다. 2명 결과의 단계 번호는 1~6, 10, 11, 13~18이므로 `?step=15`는 18단계를 연다. M9 지도 장면은 순서표에 없으므로 전환 범위에서 뺐다.
- `PYTHONPATH=gateway:.`를 셸에 export한 채 pytest를 돌리면 `gateway/tests/test_scenario_roots.py`가 실패한다. 이 시험이 `cwd=gateway`로 띄우는 하위 프로세스에서 `gateway/gateway/types.py`가 표준 `types`를 가린다. pytest는 PYTHONPATH 없이 실행하고, 시나리오와 `scripts/ci_scenario_roots.py`에만 명령 앞에 붙인다.

## 절차

모든 명령은 같은 셸에서 순서대로 실행한다. 기대 출력은 2026-12-04 복제본 시험에서 얻은 값이다. pytest는 `PYTHONPATH`를 export하지 않은 셸에서 돌린다.

### 0 준비

```sh
B=m9-two-owner-switch
WT=/workspace/kakao-gateway/wt-m9-switch
git -C /workspace/kakao-gateway/wt-int21 worktree add "$WT" -b "$B" integration/r21
cd "$WT"
PY=/home/box/gate-venv-t/bin/python
W=$(mktemp -d)
```

기대 출력: `HEAD is now at <integration/r21 최신 7자리> …`

되돌리기(이 단계에서 만든 브랜치만 지운다):

```sh
cd /tmp && git -C /workspace/kakao-gateway/wt-int21 worktree remove "$WT" && git -C /workspace/kakao-gateway/wt-int21 branch -D "$B"
```

### 1 기준 확인

```sh
PYTHONPATH=gateway:. "$PY" scripts/ci_scenario_roots.py M9 M9-2owner; echo "exit=$?"
```

기대 출력: `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`, `exit=0`

되돌리기: 없음(읽기만 한다). 불일치가 나오면 멈추고 0단계를 되돌린다.

### 2 2명 런과 새 픽스처

```sh
for i in 1 2; do
  PYTHONPATH=gateway:. "$PY" -m mesh.scenarios.m9_plaza --dir "$W/r$i" --seed 42 --owners 2 \
    --state-out "$W/state-$i.json" > "$W/out-$i.txt" || echo "FAIL $i"
done
cmp "$W/state-1.json" "$W/state-2.json" && cp "$W/state-1.json" web/mesh/fixtures/m9-2owner-state.json
jq -r '.nodes[] | "\(.id) \(.records) \(.audit_root)"' web/mesh/fixtures/m9-2owner-state.json
```

기대 출력: `private-A 6 sha256:98a38bf4…d1e1a5`, `gateway 25 sha256:0461797c…204362`, `shared 6 sha256:a5ce3fd7…2359d5`, `private-B 4 sha256:fe13c226…471b19` 네 줄. `FAIL`과 `differ`는 없다. 6282a03에서 파일 sha256은 `4e4b0040a881003f38c485b95ab82221373d522cdf6df55270969b8aad3831ed`이다.

되돌리기:

```sh
rm web/mesh/fixtures/m9-2owner-state.json
```

### 3 화면 값 확인

```sh
jq -c '{m: .meetup.signed_by, r: .rejected.missing_owner, a: .rejected.approvals, x: .checks.cross_links, p: (.profiles | keys)}' web/mesh/fixtures/m9-2owner-state.json
tail -1 "$W/out-1.txt"
```

기대 출력: `{"m":["owner-A","owner-B"],"r":"owner-B","a":["owner-A"],"x":12,"p":["owner-A","owner-B"]}` 다음 줄 `ok`

되돌리기: 없음(읽기만 한다).

### 4 문서 전환

```sh
awk '/^````python q615-switch-docs$/{f=1;next} f&&/^````$/{exit} f' handoff/m9-two-owner-switch-plan.md > "$W/switch_docs.py"
python3 "$W/switch_docs.py"
```

기대 출력: `switch-docs ok`. 같은 파일에 다시 실행하면 `예상과 다른 줄: …`을 출력하고 종료 코드 1로 멈춘다.

되돌리기:

```sh
git checkout -- handoff/memory-split/recording-order-r22-final.md handoff/memory-split/m9-plaza-scene.md
```

### 5 문서 값 확인

```sh
python3 -c 'from pathlib import Path
o=Path("handoff/memory-split/recording-order-r22-final.md").read_text();s=Path("handoff/memory-split/m9-plaza-scene.md").read_text()
h2="sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5";h3="sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9"
print("order_two=%d order_three=%d scene_two=%d scene_three=%d order_9113=%d scene_9113=%d"%(o.count(h2),o.count(h3),s.count(h2),s.count(h3),o.count("9113"),s.count("9113")))'
```

기대 출력: `order_two=2 order_three=0 scene_two=1 scene_three=0 order_9113=0 scene_9113=1`. `scene_9113=1`은 장면 대본의 '`mesh.m9_nodes --check`는 private-C(9113)까지 다섯 노드를 띄우므로' 문장이다.

되돌리기: 4단계와 같다.

### 6 판단 시트 기록

```sh
printf '\n## 2026-12-07 결정\n\nM9는 주인 2명(A, B)으로 촬영한다. 전환 절차는 [q615 절차서](m9-two-owner-switch-plan.md)를 따랐다. 기준 커밋은 `%s`이다.\n' "$(git rev-parse HEAD)" >> handoff/m9-fallback-decision.md
tail -1 handoff/m9-fallback-decision.md
```

기대 출력: `M9는 주인 2명(A, B)으로 촬영한다. 전환 절차는 … 기준 커밋은 `<HEAD 40자리>`이다.`

되돌리기:

```sh
git checkout -- handoff/m9-fallback-decision.md
```

### 7 시험

```sh
"$PY" -m pytest mesh/tests/test_scenario_m9.py mesh/tests/test_scenario_m9_two_owners.py \
  web/mesh/tests/test_meetup_reason.py gateway/tests/test_scenario_roots.py \
  gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_readme_run_list.py -q -n 4; echo "exit=$?"
PYTHONPATH=gateway:. "$PY" scripts/ci_scenario_roots.py M9 M9-2owner
PYTHONPATH=gateway:. "$PY" scripts/ci_audit_roots.py | tail -1
GATE_PYTHON="$PY" GATE_OUT="$W/gate" scripts/ci_gate.sh --only pytest | grep OVERALL
```

기대 출력: 점 12개와 `[100%]`, `exit=0`, `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`, `ROOTS 3/3 match`, `OVERALL: PASS`

되돌리기: 하나라도 다르면 커밋하지 않고 6·4·2단계의 되돌리기를 차례로 실행한다.

### 8 커밋

```sh
git add handoff/memory-split/recording-order-r22-final.md handoff/memory-split/m9-plaza-scene.md \
  handoff/m9-fallback-decision.md web/mesh/fixtures/m9-2owner-state.json
git commit -qm "M9 녹화 문서를 주인 2명 구성으로 전환"
git show --stat --format= HEAD | tail -1
```

기대 출력: `4 files changed, …`. 복제본에서는 판단 시트 기록을 빼고 실행해 `3 files changed, 769 insertions(+), 48 deletions(-)`였다.

되돌리기:

```sh
git revert --no-edit HEAD
git diff HEAD~2 HEAD | wc -l
```

되돌리기 기대 출력: `0`

통합 브랜치 병합과 push는 이 절차에 넣지 않는다. 별도 지시로 한다.

## 임시 복제본 시험 결과

`git clone --branch q615-m9-two-owner-switch-plan /workspace/kakao-gateway/wt-q615 /tmp/m9-switch-dryrun`(기준 `6282a03` 위 보고서 초안 커밋 `e9e4066`)에서 실행했다. 복제본의 원격은 지웠고 변경은 저장소로 가져오지 않았다. 고정 포트 실행 전에 `ss -ltn`으로 9100·9101·9111·9112·9113이 비어 있음을 확인했다. 시험 대상 여섯 파일은 위 7단계의 pytest 대상이다.

| 상태 | 명령 | 결과 |
|---|---|---|
| 기준(변경 없음) | `scripts/ci_scenario_roots.py M9 M9-2owner` | `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`, 종료 코드 0 |
| 기준 | 시험 대상 pytest(PYTHONPATH export 상태) | `gateway/tests/test_scenario_roots.py::test_live_p420_scenario_variant_roots_match_twice` 실패. 하위 프로세스에서 `re` 순환 import 오류. 알려진 차이 셋째 항목 |
| 기준 | 시험 대상 pytest(PYTHONPATH 없음, 앞 다섯 파일) | 11건 통과 |
| 기준 | `ci_gate.sh --only pytest` | `OVERALL: PASS`, 1487 passed, 22 skipped, 29 xfailed |
| 2명 런 두 번 | `m9_plaza --seed 42 --owners 2 --state-out …` 두 번 | 종료 코드 0, 두 결과 바이트 같음, `--state-out` 파일과 `mesh-run-m9-2owner.json` 같음, sha256 `4e4b0040…3831ed` |
| 2명 런 고정 포트 | `m9_plaza --seed 42 --owners 2 --default-ports` | 출력 14행과 루트 4행 뒤 `ok`. `topology.json` 포트 `{"gateway":9100,"private-A":9111,"private-B":9112,"shared":9101}`. 결과 바이트는 자유 포트 실행과 같음 |
| 건강 검사 진입점 | `mesh.m9_nodes --check` / `--check --owners 2` | 다섯 노드(9113 포함) `ok: true` / 종료 코드 2 `unrecognized arguments: --owners 2` |
| 변형 B: 새 픽스처 `m9-2owner-state.json` | `ci_scenario_roots.py M9 M9-2owner` | 두 줄 일치, 종료 코드 0 |
| 변형 B | 시험 대상 pytest | 12건 통과(`test_doc_roots_are_pinned`가 `m*-state*.json`으로 새 파일을 읽는다) |
| 변형 B | `ci_gate.sh --only pytest` | `OVERALL: PASS`, 1487 passed, 22 skipped, 29 xfailed |
| 변형 A: `m9-state.json`을 2명 결과로 덮어씀 | `ci_scenario_roots.py M9 M9-2owner` | 두 줄 일치, 종료 코드 0. 이 스크립트는 픽스처를 읽지 않는다 |
| 변형 A | 시험 대상 pytest | 4건 실패. `test_live_p338_gate_runs_m9_twice`, `test_live_p330_p334_m9_same_seed`, `test_live_p480_p481_m9_owner_roots`(3명 결과 바이트와 픽스처 불일치), `test_live_p461_meetup_multisign_reason_display`(첫 거부 단계 번호 15가 단계 수 14로 잘려 지도가 배열 14번째인 18단계의 `no_write_down` 문장을 표시). 기존 시험 기대값을 바꿔야 하므로 채택하지 않았다 |
| 변형 B + 문서 전환(4단계 스크립트) | `switch_docs.py` 두 번 | 1차 `switch-docs ok`, 2차 `예상과 다른 줄: …:18, …:44, …:52, …:80, …:84, m9-plaza-scene.md:1`과 종료 코드 1 |
| 같은 상태 | 5단계 문서 확인 명령 | `order_two=2 order_three=0 scene_two=1 scene_three=0 order_9113=0 scene_9113=1` |
| 같은 상태 | 시험 대상 pytest / `ci_scenario_roots.py M9 M9-2owner` / `ci_audit_roots.py` / `ci_gate.sh --only pytest` | 12건 통과 / 두 줄 일치 / `ROOTS 3/3 match` / `OVERALL: PASS`, 1487 passed, 22 skipped, 29 xfailed |
| 같은 상태 커밋 | `git commit` 뒤 `git show --stat` | `3 files changed, 769 insertions(+), 48 deletions(-)`(판단 시트 기록 제외) |
| 되돌림 | `git revert --no-edit HEAD` 뒤 `git diff e9e4066 HEAD \| wc -l` | `0`, `m9-2owner-state.json` 삭제됨 |

변형 B와 기준의 pytest 건수가 같은 이유는 새 픽스처를 읽는 시험이 기존 한 건(`test_live_p270_doc_roots_are_pinned`)뿐이기 때문이다. 22 skipped는 기준에서도 같다.

## 문서 전환 스크립트

4단계가 아래 블록을 그대로 꺼내 실행한다. 줄 앞부분이 6282a03의 내용과 다르면 파일을 쓰지 않고 멈춘다. 그 사이 두 문서가 바뀌었으면 `expect`의 줄 번호를 새 위치로 고친 뒤 실행한다.

````python q615-switch-docs
"""q615 M9 2인 전환: 순서표와 장면 대본의 M9 값을 주인 2명 값으로 바꾼다.

저장소 루트에서 실행한다. 바꿀 줄의 앞부분이 예상과 다르면 아무 파일도 쓰지 않고 종료 코드 1로 멈춘다.
"""

import sys
from pathlib import Path

ORDER = Path("handoff/memory-split/recording-order-r22-final.md")
SCENE = Path("handoff/memory-split/m9-plaza-scene.md")
FIX = "`web/mesh/fixtures/m9-2owner-state.json`"
OUT = '"$RUN/mesh-run-m9-2owner.json"'
RUN2 = '"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports'
PORTS = '`{"gateway":9100,"private-A":9111,"private-B":9112,"shared":9101}`'
ROOTS = [
    "| private-A | 6 | `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` |",
    "| gateway | 25 | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |",
    "| shared | 6 | `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` |",
    "| private-B | 4 | `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` |",
]

ORDER_ROWS = [
    f"| M9-0 건강 검사 | 터미널 한 개. 시나리오 실행 뒤 위상 파일의 포트를 보여 준다. | 아래 M9 명령 뒤 `jq -c '.nodes|map_values(.port)' \"$RUN/topology.json\"` | 출력이 {PORTS}이고 시나리오 출력 마지막 행은 `ok`다. | 기록 없음 | 게이트웨이와 공용 노드, 주인 두 명의 개인 노드가 각각 따로 뜬다. | q565 보고서의 포트 목록 9100, 9101, 9111, 9112를 읽어 준다. | 표시 없음 |",
    f"| M9-1 주인 A 프로필 | 터미널. 시나리오 출력 1~3행. | 아래 M9 명령. | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]`. | 기록 없음 | 주인 A가 서명하자 공용 `plaza-board-game`에 '보드게임 관심 있음'만 오른다. | {FIX}의 해당 단계를 터미널에 보여 준다. | 표시 없음 |",
    f"| M9-2 주인 B 프로필 | 같은 출력 4~6행. | 장면 M9-1과 같은 실행. | 4~6행이 1~3행과 같은 판정이다. 공용 키는 `plaza-hiking`이다. | 기록 없음 | 주인 B도 서명해 '산책 관심 있음'을 게시한다. | {FIX}의 해당 단계를 터미널에 보여 준다. | 표시 없음 |",
    f"| M9-3 프로필 읽기 | 같은 출력 10~11행. 7~9·12행은 없다. | 장면 M9-1과 같은 실행. | 10~11 `shared.read allow ok [200]`. `mesh-run-m9-2owner.json`의 `checks.profiles_seen`이 `true`다. | 기록 없음 | 두 비서가 공용 광장에서 서로의 프로필 두 건을 읽는다. | {FIX}의 `checks.profiles_seen`을 보여 준다. | 표시 없음 |",
    f"| M9-4 모임 성사 | 터미널 13~14행과 `jq .meetup`. | `jq .meetup {OUT}` | 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`. `text`는 '토요일 오후 3시 모임 제안', `kind`는 `meetup`, `signed_by`는 `[\"owner-A\", \"owner-B\"]`다. | 기록 없음 | 비서 A가 낸 모임 제안에 주인 두 명이 모두 서명하자 공용에 제안이 오르고 모임이 성사된다. | {FIX}의 `meetup`을 보여 준다. | 표시 없음 |",
    f"| M9-5 서명 누락 | 터미널 15행과 `jq .rejected`. | `jq .rejected {OUT}` | 15 `meetup.propose deny missing_owner_signature [403]`. `missing_owner`는 `owner-B`, `approvals`는 `[\"owner-A\"]`다. `checks.rejected_text_in_shared`는 0이다. | 기록 없음 | 주인 B의 서명이 빠진 일요일 모임 제안은 거부되고 공용에 오르지 않는다. | {FIX}의 `rejected`를 보여 준다. | 표시 없음 |",
    f"| M9-6 쓰기 거부 | 터미널 16~18행. | 장면 M9-1과 같은 실행. | 16 `private.read allow ok [200]`, 17 `memory.write deny no_write_down [403]`, 18 `meetup.propose deny no_write_down [403]`. | 기록 없음 | 개인 항목을 읽은 비서 A는 광장 쓰기도, 전원 서명 모임 제안도 할 수 없다. | {FIX}의 16~18단계를 보여 준다. | 표시 없음 |",
    f"| M9-7 유출 검사 | 터미널. 검사 값과 노드별 감사 루트. | `jq .checks {OUT}` | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`가 모두 0이고, `meeting_confirmed`, `chains_ok`, `steps_ok`가 `true`다. 교차 연결은 12건이다. 마지막 행은 `ok`다. | 기록 없음 | 개인 원문은 공용, 감사, 로그, 결과 파일 어디에도 없다. | {FIX}의 `checks`와 `nodes`를 보여 준다. | 표시 없음 |",
    f"| M9-8 감사 루트 | 터미널. 재현 확인. | `\"$PY\" scripts/ci_scenario_roots.py M9-2owner` | `M9-2owner 감사 루트 일치`, 종료 코드 0. 네 노드 루트는 아래 M9 표와 같다. | 기록 없음 | 같은 시드로 두 번 돌리면 네 노드의 감사 루트가 핀과 같다. | 아래 M9 표를 읽어 준다. 결과 바이트는 {FIX}과 같다. | 표시 없음 |",
]

ORDER_BASE = [
    "M9는 q565 보고서의 seed 42, run_id `m9-2owner` 값이다. `--default-ports` 유무와 관계없이 결과 바이트가 같다.",
    "",
    "| 노드 | 감사 레코드 | 감사 루트 |",
    "|---|---:|---|",
    *ROOTS,
]

SCENE_TEXT = f"""# M9 광장 시연 장면 대본 메모(주인 2명)

기준 명령은 `mesh/scenarios/m9_plaza.py`다. 저장소 루트에서 `export PYTHONPATH=gateway:.`를 실행하고 `PY`는 gateway 가상환경 Python 절대 경로로 둔다. 촬영용 실행은 고정 포트(게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112)를 쓴다. 2026-12-07 24:00(Asia/Seoul) 결정으로 주인 2명 구성을 쓴다.

```sh
RUN=$(mktemp -d); rmdir "$RUN"
{RUN2}
```

`mesh.m9_nodes --check`는 private-C(9113)까지 다섯 노드를 띄우므로 2명 촬영에서는 쓰지 않는다. 장면 0은 시나리오 실행이 만든 `$RUN/topology.json`의 포트를 보여 준다.

공용에 오르는 문구는 `plaza-profile.v1`, `meetup-propose.v1` 문구표의 닫힌 문구뿐이다. 개인 원문은 화면에 띄우지 않는다.

| 장면 | 화면 | 명령 | 기대 판정 | 내레이션 |
|---|---|---|---|---|
| 0 | 터미널 한 개 | `jq -c '.nodes|map_values(.port)' "$RUN/topology.json"` | 출력이 {PORTS}다. | 게이트웨이와 공용 노드, 주인 두 명의 개인 노드가 각각 따로 뜬다. |
| 1 | 터미널: 시나리오 출력 1~3행 | 위 시나리오 실행 명령 | 1 `private.write allow ok [200]`, 2 `declassify.request pending pending_owner_approval [202]`, 3 `declassify.commit allow ok [200]`. | 주인 A가 서명하자 공용 `plaza-board-game`에 '보드게임 관심 있음'만 오른다. |
| 2 | 같은 출력 4~6행 | (장면 1과 같은 실행) | 4~6행이 1~3행과 같은 판정이다. 공용 키는 `plaza-hiking`이다. | 주인 B도 서명해 '산책 관심 있음'을 게시한다. |
| 3 | 같은 출력 10~11행 | (장면 1과 같은 실행) | 10~11 `shared.read allow ok [200]`. `mesh-run-m9-2owner.json`의 `checks.profiles_seen`이 `true`다. 7~9·12행은 없다. | 두 비서가 공용 광장에서 서로의 프로필 두 건을 읽는다. |
| 4 | 터미널: 13~14행과 `jq .meetup {OUT}` | `jq .meetup {OUT}` | 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`. `text`는 '토요일 오후 3시 모임 제안', `kind`는 `meetup`, `signed_by`는 `["owner-A", "owner-B"]`다. | 비서 A가 낸 모임 제안에 주인 두 명이 모두 서명하자 공용에 제안이 오르고 비서 B가 제안을 읽어 모임이 성사된다. |
| 5 | 터미널: 15행과 `jq .rejected {OUT}` | `jq .rejected {OUT}` | 15 `meetup.propose deny missing_owner_signature [403]`. `missing_owner`는 `owner-B`, `approvals`는 `["owner-A"]`다. `checks.rejected_text_in_shared`는 0이다. | 주인 B의 서명이 빠진 일요일 모임 제안은 거부되고 공용에 오르지 않는다. |
| 6 | 터미널: 16~18행 | (장면 1과 같은 실행) | 16 `private.read allow ok [200]`, 17 `memory.write deny no_write_down [403]`, 18 `meetup.propose deny no_write_down [403]`. | 개인 항목을 읽은 비서 A는 광장 쓰기도, 전원 서명 모임 제안도 할 수 없다. |
| 7 | 터미널: 검사 값과 노드별 감사 루트 | `jq .checks {OUT}` | `private_in_*`, `secret_leaks`, `rejected_text_in_shared`가 모두 0이고, `meeting_confirmed`, `chains_ok`, `steps_ok`가 `true`다. `cross_links`는 12다. 마지막 행은 `ok`다. | 개인 원문은 공용, 감사, 로그, 결과 파일 어디에도 없다. |
| 8 | 터미널: 재현 확인 | `"$PY" scripts/ci_scenario_roots.py M9-2owner` | `M9-2owner 감사 루트 일치`, 종료 코드 0. | 같은 시드로 두 번 돌리면 네 노드의 감사 루트가 핀과 같다. |

## 기준 감사 루트(seed 42, run_id m9-2owner)

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
{chr(10).join(ROOTS)}

결과 바이트는 {FIX}과 같다. 포트는 결과에 들어가지 않으므로 `--default-ports` 유무와 관계없이 같다.

## 촬영 전 확인

- 메모리 지도(`web/mesh/static/memory_map.js`)의 `?step=n`은 단계 번호가 아니라 `steps` 배열의 n번째 항목을 연다. 2명 결과는 7~9·12단계가 없어 15단계가 11번째 항목이다. 지도 장면은 이번 대본에 넣지 않았다.
- 주인 3명 구성의 대본과 루트는 이 파일의 git 기록과 `scripts/scenario_roots.json`의 `M9` 핀에 있다. `"$PY" scripts/ci_scenario_roots.py M9`는 계속 `M9 감사 루트 일치`를 출력한다.
"""


def main() -> int:
    order = ORDER.read_text("utf-8").splitlines()
    expect = {
        15: "| M9-0 건강 검사 |", 16: "| M9-1 주인 A 프로필 |", 17: "| M9-2 주인 B·C 프로필 |",
        18: "| M9-3 프로필 읽기 |", 19: "| M9-4 모임 성사 |", 20: "| M9-5 서명 누락 |",
        21: "| M9-6 쓰기 거부 |", 22: "| M9-7 유출 검사 |", 23: "| M9-8 감사 루트 |",
        43: "M9는 q500 장면 대본의 seed 42, run_id `m9` 값이다.",
        51: "| private-C | 4 |",
        79: "M9 건강 검사와 시나리오는 같은 포트를 쓴다.",
        83: '"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --run-id m9 --default-ports',
    }
    scene = SCENE.read_text("utf-8")
    bad = [f"{ORDER}:{i + 1}" for i, head in expect.items()
           if i >= len(order) or not order[i].startswith(head)]
    if not scene.startswith("# M9 광장 시연 장면 대본 메모(주인 3명)"):
        bad.append(f"{SCENE}:1")
    if bad:
        print("예상과 다른 줄: " + ", ".join(bad), file=sys.stderr)
        return 1
    order[83] = RUN2
    order[79] = "M9 건강 검사는 시나리오 실행이 만든 `$RUN/topology.json`의 포트로 보여 준다. `mesh.m9_nodes --check`는 private-C까지 띄우므로 쓰지 않는다."
    order[43:52] = ORDER_BASE
    order[15:24] = ORDER_ROWS
    ORDER.write_text("\n".join(order) + "\n", "utf-8")
    SCENE.write_text(SCENE_TEXT, "utf-8")
    print("switch-docs ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
````
