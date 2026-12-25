# R22 배치3 통합 보고

기준: integration/r21 716bcf8. 통합 팁 38fd1df(이 보고서 커밋 이전). feat/r21-multihost와 같은 커밋이다.

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q482-x402-binding (e6b80e0) | 수락 | gateway/gateway 변경: enforce.py +14/-1, x402_binding.py 신규. P900~P905 |
| q488-stale-audit-roots-sync | 수락 | 대본·자막·HTML의 M1 옛 루트 교체, LIVE-P270 시험 |
| q489 A2(M3) | 수락 | 소문자 슬롯, KEY_RE 유지. 수락 반복 성사, 거절·한쪽 없음 불성사 |
| q490 B1(M5) | 수락 | LIVE-P240~P249 |
| q491 B4(M7) | 수락 | 가짜 의료 문자열 0건. LIVE-P250~P259 |
| q492 B5(M8) | 수락 | 실발신 0건, 모의 1건, kakao_mock 호출 0건. LIVE-P260~P269 |
| q493 approval_file 검사 | 수락 | LIVE-P280~P289 |
| q494 deal-offer 횟수 유지 | 수락 | M6 루트 불변. LIVE-P290~P292 |
| q495 지도 [::1] Host | 수락 | 오류 본문 invalid_host |
| q496 광장 규칙 | 수락 | plaza-, meetup- 예약. LIVE-P310~P314 |
| q499 owner-C(M9 노드) | 수락 | q497 재실행. 기본 init 불변, M1 루트 불변. LIVE-P320~P325 |
| q484 시나리오 루트 게이트 | 수락 | LIVE-P204 정의는 통합 때 추가 |
| q483 문서 동기화, q485 녹화 순서표 | 수락 | |
| q502 지도 런 선택·사유 표 | 수락 | LIVE-P350 |
| q504 B5 mock-kakao | 수락 | q501 재시도. M8 정적 검사를 동작 검사로 바꿈. LIVE-P340~P345 |
| q506 x402 v1·base-sepolia 변형 | 수락 | x402_binding.py 변경 0. P906~P909 |
| q507 x402 녹화 화면 | 수락 | web/x402view, Host 검사 |
| q505 리허설, q508 감사 요청서 초안 | 수락 | 문서만 |
| q501 | 보고서만 수락 | M8 정적 검사 충돌로 멈춤 -> q504로 재시도 |
| q497, q498 | 보고서만(blocked: q496) | q499, q500으로 재큐 |
| q500 M9 광장 | 수락 | q498 재큐. 주인 2명 축소 규칙(2026-12-07 24:00 KST) 유지. M9 루트 핀 추가 |
| q509 채팅 Host 거절 본문 | 수락 | 17절 |
| q510 지도 사유 표 나머지·A3 | 수락 | args_not_in_plan, body_mismatch 추가. 18절 |
| q511 기획서-실행 점검표 | 수락 | 문서만 |
| q512 빌더 엔드포인트 점검 | 수락 | deploy/endpoint_check.py. 19절 |
| q514 새 복제본 재현 | 수락 | 문서만 |
| q513 대본·문서 루트 마무리 | 보고서만 수락 | 루트가 이미 최신. 재녹화 목록만 남김 |
| q515 실시간 지도 뷰어 토큰 파일 | 보고서만 수락 | q516으로 재시도 |

## 병합 중 고친 곳
- security/properties.md: 매번 합집합. 14절이 둘(x402 결속, B5)이 되어 B5를 15절로, q492 보고서도 같이 수정
- `test_scenario_m8.py`의 예약 접두사 고정 튜플을 RULES에서 계산하도록 바꿈(q496 접두사 추가로 실패)
- gitleaks generic-api-key가 M3 픽스처의 공용 키 이름 `decision-tue-1500-a/b`를 잡음. `gateway/.gitleaks.toml` 전역 allowlist에 그 키 이름만 match 정규식으로 허용. 토큰 카나리 검출 시험(test_c1)은 통과
- LIVE-P204 정의 행 추가
- q509·q510·q512가 모두 17절을 써서 17(Host 거절 응답), 18(A3 실시간 지도), 19(빌더 배포 엔드포인트 점검)로 번호를 매김
- q510 사유 코드 2개가 q502 시험의 known 집합에 없어 LIVE-P350이 실패. 시험 집합에 두 코드를 더함(38fd1df). 표에서 집합을 만드는 정리는 q525

