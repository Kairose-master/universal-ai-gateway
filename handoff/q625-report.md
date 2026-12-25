보안 감사 대상

- `gateway/tests/test_x402_sheets_refs.py`에서 두 결정 입력 문서의 경로, 시나리오 핀 키, 속성 정의 참조를 확인한다.
- `security/properties.md`에서 신규 속성 정의와 시험 노드의 연결을 확인한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `a446cfd06874b270bad229b4073913faa5695639`이며, `integration/r21`도 같은 커밋이다.
동결일은 2026-12-09이다.

## 검증 결과

- 새 시험은 문서마다 백틱 경로가 한 개 이상 있는지 확인한다. `::`가 붙은 참조에서는 파일 경로를 검사한다. 핀 키는 문서에서 먼저 추출하므로 JSON에서 키를 지워도 누락을 검출한다.
- 상태표 시험은 기준 커밋에 이미 있던 `LIVE-P360` 참조에서 실패했다. `security/properties.md`에 이 ID의 정의 행이 없다.
- 비교표 시험은 기준 커밋에 이미 있던 `handoff/hr/mutlock2.sh` 참조에서 실패했다. 비교표에 적힌 외부 절대 경로에는 파일이 있으며 작업 사본의 상대 경로에는 파일이 없다.
- 상태표의 `gateway/gateway/enforce.py`를 임시로 `gateway/gateway/enforce-q625-missing.py`로 바꿨다. pytest가 종료 코드 1을 반환하고 오타 경로를 누락으로 표시했다. 실행 뒤 상태표 원본을 복원했다.
- 별도 임시 디렉터리의 문서 사본에서 기존 누락 참조 두 곳을 제거하자 두 검사 모두 통과했다. 같은 경로 오타를 사본에 넣자 상태표 검사가 해당 경로를 보고하며 실패했다.
- `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`를 지정 가상환경에서 `-q -n 4`로 실행해 119건이 통과했다.
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 1509건 통과, 2건 실패, 1건 건너뜀을 보고했다. 실패 2건은 위의 기준 문서 누락이다. 로그는 `/tmp/tmp.szDlQ5sJeW/pytest.log`에 있다.
- 변경은 참조 시험과 속성 정의에 한정된다. 제품 코드 변이 검사는 필요하지 않다.

## 커밋

`q625-x402-sheets-refs-test`의 구현 커밋 SHA는 `1d119fc1149b197ea5cbc2c0476e3032bd34817d`이다. 이 커밋에 시험 파일과 속성 정의가 함께 있다.
