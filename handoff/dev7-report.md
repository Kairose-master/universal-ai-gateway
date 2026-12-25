# 개발 7번 보고: C4 읽기·쓰기 세션 분리 (r12b 기준)

## 브랜치
- 기준: `main` = `integration/r12b` `d604f0c6d2eda1f610863d9e6228e9d3e3188a63`.
- 구현: `dev7/c4-impl-r12b`. `dev7/c4-impl-draft`의 C4 커밋을 d604f0c 위에 cherry-pick했고 충돌은 없었다. main·integration에 병합하지 않았고 force push를 쓰지 않았다.
- 설계: `dev7/c4-session-split-r12b`. 설계 문서 커밋을 같은 기준 위에 cherry-pick했다.
- 옛 기준 대기열 작업 `mut-run2.sh`(PID 2726737)만 종료해 대기열에서 뺐다. 다른 봇의 락과 프로세스는 건드리지 않았다.

## 커밋 (구현 브랜치, d604f0c 위)
| SHA | 내용 |
| --- | --- |
| b62ccc1 | 초안 구현(세션 taint, IR 규칙, 요약, 계약 15장, P61~P63 기본 시험) |
| ff675a3 | C3 fail-closed, C2 caveat 데이터, 계약 336줄·F6 문구 |
| f2824e0 | 기밀 축과 리뷰 9.2장 시험 추가 |
| 79be80d | 공격 시험 20개를 F-R2 형식으로 `security/live-regression/attacks/test_attacks_c4.py`에 추가(C1·F3는 재현+기대 xfail) |
| 930e951 | C1 서명 HTML 세션 배지·완화 경고. 세션 없는 IR HTML 바이트 유지. test_a1을 기대로 뒤집고 재현·xfail을 제거 |
| a735601 | C2 `_pending_block`과 `owner_approve.py`에 `read_session_integ`·`read_session_nodes` 노출 |
| 9d12070 | F3 감사 선택 필드 `session`(`_ENDORSEMENT_FIELDS`와 같은 방식). 쓰기 호출에만 기록 |
| 03ef717 | F3 기대 시험을 대기 중인 쓰기 호출 레코드까지 포함하도록 수정 |
| 7363fbb | 9번째 루트: `live_e2e --example split`(상수 결제 분리 IR) |
| (이 보고) | `handoff/dev7-report.md` |

## 게이트 (구현 트리)
| 항목 | 결과 |
| --- | --- |
| pytest 전체 | 713개 통과, 실패 0(직렬, 36초). xdist는 설치되어 있지 않아 `-n`을 쓰지 않았다 |
| q94 루트 8개 | `d604f0c` 기준과 동일. S1/S2/S3, 기본·보증·pay-ext 모두 10회 재현에서 값 1개 |
| 9번째 루트(분리 IR 상수 결제) | `sha256:1f4c271d23cdf544728a53d1af90358e4b26a27013cfc94b359f1daecc4e66e2`. 10회 재현에서 값 1개. 기존 8개는 그대로다 |
| gitleaks | `handoff/gitleaks-baseline-074eb22.json`을 쓰는 git 이력 0, dir 0 |
| `git diff --check` | 통과 |
| 변이 앵커 90개 | 모두 적용 가능. 원본 러너 sha256 `1774505f1163c3f4bbff65f6c95ca7e80c2264dde2f64130b518b95ff0066559` |
| LIVE-P23 `gateway/` 트리 ID | `79de37ea925fd1ffe42b6a7b2a01e1231f871346`. 최종 값은 개발총괄이 통합 때 다시 계산한다 |
| 공식 변이 | 원본 88/90(기준선과 같음). 사본 N-C4a~n 14개 모두 잡힘. 러너 sha256 전후 일치 |

