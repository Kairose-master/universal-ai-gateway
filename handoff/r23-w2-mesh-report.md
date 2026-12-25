# r23-w2: mesh 메시징을 빌더 gw.* 도구로 노출

작업 브랜치 `r23-w2-mesh`, 기준 `c2876837`. `gateway/` 아래 파일은 바꾸지 않았다(`git diff --stat origin/main -- gateway/` 빈 출력).

## 커밋

| 커밋 | 내용 |
| --- | --- |
| `453f66b7` | 보고서 초안 |
| `6a2cd67c` | `deploy/mesh_tools.py` 추가 |
| `e2671d20` | `deploy/builder_app.py`에 `BUILDER_MESH_MESSAGING`, `deploy/tests/test_demo_tools.py` 목록 기대값 |
| `0738e1bd` | `deploy/tests/test_mesh_tools.py`, `security/properties.md` LIVE-P762~P765 |
| `09fe5c61` | `scripts/builder_mcp_smoke.py`, `deploy/BUILDER.md`, `docs/builder.md` |

## 바꾼 파일

- `deploy/mesh_tools.py`(새 파일)
  - `MeshMessaging(data_dir)`: 프로세스 안 `GatewayNode` 하나. 위상은 `assistant-A/B/C`(주인 `owner-A/B/C`), `gateway`, `viewer`. 노드 토큰, 서명 키, 비서 Intent 키, 행위자 토큰은 생성 시 `new_keypair()`·`secrets`로 만들고 메모리에만 둔다. 행위자 토큰은 다이제스트만 위상에 남긴다. 응답·로그에 키 값을 싣지 않는다.
  - 판정은 `GatewayNode.message_send`, `message_inbox`, `message_ack`를 그대로 부른다. `MeshNode.dispatch`와 같이 `node.lock` 안에서 부르고 `Denied`는 `node.deny`로 감사 거부를 남긴다.
  - Intent는 `mesh.assistant.message_send_request`, `message_ack_request`로 만들고 그 비서의 Intent 키로 서명한다. 호출자가 고르는 값은 `intent_id`뿐이고 없으면 `mt-` + 무작위 16자를 쓴다.
  - 호출자 대응: `owner-X` → `assistant-X`. 그 밖의 행위자는 `builder:<행위자>`로 보내 노드가 403 `not_assistant`를 낸다. 감사 레코드의 행위자도 이 이름이다.
  - taint 연결: 호출 직전에 노드 `taint[주인]`을 `join(노드 taint, mesh_label(Gateway.taint(actor).label))`로 올린다. `gateway.labels`에 mesh 변환 함수가 없어 `mesh_label`(기밀 등급·무결성만 옮김)을 두었다. 두 쪽 모두 `gateway.labels.Label`을 쓴다. 올린 값은 `GatewayNode._save()`로 상태 파일에 쓴다.
  - 시드 메시지 3건(`demo-b-to-a`, `demo-a-to-b`, `demo-a-to-c`, 스레드 `demo`)을 생성 직후 같은 send 경로로 보낸다.
  - `MESH_TOOLS`, `MESH_TOOL_NAMES`, `messaging_for`, `attach(app, gateway, resolver=None)`.
  - `messaging_for(x)`: `x.extras`가 dict류이면 `extras["mesh_messaging"]`에, 아니면 `WeakKeyDictionary[x]`에 하나 둔다. 데이터 디렉터리는 `TemporaryDirectory(prefix="builder-mesh-")`(0700)이고 상태·감사 파일은 0600이다.
  - `resolver(ctx, token)` 결과는 게이트웨이, `.gateway`·`.extras`를 가진 묶음, `(게이트웨이, 묶음)` 튜플 중 하나로 받는다. awaitable이면 기다린다. 세션 격리 모듈이 아직 없어 이 모양은 추정이다. 통합 때 맞춰야 할 수 있다.
  - 신원은 서버에 고정된 토큰을 `gateway.authenticate(token)`으로 확인해서만 얻는다. 인자에 `actor` 같은 키를 넣으면 `additionalProperties: false`로 `invalid_tool_input`이다.
