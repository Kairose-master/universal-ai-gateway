보안 감사 대상

- `constraints-gateway.txt`에 Linux CPython 3.13 게이트의 직접·전이 의존성과 설치·빌드 도구 43개를 고정했다. 감사자는 `opentelemetry-api==1.45.3,<1.46`과 `fastapi==0.165.1`을 확인한다.
- `README.md`, `scripts/ci_env_parity.sh`, `.github/workflows/gate.yml`은 로컬·격리·CI 설치에 같은 제약을 적용한다. 격리 도구는 임시 홈의 pip 설정을 사용한다.
- `deploy/tests/test_gateway_dependency_pins.py`, `security/properties.md`에 LIVE-P718 검사 한 건과 정의를 추가했다. 게이트 가상환경의 설치 목록을 핀과 비교한다.
- `handoff/q872-report.md`에 설치 목록과 검증 결과를 기록한다.

- integration/r21 시작 SHA `66c7e54a4c80e57707c178f7e061e537c75725c4`
- wt-r21 시작 SHA `7c5047ca1ef129ad5cc3a845847f99524e29864f`

## 기준 설치

[cbbe750a GitHub 게이트](https://github.com/Kairose-master/kakao-ai-gateway/actions/runs/47393162912)는 성공했다. 게이트는 Linux CPython 3.13.18에서 조용한 설치 옵션을 사용했고 패키지별 버전을 출력하지 않았다. 로컬 Linux CPython 3.13.5의 빈 가상환경에서 cbbe750a의 gateway를 추출해 `python -m pip install -e 'gateway[dev]' pytest-xdist`를 실행했다. 브리프의 시작 버전 12개와 모두 일치했다. 격리 빌드 도구는 상세 설치 로그에서 setuptools==84.2.1로 확인했다.

```text
annotated-doc==0.0.7
annotated-types==0.8.0
anyio==4.16.0
attrs==26.1.0
cedarpy==4.12.2
certifi==2026.11.20
cffi==2.1.1
click==8.5.1
cryptography==51.0.1
execnet==2.1.2
fastapi==0.165.1
h11==0.16.0
httpcore==1.0.9
httpcore2==2.18.0
httpx==0.29.0
httpx2==2.18.0
idna==3.21
iniconfig==2.3.1
jsonschema==4.26.0
jsonschema-specifications==2025.9.1
kakao-gateway==0.1.0
mcp==2.3.0
mcp-types==2.3.0
opentelemetry-api==1.45.3
packaging==26.4
pip==25.1.1
pluggy==1.7.0
pycparser==3.12
pydantic==2.14.4
pydantic_core==2.50.5
Pygments==2.21.0
PyJWT==2.15.1
pytest==9.2.0
pytest-xdist==3.8.0
python-multipart==0.0.34
referencing==0.37.0
rpds-py==2026.9.1
sse-starlette==3.7.1
starlette==1.10.0
truststore==0.10.5
typing_extensions==4.16.0
typing-inspection==0.4.5
uvicorn==0.55.0
setuptools==84.2.1 (격리 빌드)
```

## 검증 결과

| 항목 | 실행 | 결과 |
| --- | --- | --- |
| 빈 환경 재설치 | 새 venv에서 `PIP_CONSTRAINT="$PWD/constraints-gateway.txt" python -m pip install -v -e 'gateway[dev]' pytest-xdist` | 기준과 재설치의 `pip list --format=freeze` 차이 0건. 격리 빌드는 setuptools==84.2.1을 설치했다. `python -m pip check` 통과. |
| 격리 도구 | `bash scripts/ci_env_parity.sh --tests deploy/tests/test_gateway_dependency_pins.py` | 새 환경에서 LIVE-P718 통과. |
| 속성·문서·설치 경로 | `python -m pytest -q -n 2 deploy/tests/test_gateway_dependency_pins.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_ci_env_parity.py` | 126건 통과. |
| 광장 API와 재현 핀 | `python -m pytest -q -n 1 web/harness/tests/test_plaza_api_contract.py gateway/tests/test_harness_plaza_pin.py::test_live_p594_pin_matches_real_run gateway/tests/test_audit_request_pins.py gateway/tests/test_pins_inventory.py` | 4건 통과, 기존 strict xfail 1건. 실제 RunStore와 서버에서 두 실행의 응답 바이트·노드 루트가 일치했다. 2인·3인 광장 감사 핀이 일치했다. |
| 공식 S1~S3와 M1 | `python -m pytest -q -n 2 deploy/tests/test_builder_app.py::test_fixed_demo_replays mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged gateway/tests/test_ci_env_parity.py` | 9건 통과. 공식 S1~S3을 두 번 실행한 결과가 기존 핀과 일치했다. M1 핀의 18단계와 노드 루트를 확인했다. |
| 빌더 위임 | 표준 데모 초기화 후 실제 `build_app()`에 HTTPX ASGI 전송으로 `GET /plaza/`, `GET /plaza/api/state?mode=details`, `POST /plaza/api/run` 호출 | HTML 200, 재현 상태 200, 실제 AI 미설정 시 409와 `{"error":"live ai unavailable"}`를 확인했다. 거부 전후 상태 바이트가 같다. |
| P23와 작업 트리 | `git rev-parse HEAD:gateway`, `git diff --check 66c7e54a` | 작업 시작 때 P23 트리 핀과 `HEAD:gateway`가 일치했다. 이 변경은 gateway 트리를 건드리지 않는다. 공백 오류 0건. |
| 프로세스와 파일 | `ps -eo pid,ppid,args`에서 `mesh.node`의 작업 경로 확인 | 이 작업의 노드 프로세스 0건. 전용 임시 디렉터리와 가상환경을 정리했다. |

기준 브랜치에서 알려진 단계 문구 결함을 재현했다. 2·5·8단계의 `label`과 `summary_ko`에 공용 프로필 키가 포함된다. 재현 명령은 `python -m pytest -q -n 1 -rx web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys`다. 기존 `xfail(strict=True, raises=KnownProfileKeyExposure)`가 해당 결함을 표시한다.

q872 변경은 게이트 설치 경로, 검사, 속성 문서와 보고서에 한정했다. 실제 AI 설정이 없는 환경에서 409 계약을 확인했다. OmniRoute 실호출과 UI 13건의 수정·브라우저 검증은 이번 변경에 포함되지 않았다. Docker 배포는 별도의 고정 런타임 목록 `deploy/requirements.lock`을 사용한다. 전체 게이트는 통합 담당 범위다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

## 커밋

- `865432a7` 보고서 초안. q872 브랜치의 첫 커밋이다.
- `78ffcd8e` 기준 설치 버전 기록.
- `daf880b5`, `1c4013dd` 설치 핀과 LIVE-P718 검사.
- `a08fba2c`, `0c5c9950`, `549b5d77` 로컬·격리 설치와 빌드 제약 적용.