## 불변 확인
- 속성 ID 중복 0건
- 예약 접두사: avail-, reply-, deal-, decision-, handoff-, care-, team-, plaza-, meetup-. 모든 완성 키가 KEY_RE 통과
- M1 18단계 루트: 시드 42, run_id m1 실행이 mesh/fixtures/m1-state.sample.json과 같음(q499 병합 뒤 재확인)
- S1~S3 핀: ROOTS 3/3
- M3~M8 각각 두 번 실행: 노드 루트 같음, 0건 검사 전부 0. `scripts/ci_scenario_roots.py`로 M3~M8, B3, B3-x402 8개 런이 핀과 일치. q500 병합 뒤 M9 포함 9개 런 일치

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8): 836d72a, 9b32a43, ad92f5a·2b49f76에서 OVERALL PASS. 마지막 1476 passed, ROOTS 3/3, M9 match, gitleaks 0/0
- git diff --check 716bcf8..HEAD: 통과
- final4.sh(PY=/home/box/gate-venv-t/bin/python): 836d72a DONE OVERALL=PASS, 9b32a43, ad92f5a, 38fd1df DONE OVERALL=PASS(38fd1df: mesh 94, web-mesh 13, ci_attacks 1362 passed·12 xfail_strict, repro 10/10)
- P23 핀: 63f2c745(gateway/ 트리, 38fd1df에서 일치)
- 변이 검사: gateway/gateway는 q482 이후 바뀌지 않음(cf74eaa 스냅숏 = 38fd1df의 gateway/gateway). mutlock2.sh --shards 3, 01:03~02:29 KST. MUTANTS killed=230 total=231, survived=N-E8c(동치), disallowed=0, rc=0

## release_holds
선행 파일이 생기자 01:10에 release_holds.sh가 q483~q485를 pending으로 옮겼고 스크립트가 끝났다. q488 시험(문서 루트 핀)과 q484 게이트(scenario_roots.json)는 파일이 겹치지 않는다. q484 핀은 web/mesh/fixtures의 값과 같아 q488 시험의 핀 집합 안에 있다.

## 큐에 넣은 브리프
- 1차: q499(owner-C), q501, q502 -> 통합 완료
- 2차: q500(M9, q498 재큐, 2026-12-07 24:00 KST 주인 2명 축소 규칙 유지), q504, q505, q506, q507, q508 -> q500만 실행 중
- 3차: q509 채팅 Host 거절 본문, q510 지도 사유 표 나머지·A3 속성, q511 기획서-실행 점검표, q512 빌더 엔드포인트 점검, q513 대본·문서 루트 마무리, q514 새 복제본 재현, q515 실시간 지도 뷰어 토큰 파일 검사 -> 통합 완료

- 4차: q516 뷰어 토큰 파일 재시도, q517 모임 다중 서명, q518 기획서 근거 수정, q519 새 명령 문서, q520 시나리오 루트 변형, q521 M9·x402 리허설, q522 녹화 순서 최종, q523 설명 장면 PNG, q524 final4 추적 동기화
- 5차: q525 사유 표 known 집합 도출, q526 endpoint_check 표면 시험, q527 gitleaks 허용 정규식 범위 시험, q528 동치 변이 기록

## x402 진행
- 어댑터(cloud/x402-adapter, X402-P1~P6), 결속(q482, P900~P905), v1·eip155:84532 변형(q506, P906~P909), 녹화 화면(q507)이 integration/r21에 들어와 있다
- 시드 42 B3-x402 감사 루트는 모의 KRW B3와 같다(sha256:ef43fa5b…). 일부 서명 때 판매 서버 호출 0건, 메인넷 이름 거부, 재결제 거부
- q482 변이 검사 killed 230/231(N-E8c 동등). q482는 4샤드로 돌렸다
- q521 M9·x402 리허설 실행 끝남. 결과는 다음 통합에서 검토
- 실제 Base Sepolia, 지갑 키, 외부 퍼실리테이터는 연결하지 않았다

## 12/7 보안 감사에 넣을 변경
- gateway/gateway/enforce.py(결제 분기), gateway/gateway/x402_binding.py, gateway/gateway/x402/*, gateway/gateway/kakao_mock/*
- gateway/.gitleaks.toml(허용 정규식 추가)
- mesh/mcp_adapter.py(q493), mesh/rules/deal_offer.py·mesh/private_node.py(q494), mesh/launch.py·mesh/m9_nodes.py(q499), mesh/rules/*(새 규칙 7개)
- web/mesh/server.py(q495, q502), web/x402view/*(q507), web/chat Host 거절(q509), deploy/endpoint_check.py(q512), web/mesh/live.py(q516 재시도 중)
- gateway/scripts/scenario_b5_team_notice.py(q504), gateway/scripts/scenario_b3_copurchase.py(q482, q506)
- 요청서 초안: handoff/security-audit-r22-request.md(q508). 보내지 않았다
