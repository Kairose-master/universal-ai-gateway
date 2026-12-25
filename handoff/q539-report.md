보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `scripts/ci_gate.sh` | 기본 실행과 `--only rerecord`에서 게이트의 Python으로 `scripts/rerecord_scan.py --scan-dir media/explainer`를 호출한다. 종료 코드 0은 PASS로, 그 외의 종료 코드는 FAIL로 요약 표에 기록한다. |
| `docs/README.md` | 게이트 단계 목록과 `rerecord`의 점검 경로 및 통과 조건을 확인한다. |
| `handoff/q539-report.md` | 기준 SHA, 검증 결과, 구현 커밋을 기록한다. |

## 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `872902b76148a7c1fc5350a2c659b76fc5389a0e`였다. `feat/r21-multihost`의 같은 SHA에서 `/workspace/kakao-gateway/wt-q539` 작업 사본과 `q539-ci-gate-rerecord-stage` 브랜치를 만들었다.
- 동결일은 2026-12-09다.
- (속성 ID 없음). 단계 목록 시험은 스크립트에서 목록을 읽고 운영 문서의 단계 이름과 대조한다. `docs/README.md` 갱신으로 기존 시험이 새 이름을 검증한다.
- 제품 코드 변경이 없어 변이 검사가 필요하지 않다.

## 검증

- `bash -n scripts/ci_gate.sh` 및 `git diff --check`가 통과했다.
- `/home/box/gate-venv-t/bin/python -m pytest -q -n 4`로 `test_ci_gate_only_names.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 실행해 종료 코드 0을 확인했다.
- `scripts/ci_gate.sh --only rerecord`는 `rerecord PASS`와 `OVERALL: PASS`를 출력했다.
- 게이트 실행은 `GATE_PYTHON=/home/box/gate-venv-t/bin/python`으로 실행했다.

## `scripts/ci_gate.sh --skip-mutants` 요약

```text
STAGE     | RESULT | VALUE                                       | NOTE
pytest    | FAIL   | 1480 passed, 1 failed, 1 skipped, 0 errors  | see pytest.log
mutants   | SKIP   | -                                           | -
roots     | PASS   | 3/3 match                                   | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match
gitleaks  | PASS   | history=0 tree=0                            | baseline=32; shallow
p23       | PASS   | 865910f89a76fecfd65f1a87b82f6ac8e466c50e    | -
rerecord  | PASS   | -                                           | -
diffcheck | PASS   | clean                                       | -

OVERALL: FAIL
Logs: /tmp/q539.HSg5nu/full
```

게이트는 모든 선택 단계를 실행하고 종료 코드 1을 반환했다. pytest 실패는 `tests/test_readme_commands_exist.py::test_readme_commands_exist` 한 건이며, 작업 시작 SHA의 작업 사본에서 같은 시험과 두 오류를 재현했다.

- `scripts/ci_scenario_roots.py --help`는 `--help`를 런 이름으로 해석해 종료 코드 2를 반환했다.
- `python -m mesh.mcp_adapter --help`는 mesh-memory 환경 설정 오류로 종료 코드 1을 반환했다.
- 기준 재현 로그는 `/tmp/q539.HSg5nu/baseline-pytest.log`에 있다.

`roots`의 S1~S3 공식 핀은 3개 모두 일치했고, M9의 같은 시드 두 실행도 감사 루트가 일치했다. M1 18단계 감사 루트와 공식 핀 파일의 Git 차이는 0건이다. `p23`은 기준의 `gateway` 트리 SHA와 일치했다.

`scripts/ci_gate.sh --only pytest`에서도 같은 시험 한 건이 실패했다. 1,480건이 통과했고 1건을 건너뛰었으며 29건은 예상 실패였다. 로그는 `/tmp/q539.HSg5nu/pytest-only/pytest.log`에 있다.

## 커밋

구현 및 검증 결과 커밋은 `f340972f348d26232d1ab028ac044def1194bdec`이다.
