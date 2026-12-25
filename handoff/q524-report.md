보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `scripts/final4.sh` | 저장소 밖 final4와 동일한 명령으로 S1~S3 공식 핀을 대조한다. `e-roots.log`의 `ROOTS` 요약과 검증 명령의 종료 코드가 게이트 결과에 반영된다. M9 단계는 이어서 실행된다. |
| `handoff/final4-diff.md` | 세 스크립트의 실행 순서, 명령, 로그 위치와 q524 실행 결과를 기록한다. |
| `handoff/q524-report.md` | 기준, 검증 범위, 커밋을 기록한다. |

## 기준과 검증 범위

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 결과와 `integration/r21`은 모두 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이었다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q524`이고, 로컬 브랜치는 `q524-final4-tracked-sync`다.
- (속성 ID 없음). 기존 감사 루트 검증기를 호출하는 게이트 변경이다. 새 속성, 규칙, 시험을 추가하지 않았다.
- M1 18단계 감사 루트, 공식 S1~S3 핀과 기존 시험의 기대값을 보존했다.
- 제품 코드 변경이 없어 변이 검사가 필요하지 않다.

## 시험

- `bash -n scripts/final4.sh`와 `git diff --check`를 통과했다.
- `/home/box/gate-venv-t/bin/python -m pytest ... -q -n 4`로 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_live_p338_gate_runs_m9_twice`, `test_live_p339_m1_and_s_pins_unchanged`를 실행해 종료 코드 0을 확인했다. 로그는 `/tmp/q524-target.eybjFJ/pytest.log`다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 통과했다. pytest 원본 출력은 1,476건 통과, 1건 건너뜀, 29건 예상 실패다. 로그는 `/tmp/q524-ci.uEJG1r/pytest.log`다.
- 추적 final4를 저장소 루트에서 한 번 실행했다. 동기화한 S1~S3은 공식 핀 3/3 일치, M9는 두 실행과 핀이 일치했다. 전체 결과는 웹 mesh 사유 표시 시험 1건으로 실패했다. 기준 커밋에서도 같은 실패를 재현했다. 단계별 결과와 재현 로그는 [final4-diff.md](final4-diff.md)에 있다.
- 저장소 밖 final4의 전후 SHA-256은 `1118d55866be43ddca322be83548527e40951c342f7ab98abe1bc25bdc8b95dd`로 일치했다.

## 커밋

- 구현 및 검증 기록 커밋은 `95b234c727fa288421fb2ebf01f6a4815ff2418f`이다. 이 SHA를 기록하는 후속 커밋을 `q524-final4-tracked-sync`에 남긴다.
