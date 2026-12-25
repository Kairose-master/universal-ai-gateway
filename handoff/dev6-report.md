# 개발6 보고: CI·회귀 게이트 (갱신 2026-12-02 KST)

- 브랜치 `ci/gate-automation-r12b`, 기준 `origin/integration/r12b` = `origin/main` = d604f0c6d2eda1f610863d9e6228e9d3e3188a63
- 이전 브랜치 `ci/gate-automation`(r12 기반, 56d15dd)은 고치지 않고 남겨 두었다.
- 이 보고서 작성 시점의 코드 커밋: `c46ba1a`. 최종 SHA는 개발총괄 전달 메시지에 적는다.
- 추가 파일: `scripts/ci_gate.sh`, `scripts/ci_audit_roots.py`, `scripts/ci_mutants_sharded.py`, `.github/workflows/gate.yml`, `security/gitleaks-baseline.json`, `handoff/dev6-flaky.md`, `handoff/dev6-p19-wait.patch`, `handoff/dev6-report.md`. `live-p23.yml`과 `gateway/`는 고치지 않았다.

## 게이트 표 (`--skip-mutants`, `-n 4`)

```
STAGE     | RESULT | VALUE                                       | NOTE
pytest    | PASS   | 689 passed, 0 failed, 0 skipped, 0 errors   | -
mutants   | SKIP   | -                                           | -
roots     | PASS   | 3/3 match                                   | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949
gitleaks  | PASS   | history=0 tree=0                            | baseline=32
p23       | PASS   | 5a562fa0512bb18ad88c056e2be1391e4a258d89    | -
diffcheck | PASS   | clean                                       | -
OVERALL: PASS
```

- gitleaks는 `gateway/.gitleaks.toml`(저장소 규칙)을 `--config`로 쓴다. 저장소 루트에서 실행하면 이 파일이 자동으로 적용되지 않아, 설정 없이 돌린 이전 게이트는 이력 0건이었다. 설정을 적용하면 이력 검사에서 074eb22의 `security/live-regression` 시험 카나리 `gateway-connection-token` 32건이 나온다.
- 이력 검사에만 `--baseline-path security/gitleaks-baseline.json`을 쓴다. 파일은 정확히 32건이고 지문(Fingerprint) 32개가 모두 다르다. 원본 `handoff/gitleaks-baseline-074eb22.json`에서 `Match`와 `Secret` 값만 `REDACTED`로 바꿨다. 값을 남기면 작업 트리 검사가 이 파일에서 64건을 잡기 때문이다. baseline 판정은 지문으로 하므로 이력 검사는 baseline 적용 후 0건이다.
- 작업 트리 검사는 baseline 없이 0건이다. 허용 목록(`.gitleaks.toml`)은 넓히지 않았다.
- pytest 689개는 `gateway/tests` 전체다(r12b 기준). 단계에 `--ignore-glob='*/test_attacks_c4.py'`를 넣었다. `test_attacks_c4.py`는 `security/live-regression/attacks/`에 있고 존재하지 않는 c4 브랜치 모듈(`test_c4_session_split` 등)을 import한다. `gateway/tests`만 수집하는 pytest 단계는 현재 이 파일을 수집하지 않아 제외가 실제로 걸리는 파일이 없다. 해제 조건은 c4 브랜치가 이 계열에 병합되는 것이다. 병합 후 `ci_gate.sh`의 `--ignore-glob` 줄과 주석을 지운다.
- p23은 d604f0c의 `live-p23.yml` `expected_tree`를 읽는다.

## p19 대기 수정을 이 브랜치에 넣지 않은 이유

`test_p19_isolation.py`는 `gateway/` 트리 안에 있어 파일 한 줄이라도 바꾸면 LIVE-P23 고정 트리 ID(5a562fa0…)가 달라진다. 실제로 수정을 얹은 상태에서 게이트 p23이 `cea5e0f7b8da7da6da65dee862995eeeb5c47433`로 실패했다. 수정은 `handoff/dev6-p19-wait.patch`(`git apply --check` 통과)로 보관했고, 적용하려면 `live-p23.yml`의 `expected_tree` 갱신이 함께 필요하다. 적용 시점과 새 트리 ID는 개발총괄과 보안 쪽이 정한다. 수정 내용: `_wait_for_signer` 폴링 한도와 `wait(timeout=…)` 4곳을 5초에서 20초로. 수정 전 6개 동시 실행은 6/6 실패, 수정 후 6/6 통과(2026-12-02 05:52 KST, load 12 근처).

## 변이

