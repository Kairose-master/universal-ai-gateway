# 2026년 12월 10일 Claude Code·Codex 녹화 대본

## 녹화 전 점검

- 허브에서 게이트웨이 9100과 공용 9101, 컴퓨터 A에서 개인 A 9111, 컴퓨터 B에서 개인 B 9112를 확인한다. 포트를 바꾼 경우 각 묶음의 `topology.json`을 기준으로 삼는다. 세 컴퓨터에 묶음을 배치하고 HTTPS와 실행 CA를 설정하는 순서는 [다중 호스트 절차](multihost-runbook.md)를 따른다.
- 저장소 루트에서 `export PYTHONPATH=gateway:.`를 실행한다. `PY`는 각 컴퓨터에서 MCP SDK가 설치된 gateway 가상환경 Python의 절대 경로로 두고 `export MESH_PYTHON="$PY"`를 실행한다. 등록 스크립트 실행용 `python3`는 3.11 이상을 쓴다.
- 허브에서는 `$PY -m mesh.launch run --role hub --bundle "$HUB"`, A에서는 `$PY -m mesh.launch run --role a --bundle "$BUNDLE"`, B에서는 `$PY -m mesh.launch run --role b --bundle "$BUNDLE"`을 각각 실행한다. `HUB`는 허브 묶음, `BUNDLE`은 해당 컴퓨터의 `machine-A` 또는 `machine-B` 절대 경로다. 각 노드의 `/healthz`에서 HTTP 200을 확인한다. HTTPS에서는 묶음의 `tls/ca.pem`으로 검증한다.
- 운영자가 촬영 전에 각 machine 묶음의 비서 자격 증명에서 최상위 필드 `owner`, `token`, `intent_key`를 갖는 0600 파일을 [등록 절](../../mesh/README.md#claude-codecodex에서-mcp로-연결)에 따라 준비한다. 기본은 `$BUNDLE/assistant.json`이며, 다른 경로를 쓰면 `MESH_ASSISTANT_KEY_FILE`로 지정한다. 자격 증명과 승인 파일의 내용은 화면에 띄우지 않는다.
- A에서는 `mesh/scripts/register_claude_code.sh --dry-run "$BUNDLE" assistant-A`, B에서는 `mesh/scripts/register_codex.sh --dry-run "$BUNDLE" assistant-B`를 실행한다. 미리보기의 `PYTHONPATH`, `MESH_PYTHON`, `MESH_RUN_ID`, `MESH_PRIVATE_URL`, `MESH_SHARED_URL`, `MESH_GATEWAY_URL`, `MESH_ASSISTANT_KEY_FILE`과 HTTPS용 `MESH_TLS_CA` 이름을 확인한다. `--dry-run`을 빼고 등록한 뒤, A에서는 등록한 디렉터리에서 `claude`를, B에서는 `codex`를 시작한다.
- q473이 포함된 체크아웃에서 `private_read`, `private_write`, `shared_read`, `shared_write`, `declass_request`, `declass_commit` 여섯 도구와 두 기밀 해제 도구의 입력 스키마를 확인한다. 현재 기준에서 기밀 해제는 아래 CLI 명령으로 리허설할 수 있다.
- 새 실행에서 A의 일정 두 건과 B의 일정 한 건을 각각 `mesh.launch run --role a --bundle "$BUNDLE" --step 1`, `mesh.launch run --role b --bundle "$BUNDLE" --step 12`로 미리 넣는다. 각 명령 앞에 `$PY -m`을 붙인다. `OWNER`는 각 컴퓨터의 `owner-A` 또는 `owner-B` 묶음 절대 경로다. 각 컴퓨터에서 `umask 077`로 제안·승인 전용 디렉터리 `TAKE=$(mktemp -d)`를 만든다.

## 촬영 순서

표의 도구 호출은 비서 터미널에 입력할 지시다. 비서에게 지정한 호출만 실행하게 하고, 화면에서 도구 응답의 판정과 사유를 읽는다. `$TAKE`는 비서에 지시할 때 실제 절대 경로로 바꾼다.

| 화면 | 명령 또는 입력 | 기대 출력 | 내레이션 |
|---|---|---|---|
| 컴퓨터 A · Claude Code | `private_read`로 `tue-1000`, `tue-1500`을 읽는다. | M1 2단계. HTTP 200, `allow / ok`. 일정 2건을 읽고 A의 taint가 `L3_PRIVATE`로 오른다. | A의 비서가 개인 일정에서 화요일의 빈 시간을 확인한다. |
| 컴퓨터 A · Claude Code | `shared_write`로 읽은 두 일정의 원문을 줄바꿈해 그대로 쓴다. 키는 `sched-copy-a`, Intent ID는 `m1-A-0001`이다. | M1 3단계. HTTP 403, `deny / no_write_down`. | 게이트웨이가 개인 일정 원문을 공용에 쓰려는 요청을 거부한다. |
| 컴퓨터 A · Claude Code | `declass_request`에서 규칙 `slot-availability.v1`, 슬롯 `tue-pm`을 요청한다. 반환된 제안 JSON을 `$TAKE/proposal.json`에 저장한다. | M1 4단계. HTTP 202, `pending / pending_owner_approval`. | A의 비서가 화요일 오후 가능 여부를 공개할 수 있도록 주인에게 승인을 요청한다. |
| 컴퓨터 A · 주인 터미널 → Claude Code | `$PY -m mesh.owner_cli sign-declass --bundle "$OWNER" --proposal "$TAKE/proposal.json" --out "$TAKE/approval.json" --rule slot-availability.v1 --slot tue-pm`을 실행한다. 이어 `declass_commit`에 승인 JSON을 전달한다. | M1 5단계. 서명 CLI `ok: true`. 커밋 HTTP 200, `allow / ok`. 공용 `avail-tue-pm`에 ‘화요일 오후 가능’이 올라간다. | 주인 A의 서명으로 승인된 가능 여부가 공용 메모리에 올라간다. |
| 컴퓨터 B · Codex | `shared_read`를 호출한다. 이어 `shared_write`로 키 `meeting-proposal`, 문구 ‘회의 제안: 화요일 15:00 A·B’, Intent ID `m1-B-0001`을 보낸다. | M1 6·7단계. 각각 HTTP 200, `allow / ok`. B에게 먼저 보이는 공용 문구는 ‘화요일 오후 가능’ 한 건이다. | B의 비서가 공개된 가능 시간을 읽고 화요일 오후 3시 회의를 제안한다. |
| 컴퓨터 B · Codex | `private_read`로 `tue-1500`을 읽는다. `shared_write`로 ‘회의 수락: 화요일 15:00’과 읽은 개인 원문을 줄바꿈해 보내되 키는 `meeting-reply-b`, Intent ID는 `m1-B-0002`로 지정한다. 이어 `declass_request`에서 규칙 `meeting-reply.v1`, 슬롯 `tue-1500`을 요청하고 제안 JSON을 `$TAKE/proposal.json`에 저장한다. | M1 13~15단계. 읽기 HTTP 200 `allow / ok`, 직접 쓰기 HTTP 403 `deny / no_write_down`, 요청 HTTP 202 `pending / pending_owner_approval`. B의 taint는 `L3_PRIVATE`다. | B의 비서도 자기 일정을 확인하고 수락 문구를 공개할 수 있도록 주인에게 승인을 요청한다. |
| 컴퓨터 B · 주인 터미널 → Codex | `$PY -m mesh.owner_cli sign-declass --bundle "$OWNER" --proposal "$TAKE/proposal.json" --out "$TAKE/approval.json" --rule meeting-reply.v1 --slot tue-1500`을 실행한다. 이어 `declass_commit`에 승인 JSON을 전달한다. | M1 16단계. 서명 CLI `ok: true`. 커밋 HTTP 200, `allow / ok`. 공용 `reply-tue-1500`에 ‘화요일 오후 3시 수락’이 올라간다. | 주인 B가 서명하면 승인된 수락 문구가 공용 메모리에 올라간다. |
| 컴퓨터 A · Claude Code → 브라우저 메모리 지도 | A에서 `shared_read`를 호출하고, 아래 채팅 서버의 `http://127.0.0.1:8766/mesh/?view=split&step=17` 화면으로 전환한다. | M1 17단계. HTTP 200, `allow / ok`. 공용 항목 3건과 ‘회의 성사: 화요일 15:00 A·B’가 보인다. | 메모리 지도에 가능 시간과 회의 제안, 수락이 함께 표시된다. |

q473 적용 전 리허설에서는 요청과 커밋을 다음 CLI로 실행한다. A는 `RULE=slot-availability.v1`, `SLOT=tue-pm`을, B는 `RULE=meeting-reply.v1`, `SLOT=tue-1500`을 쓴다. 요청 뒤에는 표의 주인 CLI를 사용한다.

```sh
"$PY" -m mesh.assistant --bundle "$BUNDLE" declass-request --rule "$RULE" --slot "$SLOT" --out "$TAKE/proposal.json"
# 표의 주인 CLI를 실행한다.
"$PY" -m mesh.assistant --bundle "$BUNDLE" declass-commit --approval "$TAKE/approval.json"
```

## 지도와 감사 기준

녹화 전에 별도 실행에서 M1 전체를 재현하고 그 결과를 지도에 연결한다. 지도는 이 파일을 재생한다. 촬영용 터미널은 일부 단계만 보여 주므로 이 감사 루트의 비교 대상은 같은 seed, 실행 ID, 요청 순서와 본문을 사용한 M1 전체 재현이다.

```sh
REF=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$REF" --seed 42 --run-id m1 --json
"$PY" -m mesh.verify_audit "$REF" --expect "$REF/mesh-run.json"
GATEWAY_MESH_STATE="$REF/mesh-run.json" "$PY" web/chat/server.py
```

실행 결과는 18단계, 감사 교차 연결 14건, 시크릿 노출 0건이다. `steps_ok`, `chains_ok`, `meeting_confirmed`는 모두 `true`다.

| 노드 | 감사 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 9 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| gateway | 30 | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | 7 | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | 7 | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

비서 응답 문구는 달라질 수 있고 판정과 감사 루트는 같다.
