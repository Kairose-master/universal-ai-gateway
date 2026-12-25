# 핀 목록

기준 커밋은 `4fd436b698fed5f049c034497a77e7f49537c9ca`이다. `feat/r21-multihost`이고 `919c868`의 자손이다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`도 같은 해시였다. 이 목록을 쓸 때 그 워킹 트리 HEAD는 `96d01be54075a2b546e76d319bf43621304506d5`이다. 작업 사본 `/workspace/kakao-gateway/wt-q573` 브랜치 `q573-pins-inventory`는 시작 커밋에 둔다.

동결은 2026-12-09이다. 동결 뒤에 핀을 바꾸면 감사 재요청 사유가 된다. 이 목록은 핀 값을 바꾸지 않는다. q560~q568은 이 커밋의 조상이 아니다.

핀은 일곱 종류다.

1. P23 `expected_tree`
2. 공식 S1~S3 q94 감사 루트
3. M1 18단계 샘플 루트
4. `scripts/scenario_roots.json` 런별 루트
5. `web/mesh/fixtures/*.json` 루트
6. 속성 시험이 들고 있는 고정 값
7. Q94 LIVE 루트

앞 16자는 저장값의 앞 16문자다. `sha256:`로 시작하면 접두사 7자와 헥스 9자다. P23과 LIVE-P38의 저장값은 접두사 없는 헥스다. P23의 앞 16자는 V-P23이 출력한다.

확인에 쓴 인터프리터는 `/home/box/gate-venv-t/bin/python`이다. 아래에서 `$PY`다. `$WT`는 `/workspace/kakao-gateway/wt-q573`이다. `PYTHONPATH`는 `$WT/gateway:$WT`이다. B3 자식은 작업 디렉터리를 `gateway/`로 바꾼다. 그때 상대 경로 `gateway:.`는 `gateway/gateway/types.py`를 표준 라이브러리 `types`로 읽는다. 아래 명령은 절대 `PYTHONPATH`를 쓴다.

게이트가 읽는 위치와, 시험이 리터럴로 비교하는 사본을 같이 고친다. `gateway/tests/test_doc_roots_are_pinned.py`의 LIVE-P270은 `README.md`, `docs/`, `mesh/README.md`, `mesh/DESIGN.md`, `proposal/`, `security/`에서 전체 64자 `sha256`을 모은다. 허용 집합은 `scripts/ci_audit_roots.py`의 S1~S3 루트와 `mesh/fixtures`, `web/mesh/fixtures`의 `m*-state*.json` 노드 `audit_root`다. `result_hash`처럼 이름이 붙은 비루트 해시는 그 검사에서 빠진다. `scripts/ci_gate.sh`의 `run_rerecord`는 `scripts/rerecord_scan.py --scan-dir media/explainer`이다. 그 허용 집합은 `scripts/scenario_roots.json`의 값과 M1 샘플 노드 `audit_root`다.

`handoff/`, `runs/`, `gateway/docs/reviews/`, `qa/`의 과거 보고, `demo/traces/`, `security/live-regression/mutants/`는 당시 측정과 녹화다. 핀이 바뀐 뒤 녹화를 다시 남길 때 그 파일을 맞춘다. 이번 목록은 그 파일을 고치지 않는다.

## 확인 명령

작업 디렉터리는 `$WT`이다.

```bash
PY=/home/box/gate-venv-t/bin/python
WT=/workspace/kakao-gateway/wt-q573
export PYTHONPATH="$WT/gateway:$WT"
cd "$WT"
```

`V-P23`. `scripts/final4.sh`와 `scripts/ci_gate.sh`의 `run_p23`와 같이 `live-p23.yml`의 `expected_tree`를 `git rev-parse HEAD:gateway`와 비교한다.

```bash
expected="$(grep -Eo 'expected_tree=[[:xdigit:]]+' .github/workflows/live-p23.yml | head -1)"
expected="${expected#expected_tree=}"
actual="$(git rev-parse HEAD:gateway)"
printf 'P23 expected_tree=%.16s\n' "$expected"
test "$expected" = "$actual" && echo "P23 match"
test -z "$(git ls-tree HEAD -- core .gitmodules)"
echo "ls-tree-exit=$?"
```

첫 줄은 워크플로 핀의 앞 16자를 출력한다. 현재 gateway 트리와 일치하면 `P23 match`를 출력한다. 마지막 줄은 `ls-tree-exit=0`이다.

`V-Q94`.

```bash
"$PY" scripts/ci_audit_roots.py
```

확인 출력은 아래 네 줄이다. 종료 코드는 0이다.

```text
S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1
S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0
S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2
ROOTS 3/3 match
```

`V-M1`. 시드 42, 런 ID `m1`로 `mesh.run_demo`를 두 디렉터리에 실행하고 바이트를 비교한 뒤 샘플로 검증했다.

```bash
D1="$(mktemp -d)"
D2="$(mktemp -d)"
"$PY" -m mesh.run_demo --dir "$D1" --seed 42 --run-id m1
"$PY" -m mesh.run_demo --dir "$D2" --seed 42 --run-id m1
cmp "$D1/mesh-run.json" "$D2/mesh-run.json" && echo "M1 two runs byte-equal"
"$PY" -m mesh.verify_audit "$D1" --expect mesh/fixtures/m1-state.sample.json
rm -rf "$D1" "$D2"
```

비교 출력은 `M1 two runs byte-equal`이다. `verify_audit` 출력 한 줄은 다음과 같다.

```text
{"ok": true, "nodes": {"gateway": {"audit_root": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", "records": 30}, "shared": {"audit_root": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", "records": 7}, "private-A": {"audit_root": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", "records": 9}, "private-B": {"audit_root": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", "records": 7}}, "links": 14, "errors": []}
```

`V-SCEN`. `scripts/ci_scenario_roots.py`는 각 런을 시드 42로 두 번 실행해 핀과 비교한다. `scripts/ci_gate.sh`의 `run_roots`는 이 스크립트에 `M9`만 넘긴다. 이번 확인은 인자 없이 12런을 돌렸다. 종료 코드는 0이다.

```bash
"$PY" scripts/ci_scenario_roots.py
```

```text
M3 감사 루트 일치
M4 감사 루트 일치
M5 감사 루트 일치
M6 감사 루트 일치
M7 감사 루트 일치
M8 감사 루트 일치
M9 감사 루트 일치
M8-kakao 감사 루트 일치
B3 감사 루트 일치
B3-x402 감사 루트 일치
B3-x402-v1 감사 루트 일치
B3-x402-sepolia 감사 루트 일치
```

`V-FIX`. m3~m9 노드 `audit_root`와, m8의 `checks.gateway_audit_root`를 `scripts/scenario_roots.json`의 같은 런과 비교했다. m8 키 `gateway-send`는 `checks.gateway_audit_root`다. 출력은 아래 `match` 줄이다.

`V-PROP`. 작업 디렉터리는 `$WT/gateway`이다.

```bash
cd "$WT/gateway"
"$PY" -m pytest \
  tests/test_demo_harness.py::test_official_scenario_hashes \
  tests/test_demo_harness.py::test_x1_result_hash \
  tests/test_workflow_replay.py::test_workflow_hashes \
  tests/test_demo_c16_scenario.py::test_live_p98_c16_scenario_keeps_confirm_state \
  tests/live/test_live_judge_flow.py::test_live_p38_e2e_audit_roots_reproduce \
  -q -n 4 --tb=line
```

확인 출력은 `..... [100%]`이다. 점은 다섯 개다. 종료 코드는 0이다.

`V-SDK`. 작업 디렉터리는 `$WT/sdk`이다.

```bash
cd "$WT/sdk"
"$PY" -m pytest \
  tests/test_webhook_adapter.py::test_live_p86_b27_p85_signed_submission_and_render \
  conformance/test_adapter_contract.py::test_p85_intent_and_verdict_contract \
  -q -n 4 --tb=line
```

확인 출력은 `..................... [100%]`이다. 점은 스물한 개다. 종료 코드는 0이다.

`V-LIVE`. 작업 디렉터리는 `$WT/gateway`이다. `run_live_example`이 기본 예와 외부 결제 예의 감사 루트를 `Q94_LIVE`와 비교한다.

```bash
cd "$WT/gateway"
"$PY" -c '
from scripts.workflows import Q94_LIVE, run_live_example
from scripts import live_e2e
pairs = (("default", live_e2e.EXAMPLE), ("pay-ext", live_e2e.PAY_EXT_EXAMPLE))
for key, example in pairs:
    result, _screen = run_live_example(example)
    expected = Q94_LIVE[key]
    got = (result["audit_root"], result["flow_audit_root"]) if len(expected) == 2 else (result["audit_root"],)
    assert result["pass"] and got == expected
    print("Q94_LIVE", key, "match", *got)
'
```

확인 출력은 두 줄이다.

```text
Q94_LIVE default match sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374 sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225
Q94_LIVE pay-ext match sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0
```

승인 예(`endorse`)는 `run_workflows`가 `run_live_example(live_e2e.ENDORSE_EXAMPLE)`로 돌린다. `V-PROP`의 `test_workflow_hashes`와 `test_live_p38_e2e_audit_roots_reproduce`가 그 감사 루트를 고정한다. `test_live_p38`은 기본 예와 승인 예의 감사 루트 헥스만 고정하고, 흐름 루트는 64자 형식과 두 실행의 일치만 본다. 기본 예의 흐름 루트 전체 값과 외부 결제 루트는 `V-LIVE`가 고정값과 비교했다.

## 재계산 명령

`R-P23`. `git rev-parse HEAD:gateway`의 40자를 `.github/workflows/live-p23.yml` 20행 `expected_tree=`에 적는다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 그 줄을 읽어 두 번째 사본을 두지 않는다. `git ls-tree HEAD -- core .gitmodules`는 빈 출력이다.

`R-Q94`. `scripts/ci_audit_roots.py`의 `RUN_ONE`과 같다. `DEMO_MODE=1`, 임시 토큰 파일, `GATEWAY_SERVER_SECRET`과 `GATEWAY_SQLITE_PATH`를 비운 뒤 시드 42로 `gateway.demo.run`을 호출한다. 나온 `audit_root`, `steps_auto`, `steps_held`를 `EXPECTED`와 2절 사본에 적는다.

```bash
cd "$WT"
"$PY" -c '
import json, os, secrets, tempfile
from pathlib import Path
td = tempfile.mkdtemp(prefix="recalc-q94-")
Path(td, "tokens.json").write_text(json.dumps({
    owner: "tok_test_" + secrets.token_hex(16)
    for owner in ("owner-A", "owner-B", "owner-C", "orchestrator")
}))
os.environ["DEMO_MODE"] = "1"
os.environ["GATEWAY_CONNECTION_TOKEN"] = str(Path(td, "tokens.json"))
os.environ.pop("GATEWAY_SERVER_SECRET", None)
os.environ.pop("GATEWAY_SQLITE_PATH", None)
from gateway.demo import run
for name in ("S1", "S2", "S3"):
    response, _gw = run(name, 42)
    print(name, response["audit_root"], response["steps_auto"], response["steps_held"])
'
```

`R-M1`. `V-M1`과 같다. 나온 네 노드를 `mesh/fixtures/m1-state.sample.json`에 적고 3절 사본을 맞춘다. 같은 시드 두 번이 샘플과 같은지 보는 기존 시험은 `mesh/tests/test_m9_owner_c.py`의 `test_live_p325_m1_twice_matches_pin`이다. LIVE-P270도 M1을 두 번 다시 실행한다.

`R-SCEN`. 한 런은 다음이다. 출력 JSON을 `scripts/scenario_roots.json`의 그 런에 적는다.

```bash
cd "$WT"
"$PY" -c 'import json, runpy; print(json.dumps(runpy.run_path("scripts/ci_scenario_roots.py")["run_roots"]("M3"), sort_keys=True))'
```

런 이름을 `M3` `M4` `M5` `M6` `M7` `M8` `M9` `M8-kakao` `B3` `B3-x402` `B3-x402-v1` `B3-x402-sepolia` 중에서 바꾼다. 메시에 대응하는 모듈과 픽스처는 4절 표에 있다. `--state-out`은 실행 JSON과 같은 바이트를 픽스처에 쓴다.

```bash
"$PY" -m mesh.scenarios.a2_decision --dir "$D" --seed 42 --run-id m3 \
  --state-out web/mesh/fixtures/m3-state.json
```

`M8-kakao`는 같은 모듈에 `--channel mock-kakao`를 붙인다. 픽스처 `m8-state.json`은 채널 `mock-messenger` 상태다. 카카오 채널을 다시 돌리면 `scenario_roots.json`의 `M8-kakao` 블록을 고친다. `--state-out`은 기본 채널 실행에 붙인다. 결제는 작업 디렉터리 `gateway/`에서 `python -m scripts.scenario_b3_copurchase`이다. 인자는 B3 `--payment mock`, B3-x402 `--payment x402`, B3-x402-v1 `--payment x402 --x402-version 1 --x402-network eip155:84532`, B3-x402-sepolia `--payment x402 --x402-version 2 --x402-network eip155:84532`이고 `--seed 42 --json`을 붙인다. 결제 런의 픽스처 파일은 없다.

`R-FIX-EX`. `web/mesh/fixtures/m1-state.json`과 `m2-state.json`의 노드 `audit_root`는 예시 해시다. `web/mesh/README.md` 50행이 두 파일을 그렇게 적는다. 재계산은 그 `audit_root` 줄을 직접 고치는 일이다.

`R-HASH`. 결과 해시는 `gateway`에서 `python -m scripts.demo_run --scenario <S1|S2|S3|X1|C16> --json --verify`의 `result_hash`다. W1~W3는 `scripts.workflows.run_workflows()`의 `result_hash`, `audit_root`, `flow_audit_root`다. Q94 LIVE는 `R-LIVE`다.

`R-LIVE`. `V-LIVE`와 같은 호출에 승인 예를 포함한다.

```bash
cd "$WT/gateway"
"$PY" -c '
from scripts.workflows import Q94_LIVE, run_live_example
from scripts import live_e2e
pairs = (
    ("default", live_e2e.EXAMPLE),
    ("endorse", live_e2e.ENDORSE_EXAMPLE),
    ("pay-ext", live_e2e.PAY_EXT_EXAMPLE),
)
for key, example in pairs:
    result, _screen = run_live_example(example)
    expected = Q94_LIVE[key]
    got = (result["audit_root"], result["flow_audit_root"]) if len(expected) == 2 else (result["audit_root"],)
    print(key, result["pass"], *got)
'
```

`pay-ext` 튜플은 감사 루트 하나다. 흐름 루트는 그 키에 없다.

`R-SDK`. `sdk/conformance/test_adapter_contract.py`의 고정 제안에서 `ProposedIntent.digest`를 다시 계산한다. 도구는 `gw.memory.read`, 인자는 그 파일의 `ARGS`, transition은 `READ`, owner는 `owner-A`, plan hash는 `sha256:` 뒤에 `ab`를 32번 붙인 값이다. `PLAN_HASH` 자체는 합성 입력이다. 나온 다이제스트를 그 파일 35행과 `sdk/tests/test_webhook_adapter.py` 96행에 적는다.

## 1. P23 expected_tree


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| gateway 트리 | .github/workflows/live-p23.yml:20 | V-P23 출력 | V-P23 | 명령 실행 시 표시 | R-P23 | 사본 없음. ci_gate.sh:254와 final4.sh:71이 이 줄을 읽는다 |


`security/live-regression/attacks/` 머리말은 당시 공격 묶음이 본 gateway 트리다. 게이트가 읽는 값은 `live-p23.yml:20`이다.

| 파일:줄 | 머리말의 앞 16자 |
| --- | --- |
| security/live-regression/attacks/test_attacks19.py:3 | fbbbf5eb8c7fe6bf |
| security/live-regression/attacks/test_attacks20.py:3 | 4d2a3ce904b5f315 |
| security/live-regression/attacks/test_attacks21.py:3 | 99c6f1a161e6e03b |
| security/live-regression/attacks/test_attacks22.py:3 | 94ab2deda7e32732 |
| security/live-regression/attacks/test_attacks23.py:3 | 7ed0bf25daec9377 |
| security/live-regression/attacks/test_attacks24.py:3 | fa369e6fdf929b65 |
| security/live-regression/attacks/test_attacks25.py:3 | f513b780d56ae68a |

## 2. 공식 S1~S3 q94 루트

기준 파일은 `scripts/ci_audit_roots.py`의 `EXPECTED`다. 시드는 42, `DEMO_MODE=1`이다. S1은 auto 7, held 1이다. S2는 auto 2, held 0이다. S3는 auto 1, held 2이다.


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | scripts/ci_audit_roots.py:13 | sha256:27183bff0 | V-Q94 | S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1 | R-Q94 | 아래 S1 코드 사본 |
| S2 | scripts/ci_audit_roots.py:14 | sha256:5a57d1621 | V-Q94 | S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0 | R-Q94 | 아래 S2 코드 사본 |
| S3 | scripts/ci_audit_roots.py:15 | sha256:3f48bae76 | V-Q94 | S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2 | R-Q94 | 아래 S3 코드 사본 |


S1 코드 사본: `qa/scripts/run_repro.py:34`, `web/chat/tests/test_screen.py:20`, `web/chat/tests/test_screen.py:178`, `gateway/scripts/demo_run.py:36`, `gateway/scripts/docker_local_check.sh:132`, `gateway/scripts/repro_10x.sh:28`, `gateway/scripts/repro_10x.sh:217`, `gateway/scripts/endpoint_watch.py:26`, `gateway/tests/test_demo_c16_scenario.py:27`, `gateway/tests/test_record_demo.py:21`, `gateway/tests/test_demo_run.py:66`, `gateway/tests/test_demo_trace.py:20`, `gateway/tests/test_record_demo_offline.py:35`, `gateway/tests/test_demo_harness.py:31`, `gateway/tests/test_workflow_replay.py:15`, `security/live-regression/test_generic_path_p0.py:57`, `mesh/tests/test_scenario_m9.py:31`, `gateway/tests/live/test_generic_path_p0.py:59`, `gateway/tests/live/test_official_roots.py:14`.

S2 코드 사본: `qa/scripts/run_repro.py:35`, `web/chat/tests/test_screen.py:21`, `gateway/scripts/demo_run.py:37`, `gateway/scripts/docker_local_check.sh:133`, `gateway/scripts/repro_10x.sh:29`, `gateway/scripts/repro_10x.sh:218`, `gateway/scripts/endpoint_watch.py:27`, `gateway/tests/test_demo_c16_scenario.py:28`, `gateway/tests/test_record_demo.py:22`, `gateway/tests/test_demo_run.py:67`, `gateway/tests/test_demo_trace.py:21`, `gateway/tests/test_record_demo_offline.py:36`, `gateway/tests/test_demo_harness.py:35`, `security/live-regression/test_generic_path_p0.py:58`, `mesh/tests/test_scenario_m9.py:32`, `gateway/tests/live/test_generic_path_p0.py:60`, `gateway/tests/live/test_official_roots.py:15`.

S3 코드 사본: `qa/scripts/run_repro.py:36`, `web/chat/tests/test_screen.py:22`, `gateway/scripts/demo_run.py:38`, `gateway/scripts/docker_local_check.sh:134`, `gateway/scripts/repro_10x.sh:30`, `gateway/scripts/repro_10x.sh:219`, `gateway/scripts/endpoint_watch.py:28`, `gateway/tests/test_demo_read_only.py:16`, `gateway/tests/test_demo_bundle_approval_view.py:37`, `gateway/tests/test_demo_c16_scenario.py:29`, `gateway/tests/test_record_demo.py:23`, `gateway/tests/test_demo_run.py:68`, `gateway/tests/test_demo_trace.py:22`, `gateway/tests/test_record_demo_offline.py:37`, `gateway/tests/test_demo_harness.py:39`, `gateway/tests/test_ui_routes.py:49`, `security/live-regression/test_generic_path_p0.py:59`, `security/live-regression/attacks/test_attacks18.py:357`, `mesh/tests/test_scenario_m9.py:33`, `gateway/tests/live/test_generic_path_p0.py:61`, `gateway/tests/live/test_official_roots.py:16`.

LIVE-P270이 읽는 문서 사본도 루트가 바뀌면 맞춘다. S1은 `docs/README.md:32`, `docs/glossary.md:276`, `docs/demo-api.md:114`, `proposal/02_impl_status.md:83`, `proposal/03_scenario_matrix.md:15`부터 `:22`, 같은 파일 `:69`. S2는 `docs/README.md:32`, `docs/glossary.md:276`, `proposal/02_impl_status.md:84`, `proposal/03_scenario_matrix.md:23`부터 `:29`, 같은 파일 `:70`. S3는 `docs/README.md:32`, `docs/glossary.md:276`, `docs/demo-api.md:138`, `proposal/02_impl_status.md:85`, `proposal/03_scenario_matrix.md:30`부터 `:38`, 같은 파일 `:71`. `proposal/`과 루트 `README.md`, `mesh/README.md`는 다른 브리프가 고치는 경로다.

게이트 스캔 밖의 인용이다. 배포 문서를 갱신할 때 맞춘다. `gateway/README.md:26`~`:28`, `gateway/docs/judge-runbook.md:36`~`:38`, `gateway/docs/freeze-checklist.md:18`~`:20`, `gateway/docs/connection-info-draft.md:149`~`:151`, `gateway/docs/evidence/endpoint-watch-rehearsal.md:56`~`:58`, `gateway/docs/evidence/docker-check.log:54`~`:56`, `plan.md:692`~`:694`, `review/core-extension-review-2.md:37`~`:39`, `qa/video-storyboard.md`, `qa/repro-report-2026-12-01-v3.md`. 녹화는 `demo/traces/s1.json:3`, `demo/traces/w1.json`, `demo/traces/s2.json:3`, `demo/traces/s3.json:3`이다. `deploy/smoke_local.py`는 `EXPECTED_V3`를 가져오고 문자열을 다시 적지 않는다.

## 3. M1 18단계 샘플 루트

기준 파일은 `mesh/fixtures/m1-state.sample.json`이다. 시드 42, 런 ID `m1`이다. 확인 출력은 위의 `verify_audit` 한 줄이다.


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| private-A records 9 | mesh/fixtures/m1-state.sample.json:11 | sha256:084e23a8e | V-M1 | 위 verify_audit 한 줄 | R-M1 | mesh/tests/test_scenario_m9.py:25, mesh/tests/test_conductor.py:23, mesh/DESIGN.md:137, media/explainer/scenes-v2/mesh-term-1.html:16, mesh-term-2.html:16, mesh-term-3.html:16, 샘플 레코드 346행. web/mesh/fixtures/m2-state.json:11은 지금 같은 문자열인 예시 핀이다 |
| gateway records 30 | mesh/fixtures/m1-state.sample.json:20 | sha256:38b467e19 | V-M1 | 위 verify_audit 한 줄 | R-M1 | mesh/tests/test_scenario_m9.py:26, mesh/tests/test_conductor.py:21, media/explainer/scenes-v2/mesh-term-1.html:14, mesh-term-2.html:14, mesh-term-3.html:14 |
| shared records 7 | mesh/fixtures/m1-state.sample.json:29 | sha256:b9f0cec95 | V-M1 | 위 verify_audit 한 줄 | R-M1 | mesh/tests/test_scenario_m9.py:27, mesh/tests/test_conductor.py:22, media/explainer/scenes-v2/mesh-term-1.html:15, mesh-term-2.html:15, mesh-term-3.html:15 |
| private-B records 7 | mesh/fixtures/m1-state.sample.json:38 | sha256:2e6bdebad | V-M1 | 위 verify_audit 한 줄 | R-M1 | mesh/tests/test_scenario_m9.py:28, mesh/tests/test_conductor.py:24, media/explainer/scenes-v2/mesh-term-1.html:17, mesh-term-2.html:17, mesh-term-3.html:17, 샘플 레코드 654행 |


`mesh/DESIGN.md:137`은 스키마 예시 안에 M1 private-A 전체 해시를 둔다. LIVE-P270이 `mesh/DESIGN.md`를 읽으므로 샘플 루트가 바뀌면 이 줄도 허용 집합 안에 있게 맞춘다. `media/explainer`는 `run_rerecord`가 읽는다. `m2-state.json:11`은 예시 해시라 샘플을 다시 써도 그 파일은 그대로다. 지금 두 값이 같다.

## 4. scripts/scenario_roots.json 런별 루트

`scripts/ci_scenario_roots.py`가 이 파일을 읽는다. 그 스크립트는 이번 브리프에서 고치지 않는다. 빈 체인 핀은 `sha256:` 뒤에 0이 64개인 값이다. 이 표의 줄이 그 핀이다. 같은 문자가 픽스처 `prev_hash`와 변이 JSON에도 있다. 그 줄은 빈 해시 상수다.


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| M3 gateway | scripts/scenario_roots.json:3 | sha256:d3f2c4952 | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:20 |
| M3 private-A | scripts/scenario_roots.json:4 | sha256:116582664 | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:11 |
| M3 private-B | scripts/scenario_roots.json:5 | sha256:f4a036ab3 | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:38 |
| M3 reject/gateway | scripts/scenario_roots.json:6 | sha256:aa9305a15 | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:571 |
| M3 reject/private-A | scripts/scenario_roots.json:7 | sha256:d951ffe0f | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:562 |
| M3 reject/private-B | scripts/scenario_roots.json:8 | sha256:9495e8821 | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:589 |
| M3 reject/shared | scripts/scenario_roots.json:9 | sha256:48fe08dba | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:580 |
| M3 shared | scripts/scenario_roots.json:10 | sha256:dd0b5f89a | V-SCEN | M3 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m3-state.json:29 |
| M4 gateway | scripts/scenario_roots.json:13 | sha256:e3f40d902 | V-SCEN | M4 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m4-state.json:20 |
| M4 private-A | scripts/scenario_roots.json:14 | sha256:7c816e870 | V-SCEN | M4 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m4-state.json:11 |
| M4 private-B | scripts/scenario_roots.json:15 | sha256:000000000 | V-SCEN | M4 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m4-state.json:38 |
| M4 shared | scripts/scenario_roots.json:16 | sha256:e352a1e59 | V-SCEN | M4 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m4-state.json:29 |
| M5 gateway | scripts/scenario_roots.json:19 | sha256:51e6853bb | V-SCEN | M5 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m5-state.json:20 |
| M5 private-A | scripts/scenario_roots.json:20 | sha256:ac1279b9c | V-SCEN | M5 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m5-state.json:11 |
| M5 private-B | scripts/scenario_roots.json:21 | sha256:ffc3749c3 | V-SCEN | M5 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m5-state.json:38 |
| M5 shared | scripts/scenario_roots.json:22 | sha256:9b524dd05 | V-SCEN | M5 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m5-state.json:29 |
| M6 gateway | scripts/scenario_roots.json:25 | sha256:63e50e3b1 | V-SCEN | M6 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m6-state.json:20 |
| M6 private-A | scripts/scenario_roots.json:26 | sha256:63f0d94c1 | V-SCEN | M6 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m6-state.json:11 |
| M6 private-B | scripts/scenario_roots.json:27 | sha256:64147d976 | V-SCEN | M6 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m6-state.json:38 |
| M6 shared | scripts/scenario_roots.json:28 | sha256:8b32fb057 | V-SCEN | M6 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m6-state.json:29 |
| M7 gateway | scripts/scenario_roots.json:31 | sha256:c66091995 | V-SCEN | M7 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m7-state.json:20 |
| M7 private-A | scripts/scenario_roots.json:32 | sha256:079ad407c | V-SCEN | M7 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m7-state.json:11 |
| M7 private-B | scripts/scenario_roots.json:33 | sha256:000000000 | V-SCEN | M7 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m7-state.json:38 |
| M7 shared | scripts/scenario_roots.json:34 | sha256:26ef323b8 | V-SCEN | M7 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m7-state.json:29 |
| M8 gateway | scripts/scenario_roots.json:37 | sha256:86360f57c | V-SCEN | M8 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m8-state.json:20, scripts/scenario_roots.json의 M8-kakao 같은 키 |
| M8 gateway-send | scripts/scenario_roots.json:38 | sha256:36e02b946 | V-SCEN | M8 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m8-state.json:379, web/mesh/fixtures/m8-state.json:400, scripts/scenario_roots.json의 M8-kakao 같은 키 |
| M8 private-A | scripts/scenario_roots.json:39 | sha256:392f4a904 | V-SCEN | M8 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m8-state.json:11, scripts/scenario_roots.json의 M8-kakao 같은 키 |
| M8 private-B | scripts/scenario_roots.json:40 | sha256:000000000 | V-SCEN | M8 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m8-state.json:38, scripts/scenario_roots.json의 M8-kakao 같은 키 |
| M8 shared | scripts/scenario_roots.json:41 | sha256:a9397fff7 | V-SCEN | M8 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m8-state.json:29, scripts/scenario_roots.json의 M8-kakao 같은 키 |
| B3 gateway | scripts/scenario_roots.json:44 | sha256:ef43fa5b1 | V-SCEN | B3 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json:47 B3-x402 gateway |
| B3-x402 gateway | scripts/scenario_roots.json:47 | sha256:ef43fa5b1 | V-SCEN | B3-x402 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json:44 B3 gateway |
| M9 gateway | scripts/scenario_roots.json:50 | sha256:5a2a58010 | V-SCEN | M9 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m9-state.json:25 |
| M9 private-A | scripts/scenario_roots.json:51 | sha256:59f50bcb1 | V-SCEN | M9 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m9-state.json:16 |
| M9 private-B | scripts/scenario_roots.json:52 | sha256:dff166413 | V-SCEN | M9 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m9-state.json:43 |
| M9 private-C | scripts/scenario_roots.json:53 | sha256:f33bd93fc | V-SCEN | M9 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m9-state.json:52 |
| M9 shared | scripts/scenario_roots.json:54 | sha256:fa06a9254 | V-SCEN | M9 감사 루트 일치 | R-SCEN | web/mesh/fixtures/m9-state.json:34 |
| B3-x402-v1 gateway | scripts/scenario_roots.json:57 | sha256:9bafb3814 | V-SCEN | B3-x402-v1 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json:60 B3-x402-sepolia gateway |
| B3-x402-sepolia gateway | scripts/scenario_roots.json:60 | sha256:9bafb3814 | V-SCEN | B3-x402-sepolia 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json:57 B3-x402-v1 gateway |
| M8-kakao gateway | scripts/scenario_roots.json:63 | sha256:86360f57c | V-SCEN | M8-kakao 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json의 M8 같은 키, web/mesh/fixtures/m8-state.json의 같은 다이제스트 |
| M8-kakao gateway-send | scripts/scenario_roots.json:64 | sha256:36e02b946 | V-SCEN | M8-kakao 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json의 M8 같은 키, web/mesh/fixtures/m8-state.json의 같은 다이제스트 |
| M8-kakao private-A | scripts/scenario_roots.json:65 | sha256:392f4a904 | V-SCEN | M8-kakao 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json의 M8 같은 키, web/mesh/fixtures/m8-state.json의 같은 다이제스트 |
| M8-kakao private-B | scripts/scenario_roots.json:66 | sha256:000000000 | V-SCEN | M8-kakao 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json의 M8 같은 키, web/mesh/fixtures/m8-state.json의 같은 다이제스트 |
| M8-kakao shared | scripts/scenario_roots.json:67 | sha256:a9397fff7 | V-SCEN | M8-kakao 감사 루트 일치 | R-SCEN | scripts/scenario_roots.json의 M8 같은 키, web/mesh/fixtures/m8-state.json의 같은 다이제스트 |


모듈은 M3 `mesh.scenarios.a2_decision`, M4 `mesh.scenarios.a4_protect`, M5 `mesh.scenarios.b1_handoff`, M6 `mesh.scenarios.b2_deal`, M7 `mesh.scenarios.b4_care`, M8과 M8-kakao `mesh.scenarios.b5_notice`, M9 `mesh.scenarios.m9_plaza`이다. M3의 `reject/<노드>`는 실행 문서의 `reject` 객체다. 결제 모듈은 `scripts.scenario_b3_copurchase`이다.

노드 `audit_root`와 같은 다이제스트가 같은 JSON의 `node_record_hash`에 다시 나온다. `--state-out`으로 상태 파일을 통째로 다시 쓰면 그 줄도 바뀐다. 4절 표의 픽스처 위치는 노드 `audit_root`와 m8 발신 루트다.

## 5. web/mesh/fixtures 루트

m1과 m2는 `R-FIX-EX`다. 확인은 파일을 읽어 노드, 기록 수, 앞 16자를 출력한 결과다.

```text
web/mesh/fixtures/m1-state.json:11 private-A records=6 sha256:ca1958f23
web/mesh/fixtures/m1-state.json:20 gateway records=4 sha256:36f31a011
web/mesh/fixtures/m1-state.json:29 shared records=4 sha256:b9c44f8ea
web/mesh/fixtures/m1-state.json:38 private-B records=0 sha256:a5f153848
web/mesh/fixtures/m2-state.json:11 private-A records=9 sha256:084e23a8e
web/mesh/fixtures/m2-state.json:20 gateway records=23 sha256:ebe17a539
web/mesh/fixtures/m2-state.json:29 shared records=7 sha256:fe26f9400
web/mesh/fixtures/m2-state.json:38 private-B records=5 sha256:e443e55b8
```

m3~m9 확인 출력은 `V-FIX`다.

```text
m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared']
m4-state.json match keys=['gateway', 'private-A', 'private-B', 'shared']
m5-state.json match keys=['gateway', 'private-A', 'private-B', 'shared']
m6-state.json match keys=['gateway', 'private-A', 'private-B', 'shared']
m7-state.json match keys=['gateway', 'private-A', 'private-B', 'shared']
m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared']
m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared']
```


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| m1-state.json private-A records 6 | web/mesh/fixtures/m1-state.json:11 | sha256:ca1958f23 | V-FIX 예시 읽기 | web/mesh/fixtures/m1-state.json:11 private-A sha256:ca1958f23 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m1-state.json gateway records 4 | web/mesh/fixtures/m1-state.json:20 | sha256:36f31a011 | V-FIX 예시 읽기 | web/mesh/fixtures/m1-state.json:20 gateway sha256:36f31a011 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m1-state.json shared records 4 | web/mesh/fixtures/m1-state.json:29 | sha256:b9c44f8ea | V-FIX 예시 읽기 | web/mesh/fixtures/m1-state.json:29 shared sha256:b9c44f8ea | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m1-state.json private-B records 0 | web/mesh/fixtures/m1-state.json:38 | sha256:a5f153848 | V-FIX 예시 읽기 | web/mesh/fixtures/m1-state.json:38 private-B sha256:a5f153848 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m2-state.json private-A records 9 | web/mesh/fixtures/m2-state.json:11 | sha256:084e23a8e | V-FIX 예시 읽기 | web/mesh/fixtures/m2-state.json:11 private-A sha256:084e23a8e | R-FIX-EX | mesh/fixtures/m1-state.sample.json:11과 지금 같은 문자열. 예시 핀이라 샘플 재기록과 별도다. web/mesh/README.md:50 |
| m2-state.json gateway records 23 | web/mesh/fixtures/m2-state.json:20 | sha256:ebe17a539 | V-FIX 예시 읽기 | web/mesh/fixtures/m2-state.json:20 gateway sha256:ebe17a539 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m2-state.json shared records 7 | web/mesh/fixtures/m2-state.json:29 | sha256:fe26f9400 | V-FIX 예시 읽기 | web/mesh/fixtures/m2-state.json:29 shared sha256:fe26f9400 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m2-state.json private-B records 5 | web/mesh/fixtures/m2-state.json:38 | sha256:e443e55b8 | V-FIX 예시 읽기 | web/mesh/fixtures/m2-state.json:38 private-B sha256:e443e55b8 | R-FIX-EX | web/mesh/README.md:50. 생성 스크립트 없음 |
| m3-state.json private-A records 6 | web/mesh/fixtures/m3-state.json:11 | sha256:116582664 | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:4 M3 private-A |
| m3-state.json gateway records 22 | web/mesh/fixtures/m3-state.json:20 | sha256:d3f2c4952 | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:3 M3 gateway |
| m3-state.json shared records 4 | web/mesh/fixtures/m3-state.json:29 | sha256:dd0b5f89a | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:10 M3 shared |
| m3-state.json private-B records 6 | web/mesh/fixtures/m3-state.json:38 | sha256:f4a036ab3 | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:5 M3 private-B |
| m3-state.json reject/private-A records 6 | web/mesh/fixtures/m3-state.json:562 | sha256:d951ffe0f | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:7 M3 reject/private-A |
| m3-state.json reject/gateway records 22 | web/mesh/fixtures/m3-state.json:571 | sha256:aa9305a15 | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:6 M3 reject/gateway |
| m3-state.json reject/shared records 4 | web/mesh/fixtures/m3-state.json:580 | sha256:48fe08dba | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:9 M3 reject/shared |
| m3-state.json reject/private-B records 6 | web/mesh/fixtures/m3-state.json:589 | sha256:9495e8821 | V-FIX | m3-state.json match keys=['gateway', 'private-A', 'private-B', 'reject/gateway', 'reject/private-A', 'reject/private-B', 'reject/shared', 'shared'] | R-SCEN | scripts/scenario_roots.json:8 M3 reject/private-B |
| m4-state.json private-A records 5 | web/mesh/fixtures/m4-state.json:11 | sha256:7c816e870 | V-FIX | m4-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:14 M4 private-A |
| m4-state.json gateway records 12 | web/mesh/fixtures/m4-state.json:20 | sha256:e3f40d902 | V-FIX | m4-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:13 M4 gateway |
| m4-state.json shared records 6 | web/mesh/fixtures/m4-state.json:29 | sha256:e352a1e59 | V-FIX | m4-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:16 M4 shared |
| m4-state.json private-B records 0 | web/mesh/fixtures/m4-state.json:38 | sha256:000000000 | V-FIX | m4-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:15 M4 private-B |
| m5-state.json private-A records 14 | web/mesh/fixtures/m5-state.json:11 | sha256:ac1279b9c | V-FIX | m5-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:20 M5 private-A |
| m5-state.json gateway records 21 | web/mesh/fixtures/m5-state.json:20 | sha256:51e6853bb | V-FIX | m5-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:19 M5 gateway |
| m5-state.json shared records 9 | web/mesh/fixtures/m5-state.json:29 | sha256:9b524dd05 | V-FIX | m5-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:22 M5 shared |
| m5-state.json private-B records 1 | web/mesh/fixtures/m5-state.json:38 | sha256:ffc3749c3 | V-FIX | m5-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:21 M5 private-B |
| m6-state.json private-A records 2 | web/mesh/fixtures/m6-state.json:11 | sha256:63f0d94c1 | V-FIX | m6-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:26 M6 private-A |
| m6-state.json gateway records 19 | web/mesh/fixtures/m6-state.json:20 | sha256:63e50e3b1 | V-FIX | m6-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:25 M6 gateway |
| m6-state.json shared records 3 | web/mesh/fixtures/m6-state.json:29 | sha256:8b32fb057 | V-FIX | m6-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:28 M6 shared |
| m6-state.json private-B records 12 | web/mesh/fixtures/m6-state.json:38 | sha256:64147d976 | V-FIX | m6-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:27 M6 private-B |
| m7-state.json private-A records 15 | web/mesh/fixtures/m7-state.json:11 | sha256:079ad407c | V-FIX | m7-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:32 M7 private-A |
| m7-state.json gateway records 18 | web/mesh/fixtures/m7-state.json:20 | sha256:c66091995 | V-FIX | m7-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:31 M7 gateway |
| m7-state.json shared records 4 | web/mesh/fixtures/m7-state.json:29 | sha256:26ef323b8 | V-FIX | m7-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:34 M7 shared |
| m7-state.json private-B records 0 | web/mesh/fixtures/m7-state.json:38 | sha256:000000000 | V-FIX | m7-state.json match keys=['gateway', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:33 M7 private-B |
| m8-state.json private-A records 4 | web/mesh/fixtures/m8-state.json:11 | sha256:392f4a904 | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:39 M8 private-A, scripts/scenario_roots.json:65 M8-kakao private-A |
| m8-state.json gateway records 8 | web/mesh/fixtures/m8-state.json:20 | sha256:86360f57c | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:37 M8 gateway, scripts/scenario_roots.json:63 M8-kakao gateway |
| m8-state.json shared records 2 | web/mesh/fixtures/m8-state.json:29 | sha256:a9397fff7 | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:41 M8 shared, scripts/scenario_roots.json:67 M8-kakao shared |
| m8-state.json private-B records 0 | web/mesh/fixtures/m8-state.json:38 | sha256:000000000 | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:40 M8 private-B, scripts/scenario_roots.json:66 M8-kakao private-B |
| m8-state.json gateway.audit_root | web/mesh/fixtures/m8-state.json:379 | sha256:36e02b946 | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:38 M8 gateway-send, scripts/scenario_roots.json:64 M8-kakao gateway-send |
| m8-state.json checks.gateway_audit_root | web/mesh/fixtures/m8-state.json:400 | sha256:36e02b946 | V-FIX | m8-state.json match keys=['gateway', 'gateway-send', 'private-A', 'private-B', 'shared'] | R-SCEN | scripts/scenario_roots.json:38 M8 gateway-send, scripts/scenario_roots.json:64 M8-kakao gateway-send |
| m9-state.json private-A records 6 | web/mesh/fixtures/m9-state.json:16 | sha256:59f50bcb1 | V-FIX | m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared'] | R-SCEN | scripts/scenario_roots.json:51 M9 private-A |
| m9-state.json gateway records 31 | web/mesh/fixtures/m9-state.json:25 | sha256:5a2a58010 | V-FIX | m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared'] | R-SCEN | scripts/scenario_roots.json:50 M9 gateway |
| m9-state.json shared records 8 | web/mesh/fixtures/m9-state.json:34 | sha256:fa06a9254 | V-FIX | m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared'] | R-SCEN | scripts/scenario_roots.json:54 M9 shared |
| m9-state.json private-B records 4 | web/mesh/fixtures/m9-state.json:43 | sha256:dff166413 | V-FIX | m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared'] | R-SCEN | scripts/scenario_roots.json:52 M9 private-B |
| m9-state.json private-C records 4 | web/mesh/fixtures/m9-state.json:52 | sha256:f33bd93fc | V-FIX | m9-state.json match keys=['gateway', 'private-A', 'private-B', 'private-C', 'shared'] | R-SCEN | scripts/scenario_roots.json:53 M9 private-C |


m8의 379행은 `gateway.audit_root`이고 400행은 `checks.gateway_audit_root`다. 둘 다 핀 키 `gateway-send`다. 336행 `node_record_hash`는 같은 다이제스트이고 상태 파일을 다시 쓰면 같이 바뀐다.

## 6. 속성 시험이 들고 있는 고정 값

S1~S3 감사 루트와 M1 루트의 시험 사본은 2절과 3절에 있다. 이 절은 그 루트와 별도로 시험이 고정한 값이다. 확인 출력 `..... [100%]`는 `V-PROP` 한 줄이다.


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 result_hash | gateway/tests/test_demo_harness.py:30 | sha256:abc88c680 | V-PROP | ..... [100%] | R-HASH | gateway/tests/test_workflow_replay.py:14, docs/demo-api.md:490, demo/traces/s1.json:11, demo/traces/w1.json:4736 |
| S2 result_hash | gateway/tests/test_demo_harness.py:34 | sha256:7aaf805e9 | V-PROP | ..... [100%] | R-HASH | demo/traces/s2.json:11 |
| S3 result_hash | gateway/tests/test_demo_harness.py:38 | sha256:eff1a0f94 | V-PROP | ..... [100%] | R-HASH | demo/traces/s3.json:11 |
| X1 audit_root | gateway/tests/test_demo_harness.py:56 | sha256:2e4e238e9 | V-PROP | ..... [100%] | R-HASH | demo/traces/x1.json:3, demo/traces/w3.json의 같은 다이제스트 |
| X1 result_hash | gateway/tests/test_demo_harness.py:59 | sha256:7b46dd225 | V-PROP | ..... [100%] | R-HASH | docs/demo-api.md:450, demo/traces/x1.json:11 |
| W2 result_hash | gateway/tests/test_workflow_replay.py:19 | sha256:cb7c923bc | V-PROP | ..... [100%] | R-HASH | docs/demo-api.md:491, demo/traces/w2.json:2408. W2는 승인 예다 |
| W3 result_hash | gateway/tests/test_workflow_replay.py:24 | sha256:3a1ff7091 | V-PROP | ..... [100%] | R-HASH | docs/demo-api.md:492, demo/traces/w3.json:3747 |
| W3 audit_root | gateway/tests/test_workflow_replay.py:25 | sha256:4f6a6c8d1 | V-PROP | ..... [100%] | R-HASH | 같은 파일 26행 flow_audit_root, web/chat/tests/test_screen.py:183, demo/traces/w3.json |
| W3 flow_audit_root | gateway/tests/test_workflow_replay.py:26 | sha256:4f6a6c8d1 | V-PROP | ..... [100%] | R-HASH | 같은 파일 25행과 같은 값 |
| C16 result_hash | gateway/tests/test_demo_c16_scenario.py:25 | sha256:e5d5774f0 | V-PROP | ..... [100%] | R-HASH | 같은 파일 84행과 107행이 이 상수를 본다. Q94_ROOTS 동등 검사는 138행 |
| SDK P85 digest | sdk/conformance/test_adapter_contract.py:35 | sha256:1b8785172 | V-SDK | ..................... [100%] | R-SDK | sdk/tests/test_webhook_adapter.py:96. 147행이 제안 digest와 비교한다 |


`gateway/tests/live/pending-quote.json`의 `action_hash`(`sha256:e60cd2d5491552cd`)와 `ir_hash`(`sha256:4d698e4d9d1b736b`)는 화면 시험이 읽는 입력 예시다. 감사 루트와 결과 해시 고정값은 위 표다.

`gateway/docs/reviews/review-r13.md:44`와 `handoff/dev7-report.md:28`에 split 예 루트 `sha256:1f4c271d23cdf544`가 있다. 현재 트리의 시험과 게이트 스크립트는 그 리터럴을 들고 있지 않다. `runs/kmesh-vm-20261203/`은 2026-12-03 녹화다.

## 7. Q94 LIVE

기준은 `gateway/scripts/workflows.py`의 `Q94_LIVE`다. `run_workflows()`는 W1, 승인 예, W3를 반환한다. W2 감사 루트와 흐름 루트는 승인 예다.


| 이름 | 위치 | 앞 16자 | 확인 | 확인 출력 | 재계산 | 같이 고칠 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| default audit | gateway/scripts/workflows.py:25 | sha256:6db22b5d8 | V-LIVE | Q94_LIVE default match sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374 sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225 | R-LIVE | gateway/tests/live/test_live_judge_flow.py:88은 접두사 없는 64자, gateway/docs/judge-runbook.md:62, gateway/docs/live-flow.md:107 |
| default flow | gateway/scripts/workflows.py:26 | sha256:de13882d6 | V-LIVE | 위 default match 줄의 두 번째 해시 | R-LIVE | gateway/docs/judge-runbook.md:62, gateway/docs/live-flow.md:106 |
| endorse audit | gateway/scripts/workflows.py:29 | sha256:559f7888b | V-PROP | ..... [100%] | R-LIVE | gateway/tests/test_workflow_replay.py:20, gateway/tests/live/test_live_judge_flow.py:89, web/chat/tests/test_screen.py:180, gateway/docs/judge-runbook.md:63, gateway/docs/live-flow.md:163 |
| endorse flow | gateway/scripts/workflows.py:30 | sha256:2771a152f | V-PROP | ..... [100%] | R-LIVE | gateway/tests/test_workflow_replay.py:21, web/chat/tests/test_screen.py:181, gateway/docs/judge-runbook.md:63, gateway/docs/live-flow.md:163, demo/traces/w2.json |
| pay-ext audit | gateway/scripts/workflows.py:32 | sha256:7039bee44 | V-LIVE | Q94_LIVE pay-ext match sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0 | R-LIVE | gateway/docs/judge-runbook.md:64, gateway/docs/live-flow.md:282 |
