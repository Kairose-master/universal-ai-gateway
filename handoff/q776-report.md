보안 감사 대상

- `mesh/harness_plaza.py`의 사용자별 기동 잠금 경로와 포트 선택부터 준비 확인까지의 잠금 범위를 확인한다.
- `handoff/q776-report.md`의 실행별 출력 해시와 노드 감사 로그 비교를 확인한다.
- `mesh/tests/test_harness_load_repeat.py`와 `security/properties.md`의 LIVE-P623 실행 조건과 핀 연결을 확인한다.

작업 시작 기준은 `integration/r21`의 `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`이다. 작업 시작 시 `wt-r21`의 HEAD는 `3ed28fa8bf4267492ec17bff4f5707869090e26d`이다.

## 감사 레코드 입력

| 필드 | 실행 순서와 시간의 영향 |
| --- | --- |
| `seq`, `prev_hash` | `AuditChain.append`가 노드별 잠금 안에서 직전 레코드 수와 루트를 취한다. 요청 하나가 삽입되거나 순서가 바뀌면 이후 레코드의 해시도 바뀐다. |
| `op`, `actor` | HTTP 경로와 인증 결과에 따른다. 다른 요청이 섞이거나 다른 기동의 포트로 요청이 가면 작업 또는 인증 행위자가 달라질 수 있다. |
| `decision`, `reason_code` | 기존 인증·보안 판정과 노드 간 호출 결과를 기록한다. 요청 시간 제한, 연결 실패, 상태 업데이트 순서의 영향을 받는 경로가 있다. |
| `key`, `label`, `content_hash` | 요청과 그 요청이 읽은 저장소·오염 상태에서 정해진다. 동시 쓰기와 읽기는 관측 상태를 바꿀 수 있다. M9 자동 실행은 동일한 작업, 키, 본문을 같은 순서로 보낸다. |
| `peer_record_hash` | 상대 체인이 기록한 해시를 동기 HTTP 응답이나 전달 요청에서 가져온다. 상대 체인의 순서가 바뀌거나 응답이 실패하면 이 값 또는 그 유무가 바뀔 수 있다. |
| `node`, `run_id` | 구성과 노드 ID로 정해진다. 세 주인은 `m9`, 두 주인은 `m9-2owner`를 쓴다. |
| `record_hash` | 위 필드의 JCS 표현을 SHA-256으로 계산한다. 시간, PID, 포트, 임시 경로, 서명값, 토큰은 필드에 없다. |

`AuditChain.append`는 JSONL 기록과 `fsync`를 끝내고 해시를 반환한다. 공용 커밋은 Gateway의 선행 해시를 수신하고, Gateway의 후속 감사 기록은 공용 노드가 응답한 해시를 사용한다. 개인 읽기와 기밀 해제도 상대 노드 응답을 기다린다. 단계기는 도구 프로세스의 완료와 오염도 조회 응답 뒤에 다음 단계로 넘어간다. 마지막 단계의 추가 상태 조회도 끝난 뒤 검증한다.

`mesh.verify_audit.verify_dir`와 M9의 `verify_nodes`는 각 파일을 줄 순서로 읽고 체인을 재계산한다. 전체 노드의 레코드 해시를 색인한 뒤 교차 참조를 검증한다. `mesh.harness_audit`는 노드 순서와 `seq`로 표시 행을 정렬한다. 두 검증 경로와 표시 경로는 감사 체인에 기록을 추가하지 않는다. `/healthz`도 감사 레코드를 추가하지 않는다. 준비 확인은 TCP 기동과 요청 제한의 영향을 받는다. 포트 선택은 후보 소켓을 먼저 닫고 노드를 띄운다.

## 시험 속성

기준의 `LIVE-P623`은 보고서 커밋 SHA 검사에 이미 배정되어 있다. 두 행을 쓰면 속성 표 검사가 중복 ID를 보고한다. 요청된 번호에 두 계약과 시험 노드를 한 행으로 연결해 기존 보고서 검사도 유지했다.

## 기준 실행

회차별 자료는 `/tmp/q776.PGG92g71`에 있다. `capture.sh`는 계산 부하의 PID를 기록하고 그 PID만 종료한다. 시드 42, 명시적 작업 디렉터리, CLI 표준 출력과 표준 오류를 기록한다. `results.tsv`의 열은 회차, 종료 코드, 정렬 JSON 해시, 원본 stdout 해시, 경과 초다.

