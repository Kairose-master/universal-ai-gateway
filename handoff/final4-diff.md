# final4 단계 비교

기준은 작업 시작 시점의 `integration/r21` 커밋 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이다. 아래 번호는 기준 시점의 실행 순서다. `→` 뒤는 q524 반영 후 명령이다. `—`는 해당 단계가 없음을 뜻한다.

`F`는 두 final4의 `LOGDIR`(기본 `/tmp/r13-verify`)이고, `C`는 `ci_gate.sh`의 `GATE_OUT`(미설정 시 `mktemp -d`)이다. 두 final4는 `F/final4.log`에 상태와 종료 코드를 모은다. CI는 `C/summary.txt`에 단계별 결과를 기록한다. 표의 `F/`와 `C/`는 이 경로를 가리킨다.

| 단계 | 저장소 밖 final4 | scripts/final4.sh | ci_gate.sh | 명령 | 로그 위치 |
| --- | --- | --- | --- | --- | --- |
| gateway pytest, 작업용 TMPDIR | 1 | 1 | 1 `pytest`는 한 번 실행 | final4는 gateway에서 `$PY -m pytest -o addopts= -p no:cacheprovider -m 'not mutation' -q --basetemp=$TMPDIR/bt-e-default`를 `TMPDIR=/home/box/tmp-rev`로 실행한다. CI는 gateway에서 `DEMO_MODE=1 PYTHONDONTWRITEBYTECODE=1 "$py" -m pytest -n "$jobs" -p no:cacheprovider`를 실행한다. CI는 해당 환경의 TMPDIR을 상속하고, xdist가 없으면 직렬로 실행한다. C4 모듈 부재 시 C4 시험 제외 옵션을 더한다. | `F/e-pt-default.log`, `C/pytest.log` |
| gateway pytest, /tmp | 2 | 2 | — | 위 final4 pytest 명령을 `TMPDIR=/tmp`, `--basetemp=$TMPDIR/bt-e-tmp`로 실행한다. | `F/e-pt-tmp.log` |
| web 채팅 pytest | 3 | 3 | — | 저장소 루트에서 `PYTHONPATH=$R/gateway:$R $PY -m pytest -o addopts= -p no:cacheprovider -q web/chat/tests` | `F/e-web.log` |
| SDK pytest | 4 | 4 | — | `$R/sdk`에서 `PYTHONPATH=$R/gateway:$R $PY -m pytest -o addopts= -p no:cacheprovider -q tests conformance` | `F/e-sdk.log` |
| 배포 pytest | 5 | 5 | — | 저장소 루트에서 `PYTHONPATH=$R/gateway:$R $PY -m pytest -o addopts= -p no:cacheprovider -q deploy/tests` | `F/e-deploy.log` |
| mesh pytest | 6 | 6 | — | 저장소 루트에서 `PYTHONPATH=$R/gateway:$R $PY -m pytest -o addopts= -p no:cacheprovider -q mesh/tests` | `F/e-mesh.log` |
| web mesh pytest | 7 | 7 | — | 저장소 루트에서 `PYTHONPATH=$R/gateway:$R $PY -m pytest -o addopts= -p no:cacheprovider -q web/mesh/tests` | `F/e-webmesh.log` |
| 보안 회귀 시험 | 8 | 8 | — | `TMPDIR=/tmp $PY scripts/ci_attacks.py --python $PY --jobs 1 --no-netns` | `F/e-atk.log` |
| 데모 재현성 | 9 | 9 | — | `DEMO_PYTHON=$PY bash demo/repro.sh` | `F/e-repro.log` |
| 감사 루트 | 10 | 10, 검증 명령 교체 | 3 `roots`의 첫 명령 | 저장소 밖 final4는 gateway에서 `PYTHONPATH=. $PY "$R/scripts/ci_audit_roots.py"`를 실행한다. 추적 final4는 `PYTHONPATH=. $PY /tmp/r13-verify/roots9.py` → 저장소 밖과 동일한 명령이다. CI는 gateway에서 `"$py" "$root/scripts/ci_audit_roots.py"`를 실행한다. | `F/e-roots.log`, `C/roots.log` |
| M9 감사 루트 | — | 11 | 3 `roots`의 둘째 명령 | 저장소 루트에서 추적 final4는 `"$PY" scripts/ci_scenario_roots.py M9`, CI는 `"$py" "$root/scripts/ci_scenario_roots.py" M9`를 실행한다. | `F/e-m9-roots.log`, `C/roots.log` |
| P23 트리 핀 | 11 | 12 | 5 `p23` | `git rev-parse HEAD:gateway`를 `.github/workflows/live-p23.yml`의 `expected_tree`와 대조한다. CI는 `git ls-tree HEAD -- core .gitmodules`로 두 엔트리의 부재도 확인한다. | `F/final4.log`, `C/p23.log` |
| gitleaks | 12 | 13 | 4 `gitleaks` | `gitleaks git`과 `gitleaks dir`에 `--no-banner --redact --config gateway/.gitleaks.toml --report-format json`을 적용한다. 이력 검사에는 `--baseline-path security/gitleaks-baseline.json`을 더한다. CI는 두 보고서의 항목 수도 확인한다. | `F/e-gitleaks-git.log`, `F/e-gitleaks-dir.log`, `C/gitleaks.log`, 양쪽의 `gitleaks-{git,dir}.json` |
| 공백 오류 검사 | 13 | 14 | 6 `diffcheck` | `git diff --check HEAD`. CI는 유효한 `GATE_DIFF_BASE` 설정 시 `git diff --check "$GATE_DIFF_BASE...HEAD" --`도 실행한다. | `F/e-diffcheck.log`, `C/diffcheck.log` |
| 회귀 결과 파일 확인 | 14 | 15 | — | `git diff -- gateway/docs/live-regression-attacks.json`으로 확인한다. `source_commit`만 달라지면 해당 파일을 `git checkout --`으로 복구하고, 그 외 차이는 실패 처리한다. | `F/final4.log` |
| 변이 검사 | — | — | 2 `mutants` | `flock --no-fork -- "$lock" "$py" "$root/scripts/ci_mutants_sharded.py" --runner "$runner" --src "$root/gateway" --work "$out/mutants" --python "$py" --shards "$shards"`. 샤드 수 상한은 4이며 문턱 설정 시 `--min-killed`를 더한다. | `C/mutants.log`, `C/mutants/mutants.json`, `C/mutants.json` |

