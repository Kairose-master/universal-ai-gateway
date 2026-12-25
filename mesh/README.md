# mesh: 공용·개인 메모리 서버 분리 (r21 코어)

설계: `mesh/DESIGN.md`. 노드 4개(게이트웨이, 공용, 개인 A, 개인 B)가 각각 별도 프로세스·포트·데이터 디렉터리로 돈다.
노드는 표준 라이브러리와 `cryptography`를 사용하고, MCP 어댑터는 MCP SDK를 사용한다. 등급 계산은 `gateway.labels`를 읽기 전용으로 가져다 쓴다.

공용 서버는 L1 항목을, 개인 서버는 각 주인의 L3 항목을 저장한다. 공용 항목의 `author`는 비서와 주인을 기록한다. `version`과 `prev_hash`는 변경 순서를 기록한다. 같은 주인이 현재 버전을 제시해 수정한다. 원저자가 철회하면 공용 읽기에서 빠지고 저장 이력과 감사 기록에 남는다.

[M3~M8·B3 실행 근거](../proposal/03_scenario_matrix.md#확장-시나리오-런)와 [구현 한계](../proposal/02_impl_status.md#7-구현-한계)를 참조한다. B3의 x402 경로는 테스트넷 명칭과 모의 네트워크만 허용한다.

## 로컬에서 실행

게이트웨이 의존성이 설치된 가상환경을 활성화한 뒤 저장소 루트에서 실행한다.

```sh
export PYTHONPATH=gateway:.
PY=python
$PY -m mesh.run_demo --dir /tmp/mesh-demo --json     # M1 18단계, 결과 /tmp/mesh-demo/mesh-run.json
$PY -m mesh.verify_audit /tmp/mesh-demo --expect /tmp/mesh-demo/mesh-run.json
$PY -m pytest -o addopts= -p no:cacheprovider -q -n 2 mesh/tests
```

`run_demo`는 빈 포트를 골라 `init`하고, 노드를 띄워 `/healthz`를 기다린 뒤, 비서 A·B(`mesh.assistant`)와 주인 CLI(`mesh.owner_cli`)를 단계마다 별도 프로세스로 부른다. 끝나면 자기가 띄운 노드만 terminate→wait로 내린다. 같은 seed·run_id면 `mesh-run.json`과 노드별 감사 루트가 같다.

주인 CLI에 하위 명령이 빠졌거나 알 수 없는 명령을 넣었으면 기밀 해제에는 `sign-declass`를, 모임 제안에는 `sign-meetup`을 지정한다. 묶음 디렉터리를 찾을 수 없으면 `--bundle`에 생성된 주인 디렉터리(예: `owner-A`)를 지정한다. 토큰 표 `secrets.json`이 없으면 묶음을 다시 생성하고 완성된 주인 묶음으로 실행한다.

손으로 하나씩 띄울 때:

```sh
$PY -m mesh.launch init --out /tmp/mesh                      # 기본 포트 9100/9101/9111/9112
$PY -m mesh.node --bundle /tmp/mesh/hub --role gateway &
$PY -m mesh.node --bundle /tmp/mesh/hub --role shared &
$PY -m mesh.node --bundle /tmp/mesh/machine-A --role private &
$PY -m mesh.node --bundle /tmp/mesh/machine-B --role private &
$PY -m mesh.assistant --bundle /tmp/mesh/machine-A private-write --key tue-1000 \
    --body-json '{"text":"화요일 10:00–12:00 진료","day":"tue","start":"10:00","end":"12:00","busy":true}'
$PY -m mesh.assistant --bundle /tmp/mesh/machine-A declass-request --slot tue-pm --out /tmp/p.json
$PY -m mesh.owner_cli sign-declass --bundle /tmp/mesh/owner-A --proposal /tmp/p.json --out /tmp/a.json
$PY -m mesh.assistant --bundle /tmp/mesh/machine-A declass-commit --approval /tmp/a.json
$PY -m mesh.assistant --bundle /tmp/mesh/machine-B shared-read
# B의 회의 답(meeting-reply.v1): 같은 꼴로 규칙·슬롯만 바뀐다
$PY -m mesh.assistant --bundle /tmp/mesh/machine-B declass-request --rule meeting-reply.v1 --slot tue-1500 --out /tmp/pb.json
$PY -m mesh.owner_cli sign-declass --bundle /tmp/mesh/owner-B --proposal /tmp/pb.json --out /tmp/ab.json \
    --rule meeting-reply.v1 --slot tue-1500
$PY -m mesh.assistant --bundle /tmp/mesh/machine-B declass-commit --approval /tmp/ab.json
```
등록된 기밀 해제 `RULE_ID`는 9개이고, 그 이름은 아래 표와 같다.

M1 18단계: 1~11은 A의 개인 일정에서 "화요일 오후 가능"을 공용에 올리고 B가 회의를 제안하는 흐름과 거부 경로, 12~18은 B가 같은 방식으로 개인 일정을 읽고(taint L3) 직접 쓰기를 거부당한 뒤 주인 B 서명으로 "화요일 오후 3시 수락"(reply-tue-1500)을 올려 A가 회의 성사를 확인하는 흐름이다. 표는 `mesh/DESIGN.md` 6절.

기밀 해제 규칙은 다음 아홉 개다.

| 규칙 ID | 판정 | 공용 키 |
| --- | --- | --- |
| `care-status.v1` | 요일별 방문 가능 여부 또는 처방 수령 가능 여부를 판정한다. | `care-<slot>` |
| `deal-offer.v1` | 제시 금액 하나의 수락 가능 여부를 판정한다. | `deal-<slot>` |
| `meeting-decision.v1` | 주인별 회의 수락·거절을 판정한다. | `decision-<slot>` |
| `meeting-reply.v1` | 회의 제안 슬롯 `tue-1500`의 수락·거절을 판정한다. | `reply-<slot>` |
| `meetup-propose.v1` | 모임 시간 슬롯 하나의 제안·사양을 판정한다. | `meetup-<slot>` |
| `plaza-profile.v1` | 관심 항목 슬롯 하나의 선택 여부를 판정한다. | `plaza-<slot>` |
| `slot-availability.v1` | 일정 슬롯 하나의 가능·불가를 판정한다. | `avail-<slot>` |
| `team-status.v1` | 선택한 팀 상태 슬롯에 대응하는 공지 문구를 정한다. | `team-<slot>` |
| `work-handoff.v1` | 업무 항목 하나의 상태가 지정한 상태와 일치하는지 판정한다. | `handoff-<slot>` |

`declass-request --rule`의 기본값은 `slot-availability.v1`이다. 주인 CLI의 `--rule`·`--slot`을 주면 제안이 그 규칙·슬롯일 때만 서명한다(다르면 `proposal_mismatch`).

비서 동작: `private-write`, `private-read [--node]`, `shared-read`, `shared-write --key --text|--text-file --intent-id [--save-request]`, `declass-request --slot [--rule]`, `declass-commit`, `message-send`, `message-inbox`, `message-ack`, `message-outbox`, `raw --node --path [--body-json|--body-file] [--no-token]`(거부 경로 시험용). 결과는 JSON 한 줄이고 토큰·키·서명값은 싣지 않는다.

```sh
# message-send: POST /v1/message/send, args는 to·text·thread
$PY -m mesh.assistant --bundle /tmp/mesh/machine-A message-send
# message-inbox: POST /v1/message/inbox, 본문은 {} 또는 after_seq
$PY -m mesh.assistant --bundle /tmp/mesh/machine-B message-inbox
# message-ack: POST /v1/message/ack, args는 msg_id
$PY -m mesh.assistant --bundle /tmp/mesh/machine-B message-ack
# message-outbox: POST /v1/message/outbox, ack 여부와 ack_record_hash
$PY -m mesh.assistant --bundle /tmp/mesh/machine-A message-outbox
```

## Claude Code·Codex에서 MCP로 연결

격리된 설정에서 두 CLI의 어댑터 등록을 확인했다. 등록 기록은 [q474 보고서](../handoff/q474-report.md)에 있다.

저장소의 gateway 가상환경(`mcp` SDK 포함)으로 `python -m mesh.mcp_adapter`를 실행한다.
`MESH_ASSISTANT_KEY_FILE`은 비서 자격 증명 파일(0600)의 절대 경로다. 운영자가 해당
machine 묶음의 비서 항목에서 `owner`, `token`, `intent_key`를 최상위 JSON 필드로
준비한다. `MESH_RUN_ID`에는 `topology.json`의 실행 ID를 넣는다. 개인 주소는 자기
개인 노드로 지정한다. HTTPS 주소를 사용하면 해당 실행의 CA 경로를 `MESH_TLS_CA`로
함께 전달한다.

Claude Code에서 아래처럼 등록한다. 예시 경로와 주소는 자신의 환경에 맞춘다.

```sh
claude mcp add --transport stdio mesh-memory \
  -e PYTHONPATH=/abs/repo/gateway:/abs/repo -e MESH_RUN_ID=m1 \
  -e MESH_PRIVATE_URL=http://127.0.0.1:9111 -e MESH_SHARED_URL=http://127.0.0.1:9101 \
  -e MESH_GATEWAY_URL=http://127.0.0.1:9100 -e MESH_ASSISTANT_KEY_FILE=/abs/assistant.json \
  -- /abs/repo/gateway/.venv/bin/python -m mesh.mcp_adapter
```

Codex에서는 `~/.codex/config.toml`에 아래 항목을 추가한다.

```toml
[mcp_servers.mesh_memory]
command = "/abs/repo/gateway/.venv/bin/python"
args = ["-m", "mesh.mcp_adapter"]

[mcp_servers.mesh_memory.env]
PYTHONPATH = "/abs/repo/gateway:/abs/repo"
MESH_RUN_ID = "m1"
MESH_PRIVATE_URL = "http://127.0.0.1:9111"
MESH_SHARED_URL = "http://127.0.0.1:9101"
MESH_GATEWAY_URL = "http://127.0.0.1:9100"
MESH_ASSISTANT_KEY_FILE = "/abs/assistant.json"
```

도구는 열 개다. 토큰은 환경 변수 `MESH_ASSISTANT_KEY_FILE`이 가리키는 자격 증명 파일에 있다. 도구 스키마에는 토큰 필드가 없다. 어댑터 로그에는 요청 본문과 토큰을 남기지 않는다.

| 도구 | 인자 | 노드 | 응답 |
|---|---|---|---|
| `private_read` | `keys`(생략하면 전체) | 개인 | 항목 본문. 본문은 호출한 비서의 도구 응답에 있다. 개인 노드 감사 체인은 항목의 `content_hash`를 남기고 본문은 남기지 않는다. 노드 로그는 메서드·경로·상태만 남긴다. 이 읽기는 공용 저장소에 항목과 해시를 쓰지 않는다. |
| `private_write` | `key`, `body` | 개인 | `http`, `decision`, `reason_code`, `record_hash` |
| `shared_read` | `keys`(생략하면 전체) | 공용 | 공용 항목 |
| `shared_write` | `key`, `text`, `intent_id`, 선택 `expected_version` | 게이트웨이 | 서명된 Intent의 판정 |
| `declass_request` | `rule_id`, `slot` | 개인 | pending 판정과 `proposal_hash` |
| `declass_commit` | `proposal_hash`와 `approval_file` 또는 `approval`·`approval_sig` | 개인 | 허용이면 노드 요약. 오류는 `reason_code`와 판정·HTTP 상태 |
| `message_send` | `to`, `text`, `thread` | 게이트웨이 | 도구 `mesh.message.send`의 서명된 Intent 판정. 허용이면 `record_hash`, `msg_id`, `seq`, `label`. 같은 `intent_id`와 `args_hash`의 재전송은 200 `duplicate`이고 배달은 1건이다. 같은 `intent_id`의 다른 인자는 409 `replay`다. |
| `message_inbox` | `after_seq`(생략하면 -1) | 게이트웨이 | `seq`가 `after_seq`보다 큰 수신 메시지를 `seq` 순으로 돌려준다. 항목이 있으면 수신 주인 taint에 라벨을 join한다. |
| `message_ack` | `msg_id` | 게이트웨이 | 도구 `mesh.message.ack`의 판정. 감사 레코드의 `peer_record_hash`는 send 감사 레코드 해시다. |
| `message_outbox` | 없음 | 게이트웨이 | 보낸 메시지의 `acked`, `ack_record_hash`, `send_record_hash`. 본문 텍스트는 싣지 않는다. |

기존 공용 항목을 수정할 때는 `shared_read` 결과의 `version`을 `expected_version`(0 이상의 정수)에 넣는다. 개인 쓰기의 `body` 예는 `{"text":"개인 일정"}`이다. 공용 쓰기는 서명된 Intent를 게이트웨이 노드에 제출한다. 기밀 해제 서명은 `mesh.owner_cli sign-declass`가 만든 파일을 `approval_file`로 넘기거나, 그 파일의 `approval`과 `approval_sig`를 넘긴다. 승인 키는 주인 묶음에 있고 주인 CLI가 서명한다.

`declass_commit`의 `approval_file`은 심볼릭 링크가 아닌 일반 파일이다. 소유자는 어댑터 프로세스의 사용자이고, 모드의 그룹 비트와 기타 비트는 0이며, 크기는 64KiB 이하다. `MESH_APPROVAL_DIR`에 디렉터리를 지정하면 그 디렉터리 아래의 파일만 읽는다. 이 변수가 없거나 비어 있으면 위의 파일 조건을 적용한다. 조건을 만족하지 못하면 응답 필드는 `reason_code`이고 값은 `bad_request`다.

## 내 컴퓨터에서 한 번에 연결

`scripts/local_mcp_quickstart.sh`가 노드 기동, 자격 증명 생성, CLI 등록을 맡는다. 모델은 내 컴퓨터에 로그인된 Claude Code나 Codex가 자기 구독으로 돌리고, 이 절차에는 API 키가 들어가지 않는다. macOS(bash 3.2)와 Linux에서 같은 명령으로 돈다. 필요한 것은 Python 3.11 이상, git, 그리고 연결할 CLI(`claude`, `codex`) 중 하나 이상이다.

```sh
git clone https://github.com/Kairose-master/kakao-ai-gateway    # 비공개 저장소: 접근 권한이 있는 GitHub 계정으로 로그인한다
cd kakao-ai-gateway
git checkout feat/local-mcp-quickstart
scripts/local_mcp_quickstart.sh setup            # gateway/.venv 생성과 의존성 설치(처음 한 번)
scripts/local_mcp_quickstart.sh up               # 게이트웨이 9100, 공용 9101, 개인 9111 기동
scripts/local_mcp_quickstart.sh creds            # ~/.kakao-gateway/local/assistant.json 생성(0600)
scripts/local_mcp_quickstart.sh register         # dry-run: 등록할 명령과 설정 항목만 출력
scripts/local_mcp_quickstart.sh register --apply # claude mcp add 실행, ~/.codex/config.toml에 항목 추가
scripts/local_mcp_quickstart.sh status           # 노드와 자격 증명 상태 확인
```

각 명령의 동작은 다음과 같다.

- `up`은 `mesh.launch init`으로 만든 묶음을 `~/.kakao-gateway/local/bundle`에 두고, `mesh.node` 세 개를 노드별 프로세스 그룹으로 띄운다. 그룹 번호는 같은 디렉터리의 `pids`에 기록한다. 로그는 `logs/`에 쌓인다.
- `creds`는 비서 A의 `owner`, `token`, `intent_key`를 `assistant.json`으로 옮기고 값은 화면에 출력하지 않는다. `MESH_RUN_ID`는 묶음의 `topology.json`에서 읽는다.
- `register --apply`는 Claude Code에 사용자 범위(`--scope user`)로 `mesh-memory`를 등록하고, Codex 설정(`$CODEX_HOME/config.toml`, 기본 `~/.codex/config.toml`)에 `[mcp_servers.mesh_memory]`를 덧붙인다. 같은 이름의 항목이 있으면 덮어쓰지 않고 알린다. 바꾸려면 `claude mcp remove mesh-memory`를 실행하거나 Codex 설정에서 해당 표를 직접 지운 뒤 다시 실행한다. `--target claude` 또는 `--target codex`로 한쪽만 고를 수 있다.
- 상태 디렉터리는 `--dir` 또는 `KG_LOCAL_DIR`로, 포트는 첫 `up` 전에 `KG_PORT_GATEWAY`, `KG_PORT_SHARED`, `KG_PORT_PRIVATE`로 바꾼다. 묶음이 이미 있으면 그 포트를 따른다.

등록 뒤 Claude Code(또는 Codex)를 새로 시작하고 `/mcp`로 `mesh-memory`가 연결 상태인지 본다. 아래 문장으로 시험한다.

```text
공용 메모리(shared_read)를 읽어서 지금 들어 있는 항목을 알려줘.
공용 메모리에 key "notice", 내용 "화요일 3시 팀 회의 가능"을 intent_id "try-1"로 올려줘.
내 개인 메모리에 key "tue-1000"으로 {"text":"화요일 10:00–12:00 진료","day":"tue","start":"10:00","end":"12:00","busy":true}를 저장해줘.
```

공용 쓰기는 서명된 Intent로 게이트웨이를 지나고, 개인 항목은 주인 서명 없이 공용으로 나가지 않는다. 개인 항목을 공용에 공개하는 기밀 해제는 주인이 CLI로 서명한다.

```sh
export PYTHONPATH=gateway:.
B=~/.kakao-gateway/local/bundle
gateway/.venv/bin/python -m mesh.assistant --bundle $B/machine-A declass-request --slot tue-pm --out /tmp/p.json
gateway/.venv/bin/python -m mesh.owner_cli sign-declass --bundle $B/owner-A --proposal /tmp/p.json --out /tmp/a.json
```

`sign-declass` 출력의 `proposal_hash`와 `/tmp/a.json` 경로를 Claude Code에 `declass_commit`의 `proposal_hash`, `approval_file`로 넘기면 공용 메모리에 `avail-tue-pm` 항목이 생긴다. 승인 파일은 0600이어야 한다.

끝낼 때는 아래를 실행한다.

```sh
scripts/local_mcp_quickstart.sh down
```

`down`은 `pids`에 기록된 그룹만 정리한다. 종료 전에 해당 프로세스의 명령줄이 이 상태 디렉터리의 `mesh.node`인지 확인한다. 데이터와 `assistant.json`은 남으므로 다시 `up`하면 이어서 쓴다. 처음부터 시작하려면 `down` 뒤에 상태 디렉터리를 지운다. 재현성 시험은 `mesh/tests/test_local_quickstart_orphans.py`(LIVE-R841)이며 up·down을 두 번 반복한 뒤 `mesh.node` 프로세스가 0개임을 확인한다.

## 다른 머신에서 실행

Tailscale MagicDNS 이름과 실행별 CA로 허브·컴퓨터 A·컴퓨터 B를 나누는 절차는 `handoff/memory-split/multihost-runbook.md`에 있다. 묶음은 암호화 아카이브로만 옮기고, 채팅에 붙이지 않는다.

```sh
# 허브. --host-gateway·--host-shared를 생략하면 둘 다 --host-hub다.
$PY -m mesh.launch init --out /tmp/mesh --host-hub hub.example.ts.net \
    --host-a a.example.ts.net --host-b b.example.ts.net --scheme https
$PY -m mesh.launch run --role hub --bundle /tmp/mesh/hub
# 컴퓨터 A (B는 --role b --bundle machine-B)
$PY -m mesh.launch run --role a --bundle /tmp/mesh/machine-A
$PY -m mesh.launch run --role a --bundle /tmp/mesh/machine-A --step 1
# 허브가 단계 직후 스냅샷을 찍고, 18단계 뒤에 모은다.
$PY -m mesh.launch run --role hub --bundle /tmp/mesh/hub --snap 1
$PY -m mesh.launch run --role hub --bundle /tmp/mesh/hub --finalize
$PY -m mesh.launch collect --root /tmp/mesh
```

https에서 노드는 묶음의 `tls/` 인증서를 쓰고, 클라이언트는 그 CA만 검증한다(시스템 CA는 쓰지 않는다). 루프백이 아닌 주소에 인증서·키가 없으면 노드는 기동을 거부한다(종료 코드 1, `refused: ...`). 루프백 단일 기계는 예전과 같이 `mesh.run_demo`이며, mesh-run.json과 감사 루트에는 인증서·호스트 이름을 넣지 않는다.

## 묶음과 비밀

| 묶음 | 비밀(secrets.json, 0600) | 쓰는 곳 |
|---|---|---|
| hub/ | gateway 토큰, 게이트웨이 서명 키 | 게이트웨이 노드 → 공용 `/v1/shared/commit` |
| machine-A/ | assistant-A 토큰, 비서 A Intent 키 / node-private-A 토큰, 개인 노드 A 서명 키 | 비서 A CLI, 개인 노드 A |
| machine-B/ | assistant-B 토큰, 비서 B Intent 키 / node-private-B 토큰, 개인 노드 B 서명 키 | 비서 B CLI, 개인 노드 B |
| owner-A/, owner-B/ | 주인 승인 키 | `mesh.owner_cli`만 |
| viewer/ | viewer 토큰 | 화면, `run_demo`의 상태 조회 |

`topology.json`(공개): 호스트·포트·scheme, 행위자별 토큰 SHA-256 다이제스트, 공개키. 노드는 토큰 값을 모르고 다이제스트만 `hmac.compare_digest`로 비교한다.

## 인증 표

| 노드 · 엔드포인트 | 받는 토큰 | 추가 검증 | 주요 거부 |
|---|---|---|---|
| 개인 X `/v1/private/write·read·declassify/*`, `/v1/audit` | assistant-X만 | read 전 게이트웨이 taint 보고(노드 서명) | 401 no_token·bad_token, 403 not_owner, 503 taint_report_failed |
| 개인 X `/v1/private/declassify/commit` | assistant-X | 주인 X 승인 키 서명, proposal_hash·output_hash 결속 | 403 approval_mismatch·bad_approval_signature, 409 replay |
| 게이트웨이 `/v1/memory/write` | assistant-A/B | 행위자=intent.owner_id, Intent 서명, args_hash, intent_id 재사용, write_reason | 403 actor_mismatch·bad_signature·args_hash_mismatch·no_write_down, 409 replay |
| 게이트웨이 `/v1/taint`, `/v1/declassify` | node-private-A/B | 노드 서명, 승인 서명·문구표 재검사 | 403 not_node·bad_signature·bad_output·bad_approval_signature, 409 replay |
| 게이트웨이 `/v1/state`, `/v1/audit` | viewer | | 403 not_viewer |
| 공용 `/v1/shared/read`, `/v1/audit` | assistant-A/B, viewer | | 403 not_reader |
| 공용 `/v1/shared/commit` | gateway | 게이트웨이 서명, L1 라벨, 비서 Intent 키 서명·승인 서명 재검증 | 403 not_gateway·bad_signature·not_team_label·bad_intent_signature, 409 replay |

모든 요청(허용·거부·대기, 401/403/404/413 포함)은 그 노드 감사 체인(`<묶음>/<노드>/audit.jsonl`)에 남는다. `/healthz`만 감사하지 않는다.

## 실행 요약

`python -m mesh.run_demo --dir <새 디렉터리> --seed 42 --summary`로 M1 요약을 출력한다. M3~M9는 각 시나리오 명령에 `--summary`를 붙인다. M9 광장 주인 2명 실행은 `python -m mesh.scenarios.m9_plaza --dir <새 디렉터리> --seed 42 --owners 2 --summary`를 쓴다. 요약에는 단계 수, 단계 번호, 노드, 종류, 단계 감사 체인 해시의 16진수 앞 12자리와 마지막 줄의 게이트웨이 감사 루트 전체가 나온다. 단계에 감사 해시가 없으면 `-`로 표시한다. `--json`과 함께 지정하면 요약을 출력한다.

## M3~M9 시나리오

`python -m mesh.scenarios --list`로 시나리오 이름과 설명을 이름순으로 확인한다. JSON 출력에는 `--json`을 붙인다.

저장소 루트에서 gateway 가상환경의 Python으로 다음 표의 모듈을 골라 실행한다. 예를 들어 M3는 `python -m mesh.scenarios.a2_decision --dir /tmp/mesh-m3`으로 실행한다. 기본 시드는 42이며 결과는 실행 디렉터리의 `mesh-run-<런 ID>.json`에 기록한다.

| 런 | 모듈 | 시연 |
| --- | --- | --- |
| M3 | `a2_decision` | 회의 결정과 거절 |
| M4 | `a4_protect` | 공용 기록 보호와 철회 |
| M5 | `b1_handoff` | 업무 인수인계 |
| M6 | `b2_deal` | 거래 가격 협의 |
| M7 | `b4_care` | 돌봄 일정 |
| M8 | `b5_notice` | 팀 공지 |
| M8-kakao | `b5_notice` | `--channel mock-kakao`로 모의 카카오 발송을 기록한다. |
| M9 | `m9_plaza` | 광장 게시와 A·B·C 전원 서명 모임 제안 |
| M10 | `m10_message` | 비서 간 메시지 전달, 재전송, ack, 등급 거부 |

M9-2owner는 `--owners 2 --run-id m9-2owner`로 주인 A·B와 개인 노드 두 대(기본 포트 9111·9112)를 구성해 두 사람의 서명으로 모임 제안을 기록한다. 2026-12-07 24:00 KST까지 주인 3명 M9가 `integration/r21`에 들어가지 않으면 주인 2명 구성으로 축소하고 B의 서명 누락을 검사한다.

owner-C가 포함된 묶음은 `python -m mesh.launch init --out <새 묶음 디렉터리> --owner-c`로 만든다. 이 진입점은 `machine-C`와 `owner-C`를 만들고 위상에 `private-C`(기본 포트 9113)와 `assistant-C`를 더한다. 루프백 시연은 M9 런이 자체 묶음을 만든다. 실행 환경과 명령 예시는 [루트 README](../README.md#시나리오-런-명령)에 있다.

기동할 컴퓨터에서 `python -m mesh.launch preflight --dir DIR`을 실행한다. `DIR`은 `init --out`의 출력 디렉터리다. 표에서 필수 파일, 토큰·키 파일 모드 0600, 위상에 지정된 TCP 주소와 포트의 바인드 가능 여부, 주인과 노드 목록을 확인한다. `--json`은 같은 행을 JSON 배열로 출력한다. 실패가 한 건이라도 있으면 종료 코드는 1이며, 검사 소켓은 명령이 끝나기 전에 닫힌다.

기동 뒤 `python -m mesh.launch status --dir DIR`을 실행한다. `DIR`은 `init --out`의 출력 디렉터리 또는 배포한 개별 묶음이다. 표는 노드 이름, 포트, TCP 연결 성공 여부와 `GET /healthz`의 HTTP 응답 코드를 보여 준다. HTTP 응답 코드를 얻지 못하면 표에 `-`가 표시된다. `--json`은 같은 행을 JSON 배열로 출력하며 코드를 얻지 못한 경우 `null`을 쓴다. 모든 포트에 연결하면 종료 코드는 0이고, 연결에 실패한 포트가 있으면 1이다. HTTPS는 묶음에 포함된 실행 CA로 인증서를 검증한다.

감사 루트 대조에는 공동 구매 런도 포함된다. B3는 모의 결제를 사용하며, B3-x402, B3-x402-v1, B3-x402-sepolia는 x402 모의 결제 경로를 실행한다.
