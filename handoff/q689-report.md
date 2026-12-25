보안 감사 대상

- `handoff/q689-report.md`에 기준과 재현 결과를 기록한다.

작업 시작 시 `integration/r21`은 `8eff37242152a8c18ff04a24dedb82d073753cd0`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `368ea2e2e16758c0e2a66762a0d75551454ba1f4`이다. 동결일은 2026-12-09다.

## 변경 파일과 감사 지점

- `handoff/q689-report.md`에 두 점검 스크립트의 실측 결과와 중단 사유를 기록했다.
- `deploy/tests/test_env_check.py`의 `test_env_05_cli_reports_all_errors_without_values`는 표준 오류 전체를 변수명 네 줄로 고정한다. 누락 안내나 형식 오류의 조치 문장을 추가하면 이 기대값을 바꿔야 한다.
- 존재하지 않는 토큰 표와 권한이 `0644`인 토큰 표를 지정해도 두 스크립트는 종료 코드 `0`을 반환했다. 두 경우에 실패 메시지를 표시하려면 검사 동작과 실측 종료 코드를 변경해야 한다.

## 기준 실행 결과

저장소 루트에서 `/home/box/gate-venv-t/bin/python -B deploy/<스크립트>.py`를 실행했다. 각 하위 프로세스에는 `DEMO_MODE=1`과 점검용 `BUILDER_PORT`를 전달하고 사례별로 토큰 표 설정을 바꿨다. 포트는 루프백 소켓에서 배정받아 소켓을 닫은 뒤 사용했다. 토큰 표는 임시 파일로 만들었다. HTML 줄바꿈은 출력의 개행을 나타내며 출력이 있는 항목은 마지막 줄도 개행으로 끝났다.

| 사례 | 점검 스크립트 | 종료 코드 | 표준 출력 | 표준 오류 |
|---|---|---:|---|---|
| 환경 변수 누락 | `env_check.py` | 1 | 없음 | `GATEWAY_CONNECTION_TOKEN` |
| 환경 변수 누락 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 |
| 토큰 표 경로 없음 | `env_check.py` | 0 | 없음 | 없음 |
| 토큰 표 경로 없음 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 |
| 토큰 표 권한 과다 | `env_check.py` | 0 | 없음 | 없음 |
| 토큰 표 권한 과다 | `startup_check.py` | 0 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`OK port` | 없음 |
| 값 형식 오류 | `env_check.py` | 1 | 없음 | `BUILDER_PORT` |
| 값 형식 오류 | `startup_check.py` | 1 | `OK python`<br>`OK imports`<br>`OK data_directory`<br>`FAIL port: BUILDER_PORT must be an integer between 1 and 65535` | 없음 |

값 형식 오류는 `BUILDER_PORT`에 정수 형식 밖의 값을 넣어 재현했다. 표준 출력과 표준 오류에서 토큰 값과 표 내용은 관찰되지 않았다.

## 중단과 검증 범위

기존 시험의 기대값을 바꿔야 할 때 중단하라는 조건을 적용했다. 메시지, 인용 문구, 신규 시험과 `LIVE-P535` 정의는 미적용 상태다. 수용 기준의 변경 및 시험 통과는 미충족 상태다. 변이 검사는 필요 없다. 변경 범위는 보고서에 한정된다.

초안 커밋은 `acc12f2`이다.

실측 결과와 중단 사유를 기록한 커밋은 `f13c0112fd4908346135afb3852917f6366e4cbf`이다.