```bash
qcap=/tmp/q776.PGG92g71
bash "$qcap/capture.sh" "$qcap/baseline3" 0 1 3
bash "$qcap/capture.sh" "$qcap/baseline2" 0 1 2
bash "$qcap/capture.sh" "$qcap/before" 8 20 3
/home/box/gate-venv-t/bin/python "$qcap/compare.py" "$qcap/baseline3/1" "$qcap"/before/{1..20}
```

| 구분 | 부하 프로세스 | 주인 수 | 완료·핀 일치 | 정렬 JSON SHA-256 | 원본 stdout SHA-256 |
| --- | ---: | ---: | ---: | --- | --- |
| 무부하 기준 | 0 | 3 | 1/1 | `5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938` |
| 무부하 기준 | 0 | 2 | 1/1 | `a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | `18587c022882d755964e0e48fb0269026c5cecaa858eafa290520a4a00cc4b46` |
| 초기 부하 | 8 | 3 | 20/20 | `5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938` |

초기 부하 20회는 모두 종료 코드 0이며 각 회차의 5개 노드 감사 JSONL이 무부하와 바이트까지 같았다. 정상 stdout의 83번째 바이트는 `audit.nodes.gateway.audit_root`의 첫 16진수 자리다. 기존 관측이 가리키는 위치는 확인했다.

## 회귀 시험과 보호 핀

| 실행 | 결과 |
| --- | --- |
| `python -m pytest mesh/tests/test_harness_load_repeat.py mesh/tests/test_harness_plaza.py -q -n 4 --durations=2` | 3개 통과, LIVE-P623 호출 28.30초, 전체 32.24초 |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_report_commit_shas.py -q -n 4` | 종료 코드 0 |
| `python -m pytest mesh/tests/test_harness_integration.py deploy/tests/test_plaza_e2e.py gateway/tests/test_harness_browser_smoke.py::test_live_p595_browser_reproducible mesh/tests/test_demo.py::test_live_p116_two_demo_runs_have_same_roots_and_steps -q -n 4` | 4개 통과. 실제 SDK·API·빌더 연결과 정적 화면을 사용했고 M1 단계 판정과 감사 루트가 두 실행에서 같았다. |
| `cd gateway && python ../scripts/ci_audit_roots.py` | 공식 S1~S3 핀 3/3 일치 |

표의 `python`은 `/home/box/gate-venv-t/bin/python`이다. 최초 수용 및 통합 시험은 추가 부하 반복과 CPU 집합을 나누어 실행했다.

## 부하 확대와 포트 경합 대조

```bash
qcap=/tmp/q776.PGG92g71
taskset -c 0-3 bash "$qcap/capture.sh" "$qcap/heavy" 12 24 3
taskset -c 0-3 bash "$qcap/paired.sh" "$qcap/paired-before" 12 4
/home/box/gate-venv-t/bin/python "$qcap/compare.py" "$qcap/baseline3/1" "$qcap"/paired-before/{1,2,3,4}-a/1
```

계산 프로세스 12개와 CLI를 CPU 0~3에 배치했다. 순차 실행 24/24회의 종료 코드가 0이었고 정렬 해시, 원본 stdout, 노드별 감사 JSONL이 모두 무부하 기준과 일치했다. 이어 두 CLI에 각기 다른 `TMPDIR`을 주고 동시 기동을 4쌍 실행했다. 두 CLI 모두 시드 42, 세 주인 구성이다.

