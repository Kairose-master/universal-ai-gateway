# r14 재판정 (integration/r14 4bca259)

- 작성: Kakao_보안검증, 2026-12-02 KST. 이전 판정: `security-verdict-r14.md`(8b4b24f, 조건부, 차단 1건).
- 대상: `4bca259165a4f31c6d01761bfc7e218fff2bf208`(8b4b24f에서 fast-forward 7커밋, 병합 0). P23 `gateway/` 트리 `4f21ac279eae1cc5a154d447414cc65d221b94ea`.
- 상세: `gateway/docs/reviews/review-r14b.md`.

## 판정

**OK. 차단 0건.** 남는 것은 낮음 이월 2건(V-B1, L-6)과 정보·게이트 권고다.

- V-M1 해소. C5 충족. N-E8c 수용(구조적 동등 변이). **C4 공식 판정: 충족(C1~C5 전부).**
- 제품 코드 변경 없음(`8b4b24f..4bca259`의 gateway/gateway·web·sdk·demo·deploy 차이 0). 기존 시험은 한 줄도 바뀌지 않았고 신규 시험 파일 4개만 더해졌다.
- main fast-forward: 보안 쪽 의견은 가능. 로컬 클론에서 `main`(52ebd3c)이 조상임을 확인했고 원격은 읽지 않았다.

변이는 이번에도 돌리지 않았고 mutlock2도 쓰지 않았다.

## 게이트 재현 (4bca259 직접)

- pytest `-m "not mutation"`: 946 passed, 29 xfailed(기본·`TMPDIR=/tmp` 각각). mutation 표시 18 passed(수집 993).
- web/chat 46, sdk 44 + conformance 16 = 60, deploy 17 passed.
- ci_attacks 16파일 `--check`: 1100 passed, strict xfail 3(V-B1 2, L-6 1), failed 0, check same.
- repro 7종 각 10/10. 감사 루트 S1·S2·S3와 live 예제 4종 각 10회 동일 값, 8b4b24f 때 출력과 같다.
- gitleaks: 기록(baseline) 0, baseline 없이 32(baseline과 Fingerprint 집합 일치), `52ebd3c..HEAD` 0, `8b4b24f..HEAD` 0, 트리 0. 양성 대조 검출.
- P23 일치, `git diff --check` 0. xfail 29건은 r14와 같은 `KNOWN_MISSING` 리뷰 SHA 시험이다.
- 실제 네트워크 시도 0건(nonet2 차단 기록 0줄).

## 러너 수정(V-M1) 확인

- 복사 범위: 저장소 루트 전체를 복사하고 변이 적용과 시험은 `<work>/<ID>/gateway`에서 한다(`run_mutants.py:_layout`, `_copy_repo`, `_gateway_in`).
- null 대조: 변이 없는 사본에서 P0·live·full이 모두 통과해야 한다. 아니면 `NULL_FAILED`와 종료 1. 원자료 두 라운드 모두 통과(25/291/941 → 25/295/964). 스텁 pytest 시험에서 FAILED·수집 오류(rc 2)·시험 0건(rc 5) 모두 `NULL_FAILED`로 끝남을 확인했다.
- 수집 오류: rc 2·4·5와 합성 `rc=` 항목은 KILLED로 세지 않고 `ERROR(collect)`다. 원자료에 그 상태는 0건이다.
- 원자료 34건: 1차(60cdad7) 12 KILLED(full)·9 KILLED(live)·1 KILLED(P0)·12 SURVIVED, 2차(f03fae2)로 생존 12건 중 11건 KILLED(full 7, live 4), N-E8c만 SURVIVED. 합쳐 130건 = KILLED(live) 92, KILLED(full) 19, KILLED(P0) 18, SURVIVED 1.
- 변이 대상 20개 파일은 5개 커밋(8b4b24f·60cdad7·f03fae2·09f0d1e·4bca259)과 `/tmp/r14-mutsrc`에서 바이트 동일. 러너·변이 정의는 60cdad7 이후 변경 없음. 정적 검사 130/0. (`/tmp/r14-vm1-src`, `vm2-src`는 이미 삭제돼 사본 바이트는 직접 비교하지 못했다.)

## N-E8c: 수용

`live.py:506`의 `label.conf`는 보증 분기에서 항상 `L1_TEAM`이다. 근거는 경험치(40회)가 아니라 코드 구조다.

- S1 `variable_labels`의 기록자는 `enforce.py:1296` 하나이고 쓰는 라벨의 conf는 코드에 `L1_TEAM`으로 박혀 있다(`live.py:56·360-363`, `enforce.py:1310-1313`). setattr·dict 갱신·별칭·`__dict__`·`pickle` 우회 없음.
- S2 호출자가 참조 키를 얹을 수 없다. 노드 키 고정(`live_plan.py:63·96`)만으로는 부족하고, 호출 키 집합 일치(`live.py:336`)가 `_policy`(`enforce.py:849`, 호출처 하나)보다 먼저 돈다. 이 고리는 개발총괄 근거에 빠져 있었다. 변이 미적용 원본에서 결제 호출에 참조 키 7종을 얹은 탐침이 모두 `args_not_in_plan`이었다.
- S3 LOW 변수 라벨이 `EXTERNAL_LOW`가 아니면 보증을 만들지 않는다(`live.py:451`, 기존 `test_p40…[L3-LOW-EXTERNAL]`).

조건: 이 동등은 현재 코드에서 도달 불가라는 뜻이다. 변수 라벨 기록자 추가, 결제 인자 키 확장, 호출 키 일치 제거, `_policy` 호출처 추가, `live.py:451` 제거 중 하나가 생기면 다시 본다. 권고: 문서에 S2 한 줄을 더하고, 위 탐침을 시험으로 넣어 불변식을 고정한다(차단 아님).

## C1~C5

| 조건 | 판정 | 근거 |
| --- | --- | --- |
| C1 | 충족 | live_summary_view.py:86-99, 151-153 |
| C2 | 충족 | live.py:525-532, mcp_tools.py:360-361, owner_approve.py:279 |
| C3 | 충족 | live.py:91-98, enforce.py:634·681·1344. 잔여 I-7 |
| C4 | 충족 | test_c4_session_split.py:314 |
| C5 | **충족** | N-C4a~j 10건 모두 KILLED(live 9, P0 1), 대조군 통과 뒤 판정, 대상 파일 바이트 동일 |

## 이번 범위의 발견

차단 없음. 새 보안 결함 없음(제품 코드 변경 없음).

| ID | 등급 | 요지 |
| --- | --- | --- |
| R-1 | 낮음(게이트) | 변이 단계가 SURVIVED·ERROR(collect)를 실패로 세지 않고 `--min-killed 88`이다(`ci_gate.sh:174`, `ci_mutants_sharded.py:130`). 수동 작업에서만 돈다 |
| N-2 | 정보 | N-E8c 근거에 호출 키 일치(`live.py:336`) 누락. 탐침 시험으로 고정 권장 |
| R-2 | 정보 | `_copy_repo`가 .git 포함 전체를 복사. `--work`가 저장소 안이면 자기 복사 |
| R-3 | 정보 | 러너에 요약 줄·종료 코드가 없어 ERROR(collect) 건수가 안 보임 |
| N-1 | 정보 | attacks19 M 시험의 앞 절반이 문자열 앵커 기반 |
| N-3 | 정보 | C2·C3 지점 단독 변이 없음, N-C4c·h는 시험 1건 의존 |
| 이월 V-B1, L-6 | 낮음 | r14 판정과 같다. strict xfail 3건 |
