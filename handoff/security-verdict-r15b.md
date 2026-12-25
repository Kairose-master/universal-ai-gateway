# 보안 판정 r15b (integration/r15 7e4bde1)

- 작성: Kakao_보안검증, 2026-12-02 17시대(KST)
- 대상: `7e4bde17bf995ff99af4d082e20284a70f6dd0f1`(main `4bca259`에서 fast-forward 가능, b5868a6에서 4커밋). P23 `99c6f1a161e6e03b48d21a75a7dbfaef7d0f3d17` 일치.
- 이전 판정: `handoff/security-verdict-r15.md`(b5868a6, 조건부, 차단 1건 F-1)
- 상세: `gateway/docs/reviews/review-r15b.md`, 시험 ID `gateway/docs/reviews/review-r15b-test-ids.txt`, 제안 회귀 시험 `security/live-regression/attacks/test_attacks21.py`

## 판정

**OK. 차단 0건.** 새 발견 F-4(중간, 비차단 이월).

## 조건 닫기

| 조건 | 결과 |
| --- | --- |
| F-1 수정 | 해소. 교체·폐기·키 없음·새 키·계획만 교체·둘 다 교체 모두 단일 승인과 같은 판정. 수정 전(b5868a6)에서는 같은 시험 4건이 실패 |
| 변이 원자료 | 충족. 134행·id 중복 0·NULL 3샤드 통과·exit 0·killed 133·생존 N-E8c만·NOT_APPLIED/ERROR/UNDETECTED 0·N-C4k~n KILLED(live)·스냅샷 b5868a6 |
| 변이 상속 | 가능. 대상 20파일이 b5868a6과 바이트 동일, 제품 코드 변경은 approval_bundle.py 4줄뿐 |
| attacks20 K | 마커 3줄만 삭제, 단언 변경 0. F-2·F-3 strict xfail 6건 그대로 |
| 기존 시험 | 제거 0, 약화 0(test_ci_mutants_sharded 1개 시험은 기대 문구를 r15 줄 번호로 갱신하고 r14b 판정서 대조는 별도 유지) |
| 내 r15 산출물 | 판정서·review-r15.md·test-ids 바이트 동일, attacks20은 마커 삭제만 다름 |

## 재현 수치

- pytest not-mutation 1052 passed / 29 xfailed(기본 TMPDIR와 `/tmp` 둘 다), mutation 표시 18 passed
- web 48, sdk 75(56 + 19), deploy 34
- ci_attacks 수집 1129, 1123 passed, strict xfail 6, failed 0, check same
- repro 7×10/10, 감사 루트 10/10(둘 다 r15 때와 동일 값)
- gitleaks: 기록(--redact + baseline) 0, baseline 없이 32 = baseline 집합, `b5868a6..HEAD` 0, `4bca259..HEAD` 0, `52ebd3c..HEAD` 0, 트리 0, 양성 대조 1
- `git diff --check` 0, `--check-applied` 134/0, P23 일치
- 실제 네트워크 시도 0, 변이 실행 0

## 발견

| ID | 심각도 | 요지 |
| --- | --- | --- |
| F-4 | 중간, 비차단 이월 | 선언 해제 승인 검증(`policy.py:164`)이 계획 용도 키를 쓴다. 승인 키 교체 뒤에도 옛 키가 통과하고 새 승인 키는 거부된다. 오너 키 관리자가 CLI·MCP·HTTP에 연결돼 있지 않아 현재 도달은 라이브러리 사용자에 한정 |
| F-2·F-3 | 낮음 이월 | attacks20 strict xfail 6건 |
| I-1 | 정보 | 오너 키 관리자는 라이브러리 API뿐(r15 F-1 서술에 도달성 설명이 빠져 있었다) |

## 조건(다음 브랜치)

1. F-4 수정: `declassification_reason`이 키 변경이 있으면 승인 용도 키를 기대 키로 쓴다. 오너 키 관리자를 운영 표면에 연결하기 전에 반드시 닫는다. `policy.py`는 변이 M14 대상이므로 M14를 다시 돌린다.
2. attacks21을 넣을 때 `live-regression-attacks.json` 재생성.

## fast-forward 의견

main(4bca259)을 7e4bde1로 fast-forward해도 된다. F-4·F-2·F-3은 이월 항목으로 남긴다.