실측 결과 **88/90 통과**. 명령 `GATE_MUTANT_SHARDS=2 scripts/ci_gate.sh --only mutants`(`flock /workspace/kakao-gateway/handoff/hr/mutants.lock`, 2샤드), 코드 커밋 4bc6170 기준, 로그 `/tmp/dev6-work/out-mut`. 다른 일꾼의 변이 작업이 락을 잡고 있어 06:36 KST에 요청해 07:03 KST에 시작했고 07:21:59 KST에 끝났다(실행 시간 2746초, 대기 포함).

```
mutants   | PASS   | 88/90   | NOT_APPLIED=0; survived=N-E2,N-E8c
```

- 상태 집계: KILLED(P0) 17, KILLED(live) 70, KILLED(full) 1, SURVIVED 2, NOT_APPLIED 0. q94 보고서의 P0 17·LIVE 70·전체 pytest 1과 같다.
- 생존 변이: `N-E2`, `N-E8c`. q94 보고서가 기존 등가 변이로 판정한 두 ID와 같다.

## GitHub Actions

- `gate` run #2, id 46750791315, https://github.com/Kairose-master/kakao-ai-gateway/actions/runs/46750791315 — 결과 success(43초). 잡 `pytest, gitleaks, P23, diff check` success, 변이 잡은 push에서 skipped.
- 같은 커밋에서 `LIVE-P23` run 46750791509도 success.
- 변이 `workflow_dispatch`는 실행하지 않았다.

## 사용법

```
scripts/ci_gate.sh                       # 여섯 단계 전부
scripts/ci_gate.sh --skip-mutants        # push 용: 변이 제외
scripts/ci_gate.sh --only pytest,p23     # 선택한 단계만
scripts/ci_gate.sh --only mutants        # 변이만 (flock + 최대 4샤드, GATE_MUTANT_SHARDS=2로 2샤드)
scripts/ci_gate.sh --skip gitleaks,roots # 단계 제외
scripts/ci_gate.sh --list                # 단계 이름
```

단계 이름은 pytest, mutants, roots, gitleaks, p23, diffcheck이며 이 순서로 실행한다. 실패한 단계가 있어도 나머지를 계속 돌리고, 마지막에 한 표를 출력하며 하나라도 FAIL이면 종료 코드 1이다(잘못된 옵션은 2).

| 변수 | 기본값 | 용도 |
| --- | --- | --- |
| `GATE_PYTHON` | `$GATE_VENV/bin/python` 또는 `python3` | pytest·xdist가 설치된 인터프리터 |
| `GATE_JOBS` | 4 | pytest `-n` 값(4 초과는 4로 낮춤) |
| `GATE_MUTANTS_RUNNER` | 저장소 `security/live-regression/mutants/run_mutants.py` | 변이 러너(수정하지 않음) |
| `GATE_MUTANTS_LOCK` | `/workspace/kakao-gateway/handoff/hr/mutants.lock` | flock 파일(없으면 생성) |
| `GATE_MUTANT_SHARDS` | 4 | 샤드 수(최대 4) |
| `GATE_MIN_KILLED` | 88 | 변이 통과 기준 |
| `GATE_DIFF_BASE` | 없음 | 지정하면 `git diff --check BASE...HEAD`도 실행 |
| `GATE_OUT` | `mktemp -d` | 로그 디렉터리 |

`run_mutants.py`는 샤드 옵션이 없어 `scripts/ci_mutants_sharded.py`가 `MUTANTS` ID를 라운드로빈으로 나눠 `--only`와 별도 `--work`로 러너를 동시에 띄우고 `mutants.json`을 합친다. 샤드 하나라도 비정상 종료하면 그 ID는 미검출로 센다.

## 불안정 테스트 요약 (상세 `handoff/dev6-flaky.md`)

- `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`: 서명자 프로세스를 3번 새로 띄우고 고정 5초 대기를 쓴다. 부하가 높으면 `duplicate.wait(timeout=5)`에서 `TimeoutExpired`가 난다(수정 전 단일 테스트 6개 동시 실행 시 6/6 재현). 소켓 경로는 `tmp_path`로 테스트마다 달라 충돌하지 않는다. `Address already in use`는 duplicate 서명자가 살아 있는 리스너를 만났을 때 내는 정상 stderr다.
- `test_p19_signer_preserves_non_socket_paths[file|symlink]`: 같은 5초 한도. 실패는 관찰하지 못한 잠재 위험.
- 수정은 위 패치에 있으나 트리 고정 때문에 이 브랜치에는 포함하지 않았다.
