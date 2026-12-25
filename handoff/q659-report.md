보안 감사 대상

# q659 보고서 머리 문구 시험

- `gateway/tests/test_report_headers.py`에서 검사 대상과 예외, 첫 문구와 미정의 속성 검출을 확인한다.
- `security/properties.md`에서 LIVE-P513의 시험 노드 연결을 확인한다.
- `handoff/q659-report.md`에 기준과 검증 결과를 기록한다.

작업 시작 시 `integration/r21`은 `999457278dabb89db96491c7f86f48b0e8b5410d`였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `6ad68ed236f487fe52c1823b9ea587c6e5afc7a7`였다.

## 보고서 검사

기준 커밋의 보고서 47개에서 첫 문구 불일치 목록은 비어 있었다. q659를 포함해 총 48개를 검사하며, 첫 문구 검사 하한을 48개로 고정했다. 첫 문구 예외 목록은 비어 있다.

| 보고서 | 속성 참조 예외 | 사유 |
| --- | --- | --- |
| `q608-report.md` | `LIVE-P36[012]`의 접두어, `LIVE-P360` | 검색 정규식과 폐기된 속성의 대체 관계를 기록한다. |
| `q612-report.md` | `LIVE-P36[12]`의 접두어 | 검색 정규식을 기록한다. |
| `q625-report.md` | `LIVE-P360` | 기준 커밋의 정의 누락을 기록한다. |

## 검증 결과

| 검증 | 실행 결과 |
| --- | --- |
| 새 보고서 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py` | 지정 가상 환경의 pytest에 `-q -n 4`를 적용해 모두 통과했다. |
| 임시 보고서 실패 검사 | 하한 미달, 첫 문구 불일치, 설명 열에만 언급된 미정의 ID를 검출했다. 빈 줄 다음의 정상 문구를 허용하고 번호 599와 하위 디렉터리를 검사 범위에서 제외했다. |
| M1 18단계 감사 루트 | `test_doc_roots_are_pinned.py`를 `-q -n 4`로 실행했다. 시드 42로 실행한 두 결과가 기존 핀과 일치했다. |
| 공식 S1~S3 q94 핀 | `scripts/ci_audit_roots.py`에서 3개 모두 일치했다. |
| 전체 pytest | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 종료 코드 0을 반환했다. 1599건 통과, 1건 건너뜀, 실패와 오류 0건이다. |
| 변경 범위와 공백 | 기준 커밋과 비교해 위 세 파일만 변경됐고 `git diff --check`를 통과했다. |

제품 코드 변경이 없어 변이 검사가 필요 없다.

보고서 초안 커밋은 `2599c22`이며, 시험과 속성 정의 커밋은 `1ab9b0653963e22d3ba9bcc8f34d080ed644773a`이다.