- `deploy/builder_app.py`: mcp 분기에 `resolver = None`, `BUILDER_MESH_MESSAGING`(미설정·`1` 켬, `0` 끔, 그 밖의 값 기동 거부), 별칭 `names`에 `MESH_TOOL_NAMES` 추가, 분기 끝(시연 도구 `attach` 뒤)에 `attach_mesh(app, gateway, resolver)`. 시연 도구를 같이 켜면 목록은 공식 13 → 시연 6 → 메시징 3 순이다.
- `deploy/tests/test_demo_tools.py`: 기본 목록 `[공식 13, 메시징 3]`, `BUILDER_MESH_MESSAGING=0`에서 공식 13개. 시연 켬 목록은 `[공식, 시연, 메시징]`, 메시징 끔에서 `[공식, 시연]`. 픽스처가 `BUILDER_MESH_MESSAGING`을 지운다.
- `deploy/tests/test_mesh_tools.py`(새 파일): LIVE-P762~P765.
- `security/properties.md`: "빌더 mesh 메시징 도구" 표에 LIVE-P762~P765.
- `scripts/builder_mcp_smoke.py`: `call_mcp`에 선택 인자 `expect`를 두고 `main`만 넘긴다. 목록이 공식 13개 + 메시징 3개(별칭 포함)와 정확히 같지 않으면 실패한다. 출력 행은 `tools`(공식 도구 수 13), `mesh_tools`(3), `listed`(16), `dotted`(공식 도구 중 점 이름 수)다. `builder_run_mimic`의 `call_mcp` 호출은 바뀌지 않는다.
- `deploy/BUILDER.md`: 환경 변수 표에 `BUILDER_MESH_MESSAGING` 행, "메시징 도구" 절(도구 3개 표). 시연 도구 절의 "기존 mcp 표면과 같다" 문장을 시연 도구 기준으로 고쳤다.
- `docs/builder.md`: 환경변수 표에 `BUILDER_MESH_MESSAGING` 행, 별칭 문단에 메시징 도구 3개. `gateway/scripts/builder_preflight.py`가 이 표를 대조한다(결과 ok).

`deploy/endpoint_check.py`, `deploy/smoke_local.py`는 도구 목록·개수를 보지 않아 고치지 않았다.

## 시험

PYTHONPATH는 `$PWD/gateway:$PWD`, `PY=/workspace/kakao-gateway/gateway/.venv/bin/python`, 워크트리 루트에서 `-o addopts= -p no:cacheprovider`. 이 venv에는 `pytest-xdist`가 없어 모두 직렬로 돌렸다.

| 대상 | 결과 |
| --- | --- |
| `deploy/tests/test_mesh_tools.py` | 4 passed |
| `deploy/tests` 전체 | 145 passed, 6 failed (76초) |
| `mesh/tests` 전체 | 191 passed, 4 failed, 4 xfailed (234초) |
| `gateway/tests/test_builder_mcp_smoke.py`, `test_builder_tool_lint.py`, `test_scripts_help.py`, `test_builder_preflight.py`, `test_deploy_smoke_workflow.py` | 43 passed, 1 skipped |
| 빌더를 쓰는 `gateway/tests` 8개 파일(c1·h1·h4·h5·s2·s3 속성, plaza_ui_e2e, live_review2) | 138 passed |
| `gateway/tests/test_properties_nodes_exist.py`, `test_design_docs_property_refs.py`, `test_docs_property_ids_defined.py` | 144 passed |
| `gateway/tests/test_env_vars_doc_complete.py`, `test_doc_command_check.py`, `test_builder_docs_ports.py` | 41 passed, 2 xfailed |

실패 내역:

