# Universal AI Gateway (범용 AI 게이트웨이)

2026 비 마이 에이전트 공모전 출품작 ‘범용 AI 게이트웨이’다. 사용자가 쓰는 비서형 AI(HQ AI)의 기억 관리와 결제·메시지·브라우저 호출에 정책을 적용한다.

시작은 [심사위원 실행 안내서](gateway/docs/judge-runbook.md)를 본다. 제품 설명과 용어는 [docs/README.md](docs/README.md), [docs/glossary.md](docs/glossary.md)에 있다. 에이전트 메시징 아키텍처 위키와의 개념–구현 대조표와 수신 메시지 연계 제안은 [docs/agent-messaging-link.md](docs/agent-messaging-link.md)에 정리했다.

공식 시나리오 S1·S2·S3를 seed 42로 다시 계산하려면 저장소 루트에서 아래를 실행한다. 게이트웨이 기동은 `DEMO_MODE`가 `0` 또는 `1`일 때만 이어진다. 공식 시나리오 재현 스크립트는 `DEMO_MODE=1`을 요구한다. `GATEWAY_CONNECTION_TOKEN`은 `{`로 시작하는 토큰 표 JSON 객체 문자열이거나 그 객체를 담은 파일 경로이고, 없는 경로는 거부된다. 토큰 표에는 `owner-A`, `owner-B`, `owner-C`, `orchestrator`마다 서로 다른 비어 있지 않은 토큰이 필요하다. 아래 예시는 임시 디렉터리에 토큰 표를 만들어 파일 경로를 넘긴다.

Python 3.11 이상(`venv` 포함), Bash, `tar`, `mktemp`, `seq`가 필요하다. 초기 설치와 재현 스크립트 안의 별도 설치에는 패키지 인덱스 또는 로컬 패키지 미러가 필요하다.

`scripts/ci_gate.sh`로 게이트를 돌리려면 아래를 더 설치한다.

- `pytest-xdist`: 아래 설치 명령이 같은 가상환경에 고정 버전을 설치한다. 없으면 pytest 단계가 직렬로 돌고 `tests/test_doc_commands_dryrun.py`의 `freeze-property-references`가 `xdist.plugin`을 가져오지 못해 실패한다.
- gitleaks 8.28.0: `.github/workflows/gate.yml`의 `GITLEAKS_VERSION`·`GITLEAKS_SHA256`과 같은 릴리스 바이너리를 `PATH`에 둔다. 없으면 gitleaks 단계가 `gitleaks missing`으로 실패한다.
- `git`과 전체 이력 복제: gitleaks 이력 검사, p23, rerecord, diffcheck 단계가 `git`을 부른다. 얕은 복제에서는 이력 검사 비고에 `shallow`가 붙는다.
- `flock`(util-linux): 변이 단계(`mutants`)에 필요하고 `GATE_MUTANTS_LOCK`도 지정해야 한다. `--skip-mutants`로 그 단계를 건너뛸 수 있다.

```bash
python3 -m venv gateway/.venv
source gateway/.venv/bin/activate
export PIP_CONSTRAINT="$PWD/constraints-gateway.txt"
python -m pip install pip==25.1.1
python -m pip install -e './gateway[dev]' pytest-xdist
JUDGE_DIR="$(mktemp -d)"
python gateway/scripts/judge_setup.py --out "$JUDGE_DIR"
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash gateway/scripts/repro_10x.sh
```

기대한 결과는 계획 18절의 v3 `audit_root`와 같고, 마지막 줄은 `REPRO PASS`로 시작한다. 전체 값은 실행 안내서와 `docs/README.md`에 있다.

## 확장 기능

공용 L1 서버와 주인별 개인 L3 서버가 별도 프로세스로 실행된다. 공용 항목은 저자, 버전, 이전 항목 해시를 기록한다. 원저자가 철회하면 공용 읽기에서 빠지고 변경 이력과 감사 기록에 남는다.

