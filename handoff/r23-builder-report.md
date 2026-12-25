> 진행: F-23 반영·시험 등록 완료, 보안검증 환경 게이트 재실행 완료(ci_gate 1976/22 PASS), final4 진행 중. 다음: final4 확정 → security-request-r23b.md 확정(전송 안 함).

# r23 빌더 배포 점검과 메시징 도구

빌더 mcp 표면의 배포 점검 여섯 항목을 고치고, mesh 메시징 send·inbox·ack를 `gw.mesh.message.*` 도구 3개로 붙였다. 기준 커밋은 `c2876837`(main)이고 작업 브랜치는 `feat/r23-builder`다. `gateway/` 트리는 바꾸지 않았다(P23 `2ede608b`).

## 1. 점검 항목

| 항목 | 확인 결과 | 조치 | 속성 |
| --- | --- | --- | --- |
| (a) `BUILDER_LINK_ROUTES` | 기본 꺼짐. 이미지 COPY 목록에 `deploy/link_routes.py`가 없어 이미지에서 켤 수 없다. | 켜면서 리스너가 루프백이 아니면 기동을 거부한다. | LIVE-P767 |
| (b) 연결 토큰 강도 | 저장소의 토큰 생성 경로는 모두 `secrets.token_urlsafe(32)`(43자, 약 256비트)다. 배포 토큰 표 값은 비밀 파일이라 읽지 않았다. | mcp 기동 때 행위자별 32자 이상, 문자 종류 추정과 섀넌 추정 중 작은 값 128비트 이상을 요구한다. `python -m deploy.token_policy --table PATH`는 길이와 비트 추정만 출력한다. | LIVE-P766 |
| (c) TLS 종료 지점 | 빌더 Git 소스 빌드는 플랫폼 앞단이 TLS를 끝내고 컨테이너는 8765 평문 HTTP를 받는다. | `endpoint_check`와 `tool_probe`는 루프백이 아닌 주소에 `https://`만 받는다. 실제 인증서 확인은 재배포 뒤 공개 주소에서 한다. | LIVE-P768 |
| (d) 심사위원 간 상태 간섭 | 빌더 인증 헤더가 하나라 심사위원 모두 같은 토큰·같은 게이트웨이를 쓴다. 공용 메모리, 재사용 판정, taint, 승인 대기가 섞인다. plaza 표면과 `demo_tools`는 이미지에 없다. | MCP 세션마다 게이트웨이·SQLite·메시징 노드를 따로 둔다(기본 켬, `BUILDER_SESSION_ISOLATION=0`이면 공유). 묶음 상한 32개, 유휴 1800초 뒤 정리. | LIVE-P760, P761 |
| (e) 핀 환경과 LIVE-P718 | 박스 가상환경은 `constraints-gateway.txt`와 버전이 달라 P718이 실패했다. 잠금 파일도 제약 파일과 7개 패키지 버전이 달랐다. | `scripts/pinned_env.sh gate DIR`로 CPython 3.13 핀 환경을 만들어 게이트를 그 환경에서 돌린다. 잠금 파일 런타임 34개를 제약 파일 버전에 맞추고 PyPI 배포 파일 SHA-256을 넣어 `--require-hashes`로 설치한다. | LIVE-P718, P769 |
| (f) 베이스 이미지 digest | 태그만 있었다. | 두 Dockerfile을 `python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7`(다중 아키텍처 index, 2026-12-11 01:59 KST 조회)로 고정한다. | LIVE-P770 |

## 2. 메시징 도구

