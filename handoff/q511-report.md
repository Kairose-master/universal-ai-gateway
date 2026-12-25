보안 감사 대상

- 변경 파일은 `handoff/proposal-run-check.md`와 `handoff/q511-report.md`다.
- 감사자는 점검표 실행 A~D의 감사 루트와 표 끝의 불일치·근거 없음 행을 확인한다. 특히 공식 S2 발신의 직접 거부 사유, 심사 재현의 DEMO_MODE 조건, mesh 규칙 수, 승인 HTML 경로와 Playwright 구현 상태를 본다.
- 기준 명령 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`의 출력은 `ad92f5a80781da73b04e2deac4e961f146a32e7e`다. 이 커밋에서 작업 사본 `/workspace/kakao-gateway/wt-q511`과 브랜치 `q511-proposal-run-checklist`를 만들었다.

## 점검 결과

대상 문서는 `proposal/*.md` 네 파일, `README.md`, `mesh/README.md`다. 점검표 1,027행 중 일치 624행, 불일치 23행, 근거 없음 380행이다. 과거 환경·외부 운영·공모전 공지의 주장은 현 기준의 저장소 실행 증거가 없으면 근거 없음으로 기록했다. 원문과 불일치·근거 없음 항목은 그대로 두었다.

- 공식 S1~S3는 `scripts/ci_audit_roots.py`에서 `ROOTS 3/3 match`가 나왔다. `repro_10x.sh`는 시나리오별 10회 동일과 `REPRO PASS`를 출력했다.
- M1은 시드 42와 실행 ID `m1`로 두 번 실행했다. 두 `mesh-run.json`이 바이트 단위로 같고 18단계의 감사 체인 4개와 링크 14개가 검증됐다. `LIVE-P325`에서 기존 M1 핀과도 일치했다.
- `scripts/ci_scenario_roots.py`는 절대 PYTHONPATH로 실행해 M3~M8·B3·B3-x402의 감사 핀 8종이 모두 일치했다. 최초 상대 경로 실행에서 B3 두 모드는 하위 프로세스 작업 디렉터리 전환 뒤 Python 모듈 가져오기에 실패했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`가 통과했다. pytest 로그는 1,476 통과, 1 건너뜀, 29 예상 실패를 기록했다.
- `/home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4`는 88개가 통과했다. 같은 실행기로 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`을 함께 실행해 종료 코드 0을 확인했다.
- 변이 검사는 필요 없다. 변경 대상은 감사 문서 두 파일이다.

## 커밋

이 보고서와 점검표를 담은 변경 커밋은 `d79e3994ef508593d2a81201f07a0a284003df8c`다. 이 SHA는 후속 기록 커밋에 적었다.
