보안 감사 대상

## 변경 파일

- `handoff/memory-split/clean-clone-readme-run.md`
- `handoff/q566-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`, `scripts/ci_audit_roots.py`의 기대값, `mesh/fixtures/m1-state.sample.json`, `security/properties.md`는 기준 커밋 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`이다. `feat/r21-multihost` 팁도 이 커밋이고 `c14071c`의 자손이다. 동결일은 2026-12-09이다. 작업 사본은 `/workspace/kakao-gateway/wt-q566`, 브랜치는 `q566-clean-clone-readme-run`이다. push하지 않았다.

[실행 기록](memory-split/clean-clone-readme-run.md)은 `git clone --branch feat/r21-multihost /workspace/kakao-gateway/wt-int21 /tmp/q566-clone`의 README.md 시나리오 런 명령 표 17행이다. 표의 줄 번호는 44부터 60까지이다. 행마다 시간, 종료 코드, 기대 결과와 같은지, 관찰이 있다.

복제본에는 가상환경이 없다. README.md 13–15행의 `python -m pip install -e '.[dev]'`는 패키지 인덱스를 호출하므로 건너뛰었다. 표의 `python`은 `/home/box/gate-venv-t/bin/activate`를 활성화한 `/home/box/gate-venv-t/bin/python`이다. `deploy/BUILDER.md`의 `docker build`는 `python:3.12-slim`을 가져오므로 건너뛰고, 점검 전에 `python -m deploy.builder_app`을 8765에서 기동했다. 토큰 표는 합성 파일이고 값은 기록에 없다.

README.md:54의 저장 JSON에는 `X-PAYMENT`와 `eip155:84532`가 없다. 종료 코드는 0이고 pass, verify 1, settle 1, headers_built 1, 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이다. 서버 PID 1701063, 1701250, 1701416, 1701658, 1702245만 SIGTERM으로 종료했다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. 같은 시드 42로 두 번 실행해 감사 루트를 대조하는 확인은 README.md:60의 `python scripts/ci_scenario_roots.py` 한 번이다. 12개 런이 `감사 루트 일치`이다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 기준 커밋 그대로다.

`gateway/gateway` 변경이 없어 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 검증

`cd /workspace/kakao-gateway/wt-q566 && GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q566-ci scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest는 1501건 통과, 1건 건너뜀, 29건 기대 실패, 36.55초이다. 게이트 표의 pytest 값은 `1501 passed, 0 failed, 1 skipped, 0 errors`이고 경과 38초이다.

변경 커밋은 `b5aaf7424c1aa485d85e5a615299790cbf68ba9c`이다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