## 조건별 처리
| 조건 | 처리 |
| --- | --- |
| C1 | 구현했다. `live_summary_view._step`에 기존 `.badge` 클래스로 `세션 read`/`세션 write`를 붙이고, 분리 IR의 서명 화면 상단에 완화 경고를 넣었다. `_STYLES`는 바꾸지 않았다. 세션 없는 `live-quote-pay-notify.json` HTML sha256은 `6ce47f7fcb565b29b3cdda8d4a295d28700a883a3317b6de545cf9279a957d87`로 유지된다. test_a1을 기대로 뒤집었다 |
| C2 | 데이터와 화면을 구현했다. `LiveGateway._pend`가 caveats에 기록하고, `_pending_block`이 내보내고, `owner_approve.review_t2`가 "읽기 세션 무결성"·"읽기 세션 노드"를 출력한다. 세션 없는 대기 블록은 그대로다. `contract.md` T2 문장도 분리 IR 의미로 고쳤다 |
| C3 | 구현했다. 알 수 없는 `session`은 `schema_violation`, `call()` 진입 때 남은 `_scope`는 `RuntimeError`, 범위 없는 `taint()`는 합산 복사본을 돌려준다 |
| C4 | 기밀 축은 외부 T1 쓰기 도구가 `ids`로 L3 청크를 참조하면 `no_write_down`이다. `test_c4_session_split.py`는 15개 함수다 |
| C5 | 사본 러너 `/tmp/kakao-dev7-verify/run_mutants_c4.py`에 N-C4a~n 14개. 원본은 수정하지 않았다. 14개 모두 KILLED |
| F3 | 구현했다. `audit.py`에 `_SESSION_FIELDS={"session"}`을 두고, `_audit`가 쓰기 범위 호출에만 `session=write`를 넘긴다. 세션 없는 레코드는 키를 생략한다. 기존 8개 루트가 이를 뒷받침한다 |
| F6 | 설계서와 `contract.md`를 "기록"으로 고쳤다 |

## 공격 테스트
파일을 `security/live-regression/attacks/test_attacks_c4.py`에 넣었다. 실행은 이 파일을 `gateway/tests/live/`에 복사해 돌린다. C1·F3는 F-R2(재현/기대, `xfail(strict=True, raises=AssertionError)`)로 넣었다가, 해당 수정 커밋에서 기대로 뒤집고 xfail을 제거했다. a2~a12·b1은 이미 구현된 속성을 바로 단언한다. 복사본에서 21개가 통과했다(매개변수화 포함, 원래 20개 + F3 필드 시험).

## C7 함수 접촉 여부
`live.py`의 `load_live_plan`, `plan_already_loaded` 본문을 고치지 않았다. `enforce.py`는 설계서 7.1 함수와 F3를 위한 `_audit`만 고쳤다.

## 9번째 루트
흐름: 분리 IR(`tests/live/fixtures/ir/live-split-const-pay.json`)에서 오너 A가 견적을 읽고, 상수 금액 T2를 승인 뒤 결제 1회. `scripts/live_e2e.py --example split`. 기존 default·endorse·pay-ext 분기는 그대로다.

## 공식 변이 결과

대상 트리: `a59003f0cc56f7709f40cd290260ba6bdff167f0`(`gateway/` `79de37ea925fd1ffe42b6a7b2a01e1231f871346`). 첫 `flock mutants.lock` 등록은 스크립트의 `set -e`와 명령 치환 `[ ] &&` 체인 때문에 락 획득 직후 종료되었다. `mut-run-r12b.sh`를 `case`로 고치고 `bash -n`과 `DRY_RUN=1`으로 샤드 인자만 확인한 뒤, 2026-12-02 07:42 KST에 `handoff/hr/mutlock2.sh`로 다시 등록했다. 슬롯 2를 07:42:29에 얻어 07:55:54에 해제했다(wait_rc=0). 실행마다 샤드 4개, `--work`는 `/tmp/kakao-dev7-verify/mutr12-*`와 `mutc4r12-*`이다.

원본 러너 `security/live-regression/mutants/run_mutants.py`는 수정하지 않았다. sha256 전후 모두 `1774505f1163c3f4bbff65f6c95ca7e80c2264dde2f64130b518b95ff0066559`로 같다.

| 집합 | 결과 |
| --- | --- |
| 원본 90개(4샤드) | KILLED 89, SURVIVED 1(`N-E8c`). 샤드 기록에서 `N-E2`는 KILLED(full)였다 |
| `N-E2` 단독 재실행 | SURVIVED(P0 25 통과, live 427 통과). worker-rules에 따라 이 값을 공식으로 친다 |
| 공식 원본 점수 | 88/90. 기준선과 같다. SURVIVED는 `N-E2`, `N-E8c`(알려진 동등 변이) |
| N-C4a~n 14개 | 모두 KILLED |

