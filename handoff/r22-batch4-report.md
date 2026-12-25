# R22 배치4 통합 보고

기준: integration/r21 89f9662(배치3 끝). feat/r21-multihost와 같은 커밋으로 push한다. 1차 push 팁은 이 보고서 커밋(c5b385a 이후 문서만).

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q525 사유 표 known 집합 도출 | 수락 | 실제 구현 있음. test_reason_table.py가 memory_map.js 표에서 known 집합을 만들고 표 밖 코드 future_reason 검사를 유지 |
| q526 endpoint_check 표면별 시험 | 수락 | 실제 구현 있음. deploy/tests/test_endpoint_check_surfaces.py(demo 11건, mcp 11건, 포트 닫힘 종료 코드 1) |
| q528 동치 변이 기록 | 수락 | 실제 구현 있음. docs/mutation-equivalents.md(N-E8c, 도달 조건 3항). 보고서 파일은 없음 |
| q527 gitleaks 허용 범위 시험 | 수락 | gateway/tests/test_gitleaks_allowlist_scope.py |
| q518 기획서 근거 수정 | 수락 | proposal/00~03, proposal-run-check.md. 문서만 |
| q519 새 명령 문서 | 수락 | README 명령 표, mesh/README, glossary |
| q520 시나리오 루트 변형 | 수락 | 핀 3개 추가(B3-x402-v1, B3-x402-sepolia, M8-kakao). LIVE-P204 수정, LIVE-P420 |
| q521 M9·x402 리허설 | 수락 | 문서만 |
| q522 녹화 순서 최종 | 수락 | 문서만 |
| q524 final4 추적 동기화 | 수락 | scripts/final4.sh가 ci_audit_roots.py를 부른다. final4 실패 1건은 q525로 해결 |
| q529 근거 없음 분류표 | 수락 | 근거 없음 380행 = 과거 환경 80, 외부 운영 57, 서술만 242, 구현 누락 후보 1 |
| q530 빌더 점검 절차서 | 수락 | docs/builder-endpoint-runbook.md. 보고서 파일은 없음 |
| q532 재녹화 점검 스크립트 | 수락 | scripts/rerecord_scan.py, LIVE-P421. 저장소 전체 1,238건(해시 종류 구분 없음), media/explainer는 0건. q538로 --roots-only 보강 |
| q534 빌더 점검 리허설 2 | 수락 | 문서만 |
| q535 README 명령 실존 시험 | 조건부 수락 | 시험이 README 두 곳을 실패로 보고했다. 통합에서 고침: ci_scenario_roots.py --help 추가, README 런 목록 갱신, mesh.mcp_adapter는 import만 검사(표준 입출력 서버라 --help 없음). 보고서 파일은 untracked |
| q536 x402 화면 Host 시험 | 수락 | web/x402view/tests/test_host_network.py |
| q516 뷰어 토큰 파일 재시도 | 수락 | web/mesh/live.py 메타 검사(lstat, 0o077, uid, 크기 65536, O_NOFOLLOW). 실패는 404 본문 동일 |
| q517 모임 다중 서명 | 수락 | mesh/meetup.py, gateway_node.py, shared_node.py. 사유 meetup_multisign_only. M9 루트 불변 |
| q523 설명 장면 PNG | 수락 | media/explainer/scenes-v2 PNG 5개. mesh-compare는 private-A만 같음으로 표시 |

## 병합 중 고친 곳
- security/properties.md 충돌 3회(q532, q516, q517): 합집합. 속성 ID 중복 0건
- q535 시험 실패 두 곳(위 표)
- P23 핀 재계산: gateway/ 트리가 시험 파일로 바뀜. 최종 핀 cf9bf9d7(09068e3 이후 gateway/ 변경 0)
- q517이 M9 실행 JSON의 taint 표에 owner-C 항목을 더해 web/mesh/fixtures/m9-state.json과 바이트가 어긋남(test_live_p330_p334, final4 mesh 단계 실패). 감사 루트는 같다. 같은 시드로 다시 만든 JSON으로 픽스처를 갱신(+76줄, owner-C taint 항목만). q517 보고서가 놓친 점으로 기록

