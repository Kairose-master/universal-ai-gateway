# 개발 7번 보고: B-C11 지표 스크립트 (P76)

## 브랜치
- `feature/metrics-r12b`, 기준 `main`/`integration/r12b` `d604f0c6d2eda1f610863d9e6228e9d3e3188a63`.
- 이전 브랜치 `feature/metrics`(기준 `integration/r12` `e9d2e5e`, HEAD `1b1fd85`)의 커밋 두 개를 `d604f0c` 위로 다시 올렸다. force push는 하지 않았다.
- 이 브랜치의 커밋: `a188858` 지표 스크립트, `af7d2ed` 이전 보고서, `438f935` 테스트 이동과 계약 서술. 이 보고서는 그 위의 커밋에 담았다.

## 현황
- 기준 트리에 C11의 앞 두 지표(미중재 경로 수, 정당한 작업 차단 비율)가 이미 있다. 위치는 `gateway/scripts/metrics.py`이고 `scripts/metrics.py`가 이를 호출한다. 두 파일은 고치지 않았다.
- 세 번째 지표(오너당 누출 비트)는 `scripts/metrics_leak_bits.py`에 있다.
- 테스트는 개발총괄 허용에 따라 `gateway/tests/test_c11_leak_bits.py`로 옮겨 기본 pytest 수집에 넣었다.
- `docs/contract.md` §13(P76)에 세 번째 지표 서술을 넣었다.
- `live_regression_attacks`는 개발6 배정이라 손대지 않았다.
- 백로그 `handoff/hr/backlog.md`는 저장소에 없다. 공용 사본의 진행 중 목록에 이전에 넣은 `개발7 지표: feature/metrics (B-C11 …) 진행 중(개발7)` 줄은 그대로 두었다. 브랜치 이름만 이 보고서에서 `feature/metrics-r12b`로 적는다.

## 구현
- 실행: 저장소 루트에서 `C11_METRICS=1 python scripts/metrics_leak_bits.py`. 설정이 없으면 출력 없이 종료 코드 0이다. 출력 형식은 기존 `metrics.py`와 같다(첫 줄 정렬 키 JSON, 둘째 줄 `sha256:` 해시).
- 오너마다 두 값을 잰다.
  - `declassified_bits`: 전체 S1 실행의 감사 기록에서 오너 서명 규칙 `busyfree-bits.v1`로 허용된 가용성 질의 수에 질의당 비트 수(스키마 `slots_bool4`에서 파싱한 4)를 곱한 값.
  - `undeclassified_bits`: 다른 오너 둘과 orchestrator가 `gw.calendar.read`(슬롯 s1~s4)와 `gw.calendar.availability`를 `plan_loaded`와 `after_s1` 두 상태에서 호출해 받은 대상 오너의 슬롯 수. 응답이 allow이고 일정 데이터를 담고 감사 기록의 오너가 관찰자와 다를 때 센다.
  - 그 밖에 `queries`, `one_bit_queries`(두 값의 합), `probes`, `allowed`, `repeat_allowed`(S1 뒤 같은 오너의 재질의 allow 횟수)를 기록한다.
- 고정 시드 42에서 같은 바이트가 나온다. 출력 해시 `sha256:1b562905be565cfd4a0da77a4694c7b6f4679ddb5709f91bce123944d45d2447`.
- 측정값: 오너 A·B·C 모두 `declassified_bits` 4, `undeclassified_bits` 0, `one_bit_queries` 4, `probes` 30, `repeat_allowed` 0, `max_undeclassified_bits` 0. `allowed`는 오너마다 2다. `plan_loaded` 상태에서 다른 관찰자가 대상 오너를 지정해 availability를 호출하면 게이트웨이가 호출자 자신의 가용성을 돌려주고, 이 응답은 누출로 세지 않는다(감사 기록의 오너가 관찰자).

## 검증 결과 (`feature/metrics-r12b`, 기준 `d604f0c`)
| 항목 | 결과 |
|---|---|
| pytest 전체 `-n 4` (`gateway/`) | 690개 수집, 종료 코드 0(새 테스트 `tests/test_c11_leak_bits.py` 포함) |
| q94 해시 루트(S1·S2·S3 각 10회, LIVE 3종 각 10회) | r12b 기준 기록(`/tmp/kakao-dev7-verify/roots-base.log`, `/tmp/kakao-dev4-r12b-verify/official-roots.log`·`live-roots.log`)과 전부 일치 |
| gitleaks 작업 트리(`gitleaks dir -c gateway/.gitleaks.toml`) | 0건 |
| gitleaks 이력(`gitleaks git --log-opts=--all`, baseline `handoff/gitleaks-baseline-074eb22.json`) | 0건 |
| `git diff --check` | 통과 |
| LIVE-P23 `gateway/` 트리 ID | `429485c6029eefd9f7c7dafd39411a51d7028d8f`. 기준 `d604f0c`의 고정값 `5a562fa0512bb18ad88c056e2be1391e4a258d89`에서, 테스트 이동과 `docs/contract.md` 수정으로 바뀌었다. `live-p23.yml`의 핀은 고치지 않았다. |
| 변이 검사 88/90 이상 | 이 HEAD로 `mutants.lock` 대기열에 다시 걸어 두었다. 아래 참조 |

## 변이 검사 상태
- 이전 기준(`e9d2e5e`의 `gateway/` 트리, 테스트 이동 전)에서 이미 끝난 실행은 88/90이었다(KILLED(P0) 17, KILLED(live) 70, KILLED(full) 1, SURVIVED 2: `N-E2`, `N-E8c`). 프로세스는 06:48 KST에 종료되어 있어 별도로 죽이지 않았다. 이 점수는 현재 트리의 공식 값이 아니다.
- 현재 HEAD의 공식 실행은 `flock /workspace/kakao-gateway/handoff/hr/mutants.lock /tmp/dev7-metrics-notes/r12b-mut.sh`로 대기열에 올려 두었다. `run_mutants.py`는 수정하지 않았고 샤드는 4개다.
- 완료 표시: `/tmp/dev7-metrics-notes/r12b-mut.done`
- 판정 집계: `/tmp/dev7-metrics-notes/r12b-mut-summary.txt`
- 샤드 로그: `/tmp/dev7-metrics-notes/r12b-mut-{0..3}.log`
- 작업 디렉터리: `/tmp/dev7-metrics-r12b-mut/s{0..3}`

## 남은 확인
- `live-p23.yml`의 `expected_tree`를 새 트리 ID `429485c6029eefd9f7c7dafd39411a51d7028d8f`로 바꿀지는 통합 쪽에서 판단해 달라.
