보안 감사 대상

- `gateway/tests/test_properties_test_paths.py`는 LIVE-P 행의 마지막 열에서 백틱으로 감싼 Python 경로를 모두 확인한다. `::시험이름`이 붙으면 파일을 가져와 실행하지 않고 구문 트리에서 최상위 함수 정의를 찾는다. 누락된 항목은 표의 줄 번호와 속성 ID를 함께 표시한다.
- `security/properties.md`에 LIVE-P460을 정의하고 새 시험 함수를 연결했다. 기준 표의 Python 시험 경로에서 누락을 발견하지 않았다.
- `handoff/q541-report.md`에 작업 기준과 검증 결과를 기록한다.

## 작업 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. 같은 커밋을 가리키던 로컬 `feat/r21-multihost`에서 `q541-properties-test-paths` 작업 사본을 만들었다.

기존 문서 시험 두 개는 문서의 속성 ID 참조를 정의와 대조한다. 새 시험은 시험 열에 적힌 파일과 함수의 실존을 검사한다. 시나리오 시험을 추가하지 않았다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

## 검증

- 새 시험과 문서 속성 ID 검사 두 개를 함께 실행해 116개가 통과했다.
- 임시 표 한 행에 경로 세 개를 넣어 두 번째 경로의 누락과 세 번째 경로의 함수 누락을 모두 찾았다. 표 밖 서술과 주장 열의 경로는 검사에서 제외됐다.
- M1 18단계 감사 루트와 공식 S1~S3 핀을 확인하는 대상 시험 2개가 통과했다. `scripts/ci_gate.sh --only roots`에서도 공식 S1~S3와 M9 감사 루트가 일치했다.
- `scripts/ci_gate.sh --only pytest`는 1,482개 통과, 건너뜀 1개, 예상 실패 29개로 완료했다. 로그는 `/tmp/tmp.4LC0Gh9Dxp/pytest.log`에 있다.

## 커밋

시험과 속성 정의를 추가한 커밋은 `c88d801603f7fdd667fa461f359164438d61bbe1`이다.
