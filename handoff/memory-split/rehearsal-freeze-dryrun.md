# q558 동결 점검표 예행

기준은 `integration/r21`의 `c14071c36472516f55444cd0cb4721004f4c8114`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 이 값이다. 작업 사본은 `/workspace/kakao-gateway/wt-q558`, 브랜치는 `q558-rehearsal-freeze-dryrun`이다. `git -C /workspace/kakao-gateway/wt-int21 worktree add /workspace/kakao-gateway/wt-q558 -b q558-rehearsal-freeze-dryrun feat/r21-multihost`로 만들었다. 동결일은 2026-12-09이다. 실행 시작은 2026-12-04 03:40:14 +0900이고 종료는 2026-12-04 03:51:49 +0900이다.

저장소 루트에서 `docs/freeze-checklist.md`의 명령 표를 1행부터 13행까지 실행했다. 준비 값은 점검표의 다음 두 줄이다.

```bash
export FREEZE_BASE=a7c24fa4e024c438f91a59334acb2e8505cf83e5
FREEZE_LOG=/tmp/q558-freeze-log.iJMVtp
```

출력 한 줄은 stdout의 마지막 비어 있지 않은 줄이다. stdout이 비어 있으면 stderr의 마지막 비어 있지 않은 줄이다. 둘 다 비어 있으면 출력 없음이다. 경과 시간은 명령 시작부터 종료까지이고 소수 셋째 자리까지 적었다. 12행 앞에 다른 `scripts/final4.sh`가 있는지 확인했고, 해당 프로세스가 없어 대기는 0.013초였다.

## 실행 기록

| 순서 | 점검표 줄 | 점검 | 종료 코드 | 경과(초) | 출력 한 줄 |
| ---: | ---: | --- | ---: | ---: | --- |
| 1 | 14 | 속성 ID 중복·번호 건너뜀 | 0 | 0.029 | `건너뜀 {'LIVE-P': [(24, 24), (36, 39), (44, 71), (74, 81), (84, 94), (97, 98), (105, 109), (134, 199), (205, 209), (217, 219), (221, 229), (234, 239), (271, 279), (293, 309), (315, 319), (326, 329), (346, 349), (351, 360), (363, 369), (371, 389), (396, 399), (414, 419), (422, 439), (441, 449), (453, 459), (463, 469), (475, 479), (482, 489), (508, 622)], 'P': [(18, 73), (75, 99), (104, 199), (201, 299), (304, 899)]}` |
| 2 | 15 | 속성 ID 문서 참조 | 0 | 2.214 | `.............................................                            [100%]` |
| 3 | 16 | 예약 접두사·슬롯·완성 키 | 0 | 0.082 | `('care-', 'deal-', 'decision-', 'reply-', 'meetup-', 'plaza-', 'avail-', 'team-', 'handoff-')` |
| 4 | 17 | RULES 등록 집합과 예약 접두사 시험 | 0 | 1.318 | `4 passed in 1.06s` |
| 5 | 18 | 제품 코드 변경 확인 | 0 | 0.007 | `gateway/gateway/demo.py` |
| 6 | 19 | LIVE-P23 트리 핀 | 0 | 0.022 | `Logs: /tmp/tmp.FcLpGkBaXC` |
| 7 | 20 | M1 18단계 감사 루트 | 0 | 4.726 | `2 passed in 4.45s` |
| 8 | 21 | 공식 S1~S3 q94 핀과 M9 | 0 | 8.241 | `Logs: /tmp/tmp.srZ0DjfGTO` |
| 9 | 22 | 등록 시나리오 루트 핀 전체 | 0 | 40.118 | `B3-x402-sepolia 감사 루트 일치` |
| 10 | 23 | gitleaks 이력·작업 트리 | 0 | 1.915 | `Logs: /tmp/tmp.Ri7JhpRWru` |
| 11 | 24 | ci_gate pytest | 1 | 78.830 | `Logs: /tmp/tmp.6Ak9DL9SqO` |
| 12 | 25 | final4 릴리스 게이트 | 124 | 120.000 | `2026-12-04 08:34:49 start HEAD=534554d tree=91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9 R=/tmp/q646-final4b` |
| 13 | 26 | 공백 오류 | 0 | 0.005 | 출력 없음 |

1행부터 10행과 13행의 종료 코드는 0이다. 11행 종료 코드는 1이다. 12행은 이번 재실행에서 120초 제한으로 종료 코드 124가 나왔다. 변이 검사 명령은 실행하지 않았다.

