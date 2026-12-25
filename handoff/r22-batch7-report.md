# R22 배치7 통합 보고

기준: integration/r21 6134e95(배치6 CI 수정 push, 전부 success). 통합 팁 1e67bd7(이 보고서 커밋 직전).

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q573 핀 목록 | 수락 | handoff/pins-inventory.md. 끝 빈 줄 한 개를 통합에서 제거(diff --check) |
| q574 영상 대본 일관성 | 수락 | 34행: 일치 22, 부분 1, 어긋남 4, 누락 7 -> q586 |
| q575 Host 거절 계약 시험 | 수락 | LIVE-P492. 단언은 빌더 한 곳. 세 웹 서버의 content-type은 `; charset=utf-8`이 붙어 전체 값이 다름 -> q587 |
| q576 ci_gate --list | 수락 | LIVE-P493 |
| q577 절차서·점검 항목 일치 시험 | 수락 | LIVE-P494 |
| q578 장면 PNG 쌍 | 수락 | 문서만. mesh-compare.png는 HTML과 같음 |
| q579 동결 뒤 수정 절차서 | 수락 | 문서만 |
| q580 M9 축소 판단 시트 | 수락 | 값만 적음. 미완료 칸은 q589가 채움 |
| q581 요청서 누락 추가 | 수락 | 누락 4건과 q565·q568·q569 변경 추가. 요청서는 보내지 않았다 |
| q582 README M9 2명 런 | 수락 | README, mesh/README, 런 표 시험 확장 |
| q583 녹화 순서표 2명 값 | 수락 | 문서만 |
| q584 기획서 근거 표시 개수 | 수락 | scripts/proposal_marks.py, LIVE-P495 |
| q585 따라하기 결과 분류 | 다음 통합 | 실행 중 |

## 병합 중 고친 곳
- security/properties.md 충돌 2회(q576, q584): 합집합. 속성 ID 중복 0건
- handoff/pins-inventory.md 끝 빈 줄 제거
- P23 핀 재계산 565cfe27b5d3a16e2f41fdd75b78cf1dc607fa61, 요청서 P23 값(266~267행)도 같이 갱신

## 불변 확인
- gateway/gateway, mesh 코드 변경 0건. 변경은 mesh/README.md, scripts, web/tests, deploy/tests, 문서뿐이다(변이 검사 해당 없음)
- M1 18단계 루트, S1~S3 핀 ROOTS 3/3, M9 match 불변

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8) 1e67bd7: OVERALL PASS. pytest 1506 passed, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean
- git diff --check 716bcf8..HEAD: 통과

## 큐
- 새로 넣음: q586 대본·자막 수정(어긋남 4행, 범위 문구), q587 Host 거절 미디어 타입 시험 확장, q588 핀 목록 일치 시험, q589 M9 축소 시트 빈칸, q590 점검표 --list 정리, q591 기획서 근거 표시 우선순위
- 진행 중: q585 따라하기 결과 분류

## 동결(12/9) 전 남은 일
- 12/6 저녁 x402 판단과 12/7 24:00 M9 축소: 핀·녹화 값 준비됨(q565, q583), 시트 q589
- 영상: 대본·자막 수정(q586), 저장소 밖 장면 09~11 재촬영
- 기획서: 근거 표시 우선순위(q591), 숫자 불일치(q554 제안), 따라하기 어긋남 정리(q585)
- 12/7 보안 감사: 요청서(handoff/security-audit-r22-request.md)는 보내지 않았다
- final4.sh 1e67bd7: DONE OVERALL=PASS(pytest 1488 x2, web 101, sdk 75, deploy 53, mesh 99, web-mesh 24, ci_attacks 1362 passed·12 xfail_strict, repro 10/10, ROOTS 3/3, P23 565cfe27 일치, gitleaks 0/0, diff --check 통과)
- ci_scenario_roots.py: 13개 런 모두 두 번 실행해 핀과 일치