mesh MCP 어댑터는 Claude Code와 Codex에 등록할 수 있다. [메모리 실행 안내](mesh/README.md)에 연결 절차가 있다. M3~M9는 회의 결정, 공용 기록 보호, 업무 인수인계, 거래 가격 협의, 돌봄 일정, 팀 공지, 광장과 모임 제안을 시연한다. 비서 간 메시지는 mesh 게이트웨이 노드(:9100)의 서명된 Intent로 수신 비서에게 전달되고, ack 감사 레코드의 `peer_record_hash`는 send 감사 레코드 해시다. B3는 공동 구매의 레인 서명과 T2 승인을 결제에 결속한다. x402 경로는 테스트넷 명칭과 모의 네트워크만 허용하며, B3는 루프백에서 모의 결제를 실행한다.

[구현 현황과 한계](proposal/02_impl_status.md)와 [확장 런 대조표](proposal/03_scenario_matrix.md#확장-시나리오-런)에 실행 근거를 정리했다.

## 시나리오 런 명령

저장소 루트에서 `gateway` 의존성이 설치된 가상환경을 활성화하고 아래를 실행한다. 감사 루트 대조는 하위 프로세스의 작업 디렉터리를 바꾸므로 모듈 경로를 절대 경로로 지정한다.

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
D=$(mktemp -d)
```

M3~M9의 기본 시드는 42다. 런 결과는 지정한 디렉터리의 `mesh-run-<런 ID>.json`에 저장한다.

| 런 | 명령(저장소 루트 기준) | 기대 결과 | 모의 여부 |
| --- | --- | --- | --- |
| M3 회의 결정 | `python -m mesh.scenarios.a2_decision --dir "$D/m3"` | 회의 결정과 거절 경로를 기록한다. | 시연 데이터·로컬 노드 |
| M4 공용 기록 보호 | `python -m mesh.scenarios.a4_protect --dir "$D/m4"` | 철회한 항목이 공용 읽기에서 빠진다. | 시연 데이터·로컬 노드 |
| M5 업무 인수인계 | `python -m mesh.scenarios.b1_handoff --dir "$D/m5"` | 승인된 인수인계 내용을 기록한다. | 시연 데이터·로컬 노드 |
| M6 거래 가격 협의 | `python -m mesh.scenarios.b2_deal --dir "$D/m6"` | 가격 제안과 협의 결과를 기록한다. | 시연 데이터·로컬 노드 |
| M7 돌봄 일정 | `python -m mesh.scenarios.b4_care --dir "$D/m7"` | 돌봄 가능 시간을 공용에 게시한다. | 시연 데이터·로컬 노드 |
| M8 팀 공지 | `python -m mesh.scenarios.b5_notice --dir "$D/m8"` | 모의 메신저 발송을 기록한다. | 모의 메신저 |
| M8 팀 공지(B5 카카오) | `python -m mesh.scenarios.b5_notice --dir "$D/m8-kakao" --channel mock-kakao` | 모의 카카오 호출 한 건을 기록한다. | 모의 카카오 |
| M9 광장 | `python -m mesh.scenarios.m9_plaza --dir "$D/m9"` | 관심 항목 세 개를 게시하고 A·B·C 전원 서명으로 모임 제안을 기록한다. 서명이 빠진 요청은 거부한다. | 시연 데이터·로컬 노드 |
| M9 주인 2명 | `python -m mesh.scenarios.m9_plaza --dir "$D/m9-2owner" --owners 2 --run-id m9-2owner` | 관심 항목 두 개를 게시하고 A·B 전원 서명으로 모임 제안을 기록한다. B의 서명이 빠진 요청은 `missing_owner_signature`로 거부한다. | 시연 데이터·로컬 노드 |
| M10 메시지 | `python -m mesh.scenarios.m10_message --dir "$D/m10"` | A→B 메시지 한 건을 배달하고 재전송은 duplicate, 서명 없이 바꾼 인자는 거부한다. B의 ack가 A의 outbox에 보인다. L3를 읽은 A의 발신은 no_write_down이다. | 시연 데이터·로컬 노드 |
| owner-C 묶음 | `python -m mesh.launch init --out "$D/owner-c" --owner-c` | `machine-C`와 `owner-C`를 만들고 `topology.json`에 private-C를 기록한다. | 로컬 실행용 구성 |
| B3 x402 v2 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 2 --x402-network mock:test --json > "$D/b3-x402.json"` | 전원 서명과 T2 승인 뒤 모의 검증·정산을 한 번씩 기록한다. | 루프백 모의 결제 |
| B3 x402 v1 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json > "$D/b3-x402-v1.json"` | 저장 JSON의 `pass`가 true이고 `x402`의 `verify`·`settle`·`headers_built`가 각각 1이며 `plan.payee`가 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이면 완료다. | 루프백 모의 결제 |
| 메모리 지도 M3~M8 | `python web/mesh/server.py --run m3` | `http://127.0.0.1:8767/`에 M3 기록을 표시한다. `m3`부터 `m8`까지 선택할 수 있다. | 저장 기록 재생 |
| 메모리 지도 M9 | `python web/mesh/server.py --state "$D/m9/mesh-run-m9.json"` | 같은 주소에 M9 실행 기록을 표시한다. | 저장 기록 재생 |
| x402 화면 | `python web/x402view/server.py --result "$D/b3-x402.json"` | `http://127.0.0.1:8768/`에 B3 x402 v2의 서명·승인·결제 순서를 표시한다. | 저장 기록 재생 |
| 빌더 MCP 점검 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp` | 상태 응답, 인증 거부와 경로·Host 경계를 검사하고 `"ok":true`를 출력한다. | 기동한 빌더에 HTTP 요청 |
| 빌더 데모 점검 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo` | S1 실행, 상태 응답과 경로·Host 경계를 검사하고 `"ok":true`를 출력한다. | 기동한 빌더에 고정 데모 요청 |
| 감사 루트 대조 | `python scripts/ci_scenario_roots.py` | M3~M10, M8-kakao, M9-2owner, B3, B3-x402, B3-x402-v1, B3-x402-sepolia를 각각 두 번 실행해 두 결과와 핀을 대조하고 런마다 `감사 루트 일치`를 출력한다. | 시드 42 재현 |

B3 x402의 기본 조합은 v2와 `mock:test`다. v2에는 `eip155:84532`도 지정할 수 있고, v1에는 `eip155:84532`를 지정한다.

지도 명령은 같은 포트를 쓰므로 앞서 띄운 지도를 종료한 뒤 다음 명령을 실행한다. 빌더 점검 전에 대상 표면을 기동한다. 배포 주소가 다르면 `--base`에 그 주소를 지정한다. 기동 설정은 [빌더 배포 안내](deploy/BUILDER.md)에 있다.

배포 당일에는 [빌더 배포 엔드포인트 점검 절차](docs/builder-endpoint-runbook.md)를 따른다.

## 이 저장소에 대하여

이 저장소는 2026 비 마이 에이전트 공모전에 낸 출품작 ‘범용 AI 게이트웨이’의 제출 시점 코드를 이력 없이 한 커밋으로 옮긴 공개본이다. 카카오와 제휴하거나 카카오가 보증하는 프로젝트가 아니다. 저장소 안의 일부 이름(`kakao-gateway`, 모의 카카오 채널 등)은 공모전 당시 이름을 그대로 둔 것이다.

제3자 화면이 포함된 비교 캡처는 공개본에서 제외했다. 비교 대상과 파일명은 [UI 비교 목록](media/ui-compare/README.md)에 남겼다.

## 라이선스

코드는 [MIT 라이선스](LICENSE)로 배포한다. 함께 들어 있는 글꼴(Pretendard, JetBrains Mono)은 SIL Open Font License 1.1을 따르며, 자세한 내용은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있다.