## 추적 final4 실행

`/workspace/kakao-gateway/wt-q524`의 저장소 루트에서 다음 명령을 한 번 실행했다.

```bash
LOGDIR=/tmp/q524-final4.RDQTA7 R=/workspace/kakao-gateway/wt-q524 PY=/home/box/gate-venv-t/bin/python scripts/final4.sh
```

종합 로그는 `/tmp/q524-final4.RDQTA7/final4.log`다.

| 실행 단계 | 결과 |
| --- | --- |
| gateway pytest, TMPDIR 두 환경 | 각각 1,458건 통과, 1건 건너뜀, 18건 제외, 29건 예상 실패 |
| web 채팅, SDK, 배포, mesh | 각각 101건, 75건, 44건, 94건 통과 |
| web mesh | 12건 통과, 1건 실패 |
| 보안 회귀 시험 | 1,374건 수집, 1,362건 통과, 12건 예상 실패, 종료 코드 0 |
| 데모 재현성 | 7개 시나리오 각각 10/10 일치, 종료 코드 0 |
| 동기화한 S1~S3 감사 루트 | `ROOTS 3/3 match`, 종료 코드 0. 세 루트와 자동 처리·보류 건수가 공식 핀에 일치했다. |
| M9 감사 루트 | `M9 감사 루트 일치`, 종료 코드 0. 같은 시드로 실행한 두 결과가 핀과 일치했다. |
| P23 트리 핀 | `63f2c74588cddbc946989957ad4005e76bc87add` 일치 |
| gitleaks | 이력과 작업 트리 모두 종료 코드 0 |
| 공백 오류 검사 | 종료 코드 0 |
| 회귀 결과 파일 확인 | 시험이 갱신한 `source_commit`을 스크립트가 복구했다. |

전체 결과는 `OVERALL=FAIL`, 종료 코드 1이다. `web/mesh/tests/test_reason_table.py::test_live_p350_fixture_reason_display`에서 M8의 `args_not_in_plan`을 검사할 때 시험은 일반 사유 문구를 기대했고 UI는 전용 문구를 반환했다. 기준 커밋에서 `web/mesh`를 추출해 같은 시험을 실행했을 때도 동일하게 실패했다. 기준 재현 로그는 `/tmp/q524-baseline.Qab7HZ/pytest.log`다.
