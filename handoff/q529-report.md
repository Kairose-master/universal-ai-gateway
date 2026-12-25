보안 감사 대상

- 변경 파일은 `docs/proposal-evidence-gaps.md`와 작업 기록 `handoff/q529-report.md`다. 분류표 커밋에는 새 분류표 한 파일만 들어 있다.
- 감사자는 근거 없음 380행의 원본 행 번호와 분류, 1018행의 키 분실 복구·가입·초대·C1 코드 검색 범위, 불일치 23행의 수정 문장과 근거 줄을 확인한다. 공식 S2 발신 사유와 소유자 승인 미리보기의 범위도 확인한다.

## 기준과 결과

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`의 출력은 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다. 이 기준은 `89f9662`를 포함한다. 작업 사본은 `/workspace/kakao-gateway/wt-q529`, 작업 브랜치는 `q529-proposal-gap-classify`다. 동결일은 2026-12-09다.

q511 보고서가 지정한 점검표는 q518 갱신 전 `d79e399:handoff/proposal-run-check.md`에서 읽었다. 원본의 근거 없음 380행은 과거 환경 80행, 외부 운영 57행, 서술만 242행, 구현 누락 후보 1행이다. 403개 표 행의 번호가 원본과 일치하고 중복이 없음을 확인했다. 구현 여부를 우선 대조한 68행을 추적 코드와 설정에서 개별 검색했다. 범용 계획 흐름, 승인 미리보기, 선택형 Chromium 포트 등은 로컬 코드 근거를 연결했다. 구현 누락 후보 1018행에는 키 분실 복구·가입·초대와 외부 행동·분리 메모리의 통합 진입점이 남았다. 외부 운영, 공식 공지 및 외부 문헌은 제출 시 대조할 증빙으로 기록했다.

## 검증

- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 통과했다.
- 같은 시드 두 번 실행 시험은 `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin` 한 건을 실행했다. 기존 M1 감사 핀과 두 실행의 결과가 일치했다.
- `scripts/ci_audit_roots.py`는 공식 S1~S3 핀과 일치했고 `ROOTS 3/3 match`를 출력했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`가 통과했다. 1,479개 통과, 1개 건너뜀, 실패와 오류는 0건이다.
- 새 속성은 (속성 ID 없음)이다. 변이 검사는 문서 변경이므로 필요 없다.

## 커밋

분류표 커밋은 `72943d01b77a027ea327b684134c0dd1dc5f819c`다. SHA는 이 후속 기록 커밋에 남긴다.