- 이번 변경 때문: `deploy/tests/test_dockerfile_copy_imports.py::test_dockerfile_copy_imports`. Dockerfile COPY에 `deploy/mesh_tools.py`와 `mesh/`가 없다. 통합 단계 COPY 수정 몫이다.
- 기준 `c2876837`에서도 같은 실패(임시 워크트리로 확인):
  - `deploy/tests/test_gateway_dependency_pins.py`: venv 패키지 판과 핀이 다르다(httpx2 2.17.0 대 2.18.0 등).
  - `deploy/tests/test_smoke_local.py` 2건, `test_smoke_local_json.py`, `test_smoke_only.py`: `smoke_local`이 PYTHONPATH 없는 환경으로 빌더를 띄우는데 이 venv에는 `gateway`가 설치돼 있지 않아 `adapters` import가 실패한다. 하위 프로세스에 PYTHONPATH만 더해 `smoke_local --json`을 돌리면 기준·변경 모두 통과(5/5)했다.
  - `mesh/tests/test_owner_cli_errors.py` 4건: 같은 원인(하위 프로세스의 `gateway.jcs` import 실패).

taint 연결 확인: `gw.calendar.read`(owner-A, s1) 뒤 빌더 taint가 L3_PRIVATE이 되고, 도구 send·첫 ack가 403 `no_write_down`이다(P763·P764). `run_tool`의 taint 연결을 임시로 끄면 P763·P764가 실패하는 것도 확인하고 되돌렸다.

P762의 노드 HTTP 대조는 같은 위상의 두 번째 `MeshMessaging` 노드를 `make_server`(127.0.0.1, 임의 포트)로 띄워 같은 서명 요청을 `mesh.common.call`로 보낸 판정 목록과 비교한다. 시험 토큰은 `secrets.token_urlsafe(32)`로 만든다.

## 이미지에 넣어야 하는 파일

`deploy/mesh_tools.py`를 import할 때 실제로 불리는 저장소 파일(`sys.modules` 추적):

- `deploy/mesh_tools.py`
- `mesh/__init__.py`
- `mesh/assistant.py`, `mesh/certissue.py`(assistant가 import), `mesh/common.py`, `mesh/gateway_node.py`, `mesh/meetup.py`, `mesh/messaging.py`
- `mesh/rules/__init__.py`와 그 디렉터리의 규칙 파일 전부(`mesh/common.py`가 import 시 `mesh.rules`를 모은다): `care_status.py`, `deal_offer.py`, `meeting_decision.py`, `meeting_reply.py`, `meetup_propose.py`, `plaza_profile.py`, `slot_availability.py`, `team_status.py`, `work_handoff.py`

외부 패키지는 `cryptography`(이미 `deploy/requirements.lock`에 50.0.2)다. 기본값이 켬이라 COPY를 맞추기 전 이미지는 mcp 표면 기동이 `ModuleNotFoundError`로 실패한다. 그 사이에 이미지를 쓰려면 `BUILDER_MESH_MESSAGING=0`을 준다.

## 남은 문제

- `gateway/tests/test_builder_mcp_smoke.py:71-72`는 `tools == 13`, `dotted == 13`을 고정한다. `gateway/`를 바꿀 수 없어 스모크 출력의 `tools`를 공식 도구 수로 두고 전체 수는 `listed`로 따로 냈다. 행 이름 뜻이 "목록 전체 수"에서 "공식 도구 수"로 바뀌었다.
- 세션 격리 모듈의 `resolver` 반환 모양을 모른 채 맞췄다. 통합 때 `_split`(`deploy/mesh_tools.py`)이 그 모양을 받는지 확인해야 한다.
- 노드 taint 올리기에 `GatewayNode._save()`(비공개 메서드)를 쓴다. 감사 레코드는 남기지 않는다. 노드의 `/v1/taint` 경로는 서명된 노드 보고와 다른 체인의 `peer_record_hash`를 요구해서 `verify_audit` 대조가 깨지므로 쓰지 않았다.
- 인스턴스는 게이트웨이(또는 세션 묶음)마다 하나이고 프로세스 메모리에만 있다. 프로세스가 다시 뜨면 키·메시지가 새로 만들어진다.