## 여러 줄 출력의 판정 줄

1행 stdout은 두 줄이다. 첫째 줄은 `중복 {}`이고 중괄호 뒤에 공백이 하나 있다.

6행, 8행, 10행, 11행의 마지막 줄은 `Logs:` 경로다. 판정은 그 앞의 단계 행과 `OVERALL` 줄이다.

6행:

```text
p23       | PASS   | 91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9    | -
OVERALL: PASS
```

`/tmp/tmp.qaeOvhaVGx/p23.log`:

```text
expected=91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9
actual=91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9
```

8행:

```text
roots     | PASS   | 3/3 match                                   | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match
OVERALL: PASS
```

`/tmp/tmp.srZ0DjfGTO/roots.log`의 핀 줄:

```text
S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1
S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0
S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2
ROOTS 3/3 match
M9 감사 루트 일치
```

9행 stdout은 13줄이고 각 줄이 `감사 루트 일치`로 끝난다.

```text
M3 감사 루트 일치
M4 감사 루트 일치
M5 감사 루트 일치
M6 감사 루트 일치
M7 감사 루트 일치
M8 감사 루트 일치
M9 감사 루트 일치
M8-kakao 감사 루트 일치
M9-2owner 감사 루트 일치
B3 감사 루트 일치
B3-x402 감사 루트 일치
B3-x402-v1 감사 루트 일치
B3-x402-sepolia 감사 루트 일치
```

10행:

```text
gitleaks  | PASS   | history=0 tree=0                            | baseline=32; shallow
OVERALL: PASS
```

11행:

```text
pytest    | FAIL   | 1593 passed, 1 failed, 1 skipped, 0 errors  | see pytest.log
OVERALL: FAIL
```

`/tmp/tmp.6Ak9DL9SqO/pytest.log`의 요약 줄은 `1 failed, 1593 passed, 1 skipped, 29 xfailed in 78.83s`이다. 실패는 `tests/test_scripts_help.py::test_live_p504_scripts_help`이다.

12행 이번 실행의 stdout은 `2026-12-04 08:34:49 start HEAD=534554d tree=91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9 R=/tmp/q646-final4b`이고 종료 코드는 124이다. 아래 블록은 이전 기록이다.

```text
2026-12-04 03:41:47 start HEAD=c14071c tree=7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7 R=/workspace/kakao-gateway/wt-q558
2026-12-04 03:43:46 pytest default: 1469 passed, 1 skipped, 18 deselected, 29 xfailed in 117.51s (0:01:57) | exit=0
2026-12-04 03:45:43 pytest tmp: 1469 passed, 1 skipped, 18 deselected, 29 xfailed in 115.97s (0:01:55) | exit=0
2026-12-04 03:46:00 web: 101 passed in 16.85s exit=0
2026-12-04 03:46:03 sdk: 75 passed in 1.69s exit=0
2026-12-04 03:46:14 deploy: 46 passed in 10.94s exit=0
2026-12-04 03:48:29 mesh: 98 passed in 134.86s (0:02:14) exit=0
2026-12-04 03:48:39 web-mesh: 24 passed in 9.60s exit=0
2026-12-04 03:51:15 ci_attacks exit=0 attacks collected=1374 errors=0 failed=0 passed=1362 skipped=0 xfail_strict=12 xpass=0
2026-12-04 03:51:39 repro exit=0 7 scenarios 10/10
2026-12-04 03:51:41 roots: ROOTS 3/3 match exit=0
2026-12-04 03:51:47 m9 roots exit=0 M9 감사 루트 일치
2026-12-04 03:51:47 P23 expected_tree=7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7 match
2026-12-04 03:51:49 gitleaks git exit=0 dir exit=0
2026-12-04 03:51:49 git diff --check exit=0
2026-12-04 03:51:49 reverted attacks JSON source_commit rewrite
2026-12-04 03:51:49 git status:
2026-12-04 03:51:49 DONE OVERALL=PASS
```

12행은 `gateway/docs/live-regression-attacks.json`의 `source_commit`을 되돌렸다고 적고, 그 다음 `git status:` 뒤에는 경로가 없다. 13행 직후 `git status --porcelain`도 비어 있다.

## 점검표와 다른 점

### 14행, 28행 기대 값

