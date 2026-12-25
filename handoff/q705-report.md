보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `sdk/assistant_adapters/__main__.py` | `--version`이 패키지 버전 한 줄을 내는지, `doctor`가 파이썬 버전·의존 모듈 임포트·서버 주소 환경 변수의 설정 여부만 표로 내는지, 값이 출력에 없는지, 문제가 있으면 종료 코드 1인지를 확인한다. |
| `sdk/tests/test_module_doctor.py` | 버전 형식, doctor 표의 항목 이름 집합, 환경 변수 부재의 종료 코드, 키 값 미출력, 같은 실행 두 번의 바이트 일치를 확인한다. |
| `sdk/README.md` | 설치 직후 확인 한 문단을 확인한다. |
| `security/properties.md` | LIVE-P546 정의와 시험 노드 연결을 확인한다. |
| `handoff/q705-report.md` | 기준 커밋, 실제 실행 출력, 종료 코드, 바이트 일치, 검증 커밋을 확인한다. |

공개 함수가 있는 `sdk/assistant_adapters/__init__.py`와 `sdk/examples`는 변경 목록에 없다.

## 기준

작업 사본 생성 직후 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`이다. `f10a873`은 이 커밋의 조상이다. 동결일은 2026-12-09다. 브랜치는 `q705-sdk-module-version`이다.

추가한 시험은 LIVE-P546에 묶여 있다. 기준 대비 변경 파일은 위 다섯 개다. 시나리오 핀과 M1 감사 루트 파일의 차이는 0이다.

`gateway/gateway` 제품 코드의 차이는 0이다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`와 mutants 단계는 실행하지 않았다.

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `dbe8ab14aa597cb56f6b15d25206b77629cc0ca9` |
| 진입점, 시험, README, LIVE-P546 | `925e0be61ea233b557bc08d71548453d5ebdb2ed` |
| 실행 결과 기록 | `fdd2966c7134c5746d8d06ee58d31f3f1d9504d2` |

## 실행

실행 파일은 `/home/box/gate-venv-t/bin/python`이다. 작업 디렉터리는 `sdk`이다. `PYTHONPATH`는 저장소의 `sdk`와 `gateway`이다. `PYTHONHASHSEED=0`, `PYTHONDONTWRITEBYTECODE=1`, `LANG=C.UTF-8`이다. 키 환경 변수 `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GATEWAY_CONNECTION_TOKEN`에는 합성 값을 넣었다. 설정한 실행의 `GATEWAY_DEMO_BASE_URL`은 키 질의 문자열이 붙은 `http://127.0.0.1:8000/` 주소이고 `GATEWAY_HOST`는 `127.0.0.1`, `GATEWAY_PORT`는 `8000`이다. 비운 실행은 그 세 변수를 unset했다.

| 실행 | 회차 | 종료 코드 | stdout 바이트 | stderr 바이트 | stdout SHA-256 |
| --- | --- | ---: | ---: | ---: | --- |
| `--version` | 1 | 0 | 6 | 0 | `e9dd8507f4bf0c6f42458e41aea833ad0bd3f6127272335eee9bf4d58541ed67` |
| `--version` | 2 | 0 | 6 | 0 | `e9dd8507f4bf0c6f42458e41aea833ad0bd3f6127272335eee9bf4d58541ed67` |
| `doctor` 서버 주소 설정 | 1 | 0 | 507 | 0 | `531c2e6021c0ba44b554e0b57b7d2e5d57636638e0157e48afef9629918b563e` |
| `doctor` 서버 주소 설정 | 2 | 0 | 507 | 0 | `531c2e6021c0ba44b554e0b57b7d2e5d57636638e0157e48afef9629918b563e` |
| `doctor` 서버 주소 비움 | 1 | 1 | 516 | 0 | `d0231bcb1b291197515e101a69eb7ef026dfecf8aeedef672874677c4f1f5516` |
| `doctor` 서버 주소 비움 | 2 | 1 | 516 | 0 | `d0231bcb1b291197515e101a69eb7ef026dfecf8aeedef672874677c4f1f5516` |

세 쌍 모두 `cmp`에서 stdout과 stderr가 일치했다. stderr SHA-256은 빈 바이트열의 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`이다. 여섯 출력에서 `synthetic-q705-key`의 출현 횟수는 0이다.

`--version` stdout:

```text
0.1.0
```

`doctor` 서버 주소 설정 stdout:

```text
| 항목 | 판정 | 내용 |
| --- | --- | --- |
| python | PASS | 3.13.5 |
| adapters.openai_names | PASS | 임포트 가능 |
| gateway.crypto | PASS | 임포트 가능 |
| gateway.enforce | PASS | 임포트 가능 |
| gateway.intent | PASS | 임포트 가능 |
| gateway.jcs | PASS | 임포트 가능 |
| gateway.projection | PASS | 임포트 가능 |
| gateway.types | PASS | 임포트 가능 |
| GATEWAY_DEMO_BASE_URL | PASS | 설정 |
| GATEWAY_HOST | PASS | 설정 |
| GATEWAY_PORT | PASS | 설정 |
```

`doctor` 서버 주소 비움 stdout:

```text
| 항목 | 판정 | 내용 |
| --- | --- | --- |
| python | PASS | 3.13.5 |
| adapters.openai_names | PASS | 임포트 가능 |
| gateway.crypto | PASS | 임포트 가능 |
| gateway.enforce | PASS | 임포트 가능 |
| gateway.intent | PASS | 임포트 가능 |
| gateway.jcs | PASS | 임포트 가능 |
| gateway.projection | PASS | 임포트 가능 |
| gateway.types | PASS | 임포트 가능 |
| GATEWAY_DEMO_BASE_URL | FAIL | 미설정 |
| GATEWAY_HOST | FAIL | 미설정 |
| GATEWAY_PORT | FAIL | 미설정 |
```

## 시험

`scripts/final4.sh`와 같이 `PYTHONPATH`에 저장소 루트와 `gateway`를 넣고 `cd sdk && /home/box/gate-venv-t/bin/python -m pytest tests -q -n 4 -o addopts=`를 실행했다. 83개가 통과했고 종료 코드는 0이다.

같은 명령을 `PYTHONPATH` 없이 실행하면 종료 코드는 1이다. 82개가 통과했고 `sdk/tests/test_gemini_example.py` 수집에서 `ModuleNotFoundError: No module named 'sdk'`가 났다. 이 파일과 `sdk/tests/conftest.py`는 기준 커밋과 차이가 0이다.

`GATE_OUT=/tmp/q705-ci GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`의 종료 코드는 0이다.

```text
STAGE     | RESULT | VALUE                                       | NOTE
pytest    | PASS   | 1610 passed, 0 failed, 1 skipped, 0 errors  | -
mutants   | SKIP   | -                                           | -
roots     | SKIP   | -                                           | -
gitleaks  | SKIP   | -                                           | -
p23       | SKIP   | -                                           | -
rerecord  | SKIP   | -                                           | -
diffcheck | SKIP   | -                                           | -

OVERALL: PASS
Logs: /tmp/q705-ci
```

`gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 이 pytest 단계에 포함되어 있다.
