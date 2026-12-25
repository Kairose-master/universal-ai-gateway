보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `README.md:7` | 기동 시 허용하는 모드와 공식 재현에 필요한 모드를 각각 확인한다. 토큰 표의 두 입력 형식, 필수 행위자, 예제의 임시 파일 사용을 확인한다. |
| `mesh/README.md:46` | 기밀 해제 규칙 9개의 ID, 판정 설명, 공용 키 접두사를 각 규칙 모듈과 대조한다. |
| `handoff/q560-report.md` | 기준 SHA, 검증 결과와 변경 커밋 SHA를 확인한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`다. 작업 사본을 만들 때 `feat/r21-multihost`도 같은 SHA였으며 `c14071c`를 포함한다. 작업 브랜치는 `q560-readme-env-rules-fix`다.

속성 ID는 (속성 ID 없음)이다.

## 구현 근거

- `gateway/gateway/demo.py:119-135`는 기동 시 `DEMO_MODE`에 문자열 `0` 또는 `1`을 요구하고 토큰 표를 적재한다. FastAPI는 `gateway/gateway/api.py:228-239`에서 이 검사를 사용하고 `1`일 때 데모 실행 경로를 등록한다. MCP도 `gateway/adapters/mcp_server.py:105-111`에서 같은 기동 검사를 사용한다.
- `gateway/scripts/repro_10x.sh:46-66`은 `DEMO_MODE=1`과 비어 있지 않은 토큰 설정을 요구한다. 파일 입력의 상대 경로를 절대 경로로 바꾸고, `gateway/scripts/repro_10x.sh:233`에서 재현 실행에 값을 전달한다. 공식 시나리오 모듈도 `gateway/gateway/demo.py:474-480`에서 `1`을 요구한다.
- `gateway/gateway/types.py:21`, `gateway/gateway/types.py:30-71`은 `{`로 시작하는 JSON 객체 문자열 또는 JSON 파일 경로를 처리한다. 네 필수 행위자의 토큰을 검사하며 누락, 빈 값, 카나리 토큰, 폐기된 공개 데모 토큰, 중복 토큰을 거부한다. `gateway/scripts/judge_setup.py:27-31`, `gateway/scripts/judge_setup.py:53-60`은 각 행위자의 토큰을 생성하고 권한 `0600`으로 표를 저장한다.
- `mesh/rules/*.py`의 `RULE_ID` 9개를 문서에 적었다. `mesh/tests/test_rules_registry.py:22-36`의 기대 집합 및 실행 시 등록표와 문서의 집합이 일치했다. 문서의 접두사를 등록표와 대조했고, 슬롯으로 완성한 공용 키 58개 모두 `mesh/common.py:39`의 `KEY_RE`를 통과했다.

## 검증

- 지정한 문서 시험 4개와 `gateway/tests/test_docs_property_ids_defined.py`, `mesh/tests/test_rules_registry.py`를 `/home/box/gate-venv-t/bin/python -m pytest`에 `-q -n 4`로 실행해 158건이 통과했다.
- 시드 42로 M1 18단계를 임시 디렉터리 두 곳에서 각각 실행했다. 두 `mesh-run.json`은 서로 바이트 단위로 같고 기존 `mesh/fixtures/m1-state.sample.json`과도 일치했다. `scripts/ci_audit_roots.py`의 공식 S1~S3 감사 루트는 핀과 3/3 일치했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q560-ci.Z9ZcLt bash scripts/ci_gate.sh --only pytest`는 1501건 통과, 1건 건너뜀, 29건 기대 실패로 전체 통과했다.
- 제품 코드 변경이 없어 변이 검사는 필요 없다.

변경 커밋은 `5560533f6d505e11ebcafdee9c7741e7a54bbad2`다.