14행의 q531 결과는 `통과. 중복 0건, 기존 공백 구간 25개`이다. 28행은 기준 작업 사본에서 `LIVE-P` 20개, 접두어 없는 `P` 5개라고 적는다.

1행은 종료 코드 0이다. 첫째 줄의 중복 집합은 비어 있다. 마지막 줄의 `LIVE-P` 구간은 29개, `P` 구간은 5개, 합은 34개이다.

같은 식을 `c4efd92:security/properties.md`에 적용하면 `LIVE-P` 20개, `P` 5개, 합 25개이다. `c4efd92`는 점검표를 넣은 커밋이다. HEAD의 `LIVE-P` 최대 번호는 623이다. `(351, 369)`는 `(351, 360)`과 `(363, 369)`로 나뉘고, 361과 362가 그 사이에 있다. 구간 `(463, 469)`, `(475, 479)`, `(482, 489)`, `(508, 622)`가 더 있다.

### 19행 기대 값

19행의 q531 결과는 `7c3166131f6b5b6043075a6f5cf0b16b59702662` 일치이다. 6행의 p23 값은 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이고 `expected`와 `actual`이 같다. `.github/workflows/live-p23.yml`의 `expected_tree`와 `git rev-parse HEAD:gateway`도 이 값이다. 점검표 파일의 마지막 수정은 `c4efd92`이고, 그 커밋의 워크플로 핀은 `7c3166131f6b5b6043075a6f5cf0b16b59702662`이다. 이후 핀 갱신 `872902b`, `09068e3`, `45f2ddf`가 점검표의 해시 칸을 그대로 두었다.

### 24행 기대 값

24행의 q531 결과는 `1,480건 통과, 1건 건너뜀`이다. 11행 값은 `1593 passed, 1 failed, 1 skipped, 0 errors`이다. 건너뜀 1건은 같다. 통과 수는 1,593이고 실패는 1건이다. pytest 로그는 `29 xfailed`를 더 적는다.

12행은 120초 제한으로 끊겼다. 이전 기록의 pytest 두 번 `1469 passed, 1 skipped, 18 deselected, 29 xfailed`와 1,469와 18의 합은 이번 실행에서 다시 측정하지 않았다.

### 32행 경로

32행은 제품 코드 경로가 나올 때 `handoff/hr/mutlock2.sh`를 경유하고 실행기에 `--shards 3` 또는 그 이하를 주라고 적는다. 5행 stdout은 `gateway/gateway/demo.py`이고 종료 코드는 0이다. `FREEZE_BASE`와 HEAD 사이에 그 경로가 있다. 이 브랜치의 커밋은 그 파일을 수정하지 않는다. 작업 사본에서 `ls handoff/hr/mutlock2.sh`의 종료 코드는 2이고 stderr는 `ls: cannot access 'handoff/hr/mutlock2.sh': No such file or directory`이다. `git ls-files handoff/hr`도 비어 있다. 변이 검사는 실행하지 않았다. `--shards` 실행 출력은 없다.

### 옵션 이름과 순서

1행부터 10행과 13행의 종료 코드는 0이다. 11행 종료 코드는 1이다. 12행 종료 코드는 124이다. stderr에 모르는 옵션이라는 문구는 없다. 실행 순서는 표의 1행부터 13행까지이다. 9행 출력 순서는 `M3`, `M4`, `M5`, `M6`, `M7`, `M8`, `M9`, `M8-kakao`, `M9-2owner`, `B3`, `B3-x402`, `B3-x402-v1`, `B3-x402-sepolia`이다. 8행 노트 순서는 `S1`, `S2`, `S3`, `M9`이다.

## 이력 범위

10행 노트는 `baseline=32; shallow`이다. `git rev-parse --is-shallow-repository`는 `true`이다. 얕은 이력의 루트는 `b56a9fedfa25deb818e22ec349bc1e88bc6acd71`이고 `git rev-list --count HEAD`는 673이다. 34행은 동결 판정의 이력 범위를 후보 사본과 함께 적으라고 한다.

## 동결 뒤 변경 기준

40행 허용과 41행 금지는 명령이 없다. 이번 예행은 핀, 제품 코드, 공용 규칙, 기존 시험 기대값을 바꾸지 않았다. 커밋 파일은 예행 기록과 보고서이다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. M1 18단계 시험 2건은 `2 passed in 4.45s`이다. 공식 S1~S3 루트는 8행 로그의 세 해시이다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.