- 도구: `gw.mesh.message.send {to, text, thread, intent_id?}`, `gw.mesh.message.inbox {after_seq?}`, `gw.mesh.message.ack {msg_id, intent_id?}`. 기본 켬(`BUILDER_MESH_MESSAGING=0`이면 끔). 별칭 켬이면 `gw_mesh_message_*`.
- 판정은 프로세스 안 `mesh.gateway_node.GatewayNode`의 `message_send`·`message_inbox`·`message_ack`가 낸다. 서명 검사, run_id, args_hash, 재사용, 수신자, `write_reason(taint, L1)`이 mesh :9100 경로와 같다.
- 신원은 서버에 고정된 Bearer 토큰에서만 나온다. `owner-X`는 비서 `assistant-X`이고 `orchestrator`는 403 `not_assistant`다.
- 비서 Intent 키는 세션 노드를 만들 때 새로 만들어 메모리에 둔다. 도구 경로에서는 어댑터가 그 키로 Intent에 서명한다.
- taint 연결: 호출 직전에 노드 taint를 `join(노드 taint, 빌더 게이트웨이 taint)`로 올린다. 그래서 `gw.calendar.read`로 원문 일정을 읽은 세션의 send·ack는 403 `no_write_down`이다(LIVE-P763, P764). 이 올림은 노드 감사에 기록을 남기지 않는다.
- 시드 메시지: 세션 노드마다 B→A, A→B, A→C 한 건씩 같은 send 경로로 넣는다. 토큰 하나로 inbox→ack를 해 볼 수 있다.
- 감사: 도구 send·ack 뒤 노드 감사는 `mesh.verify_audit`를 통과하고, 허용 ack에서 `peer_record_hash`를 지운 사본은 오류다(LIVE-P765, F-17).
- 격리 켬에서는 주인마다 세션이 달라 다른 주인 세션의 메시지가 보이지 않는다(404 `unknown_message`). 여러 토큰이 한 노드를 나누는 시연은 `BUILDER_SESSION_ISOLATION=0`으로 한다.
- 재배포 뒤 확인 도구: `BUILDER_PROBE_TOKEN=<값> python -m deploy.tool_probe --base https://<주소>`(LIVE-P771). 값은 출력하지 않는다.

## 3. 게이트

게이트는 CPython 3.13 핀 환경 `/tmp/r23-gatevenv`에서 코드 기준 커밋 `bfa2fc73`으로 돌렸다. 로그는 `/tmp/r23-logs/`(ci_gate.log, final4/final4.log, roots_m9_m10.log).

- `ci_gate.sh --skip-mutants`: OVERALL PASS. pytest 1967 pass / 0 fail / 29 skip / 0 error, roots 3/3(M9 일치), gitleaks history=0 tree=0, P23 `2ede608bbb1d51fb63faeb088d87e4b54e7eabd6`, rerecord·diffcheck PASS.
- `final4.sh`: DONE OVERALL=PASS. pytest 기본 TMPDIR와 별도 TMPDIR 각각 1949 pass / 0 fail / 29 skip / 39 xfail, web 141, sdk 183, deploy 171, mesh 195(+4 xfail), web-mesh 44, ci_attacks(`--jobs 1`) 수집 1374 / 1362 pass / strict xfail 12 / xpass 0, repro 7개 시나리오 10/10, roots 3/3, M9 일치, P23 일치, gitleaks git·dir 0.
- M9·M10: `scripts/ci_scenario_roots.py M9 M10` 둘 다 핀과 일치.
- LIVE-P718은 핀 환경에서 통과한다(deploy 171 pass에 포함). 박스 기본 가상환경에서는 이전처럼 버전 차이로 실패한다.
- `gateway/docs/live-regression-attacks.json` 부산물은 되돌렸다. `git status` 깨끗, `gateway/` 트리 `2ede608b`.
- 첫 시도의 ci_gate는 9건이 실패했다(스크립트·이미지 목록·도구 16개 기대값 어긋남). r23-w5에서 `scripts/`와 문서를 고쳐 해소했다.

## 4. 이미지 재현

Docker가 박스에 없어 이미지와 같은 설치를 가상환경으로 재현했다. `/tmp/r23-imgvenv`(잠금 파일 `--require-hashes --no-deps`, `pip check` 통과)와 Dockerfile COPY 규칙으로 만든 140개 파일 트리에서 `python -m deploy.builder_app`을 루프백에 띄웠다. `deploy.tool_probe` 16단계(도구 목록 16개, `gw.calendar.read` allow, taint 뒤 send `no_write_down`, inbox·ack `ok`, 재 ack `duplicate`, 새 세션 send `ok`, 세션 정리)와 `endpoint_check` 11건이 별칭 끔·켬 모두 통과했다. 출력에 토큰 문자열은 없었다.

## 5. 감사와 배포

- 사전 리뷰 `handoff/review-r23.md`(조건부 OK, 블로커 R23-1)와 처리 내역 `handoff/r23-w6-review-report.md`. R23-1은 시연 도구가 세션 묶음 게이트웨이를 쓰게 하고 링크 경로는 격리 켬에서 기동을 거부하는 쪽으로 처리했다(LIVE-P772). R23-2는 격리를 유지하고 도구 설명과 `BUILDER.md`에 범위(메시지는 같은 세션 안에서만 보임, 재연결하면 초기화)를 적었다.
- 감사 요청서 `handoff/security-request-r23.md`. 판정 파일은 `handoff/security-verdict-r23.md`.

## 6. 이월

## 7. 커밋