| 동시 기동 쌍 | A 종료·정렬 JSON SHA-256 | B 종료·정렬 JSON SHA-256 | 완료한 A의 첫 stdout 차이 |
| --- | --- | --- | --- |
| 1 | 0, `7c976c9885bf87d6116422e5aaa4a2587ba7120e9c3f7ff405f7dae47261a89d` | 1, 결과 JSON 없음 | 83번째 바이트 |
| 2 | 0, `da3760ad1dba84a597c22c546c4d63a0ee798b35ea925c2835e8b62b46613109` | 1, 결과 JSON 없음 | 83번째 바이트 |
| 3 | 0, `44a1c5f162a2b8a56607a3048f122ee5deefaca01d3cf5c2f38f915503185ee6` | 0, `5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 83번째 바이트 |
| 4 | 0, `da3760ad1dba84a597c22c546c4d63a0ee798b35ea925c2835e8b62b46613109` | 1, 결과 JSON 없음 | 83번째 바이트 |

각 노드의 첫 상이 레코드를 `paired-before-audit-diff.txt`에 기록했다. 표의 번호는 0부터 세는 `seq`다. 필드 목록에는 그 줄에서 값이 바뀐 체인 입력을 적었다. 네 실행 모두 첫 상이 줄의 `record_hash`도 바뀌었다.

| 실행·노드 | 처음 다른 seq | 기준 → 관측 | 다른 필드 |
| --- | ---: | --- | --- |
| 1-A shared | 0 | `shared.commit allow/ok` → `unknown deny/bad_token` | `actor`, `op`, `decision`, `reason_code`, `key`, `label`, `content_hash`, `peer_record_hash` |
| 1-A gateway, private-A/B/C | 각 3 | 단계와 판정 동일 | `peer_record_hash` |
| 2-A 및 4-A gateway | 1 | `state.read allow/ok` → `state.read deny/bad_token` | `actor`, `decision`, `reason_code` |
| 2-A 및 4-A private-A | 1 | `declassify.request pending/pending_owner_approval` → `private.write deny/bad_token` | `actor`, `op`, `decision`, `reason_code`, `key`, `label`, `content_hash` |
| 2-A 및 4-A shared, private-B/C | shared 0, private-B/C 3 | 단계와 판정 동일 | `peer_record_hash` |
| 3-A gateway | 0 | `state.read allow/ok` → `unknown deny/bad_token` | `actor`, `op`, `decision`, `reason_code` |
| 3-A shared | 0 | `shared.commit allow/ok` → `unknown deny/bad_token` | `actor`, `op`, `decision`, `reason_code`, `key`, `label`, `content_hash`, `peer_record_hash` |
| 3-A private-A/B/C | 각 3 | 단계와 판정 동일 | `peer_record_hash` |

## 원인과 변경

1쌍에서는 B의 private-A와 A의 shared가 19126번을 선택했다. A의 shared가 먼저 바인드했고 B의 private-A 기동 로그에 `Address already in use`가 기록됐다. A의 shared는 B가 private-A로 보낸 쓰기와 기밀 해제 요청을 401로 기록했다. 2쌍과 4쌍에서는 각 쌍의 A와 B가 다섯 포트를 모두 같은 값으로 선택했다. B에서 다섯 바인드 실패가 났고 A의 private-A와 Gateway는 각각 쓰기와 상태 조회를 `bad_token`으로 기록했다. 3쌍에서는 두 위상의 포트가 서로 달랐다. 3-A에도 같은 종류의 거부가 추가됐으나 그 요청의 발신 실행은 확인하지 못했다.

포트 선택과 준비 확인을 묶는 잠금의 기준 경로가 `gettempdir()`였다. `TMPDIR`이 다른 두 실행은 별도 잠금 파일을 잡고 같은 루프백 포트를 골랐다. 포트 탐색 소켓은 실제 노드 기동 전에 닫힌다. 준비 확인은 하위 PID의 생존을 확인한 뒤 `/healthz`의 200으로 완료한다. 이 사이에 상대가 포트를 점유하면 상대 응답으로 준비를 통과할 수 있다. 실행별 토큰이 다르므로 기존 인증은 잘못 도착한 요청을 401로 거부하고 그 거부를 감사 체인에 남긴다. 이후 정상 작업의 `prev_hash`와 이를 참조하는 다른 노드의 `peer_record_hash`가 함께 바뀐다. 교차 참조는 이미 기록된 상대 해시를 가리켰고 검증 성공 상태를 유지했다.

`mesh/harness_plaza.py`의 `_M9Nodes.__init__`는 같은 사용자와 임시 파일시스템에서 기동하는 실행이 `TMPDIR`과 무관하게 `/tmp`의 사용자별 잠금을 쓰도록 했다. 같은 잠금 아래 포트 선택, 묶음 초기화, 노드 기동과 준비 확인을 순서대로 수행한다. 감사자는 잠금 위치와 잠금 해제 범위를 확인한다. 같은 사용자와 `/tmp`를 공유하는 하네스 기동 사이의 경합을 재현하고 제거하는 범위다. 별도 기동 프로그램이 같은 포트 범위를 병행해서 쓰는 경우는 이 잠금에 참여해야 직렬화된다.

새 시험은 두 CLI의 `TMPDIR`과 작업 디렉터리를 분리하고, 계산 프로세스 4개가 실행되는 동안 두 CLI를 동시에 기동해 재현 조건을 포함한다.

## 수정 후 동시 기동과 단독 재실행

| 항목 | 부하 프로세스 | 주인 수 | 종료 0·핀 일치 | 무부하 기준과 stdout·감사 JSONL 일치 |
| --- | ---: | ---: | --- | --- |
| `paired-after`, 서로 다른 `TMPDIR`에서 동시 기동 4쌍 | 12 | 3 | 8/8 | 8/8 |
| `after-baseline3`, 단독 | 0 | 3 | 1/1 | 1/1 |
| `after-baseline2`, 단독 | 0 | 2 | 1/1 | 1/1 |

수정 후 동시 기동 4쌍 모두 두 실행이 선택한 포트의 교집합이 비어 있었다. 기준과 수정 후 단독 실행의 stdout은 두 구성 모두 `cmp`로 일치했다. 각 구성의 정렬 JSON 해시와 원본 stdout 해시는 기준 실행 표의 값과 같다.

최종 수용 시험은 `python -m pytest mesh/tests/test_harness_load_repeat.py mesh/tests/test_harness_plaza.py -q -n 4 --durations=2`에서 3개 통과했다. LIVE-P623 호출은 10.19초, 전체는 19.15초였다. 속성 문서 검사와 실제 통합·M1 시험을 묶은 수정 후 실행도 종료 코드 0이었다.

## 공통 잠금 적용 뒤 추가로 확인한 경합

공통 잠금만 적용한 상태의 40회에서는 38회가 `owners3` 핀과 일치했다. 38회차는 정상 종료했으나 정렬 JSON 해시가 `1f53f639f2ddc76af4b9b31153effc9a01d054abb96e896442920dbcae1cdd24`였고 stdout이 84번째 바이트부터 달랐다. 39회차는 private-A의 바인드 실패와 주인 A 서명 생성 실패를 기록하고 종료 코드 1로 끝났다. 같은 조건의 두 주인 보조 실행은 2/2회 핀과 일치했다.

| 실행·노드 | 처음 다른 seq | 기준 → 관측 | 다른 체인 입력 |
| --- | ---: | --- | --- |
| 38회차 gateway | 2 | `declassify allow/ok` → `state.read deny/bad_token` | `actor`, `op`, `decision`, `reason_code`, `key`, `label`, `content_hash`, `peer_record_hash` |
| 38회차 private-A | 2 | `declassify.commit pending/forward_gateway` → `private.write deny/bad_token` | `actor`, `op`, `decision`, `reason_code`, `key`, `label`, `content_hash` |
| 38회차 shared, private-B/C | shared 0, private-B/C 3 | 단계와 판정 동일 | `peer_record_hash` |

38회차의 Gateway와 private-A 로그에 각각 상태 조회와 쓰기 401이 있다. 이 회차의 발신 실행과 39회차의 포트 점유 프로세스는 확인하지 못했다. 공통 잠금은 잠금을 사용하는 실행의 시작 순서만 보장한다. 기존 고정 포트 대역에서 경합이 계속 관측되어 `_ports`는 루프백 소켓마다 포트 0에 바인드하고 운영체제가 정한 값을 받는다. 한 실행에서 선택할 포트를 모두 받는 동안 탐색 소켓을 함께 유지한다. 노드가 정상 기동할 때까지 공통 잠금도 유지한다. 감사자는 `_ports`의 루프백 바인드와 소켓 해제 순서를 확인한다.

공통 잠금만 적용한 시점에 반복 실행과 겹쳐 전체 pytest를 실행했을 때 `test_live_p506_scenario_roots_env_independence[M3-A]`의 감사 루트가 달랐다. 전체는 1656개 통과, 1개 실패, 1개 건너뜀, 30개 xfail이었다. 이 실행의 M3 루트 차이를 하네스 요청과 연결하는 증거는 없다.

운영체제 포트를 사용한 뒤 별도 `TMPDIR` 동시 기동 4쌍의 8회 모두 핀과 일치했고, 각 쌍의 포트 교집합은 비어 있었다. 시험 환경의 커널 임시 포트 범위는 32768~60999다. 하네스 준비 경로는 이 범위의 루프백 포트를 사용했고, 녹화용 고정 포트 검사 경로는 그대로 적용된다. 최종 구현에서 두 주인·세 주인의 무부하 stdout은 두 구성 모두 수정 전과 `cmp`로 일치했다. 요청된 직렬 수용 명령은 3개 통과했다.

## 기준 코드에서 포트 경합을 재현하는 명령

기준 소스의 저장소 루트에서 Bash로 실행한다. 작업과 결과는 새 임시 디렉터리에 남는다.

```bash
(
    qpy=/home/box/gate-venv-t/bin/python
    qdir=$(mktemp -d /tmp/q776-pair.XXXXXXXX)
    mkdir "$qdir/tmp-a" "$qdir/tmp-b"
    pids=()
    cleanup() {
        for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
        for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null || true; done
    }
    trap cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    for worker in {1..12}; do
        taskset -c 0-3 "$qpy" -c 'from hashlib import pbkdf2_hmac
while True:
    pbkdf2_hmac("sha256", b"harness", b"plaza", 100000)' &
        pids+=("$!")
    done
    for round in {1..4}; do
        pair=()
        for side in a b; do
            (
                TMPDIR="$qdir/tmp-$side" taskset -c 0-3 timeout --signal=INT --kill-after=5s 115s \
                    "$qpy" -m mesh.harness_plaza --seed 42 --owners 3 --auto --json \
                    --dir "$qdir/$round-$side" >"$qdir/$round-$side.json" 2>"$qdir/$round-$side.stderr"
                printf '%s\n' "$?" >"$qdir/$round-$side.exit"
            ) &
            pair+=("$!")
        done
        for pid in "${pair[@]}"; do wait "$pid"; done
    done
    printf '%s\n' "$qdir"
)
```

최종 코드에서 수용 시험을 `-q -n 4 --durations=2`로 실행한 결과 3개 통과였다. LIVE-P623 호출은 17.86초, 전체는 35.83초였다. 실제 API·빌더·브라우저와 M1 두 실행, 문서 속성 검사도 종료 코드 0이었다. S1~S3 공식 핀은 다시 3/3 일치했다.

## 최종 부하 40회

```bash
qcap=/tmp/q776.PGG92g71
bash "$qcap/capture.sh" "$qcap/ephemeral-after" 8 40 3
/home/box/gate-venv-t/bin/python "$qcap/compare.py" "$qcap/baseline3/1" "$qcap"/ephemeral-after/{1..40}
```

| 회차 | 부하 프로세스 | 주인 수 | 종료 0 | 핀 일치 | 수정 전 stdout·감사 JSONL 일치 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1~40 | 8 | 3 | 40/40 | 40/40 | 40/40 |

회차별 정렬 해시와 원본 stdout 해시는 `ephemeral-after/results.tsv`에 있다. 모든 회차의 해시 두 값이 기준 실행 표의 세 주인 값과 일치했다. 각 CLI는 7.137~16.296초에 끝났으며 합계는 453.991초였다. 감사 JSONL 대조는 `ephemeral-after-audit-diff.txt`에 있다.

같은 부하에서 두 주인 보조 실행은 2/2회 종료 코드 0이었고, `owners2` 핀과 수정 전 stdout·감사 JSONL이 일치했다. 두 회차는 11.428초와 10.612초였다. 기록은 `ephemeral-after2/results.tsv`에 있다.

## 전체 게이트와 커밋

부하 실행이 끝난 뒤 `test_live_p506_scenario_roots_env_independence[M3-A]`를 `-q -n 4`로 별도 실행해 통과했다. 이어 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 통과했다. 123.02초 동안 1657개 통과, 1개 건너뜀, 기존 xfail 30개였다. `gateway/gateway`, 광장 핀, 시나리오 핀, 기존 시험 기대값의 변경이 없으므로 변이 검사 대상이 없다.

| 변경 | 커밋 SHA |
| --- | --- |
| 조사 보고서 초안 | `d7aca920264bf36ae4a35c16ee4dfaab7682878b` |
| 사용자별 공통 기동 잠금 | `a9adeb3b2ecda49ec1118a5729449dd67fb63b0d` |
| 동시 기동 회귀 시험과 LIVE-P623 정의 | `4b2d08684e23839f9b91ef629d0423b9e2888257` |
| 운영체제 배정 루프백 포트 | `1c6a397527cf3d853d81ad3c7e4a0adbe2704820` |
| 최종 40회 실행 증거 | `f80c5e0e814633262990ba3a096124f1bc064628` |
