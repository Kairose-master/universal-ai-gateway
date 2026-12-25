보안 감사 대상

- `gateway/tests/test_ci_gate_stages.py`에서 단계 목록, 선택, 건너뛰기, 종료 코드 및 실패 주입 결과를 확인한다.
- `security/properties.md`에서 LIVE-P503과 시험 노드의 연결을 확인한다.
- `handoff/q637-report.md`에 실행 결과와 커밋을 기록한다.

작업 시작 시 `integration/r21`은 `6f5673869daf7a0b9786d98f471bdb377bcbace1`이다.
작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `ee464fbaecc419134d452153e54f017b611d4b1e`이다.

## 실행 결과

| 확인 항목 | 실제 결과 |
| --- | --- |
| `--list` | `pytest mutants roots gitleaks p23 rerecord diffcheck`가 순서대로 한 줄에 하나씩 출력됐다. 종료 코드는 0이며 결과 디렉터리가 생성되지 않았다. |
| `diffcheck` 깨끗한 커밋 | 첫 커밋을 `GATE_DIFF_BASE`로 지정했을 때 PASS와 종료 코드 0을 확인했다. |
| `diffcheck` 끝 공백 커밋 | FAIL과 종료 코드 1을 확인했다. 출력에 `gateway/sample.txt:1: trailing whitespace.`가 포함됐다. |
| `p23` 일치하는 트리 | 임시 저장소의 `HEAD:gateway` 값을 `expected_tree`에 넣었을 때 PASS와 종료 코드 0을 확인했다. |
| `p23` 잘못된 트리 | `expected_tree`를 0으로 채웠을 때 FAIL과 종료 코드 1을 확인했다. 출력에 트리 불일치와 기대값·실제값이 포함됐다. |
| 단계 건너뛰기 | 쉼표 목록과 `--skip-mutants`를 조합했을 때 일곱 단계 모두 SKIP이었다. 단계별 실행 로그는 0개였고 종료 코드는 0이었다. |
| 잘못된 단계 이름 | `--only unknown`과 `--skip unknown`에서 오류 메시지와 종료 코드 2를 확인했다. |
| 기대값 뒤집기 | 별도 임시 복사본에서 끝 공백 사례의 종료 코드 기대값을 1에서 0으로 바꿨다. 실제 코드 1과 달라 해당 노드가 실패했다. `1 failed in 0.53s`였다. |
| 대상 pytest 실행 | 새 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지시된 가상 환경에서 `-q -n 4`로 실행했다. 요약 표시를 활성화한 재실행에서 125개가 통과했다. 새 시험에서 가장 오래 걸린 호출은 0.08초였고 가장 긴 준비 시간은 0.03초였다. |
| 속성 ID 중복 검사 | 요청된 `rg -o`, `sort`, `uniq -d` 파이프라인 출력이 비어 있었다. LIVE-P503 정의 행은 하나였다. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`의 결과는 PASS와 종료 코드 0이었다. 게이트 표에 1521 passed, 0 failed, 1 skipped, 0 errors가 기록됐다. 로그는 `/tmp/q637-gate.3UXQvU/pytest.log`에 있다. |
| 커밋 범위와 공백 검사 | 기준 커밋 대비 변경 파일은 보고서에 적은 세 개이며 `git diff --check 6f56738 HEAD`가 통과했다. |

시험은 게이트 스크립트만 복사한 `tmp_path`에서 실행하며, Git 설정 파일과 외부 게이트 설정을 격리한다. 자식 프로세스마다 3초 제한을 적용한다. 시나리오 실행은 이번 게이트 자체 시험의 범위 밖이다. 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh` 변이 검사 대상은 없다.

시험과 속성 정의의 커밋은 `41a89a8234c4c8b815e73b845c075c499093bf7e`이고, 표 연결을 정리한 커밋은 `c72326bf23704d37972350370d2561f83937c4d8`이다.
