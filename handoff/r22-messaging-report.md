# r22 에이전트 메시징 최종 보고

브랜치 `feat/r22-messaging`, 기준 `feat/r21-multihost` e9bd3353(PR #8 병합 커밋). 설계는 `handoff/r22-messaging-design.md`다.

## 빈 곳과 강화 항목

기존에는 비서 A가 비서 B에게 내용을 전하려면 공용 메모리 쓰기나 모임 제안을 거쳐야 했다. 수신자 지정, 수신 확인, 재시도 안전성, 수신 쪽 등급 전파가 없었다. 아래 다섯 항목을 mesh 게이트웨이 노드(:9100)에 넣었다.

| # | 항목 | 이유 | 속성 |
| --- | --- | --- | --- |
| 1 | 서명된 비서 간 메시지 `POST /v1/message/send` | 수신자·본문이 주인 Ed25519 Intent(`mesh.message.send`)에 묶인다. 거부 감사에는 본문 대신 `content_hash`만 남는다. | LIVE-P750 |
| 2 | 멱등 재전송과 `intent_id` 재사용 방지 | 같은 요청 재시도는 200 `duplicate`(배달 1건), 다른 인자나 다른 경로가 쓴 `intent_id`는 409 `replay`. 재시작 뒤에도 유지한다. | LIVE-P751 |
| 3 | 등급·taint 전파 | L3를 읽은 주인의 발신은 `no_write_down`. 받은편지함을 읽으면 수신 주인 taint에 메시지 라벨을 join한다(LOW 무결성 전파). | LIVE-P752, LIVE-P753 |
| 4 | 수신 확인(`/v1/message/ack`)과 감사 연결 | ack 레코드의 `peer_record_hash`가 send 레코드를 가리키고, 보낸 비서는 outbox에서 영수증을 본다. 수신자가 아닌 행위자는 없는 메시지와 같은 404를 받는다. | LIVE-P754 |
| 5 | CLI, MCP 도구, M10 시나리오 | `mesh.assistant` 동작 4개, MCP 도구 4개, 시드 42 재현 런 `m10_message`(8단계). | LIVE-P755 |

## 구현 분담과 커밋

- 서버(Codex): `mesh/messaging.py`, `mesh/gateway_node.py`, `mesh/tests/test_message_props.py`.
- CLI·MCP·M10(Claude): `mesh/assistant.py`, `mesh/mcp_adapter.py`, `mesh/scenarios/m10_message.py`, `mesh/tests/test_scenario_m10.py`.
- 문서(Grok): `docs/ARCHITECTURE.md` 비서 간 메시지 절, `README.md`, `mesh/README.md`, `docs/builder.md`.
- 통합: `mesh/verify_audit.py`가 같은 체인 안 ack→send 연결을 받도록 고쳤다(허용 send, 같은 key·content_hash, 앞선 seq일 때만). `security/properties.md`에 LIVE-P750~P755를 등록했다. 시나리오 핀에 M10을 추가했다.

## 감사 루트 변경

기존 루트는 바뀌지 않았다(S1~S3, M3~M9, B3, B3-x402 계열 3/3·M9 일치). 메시지 라우트는 기존 라우트와 감사 레코드를 건드리지 않는다. `scripts/scenario_roots.json`에 새 런 M10 핀만 더했다.

| 노드 | M10 감사 루트(시드 42, 런 ID m10) |
| --- | --- |
| gateway(19건) | `sha256:20255cd1da5f6e80180e71d017c88d4db054a7a3abdadbc46b4eb5d276d82eec` |
| private-A(3건) | `sha256:f8ffada4b5596d00dd17e9569ee706d34aa826c33c4449b1b5cdb96df80ec01e` |
| shared, private-B | 0건(genesis) |

## 게이트

- `ci_gate.sh --skip-mutants`(GATE_JOBS=2) 최종 커밋에서 OVERALL PASS: pytest 1976 pass / 0 fail / 22 skip / 0 error, roots 3/3 일치(M9 일치), gitleaks history=0 tree=0(baseline 38, shallow), P23 `2ede608bbb1d51fb63faeb088d87e4b54e7eabd6`(기준과 같음), rerecord PASS, diffcheck clean.
- 첫 시도는 메모리 압박으로 시간 초과 22건이 났고, 원인별로 시나리오 핀·README 런 목록·핸드오프 색인·도움말 예외가 M10과 어긋난 것을 고쳤다. `gateway/` 트리를 바꾸는 시험 수정은 P23을 깨뜨려 되돌리고, `mesh/messaging.py`에 `--help`를 달아 해결했다. `gateway/` 아래 변경은 0이다.
- 변이 검사: 제품 코드(`gateway/gateway`, `gateway/adapters`) 변경이 없어 돌리지 않았다(변이 대상 규칙). 기준선 88/90 이상은 r21과 같은 코드라 유지된다.
- 스킵 22건: 첫 실행부터 같다. 브라우저 계열 시험이 이 박스에서 건너뛰어진 값이다.
- `final4.sh`(PY 지정, 커밋 85674775에서 시작): 기본 TMPDIR pytest 1958 pass / 0 fail, web 141, sdk 183, mesh 172(+3 xfail), web-mesh 44, ci_attacks 1362 pass(xfail 12), repro 7개 시나리오 10/10, roots 3/3, M9 루트 일치, P23 일치, gitleaks git·dir 0, `git diff --check` 0. 별도 TMPDIR 실행은 과부하로 9건이 실패했다. 이 중 핸드오프 색인 2건은 보고서 파일이 늘어 색인을 다시 만든 뒤(커밋 1debabfd) 통과했고, 나머지 6건(P506 5건, P602, P680)은 직렬 재실행에서 86 pass / 0 fail이었다.
- `deploy/tests/test_gateway_dependency_pins.py::test_live_p718`(final4의 deploy 단계)는 이 박스의 가상환경 설치본(`cryptography` 51.0.0, `fastapi` 0.165.0, `httpx2`·`httpcore2` 2.17.0 등)이 `constraints-gateway.txt` 핀(51.0.1, 0.165.1, 2.18.0)과 달라 실패한다. 이 브랜치는 `constraints-gateway.txt`와 `deploy/`를 건드리지 않았으므로 환경 차이다. 핀 버전을 설치한 새 가상환경에서 확인해야 한다.

## 남은 위험과 결정 사항

- 메시지는 mesh 게이트웨이 노드(:9100) 경로다. 빌더 엔드포인트(`deploy/builder_app.py`)의 `gw.*` 도구 13개에는 들어가지 않았으므로 빌더 재배포 없이는 심사 화면에 나타나지 않는다. 노출이 필요하면 별도 결정이다.
- MCP `message_inbox`는 위상에 `keys.intent`가 없어 `sig_ok`를 싣지 않는다. CLI는 싣는다.
- `handoff/freeze-status-r22.md`의 `mesh/README.md` 줄 인용 3곳을 새 줄 번호로 고쳤다.
- 사용자 결정: PR 병합, main fast-forward, 빌더 재배포, 보안검증 감사 요청.

## 보안 판정 반영

보안검증의 r22 판정(`handoff/security-verdict-r22.md`, 조건부 OK)에 따라 다음을 반영했다.

| 항목 | 처리 | 커밋 |
| --- | --- | --- |
| F-16(중간): L3 taint 수신 비서의 ack가 송신자 outbox의 `acked` 비트를 바꾼다 | 수정. `message_ack`가 상태를 바꾸기 전에 수신 주인 taint로 `write_reason(taint, L1)`을 검사하고, 막히면 403 `no_write_down`을 돌려준다. 이미 ack한 메시지의 재시도(`duplicate`, `already_acked`)는 이전 판정을 그대로 돌려준다. | 5906ce55 |
| F-17(정보): `peer_record_hash` 없는 허용 ack를 감사 검증이 받는다 | 수정. `mesh.verify_audit`가 이런 레코드를 오류로 낸다. | 5906ce55 |
| attacks26 시험 | 보안검증 시험 `mesh/tests/test_attacks26.py`를 넣었다. F-16·F-17 시험의 strict xfail을 떼어 일반 통과 시험으로 만들고 LIVE-P756·P757로 등록했다. F-18 시험은 strict xfail로 남겼고, 목록 검사(LIVE-P680)가 사유를 읽도록 마커에 사유를 직접 적었다. | 5ed66440, 6a0f0974, b807f8c1 |
| F-19(정보): Intent 키는 비서 번들에 있다 | 문구 수정. `handoff/r22-messaging-design.md`의 "수신 주인 Intent 서명"을 "수신 비서의 Intent 키로 서명한 Intent"로, `mesh/README.md`의 "주인 Intent·승인 서명 재검증"을 "비서 Intent 키 서명·승인 서명 재검증"으로, `security/properties.md` LIVE-P750의 "보내는 주인의 Intent 서명"을 "보내는 비서의 Intent 키로 서명한 Intent"로 바꿨다. `docs/ARCHITECTURE.md`, `docs/builder.md`, `README.md`에는 해당 표현이 없었다. | 5ed66440 |
| `mesh/tests/helpers.py` 끝 빈 줄 | 지웠다. r21 구간의 `7a83d32b`에서 생긴 줄이고, `git diff --check origin/main`이 이제 깨끗하다. | 5ed66440 |

이월 항목:

- F-18(낮음): 다른 주인 본문이 수신 쪽에서 무결성 HIGH로 들어온다. 시험은 strict xfail이다.
- F-20(정보): 거부 감사의 `content_hash`가 솔트 없는 sha256이다.
- F-21(정보): `intent_id`가 전역 이름공간이라 선점과 사용 여부 확인이 가능하다.

판정이 권한 이월 항목:

- r20/r21 미감사 범위: x402_binding과 x402/*, host_check, kakao_mock, shared_node 저자·철회, multihost, deploy/demo_tools·link_routes·plaza_mcp, web 서버 변경은 r19 이후 보안감사를 받지 않았다.
- 빌더 배포 점검: `BUILDER_LINK_ROUTES=1`일 때 `/link/*` 읽기 경로의 무인증, demo_tools·plaza 공유 상태 간섭, 베이스 이미지 digest·해시 고정 없음, 핀 환경 이미지 빌드 미재현. 배포 env 값, 토큰 강도, TLS 종단, 이미지 빌드와 P718 통과를 확인해야 한다.
- mesh 변이 미측정: mesh/는 변이 대상이 아니어서 메시징 코드는 변이로 잰 적이 없다.

`gateway/docs/live-regression-attacks.json`은 ci_attacks가 `source_commit`만 현재 HEAD로 다시 쓰는 부산물이다. 되돌렸고 커밋하지 않았다. `gateway/` 트리는 `2ede608b`로 그대로다.

### 게이트(보안 판정 반영 뒤)

- `ci_gate.sh --skip-mutants`(GATE_JOBS=1, 커밋 b807f8c1): 첫 실행은 pytest 1975 pass / 1 fail / 22 skip이었다. 실패한 `test_live_p642_output_omits_key`는 90초 시간 초과였고 단독 재실행에서 4 pass였다. 직렬 재실행은 OVERALL PASS다. pytest 1976 pass / 0 fail / 22 skip / 0 error, roots 3/3(M9 일치), gitleaks history=0 tree=0, P23 `2ede608b` 일치, rerecord·diffcheck PASS.
- 보고서 커밋 c1304e06은 b807f8c1에 handoff 문서만 더한다. `gateway/` 트리는 두 커밋 모두 `2ede608b`다. 게이트 설정의 gitleaks(config·baseline 지정)로 다시 재서 git 0, dir 0이다.
- `final4.sh`(PY 지정): pytest 기본 TMPDIR와 별도 TMPDIR 각각 1958 pass / 0 fail / 22 skip / 39 xfail, web 141, sdk 183, mesh 195(+4 xfail), web/mesh 44, ci_attacks(`--jobs 1`) 수집 1374 / 1362 pass / strict xfail 12 / exit 0, repro 7×10/10, roots 3/3, M9 일치, P23 일치, gitleaks git·dir 0, `git diff --check` 0. deploy 단계는 146 pass / 1 fail이고 실패는 `test_live_p718`이다. 박스 가상환경의 의존성 버전이 `constraints-gateway.txt` 핀과 달라서 나는 기존 환경 문제다.
- M9·M10: `scripts/ci_scenario_roots.py M9 M10`에서 둘 다 핀과 일치했다.
- 변이 검사: 제품 코드 변경이 없어 돌리지 않았다.