## 불변 확인
- gateway/gateway 변경 0건(89f9662..HEAD) -> 변이 검사 해당 없음(배치3에서 230/231, N-E8c 동치)
- M1 18단계 루트, S1~S3 핀 ROOTS 3/3 불변. 시나리오 루트 12개 런(M3~M9, M8-kakao, B3 4종) 각각 두 번 실행 일치
- 예약 접두사, KEY_RE 변경 없음. q517은 mesh 코드만 바꿨고 M9 핀은 그대로 일치

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8): 09068e3 OVERALL PASS. pytest 1481 passed, ROOTS 3/3, M9 match, gitleaks 0/0
- git diff --check 716bcf8..HEAD: 통과
- final4.sh: 첫 실행(a7c24fa)은 tests/live/test_p19_isolation.py 한 건이 서명 프로세스 10초 제한을 넘겨 FAIL. 단독 3회 통과이고 에이전트 7개가 동시에 돌던 부하 탓이다. 같은 커밋 두 번째 실행의 pytest 두 벌은 통과했다.
- final4.sh 09068e3: mesh 단계에서 test_live_p330_p334_m9_same_seed 실패(q517의 taint 표 변화, 위 병합 중 고친 곳). 픽스처 갱신 뒤 c5b385a: DONE OVERALL=PASS(pytest 1463 x2, web 101, sdk 75, deploy 46, mesh 98, web-mesh 23, ci_attacks 1362 passed·12 xfail_strict, repro 10/10, ROOTS 3/3, P23 cf9bf9d7 일치, gitleaks 0/0, diff --check 통과)

## 큐에 넣은 브리프
- 4차 후반(이번 통합 전): q529~q536
- 이번: q537 불일치 23행 수정, q538 재녹화 점검 --roots-only, q539 ci_gate 재녹화 단계, q540 빌더 문서 링크, q541 속성 표 시험 경로, q542 S1~S3 세 번 리허설, q543 동결 현황표, q544 지도 사유 표 모임 다중 서명, q545 x402 시연 대본, q546 README 런 표 시험, q547 심사 예상 문답
- 진행 중 q531 동결 점검표. q533 재녹화 촬영 지시서는 끝났고 다음 통합에서 병합
- 동결(12/9) 전 남은 일: 기획서-실행 일치(q537), 녹화 순서·재녹화(q533, q538, q539, q545), 빌더 엔드포인트(q530 병합, q540, q534 병합)

## 12/7 보안 감사 요청서에 더할 변경
- web/mesh/live.py(q516): 뷰어 토큰 파일 메타 검사
- mesh/meetup.py, mesh/gateway_node.py, mesh/shared_node.py(q517): 모임 키 일반 쓰기·공개 경로 거절
- deploy/endpoint_check.py와 시험(q512, q526), web/x402view 시험(q536)
- scripts/ci_scenario_roots.py(q520, --help), scripts/final4.sh(q524), scripts/rerecord_scan.py(q532)
- gateway/tests 새 시험: test_gitleaks_allowlist_scope.py, test_readme_commands_exist.py, test_rerecord_scan.py
- 요청서 파일: handoff/security-audit-r22-request.md(보내지 않았다)

## 후속 병합(4b): q531, q533, q537~q547
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q531 동결 점검표 | 수락 | docs/freeze-checklist.md |
| q533 재녹화 촬영 지시서 | 수락 | handoff/memory-split/rerecord-shotlist.md |
| q537 기획서 불일치 23행 | 수락 | 기획서 21행 일치로 정리, README 2행은 근거와 함께 남김 |
| q538 재녹화 점검 --roots-only | 수락 | scripts/rerecord_scan.py, 시험 |
| q539 ci_gate 재녹화 단계 | 수락 | ci_gate 요약에 rerecord PASS 행 |
| q540 빌더 문서 링크 | 수락 | README.md, docs/builder.md |
| q541 속성 표 시험 경로 시험 | 수락 | LIVE-P460, 누락 0건 |
| q542 S1~S3 세 번 리허설 | 수락 | 문서만 |
| q543 동결 현황표 | 수락 | handoff/freeze-status-r22.md |
| q544 지도 사유 meetup_multisign_only | 수락 | LIVE-P461, memory_map.js 표 한 줄 |
| q545 x402 시연 대본 | 수락 | 문서만 |
| q546 README 런 표 시험 | 수락 | LIVE-P462. properties.md 충돌은 합집합 |
| q547 심사 예상 문답 | 수락 | 문서만 |

- gateway/gateway 변경 0건. 변이 검사 해당 없음
- 팁 45f2ddf, P23 핀 7a42755f(gateway/ 트리). ci_gate --skip-mutants OVERALL PASS: pytest 1487 passed, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean
- final4.sh 45f2ddf: DONE OVERALL=PASS(pytest 1469 x2, web 101, sdk 75, deploy 46, mesh 98, web-mesh 24, ci_attacks 1362 passed·12 xfail_strict, repro 10/10, ROOTS 3/3, P23 일치, gitleaks 0/0). ci_scenario_roots 12개 런 일치
- 1차 push 8905031(배치4 본체)은 integration/r21과 feat/r21-multihost에 올림

## 후속 큐(4b 이후)
- q548 빌더 이미지에 endpoint_check 복사, Host 거절 본문 invalid_host까지 점검(q530 지적 반영, 우선)
- q549 재녹화 문서·게이트 연결 후속, q550 문서 명령 실행 점검, q551 녹화일 리허설, q552 보안 감사 요청서 갱신(보내지 않음)
- q553 smoke_local과 endpoint_check 연결, q554 기획서 숫자 대조, q555 문체 점검 목록
