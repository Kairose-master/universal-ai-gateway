보안 감사 대상

- `deploy/env_check.py`, `deploy/startup_check.py`의 엄격 모드 진입 조건, 토큰 표 파일 권한 검사와 표준 오류를 확인한다.
- `deploy/BUILDER.md`의 실행 절차를 확인한다.
- `deploy/tests/test_check_strict.py`, `security/properties.md`의 LIVE-P535 연결과 출력 재현성을 확인한다.

작업 시작 시 `integration/r21`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `c81927ba7988d412880feb91f3fd87dd69fa599f`였다.

동결일은 2026-12-09다. 기준 커밋에 `f10a873`이 포함된 것을 확인했다.

## 실행 전후 실측

기준과 변경본에서 `/home/box/gate-venv-t/bin/python -B deploy/<스크립트>.py`에 표의 옵션을 적용해 각 행을 두 번씩 실행했다. 시험용 토큰 표와 SQLite 경로는 임시 디렉터리에서 지정했다. 포트는 루프백에서 임시 배정받았다. 출력이 있는 셀은 각 줄 끝에 개행이 있으며 두 실행의 종료 코드와 두 출력이 일치했다.

| 사례 | 스크립트 | 변경 전 종료 코드 | 변경 전 표준 출력 | 변경 전 표준 오류 | 변경 후 종료 코드 | 변경 후 표준 출력 | 변경 후 표준 오류 |
| --- | --- | ---: | --- | --- | ---: | --- | --- |
| 옵션 없음, 파일 없음 | `env_check.py` | 0 | 없음 | 없음 | 0 | 없음 | 없음 |
| 옵션 없음, 파일 없음 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 |
| `--strict`, 정상 표 0600 | `env_check.py` | 0 | 없음 | 없음 | 0 | 없음 | 없음 |
| `--strict`, 정상 표 0600 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 |
| `--strict`, 파일 없음 | `env_check.py` | 0 | 없음 | 없음 | 1 | 없음 | `토큰 표 파일을 찾을 수 없다.`<br>`GATEWAY_CONNECTION_TOKEN에 접근 가능한 토큰 표 파일 경로를 지정한다.` |
| `--strict`, 파일 없음 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 | 1 | 없음 | `토큰 표 파일을 찾을 수 없다.`<br>`GATEWAY_CONNECTION_TOKEN에 접근 가능한 토큰 표 파일 경로를 지정한다.` |
| `--strict`, 권한 0644 | `env_check.py` | 0 | 없음 | 없음 | 1 | 없음 | `토큰 표 파일에 소유자 외 읽기·쓰기 권한이 설정되어 있다.`<br>`토큰 표 파일에 chmod 600을 적용한다.` |
| `--strict`, 권한 0644 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 | 1 | 없음 | `토큰 표 파일에 소유자 외 읽기·쓰기 권한이 설정되어 있다.`<br>`토큰 표 파일에 chmod 600을 적용한다.` |

## 검증과 커밋

- `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`에서 68개가 통과했다. 기존 시험의 기대값을 유지했다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 함께 `-q -n 4`로 실행해 통과했다.
- 그룹·기타 사용자 읽기·쓰기 비트 네 개를 각각 설정해 거부를 확인했다. 소유자 외 실행 비트와 인라인 JSON 입력의 허용을 확인했다.
- M1 18단계 감사 루트와 공식 S1~S3 핀 정의를 유지했다. 변이 검사는 필요 없다. `gateway/gateway` 제품 코드에는 변경이 없다.
- 보고서 초안은 `1df6f0fe8abf9c72661f76b52a177826624450a9`에 기록했다.
- 시험과 LIVE-P535 정의는 `20deddf92d739cb3f97f438d7848b17489fa575f`, 점검 스크립트와 절차는 `2b989298951b92dc57bf19cbf63ff00bd0cc6e41`, 시험용 표 생성기 적용은 `4e70014173baf5e2a4aa67d54e252b7013b9c9d9`에 기록했다.
- 실행 전후 표는 `90461c7d427d3d85c2e8cdd05e6d2686166e2fdb`에 기록했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`가 통과했다. 게이트 집계는 1609개 통과, 1개 건너뜀, 실패와 오류 0개였다.
