# r13 보안 판정 (integration/r13 52ebd3c)

- 작성: Kakao_보안검증, 2026-12-02 (KST). 대상 `52ebd3cd3fa8e280ac368cc5e0e7d327d48570c3`(36aae9f → f480c73 → c339e15 → 52ebd3c), 기준 main `d604f0c`.
- 상세: `gateway/docs/reviews/review-r13.md`. 시험: `security/live-regression/attacks/test_attacks18.py`.

## 판정

OK. 차단 항목 0건. 낮음 6건(V-S1, V-T1, V-T2, V-U1, L-4, L-5)과 정보 4건은 r14에서 고친다. B50(F2 해시 고정 범위)은 r14 범위로 두고 차단으로 보지 않는다.

## 게이트 재현 (52ebd3c)

- pytest 직렬 `-m "not mutation"`: 568 passed, 0 failed(기본, TMPDIR=/tmp 각각). mutation 표시 18 passed.
- ci_attacks 15파일: 1054 passed, strict xfail 1(ui_sdk B33-5), failed 0.
- repro W1 W2 W3 S1 S2 S3 X1: 각 10/10.
- q94 루트 9개: 각 10/10, 기존 8개 값 불변. 9번째(split 상수 결제) 1f4c271d…e66e2.
- 변이: 직접 실행 안 함, 로그로 확인. 개발총괄 36aae9f 90/90(live 71, P0 17, full 2, 생존 0)을 원자료 `/tmp/r13-mut3/s*/mutants.json`으로 확인했다. 36aae9f..52ebd3c 변이 대상 파일 `git diff --stat` 출력 없음(러너 포함).
- gitleaks: 기록(baseline 32건, 전부 074eb22 공개 카나리) 0, 트리 0, 654e625..52ebd3c 0. 양성 대조 2종 검출.
- P23: `52ebd3c:gateway` = 34807d16c269f7c1893ff24f6f6b185995f8804f, 워크플로 핀과 같다. c339e15는 attacks JSON `source_commit` 한 줄, 52ebd3c는 `expected_tree` 한 줄만 바꿨다.
- 격리: `unshare -n --map-current-user`에서는 `/`가 uid 65534로 보여 r13 신뢰 경로 검사가 모든 경로를 거부한다(pytest 6 failed·28 errors). 수치는 `env -i` + AF_UNIX 외 소켓 차단 LD_PRELOAD로 냈다. 상세 2절.

## 36aae9f 대비 해소 확인

- 데모 UI 병합 계약(화면 GET의 `/demo/state` 변경, `/demo/ui/plan`·`/mcp` 이중 등록, 화면 HTML nosniff 누락)은 f480c73에서 고쳐졌다. attacks18 U1~U3 9건이 36aae9f에서 실패하고 52ebd3c에서 통과한다.
- `register_demo_views`는 호출처가 없다. DEMO_MODE=0에서 데모 경로 전부 404.

## 미완료 점검

- 없음(변이는 지시대로 로그 확인으로 대체). C4 공식 판정은 r14 감사 범위다.

## 낮음 (r14)

| ID | 위치 | 재현 | 수정 방향 |
| --- | --- | --- | --- |
| V-S1 | enforce.py:280-286, 1309 | 읽기 세션 호출 뒤 off-plan 오너 L3 달력 읽기 → 합산 taint L1. `test_s_offplan_l3_read_after_split_session_is_kept` | 범위 없는 관측을 기본 taint 객체에 쓴다 |
| V-T1 | external_mcp.py:42, 49 | `/tmp/<개인>/abs.py -> /tmp/x.py` 수용(상대 링크는 거부). `test_t_absolute_symlink_to_direct_sticky_child_rejected` | `checked`에 엄격 여부를 함께 기록 |
| V-T2 | external_mcp.py:47-51 | 링크 자체 소유자 미검사(소유자 모의). `test_t_symlink_component_owned_by_other_user_rejected` | 링크마다 lstat 소유자 검사 |
| V-U1 | demo_views.py:19-22 | 화면 CSP가 같은 출처 스크립트 허용. `test_u6_ui_csp_forbids_scripts` | `script-src 'none'` |
| L-4 | enforce.py:899-902 | 2단 감사 밖 도구는 감사 싱크에서 효과 전 `ok` | 2단 감사 확대 |
| L-5 | demo_views.py:132 | `/demo/ui/mcp`가 명령 배열 전체 노출 | 인자 가림 |

네 재현 시험은 `xfail(strict=True, raises=AssertionError)`이고, 수정 모양을 얹은 사본에서 모두 XPASS(strict)로 바뀐다.

## r12b 조건

| 조건 | 상태 |
| --- | --- |
| F-R1 | 해소. allowlist 변경 0, baseline 32건 전부 074eb22 카나리, 기록 스캔 전용 |
| F-R2 | 해소. extmcp F1·F2·F4·F5, send F1은 수정 확인 시험으로 전환. 남은 strict xfail 1건은 raises=AssertionError |
| F-R3 | 해소. attacks13 import 수정, 기존 12건은 단언 강화, attacks15 F-C는 LOW·low_integrity_t2 기대 |
| N1 | 해소(4088022 포함) |
| N2 | 발송·결제·외부 경로 해소. 내부 도구 잔여 L-4 |
| N3 | 정보 유지 |

## 추가 권고 (r14)

- `_check_trusted_file` 변이 ID TF-1~TF-12를 r14 러너에 넣는다(제안). 중지 지시 전 사본 참고 측정에서 기존 시험은 TF-4·TF-8·TF-9를 놓쳤고 attacks18 T 묶음이 죽였다. TF-3은 동치로 본다.
- C4 예비 조건 C3(V-S1)·C5(N-C4 변이 공용 러너 미반영)는 r14 C4 공식 판정에서 본다.
- CI가 userns로 돌면 LIVE-P58 3건이 skip된다. skip 수를 게이트에서 본다.
