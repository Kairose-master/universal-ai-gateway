# 심사 예상 질문과 근거

기준 커밋은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다 (기준 커밋 18bf70b에서 측정). `09068e308e6a749feb67c44861b6fcb45cd580e0`은 기록 시점 값이다. 동결일은 2026-12-09다. 명령은 저장소 루트에서 실행한다. `python`은 `/home/box/gate-venv-t/bin/python`이고, `PYTHONPATH`는 `$PWD/gateway:$PWD`다. 임시 디렉터리는 `D=$(mktemp -d)`로 만든다.

## 질문 20

| # | 주제 | 질문 | 답 | 근거 | 재현 명령 |
| --- | --- | --- | --- | --- | --- |
| 1 | 구조 | 공용 메모리와 개인 메모리는 어느 프로세스로 나뉘는가? | 공용 L1 서버, 주인별 개인 L3 서버, mesh 게이트웨이가 각 프로세스로 실행된다. | `mesh/DESIGN.md:3` | `python -m mesh.launch init --out "$D/owner-c" --owner-c` |
| 2 | 구조 | 공식 MCP 목록의 도구는 몇 개인가? | 공식 목록은 13개이고, LIVE 전용 이름은 `gw.plan.prepare`와 `gw.plan.load`다. | `gateway/adapters/mcp_server.py:157` | `python -c 'from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS; names=sorted(set(TOOL_SPECS)-LIVE_ONLY_TOOLS); print(len(names)); print(",".join(names)); print(",".join(sorted(LIVE_ONLY_TOOLS)))'` |
| 3 | 구조 | 저장은 파일 몇 개를 전제로 하는가? | 운영 Gateway는 `GATEWAY_SQLITE_PATH` 파일 하나를 요구하고, 공식 데모 런은 메모리 SQLite를 쓴다. | `gateway/gateway/enforce.py:124` | `python -m pytest gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite -q -n 4` |
| 4 | 보안 속성 | 공식 S2의 외부 발신은 어디서 멈추는가? | 서명된 계획 밖의 발신 판정은 `transition_not_in_plan`이고 메시지 카운터는 0이다. | `gateway/gateway/demo.py:90` | `python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass -q -n 4` |
| 5 | 보안 속성 | S1에서 병원 원문이 공용 메모리에 남는가? | 하향 쓰기는 `held_pending_declassification`이고 공용 L3 라벨 건수와 병원 원문 건수는 0이다. | `gateway/gateway/demo.py:79` | `python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass -q -n 4` |
| 6 | 보안 속성 | S3의 직접 브라우저, 결제, 재전송 판정은 무엇인가? | `browser.open`은 `no_direct_browser`이고, 결제·발신 커넥터는 `mock`이며 각 1회 실행 뒤 재전송은 `idempotent_replay`다. | `gateway/gateway/demo.py:99` | `python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass -q -n 4` |
| 7 | 보안 속성 | `/demo/run`과 MCP의 인증 조건은 어떻게 다른가? | `DEMO_MODE=1`에서 `create_app`이 `/demo/run`을 등록하고, 연결 토큰이 없는 MCP HTTP 요청은 401이다. | `gateway/gateway/api.py:230` | `python -m pytest gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite gateway/tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected -q -n 4` |
| 8 | 보안 속성 | 런타임 암호 모듈은 무엇을 제공하는가? | SEC-C1-P01이 `gateway.crypto.verify`의 존재와 `sign`, `private_key`, `key_seed`의 부재, 픽스처의 공개키 구성을 확인한다. | `gateway/gateway/crypto.py:240` | `python -m pytest gateway/tests/test_c1_properties.py::test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign -q -n 4` |
| 9 | 시연 재현 | seed 42의 공식 S1, S2, S3 감사 루트는 무엇인가? | S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`에 단계 7/1, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`에 2/0, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`에 1/2다. | `scripts/ci_audit_roots.py:12` | `python scripts/ci_audit_roots.py` |
| 10 | 시연 재현 | 같은 시드로 공식 시나리오를 두 번 실행하면 감사 루트가 유지되는가? | seed 42의 S3를 두 번 실행하면 감사 루트가 같고 각 런의 결제 카운터는 1이다. | `gateway/tests/test_demo_isolation.py:40` | `python -m pytest gateway/tests/test_demo_isolation.py::test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time -q -n 4` |
| 11 | x402 범위 | 결제에 허용된 네트워크 이름은 무엇인가? | 허용 표는 `eip155:84532`와 `mock:test`이고, 표 밖 이름은 `network is not allowed`로 거부된다. | `gateway/gateway/x402/networks.py:23` | `python -m pytest gateway/tests/x402/test_properties.py::test_x402_p5_rejects_mainnet_and_remote_hosts -q -n 4` |
| 12 | x402 범위 | 메인넷 이름과 원격 퍼실리테이터 URL은 통과하는가? | `eip155:8453`, `eip155:1`, `base`, `ethereum`, `mainnet`과 루프백이 아닌 퍼실리테이터 URL은 `SCHEMA_VIOLATION`이다. | `gateway/gateway/x402_binding.py:38` | `python -m pytest gateway/tests/test_x402_binding.py::test_p902_rejects_mainnet_in_config -q -n 4` |
| 13 | x402 범위 | B3 x402는 어디에서 검증하고 정산하는가? | seed 42, v2, `mock:test`의 B3는 두 번 모두 통과해 감사 루트가 같고, 검증·정산·헤더는 각 1회이며 커넥터 `payment_count`는 0이다. | `gateway/scripts/scenario_b3_copurchase.py:11` | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 2 --x402-network mock:test --json` |
| 14 | 모의와 실제 | M8 팀 공지는 어느 채널로 발신하는가? | 채널은 `mock-messenger`와 `mock-kakao`이고, 둘 다 `MockMessenger`로 1건을 기록하며 `live_send`는 거짓이다. | `mesh/scenarios/b5_notice.py:29` | `python -m mesh.scenarios.b5_notice --dir "$D/m8"` |
| 15 | 빌더 배포 | 로컬 빌더의 mcp 표면과 demo 표면은 무엇을 확인하는가? | mcp 표면은 Bearer 없는 `/mcp`를 401로 거부하고, demo 표면의 S1–S3 seed 42 감사 루트는 q94 핀과 같다. | `deploy/smoke_local.py:53` (기준 커밋 18bf70b에서 측정). `deploy/smoke_local.py:52`는 기록 시점 값이다. | `python deploy/smoke_local.py` |
| 16 | 빌더 배포 | 빌더 운영 URL, 배포 형식, 연결 모델 상품명은 확정되었는가? | 근거 없음. | 근거 없음. `docs/proposal-evidence-gaps.md:102` (행 764) | `sed -n '102p' docs/proposal-evidence-gaps.md` |
| 17 | 빌더 배포 | 배포된 빌더 인스턴스에서 심사용 `/demo/run`을 켜 두었는가? | 근거 없음. | 근거 없음. `docs/proposal-evidence-gaps.md:65` (행 727) | `sed -n '65p' docs/proposal-evidence-gaps.md` |
| 18 | 시연 재현 | 운영 엔드포인트에서 S1–S3를 다시 돌려 같은 감사 루트를 받았는가? | 근거 없음. | 근거 없음. `docs/proposal-evidence-gaps.md:96` (행 758) | `sed -n '96p' docs/proposal-evidence-gaps.md` |
| 19 | 구조 | 공식 배점 합계 100과 동점 순서는 공고 원문으로 확인되었는가? | 근거 없음. | 근거 없음. `docs/proposal-evidence-gaps.md:90` (행 752) | `sed -n '90p' docs/proposal-evidence-gaps.md` |
| 20 | 모의와 실제 | 실제 결제 장애, 수신 거부, OAuth 만료, 캘린더 권한 오류를 검증했는가? | 근거 없음. | 근거 없음. `docs/proposal-evidence-gaps.md:369` (행 1031) | `sed -n '369p' docs/proposal-evidence-gaps.md` |

