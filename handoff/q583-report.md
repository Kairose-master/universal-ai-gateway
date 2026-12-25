보안 감사 대상

| 변경 파일 | 감사자가 확인할 지점 |
|---|---|
| `handoff/memory-split/recording-order-r22-final.md` | 2026-12-07 24:00 KST 축소 절의 M9-0~M9-8 값이 q565 보고서 및 재실행 결과와 일치한다. 포트 9100·9101·9111·9112, 공용 프로필 2건, A·B 서명, 교차 연결 12건, 네 노드의 감사 루트와 레코드 수를 기록했다. |
| `handoff/memory-split/m9-plaza-scene.md` | 기존 3명 대본을 보존하고 ‘2명 구성’ 아래 장면 2·4·5의 화면, 판정, 내레이션을 추가했다. 일요일 제안은 B 서명 누락으로 거절된다. |
| `handoff/q583-report.md` | 작업 기준, 검증 결과, 문서 반영 커밋을 기록한다. |

## 작업 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6b38ff3de43fb89989846e89a7013145f89cbcc4`를 반환했다. `integration/r21`과 `feat/r21-multihost`의 기준 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q583`, 브랜치는 `q583-recording-order-two-owner-values`다. 동결일은 2026-12-09다. (속성 ID 없음)

## 검증

- 지정 가상환경에서 `python -m mesh.scenarios.m9_plaza --owners 2 --dir "$RUN" --seed 42 --default-ports`를 별도 디렉터리 두 곳에서 실행했다. 두 결과의 네 노드 감사 루트와 레코드 수가 일치했고 루트는 `M9-2owner` 핀과 같았다. q565의 행별 값과 대조하고 M9-0~M9-8에 빈 칸이 없음을 확인했다.
- `scripts/ci_scenario_roots.py M9-2owner`는 `M9-2owner 감사 루트 일치`를 출력했다.
- 기존 M9 2명 재현성 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정 가상환경에서 `-q -n 4`로 실행해 통과했다.
- `scripts/ci_gate.sh --only pytest`는 1503개 통과, 1개 건너뜀, 실패와 오류 0개를 보고했다. 전체 게이트의 M1 재실행 대조가 통과했고, 별도로 실행한 `scripts/ci_audit_roots.py`에서 공식 S1~S3 q94 핀이 3개 모두 일치했다.
- 변경은 문서에 한정되어 `handoff/hr/mutlock2.sh` 변이 검사는 필요하지 않다.

## 커밋

두 녹화 문서와 보고서 본문을 반영한 커밋은 `befde5dc69a0fbf4df34df00b3bb02a0db89cbbc`다.
