보안 감사 대상

- `scripts/freeze_check.sh`에서 동결 점검 명령의 읽기 전용 동작과 종료 코드를 확인한다.
- `gateway/tests/test_freeze_check_script.py`에서 임시 Git 저장소의 일치·불일치 결과를 확인한다.
- `security/properties.md`에서 `LIVE-P507`의 시험 노드 연결을 확인한다.
- `handoff/q645-report.md`에 기준 SHA와 검증 결과를 기록한다.

동결일은 2026-12-09다.

작업 시작 시 integration/r21 SHA는 `72748be6854b4b15504800098026dc45dfb94617`다.
작업 시작 시 wt-r21 HEAD SHA는 `f10a87364a1d8675483d64fc48c9004e0a211f36`다.

## 실행 결과

구현 커밋은 `6749454c5f19e15bd79939030834f3923910049e`다. 이 커밋의 깨끗한 작업 사본 루트에서 `scripts/freeze_check.sh`를 실행했다. 실행 중 두 비교 브랜치는 `f10a87364a1d`를 가리켰다.

```text
PASS (a) 작업 트리가 깨끗하다.
PASS (b) 두 브랜치가 같은 커밋 f10a87364a1d을 가리킨다.
FAIL (c) P23 expected_tree와 HEAD:gateway의 일치를 확인하지 못했다.
PASS (d) 보안 감사 요청서의 expected와 actual이 일치한다.
PASS (e) 716bcf8..HEAD의 공백 검사를 통과했다.
PASS (f) ci_gate.sh --list가 7개 단계를 출력했다.
OVERALL: FAIL
```

종료 코드는 1이었다. 새 시험 파일을 커밋하면서 `HEAD:gateway`가 `1a90694`로 바뀌었다. 워크플로 핀은 수정 범위에 포함되지 않아 `75b2d713fb90`을 유지했다. 감사 요청서의 두 값은 서로 일치했다.

## 검증

아래 시험은 `gateway/`에서 `/home/box/gate-venv-t/bin/python -m pytest <대상> -q -n 4 --durations=10`으로 함께 실행했다. 124건이 통과했다. 새 시험에서 가장 긴 호출은 0.30초였다.

| 대상 | 실행 결과 |
| --- | --- |
| `test_freeze_check_script.py` | P23 일치와 불일치, 커밋 끝 공백, 더러운 작업 트리, 도움말을 확인하는 5건이 통과했다. |
| `test_freeze_checklist_1209_commands.py` | 통과했다. |
| `test_docs_property_ids_defined.py` | 통과했다. |
| `test_properties_nodes_exist.py` | 통과했다. |
| `test_design_docs_property_refs.py` | 통과했다. |
| `bash -n scripts/freeze_check.sh` | 종료 코드 0이었다. |
| `git diff --check 716bcf8..HEAD` | 출력 없이 종료 코드 0이었다. |

기준 대비 변경 경로는 스크립트, 시험, 속성 정의, 이 보고서다. M1 18단계 감사 루트와 공식 S1~S3 핀, 기존 시험 기대값을 유지했다. `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않았다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q645-gate.WjjuRA scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`와 종료 코드 0을 반환했다. pytest는 77초 동안 1520건 통과, 1건 건너뜀, 실패와 오류 0건을 기록했다.