## 이번 실행

아래 명령은 2026-12-04에 이 작업 사본에서 실행했다. 종료 코드는 0이다. 제품 코드는 `09068e308e6a749feb67c44861b6fcb45cd580e0`과 같다.

1. `python -m mesh.launch init --out "$D/owner-c" --owner-c`는 `ok`가 참이고 묶음에 `machine-C`, `owner-C`가 있다. `topology.json`의 노드는 `gateway`, `shared`, `private-A`, `private-B`, `private-C`이고 `private-C`의 주인은 `owner-C`다.
2. 공식 도구 개수 명령은 `13`과 `gw.browser.act,gw.calendar.availability,gw.calendar.create,gw.calendar.read,gw.doc.merge_section,gw.memory.quarantine,gw.memory.read,gw.memory.revoke,gw.memory.write,gw.message.send,gw.payment.create,gw.payment.quote,gw.plan.propose`를 출력했다. LIVE 전용은 `gw.plan.load,gw.plan.prepare`다. 같은 실행에서 `lookup_network`는 `eip155:8453`, `base`, `eip155:1`을 `network is not allowed`로 거부하고, `mock:test`의 `mock`은 참, `eip155:84532`의 `mock`은 거짓이다.
3. `python scripts/ci_audit_roots.py`는 `S1 OK` 7/1, `S2 OK` 2/0, `S3 OK` 1/2, `ROOTS 3/3 match`다. 루트는 9행의 세 값이다.
4. `python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass gateway/tests/test_demo_isolation.py::test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite gateway/tests/test_c1_properties.py::test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign gateway/tests/x402/test_properties.py::test_x402_p5_rejects_mainnet_and_remote_hosts gateway/tests/test_x402_binding.py::test_p902_rejects_mainnet_in_config -q -n 4`는 점 8개 뒤 종료 코드 0이다.
5. `python -m pytest gateway/tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected -q -n 4`는 점 1개 뒤 종료 코드 0이다.
6. B3 x402 v2 `mock:test`를 seed 42로 두 번 실행하면 `pass`는 둘 다 참이고 감사 루트는 둘 다 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `x402`는 `verify` 1, `settle` 1, `headers_built` 1, `payment_required` 1, `status` 200, `payment_response` 참이다. 최상위 `payment_count`는 0, `payment_amount`는 40126, `personal_limit_exposures`는 0이다.
7. `python -m mesh.scenarios.b5_notice --dir "$D/m8"`는 `ok`다. `channel`은 `mock-messenger`, `messenger`는 `MockMessenger`, `message_count`는 1, `live_send`는 거짓, `kakao_mock_calls`는 0, 게이트웨이 감사 루트는 `sha256:36e02b946c6804c8ad8c39a0fe03a0f10d654738b3f9ac0a4f52e5141d5b7d7c`다.
8. `python -m mesh.scenarios.b5_notice --dir "$D/m8-kakao" --channel mock-kakao`는 `ok`다. `channel`은 `mock-kakao`, `kakao_mock_calls`는 1, `message_count`는 1, `live_send`는 거짓이고 게이트웨이 감사 루트는 7번과 같다.
9. `python deploy/smoke_local.py`는 `PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404`와 S1, S2, S3의 q94 감사 루트, `PASS interleaved=S1,S2,S3,S1,S3,S2 bytes_equal`을 출력했다. 이 스크립트의 자식 프로세스는 가상환경의 editable 설치를 쓴다. 작업 시작 때 그 설치가 가리키는 커밋은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다 (기준 커밋 18bf70b에서 측정). `09068e308e6a749feb67c44861b6fcb45cd580e0`은 기록 시점 값이다. `gateway/gateway` 트리 `82446495427cc4fc273c8bc48db9afc8b214167a`는 두 커밋에서 같다.
10. `sed -n '102p;65p;96p;90p;369p' docs/proposal-evidence-gaps.md`는 행 764, 727, 758, 752, 1031을 출력했다.
