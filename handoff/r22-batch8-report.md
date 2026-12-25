# R22 배치8 통합 보고

기준: integration/r21 7bb146b(배치7 push). 통합 팁 b2f8c56(이 보고서 커밋 직전).

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q585 따라하기 결과 분류 | 수락 | handoff/memory-split/walkthrough-triage.md. 어긋남 13행(R1, B1~B12)과 브리프 후보 5개 -> q592~q595 |
| q586 대본·자막 수정 | 수락 | media/explainer/script-v2.md, subtitles-v2.srt. rerecord_scan media/explainer 종료 코드 0 유지 |
| q587 Host 거절 미디어 타입 시험 | 수락 | 네 서버의 미디어 타입 application/json을 단언(charset 매개변수는 서버마다 다름을 시험 주석에 기록) |
| q588 핀 목록 일치 시험 | 수락 | gateway/tests/test_pins_inventory.py, LIVE-P496 |
| q590 점검표 --list 정리 | 수락 | docs/freeze-checklist.md만 변경. hotfix 절차서는 어긋난 이름이 없어 그대로 |
| q589 시트 빈칸, q591 근거 표시 우선순위 | 다음 통합 | 실행 중 |

## 병합 중 고친 곳
- 충돌 없음. 속성 ID 중복 0건
- P23 핀 재계산 27b7659686e1777e06973f317b3693e06a105bbc, 요청서 P23 값(266~267행)도 같이 갱신

## 불변 확인
- gateway/gateway, mesh 코드 변경 0건(변이 검사 해당 없음)
- M1 18단계 루트, S1~S3 핀 ROOTS 3/3, M9 match 불변
- 7bb146b(배치7) 결과: ci_scenario_roots 13개 런 일치(재실행으로 확인), final4 PASS

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8) b2f8c56: OVERALL PASS. pytest 1507 passed, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean
- git diff --check 716bcf8..HEAD: 통과

## 큐
- 새로 넣음: q592 docs/builder.md 수정, q593 endpoint 점검 절차서 수정, q594 deploy/BUILDER.md 수정, q595 README x402 행·deploy 문서 링크, q596 mcp 표면 컨테이너 안 점검, q597 x402 상태표
- 진행 중: q589 M9 시트 빈칸, q591 근거 표시 우선순위

## 동결(12/9) 전 남은 일
- 12/6 저녁 x402 판단: 상태표 q597, 12/7 24:00 M9 축소 시트 q589
- 빌더 문서 어긋남 정리: q592~q595. 컨테이너 안 점검 mcp 표면 q596
- 영상: 대본·자막 수정은 q586으로 반영됨. 저장소 밖 장면 09~11 재촬영
- 기획서: 근거 표시 우선순위 q591, 숫자 불일치(q554 제안) 반영은 아직 브리프 없음
- 12/7 보안 감사: 요청서(handoff/security-audit-r22-request.md)는 보내지 않았다

## 게이트 결과 (b2f8c56)

- ci_gate --skip-mutants: OVERALL PASS (pytest 1507 passed, ROOTS 3/3, M9 일치, gitleaks 0/0, P23 27b76596…, diffcheck 깨끗).
- final4 (LOGDIR=/tmp/r22b8-verify): 기본 pytest 1회 `tests/test_c11_leak_bits.py::test_p76_leak_bits`가 하위 프로세스 SIGTERM(Signals 15)으로 실패했다. 시간 초과가 아니라 외부 종료 신호다(박스 공용 부하). 같은 시험은 단독 3/3 통과, 같은 final4의 tmp 판 pytest는 1489 passed로 통과, 나머지 단계(web 101, sdk 75, deploy 53, mesh 99, web-mesh 24, 회귀 1362/1374, repro 10/10, ROOTS 3/3, P23 일치, gitleaks, diff --check)는 모두 exit=0. 이 한 건은 환경 플레이크로 기록한다. gateway/gateway 변경 없음.
- ci_scenario_roots: 13/13 일치, rc=0.
- 추가 큐: q598(codex, proposal 숫자 수정 적용).
