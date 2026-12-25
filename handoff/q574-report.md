보안 감사 대상

- `handoff/memory-split/script-consistency.md`: 대본·자막·장면 HTML의 사실 주장 34행. 어긋남은 11, 21, 25, 27행이고 누락은 14, 16, 19, 22, 28, 29, 30행이다. 대본과 문서는 그대로다.
- `handoff/q574-report.md`: 기준 커밋, 핀 유지, 시험 결과, 변이 검사 생략.

감사자가 볼 지점: 8–11단계 사유가 `not_owner`, `no_token`, `replay`, `not_gateway`인지, 공식 10회 명령이 `scripts/repro_10x.sh`인지, 런북 §7 호스트가 `kmesh3-hub`·`kmesh3-a`·`kmesh3-b`인지, VM 로그에 `127.0.0.1:9100`과 `127.0.0.1:9101`이 있는지, x402 모의 범위 문구가 대본에 없는지, M1 18단계 루트와 S1~S3 q94 핀이 그대로인지.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `96d01be54075a2b546e76d319bf43621304506d5`다. 작업 사본은 `/workspace/kakao-gateway/wt-q574`, 브랜치는 `q574-video-script-consistency`, 시작점은 `feat/r21-multihost`다. `integration/r21`(`wt-int21`) HEAD도 같은 커밋이다. 동결일은 2026-12-09다. q560 팁 `1e91b56`는 이 커밋의 조상이 아니다. push하지 않았다.

## 범위

바꾼 파일은 이 보고서와 `handoff/memory-split/script-consistency.md`다. `media/explainer` 대본·자막·장면 HTML, `README.md`, `mesh/README.md`, `proposal/*.md`, `mesh/scenarios`, `scripts/ci_scenario_roots.py`, `web/x402view`는 그대로 두었다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 그대로다. 같은 시드 두 번 실행은 기존 `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin` 한 건이다.

## 측정

`PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4`는 1 passed, 4.58초다. 두 실행의 노드별 감사 루트는 `mesh/fixtures/m1-state.sample.json`과 같다.

`/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`다. S1 접두 `27183bff` auto 7 held 1, S2 접두 `5a57d162` auto 2 held 0, S3 접두 `3f48bae7` auto 1 held 2다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=/tmp/q574-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, OVERALL PASS다. 로그는 `1501 passed, 1 skipped, 29 xfailed in 36.48s`다. 로그 디렉터리는 `/tmp/q574-ci`다.

공식 S1~S3 핀과 M1 18단계 감사 루트, 기존 시험 기대값은 유지됐다. 측정이 핀과 같아 작업을 계속했다.

대본 117–119행의 집행점 12개와 공격 회귀 1374·1362·F-14 12건은 시나리오 런 표의 비교 항목 밖에 둔다. `security/live-regression/attacks/test_attacks25.py`의 `F14_BYPASSES` 키는 12개다. `scripts/ci_attacks.py`는 다시 실행하지 않았다.

## 변이

`gateway/gateway` 제품 코드 변경은 0건이다. `handoff/hr/mutlock2.sh` 실행 기록은 없다.

## 커밋

대조표와 이 보고서를 넣은 커밋은 `bcc669c41b0ccc898d2d737d1f2ce8a2c03756f4`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
