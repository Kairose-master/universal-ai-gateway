보안 감사 대상

## 변경 파일

- `handoff/repro-clean-r22.md`
- `handoff/q514-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`, `scripts/ci_audit_roots.py`의 `EXPECTED`, `mesh/fixtures/m1-state.sample.json`은 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `ad92f5a80781da73b04e2deac4e961f146a32e7e`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q514`, 브랜치는 `q514-clean-clone-scenario-repro`이다. push하지 않았다.

[재현 기록](repro-clean-r22.md)은 그 커밋을 `git clone /workspace/kakao-gateway/wt-int21 /tmp/q514-clone`으로 복제한 뒤 `integration/r21`에서 의존성을 설치하고, 복제본 루트에서 명령을 실행한 결과다. 시나리오 루트 게이트는 두 번, 공식 감사 루트는 한 번, M1 `mesh.run_demo`는 시드 42와 `--run-id m1`로 두 번이다. 게이트와 감사 루트는 `PYTHONPATH`를 비웠다. M1은 `PYTHONPATH=gateway:.`이다.

설치 여섯 단계의 종료 코드는 0이다. 막힌 단계는 없다. `deploy/requirements.lock`은 `--no-deps`로 설치했다. `gateway/pyproject.toml` 패키지는 `--no-deps -e`로 설치했다. `pip check`는 `No broken requirements found.`이다. 휠 표시는 `Using cached`이다. `pip freeze`의 패키지 출처는 복제 원본 `wt-int21`의 같은 커밋이고, 실행 중 `gateway.demo.__file__`은 `/tmp/q514-clone/gateway/gateway/demo.py`이다.

시나리오 게이트 두 호출의 종료 코드는 0이다. stdout은 M3, M4, M5, M6, M7, M8, B3, B3-x402가 `감사 루트 일치`이다. 스크립트는 호출마다 그 런들을 두 번 실행한다. M1 두 실행의 `mesh-run.json` 바이트는 같고, 노드 루트와 기록 수는 `mesh/fixtures/m1-state.sample.json`과 같다. S1, S2, S3는 `ROOTS 3/3 match`이고 `scripts/ci_audit_roots.py`의 `EXPECTED`와 같다. 기대값 파일은 수정하지 않았다. 실행 뒤 `/tmp/q514-clone`과 `/tmp/q514-venv`를 지웠다.

속성 ID는 (속성 ID 없음)이다. 새 시험 파일은 없다. 수정 범위는 위 두 파일이다. `security/properties.md`는 그 목록에 없다. 같은 시드로 두 번 실행해 같은 감사 루트가 나오는 확인은 이 재현 기록이다.

`gateway/gateway` 변경이 없어 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

작업 사본에서 `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q514-ci scripts/ci_gate.sh --only pytest`는 pytest FAIL이다. 값은 `1475 passed, 1 failed, 1 skipped, 0 errors`이다. 로그 요약은 `1 failed, 1475 passed, 1 skipped, 29 xfailed in 40.39s`이다. 실패 시험은 `tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener`이다. 자식 stderr는 `OSError: [Errno 98] Address already in use`이고, 대기 20초 뒤 `TimeoutExpired`이다.

같은 시험을 작업 사본의 `gateway`에서 다시 실행했다. 명령은 `unset GATEWAY_SQLITE_PATH GATEWAY_SERVER_SECRET && DEMO_MODE=1 PYTHONDONTWRITEBYTECODE=1 /home/box/gate-venv-t/bin/python -m pytest tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener -q -n 4 -p no:cacheprovider`이다. 종료 코드는 0이다.

`GATE_OUT=/tmp/q514-ci2`로 같은 게이트를 다시 실행했다. pytest PASS이다. 값은 `1476 passed, 0 failed, 1 skipped, 0 errors`이다. 로그 요약은 `1476 passed, 1 skipped, 29 xfailed in 33.79s`이다.

## 커밋

재현 기록 커밋은 `7f0f76c7123a7c645bc27ab1242b0601d28c33f8`이다.