`N-E2` 단독 재실행도 `mutlock2.sh` 슬롯 2로 08:03:18~08:04:23에 돌렸다. `--work`는 `/tmp/kakao-dev7-verify/mut-ne2-solo`이다.

## r13 병합: dev7/c4-on-send-r13 (개발1 7e5a928 + C4 0fd89cb)

작업 사본 `/tmp/Kakao_개발7/kakao-ai-gateway`. `feature/real-send-hardening-main`의 `7e5a928`에서 `dev7/c4-on-send-r13`을 만들고 `0fd89cb`를 `git merge --no-ff`로 한 번 병합했다(병합 커밋 `587acbb`). 리베이스와 force push는 쓰지 않았다.

### 충돌과 해결
| 파일 | 해결 |
| --- | --- |
| `gateway/gateway/audit.py` | `_SESSION_FIELDS={"session"}`을 유지하고 `_OPTIONAL_FIELDS = _ENDORSEMENT_FIELDS \| _SESSION_FIELDS \| {"send_mode"}`로 합쳤다. `_check_fields`는 send_mode 분기와 session 분기를 둘 다 둔다. `AuditLog.append`의 미지 필드 검사는 `_OPTIONAL_FIELDS` 기준이다. session 값 검증(read/write, 없으면 키 없음)은 C4 원래 규칙이다. 직렬화(`chain_hash`, JCS)는 바꾸지 않았다 |
| `gateway/gateway/enforce.py` `_audit` | send_mode 기록과 `session=write` 기록을 둘 다 남긴다 |
| `gateway/gateway/enforce.py` `call()` | 개발1의 `_EffectAuditUnavailable` 처리와 `_ExternalEffectDenied` 처리를 그대로 두고, 바깥에 C4의 `try/finally`(`self._scope = None`)를 씌웠다 |

### 병합 후 시험 수정
`test_attacks_c4.py::test_b1_non_task_transition_id_with_pay_tool`은 `KeyError`를 기대했다. 개발1 쪽 `4088022`(N1)가 비과업 전이 id의 결제 호출을 감사된 `transition_not_in_plan` 거부로 바꿨으므로, 시험을 같은 기대(`TRANSITION_NOT_IN_PLAN`, 감사 +1, `_scope is None`, 결제 0회)로 고쳤다. 커밋 `Update C4 attack b1 ...`.

### 게이트
| 항목 | 결과 |
| --- | --- |
| pytest 전체(`gateway/`, 직렬) | 721개 통과, 실패 0 |
| 공격 회귀(`security/live-regression/attacks` 전체를 `tests/live/`에 복사, `unshare -rn env -i`) | 1050 통과, XFAIL 3(extmcp F1·F2·F5), 실패 1(`test_attacks15::test_m1`). m1은 `unshare -r`의 가짜 root 때문에 `7e5a928` 단독에서도 같게 실패하고, 일반 사용자 셸에서는 통과한다. `test_attacks_c4.py`는 모두 통과 |
| q94 루트 8개 | `7e5a928`과 병합본이 동일. S1 `27183bff…`, S2 `5a57d162…`, S3 `3f48bae7…`, 기본 `6db22b5d…`, 보증 `559f7888…`, pay-ext `7039bee4…` 등 10회 재현에서 값 1개 |
| 9번째 루트(split) | `sha256:1f4c271d23cdf544728a53d1af90358e4b26a27013cfc94b359f1daecc4e66e2` 일치, 10회 재현 값 1개 |
| gitleaks | `handoff/gitleaks-baseline-074eb22.json` 기준 git 이력 0, dir 0 |
| LIVE-P23 `gateway/` 트리 ID | `e471c67ba325b1d883843c8a03d5f5f707da49c1`(`7e5a928`은 `26a7f027…`). `live-p23.yml`의 핀을 이 값으로 고쳤다 |
| `git diff --check` | 통과 |
| 변이 검사 | 돌리지 않았다. r13 빌드에서 한 번에 돌린다 |

병합 결과에서 양쪽 원본에 없는 줄은 `audit.py` 1줄(`_OPTIONAL_FIELDS` 합침)과 `enforce.py` 9줄(`call()` 중첩 들여쓰기로 옮겨진 `_execute` 호출과 `_EffectAuditUnavailable` 처리)이다. 새 로직은 없다.
