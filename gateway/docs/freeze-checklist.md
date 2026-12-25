# 동결 체크리스트 (12/10 `contest-freeze`부터 12/21 결과 발표까지)

`plan.md` §11(제출 직전 체크리스트)의 후속 문서. 기간: 12/10(목) 동결 태그부터 12/21(월) 14:00 결과 발표까지.
일정 근거는 `plan.md` §1.2, 리허설 기록은 `docs/evidence/endpoint-watch-rehearsal.md`.

## 0. 자리표시자

| 이름 | 값 |
| --- | --- |
| `<BUILDER_ENDPOINT_URL>` | 빌더 배포 주소 (12/4 가이드 확인 뒤 기입) |
| `<WATCH_TOKEN_ENV>` | 가이드가 요청 인증을 요구할 때만 `GATEWAY_WATCH_TOKEN`에 넣는다. 값은 이 문서·로그에 적지 않는다 |
| `<OFFICE_CONTACT>` | 사무국 연락 창구 (공고 기준으로 기입) |
| `<WATCH_OWNER>` | 일일 확인 담당 |

## 1. v3 기준값 (seed 42)

```
S1 sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
```

이 값은 `scripts/endpoint_watch.py`의 `EXPECTED_V3`와 같다. 동결 뒤에는 둘 다 바꾸지 않는다.

## 2. 동결 시점 (12/10)

- [ ] `contest-freeze` 태그 커밋 SHA를 기록한다: `<FREEZE_SHA>`
- [ ] 배포본이 그 SHA로 만든 이미지(또는 빌더 산출물)인지 확인한다
- [ ] 배포 방식에서 토큰 표를 넘기는 경로를 확인한다. 인라인 JSON은 `{`로 시작하면 JSON으로 파싱된다. 컨테이너에서는 파일 경로 또는 `--env-file`을 권고한다. 리허설 기록 §1.1의 255바이트 실패는 그 시각 트리의 동작이다.
- [ ] `endpoint_watch.py` 1회 PASS와, `scripts/repro_10x.sh`의 공식 10회 재현 통과를 기록한다. 이미 떠 있는 HTTP 서버에 `replay_audit_root.py`를 보내는 확인은 캐시를 탈 수 있으므로, 공식 재현 기록과 구분해 적는다
- [ ] 12/11 15:00 마감 전 최종 제출. 그 뒤로는 재제출하지 않는다

`scripts/ci_gate.sh --only`는 쉼표로 구분한 단계 이름을 받는다.

게이트 단계: `pytest`, `mutants`, `roots`, `gitleaks`, `p23`, `diffcheck`

- `pytest`는 `gateway/`에서 데모 모드로 pytest를 실행하고 결과를 집계한다.
- `mutants`는 파일 잠금 아래 변이 시험을 샤드로 실행하고 검출 수를 기준과 비교한다. 전체 변이 실행은 handoff/hr/mutlock2.sh 경유 전역 3샤드만 사용한다.
- `roots`는 S1~S3의 감사 루트와 자동·보류 단계 수, 통과 여부를 기록된 값과 비교한다.
- `gitleaks`는 Git 이력과 작업 트리에서 비밀 유출을 검사하며, 기준 목록은 이력 검사에만 적용한다.
- `p23`은 HEAD의 `gateway` 트리 SHA를 워크플로의 `expected_tree`와 비교하고 최상위 `core`와 `.gitmodules`가 없는지 확인한다.
- `diffcheck`는 HEAD 대비 작업 트리의 공백 오류를 검사하고, 유효한 `GATE_DIFF_BASE`가 지정되면 기준과 HEAD 사이도 검사한다.

## 3. 매일 확인 (12/11 – 12/21)

하루 1회 이상, 심사 기간(12/15–12/18)에는 오전·오후 2회.

```
GATEWAY_DEMO_BASE_URL=<BUILDER_ENDPOINT_URL> python scripts/endpoint_watch.py
```

| 결과 | 종료 코드 | 조치 |
| --- | --- | --- |
| `PASS health=ok S1=v3 S2=v3 S3=v3` | 0 | 날짜·시각(KST)·판정 한 줄을 기록 |
| `FAIL ...` 판정 불일치 | 1 | 10분 뒤 1회 재확인. 다시 1이면 §5 |
| `FAIL base_url=empty` | 2 | 확인 환경 설정 오류. URL을 넣고 다시 실행 |
| `FAIL unreachable (...)` | 3 | 확인자 네트워크를 점검하고 다른 망에서 재확인. 다시 3이면 §5 |

이미 배포된 HTTP 엔드포인트에 `scripts/replay_audit_root.py`(S1–S3 각 10회)를 보내는 날은 아래와 같다. 이 확인은 서버 캐시를 탈 수 있다. 새 프로세스에서 다시 계산한 기록은 `scripts/repro_10x.sh`로 남긴다.

- 12/11 제출 직후 1회
- 12/14 심사 전날 1회
- `endpoint_watch.py`가 0 이외로 끝난 뒤 복구를 확인할 때
- 빌더 공지에 플랫폼 점검·재시작이 있었을 때

```
GATEWAY_DEMO_BASE_URL=<BUILDER_ENDPOINT_URL> python scripts/replay_audit_root.py
```

두 스크립트는 공식 S1–S3 seed 42 요청만 보낸다. 다른 변경 요청을 엔드포인트에 보내지 않는다.

참고: 지금의 `/demo/health`·`/demo/run`은 요청 토큰을 확인하지 않아 위조 Bearer로도 PASS가 나온다. 가이드가 인증을 정하면 위 표에 인증 실패 확인 항목을 더한다.

## 4. 동결 뒤 바꾸지 않는 것

- 코드 전체(게이트웨이·어댑터·스크립트·정책·`Dockerfile`)
- 공식 픽스처(`fixtures/`)와 서명
- `audit_root` v3 값과 `EXPECTED_V3`
- 배포 엔드포인트의 동작: URL, 경로, 응답 형식, 환경 변수, 워커 수, 재배포
- 제출한 기획서 PDF, 시연 영상 링크와 영상 파일, 「연결 정보」칸

제출 뒤 수정한 작품은 심사에서 제외될 수 있다. 오타·문서 개선도 12/21 이후로 미룬다. 저장소 기록이 필요하면 태그 이후 커밋을 배포에 반영하지 않는 범위에서만 남긴다.

## 5. 장애 대응

- 빌더 플랫폼 장애(배포 주소 응답 없음, 플랫폼 오류 화면)로 보이면 작품을 고치거나 재배포하지 않는다
- 증상, 첫 발견 시각(KST), `endpoint_watch.py` 한 줄 판정과 종료 코드를 정리해 `<OFFICE_CONTACT>`에 알린다
- 사무국 안내를 받은 범위에서만 조치하고, 안내 내용과 시각을 기록한다
- 복구 뒤 `endpoint_watch.py`를 다시 돌려 PASS를 기록한다. 로컬에서 다시 계산한 확인이 필요하면 `scripts/repro_10x.sh`를 쓴다.
- 기록과 연락문에 토큰·비밀 파일 경로·env-file 내용을 넣지 않는다

## 6. 기록 양식

```
YYYY-MM-DD HH:MM KST | endpoint_watch exit=<0|1|2|3> | <한 줄 판정> | replay=<생략|0|1|3> | <WATCH_OWNER>
```
