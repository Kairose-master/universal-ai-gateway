보안 감사 대상

## 변경 파일과 감사 지점

- `gateway/tests/test_readme_run_list.py`는 `runpy.run_path`로 `RUN_NAMES`를 읽고 JSON 핀 키 집합과 비교한다. README의 감사 루트 대조 행에서 `M3~M9` 같은 범위를 펼친다. 하이픈과 영문자·숫자·밑줄을 런 이름 경계에 반영하므로 `B3-x402-v1`만 남았을 때 `B3-x402`의 누락을 검출한다.
- `security/properties.md`에 LIVE-P462의 정의와 시험 경로를 추가했다.
- `handoff/q546-report.md`에 작업 기준과 검증 결과를 기록한다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. 작업 트리도 같은 커밋에서 만들었다.
- 작업 트리는 `/workspace/kakao-gateway/wt-q546`이고 브랜치는 `q546-readme-run-list-test`다.
- 새 시험은 저장소 파일을 읽어 런 목록을 비교한다. 제품 코드 변경이 없어 변이 검사 대상이 없다.

## 검증

- 지정 가상환경에서 새 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 116개가 통과했다.
- 임시 복사본에서 README의 `B3-x402`를 지운 경우와 JSON의 `B3-x402` 핀을 지운 경우에 각각 시험 실패를 확인했다.
- 첫 전체 게이트에서 런 이름 바로 뒤에 붙은 한글 조사를 이름의 일부로 인식해 시험이 실패했다. 이름 경계를 ASCII 영문자·숫자·밑줄·하이픈으로 지정한 뒤 재실행했다.
- 재실행한 `scripts/ci_gate.sh --only pytest`는 1,482개 통과, 건너뜀 1개, 예상 실패 29개로 완료했다. 로그는 `/tmp/tmp.Ppe5h6Jx2e/pytest.log`다.

## 커밋

시험과 속성 정의를 추가한 커밋은 `29be11df895a9a1e361bec2fa96851f997f7f90e`다.
