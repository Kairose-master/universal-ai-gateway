보안 감사 대상

- `handoff/memory-split/judge-qa-evidence.md`: 기준 커밋, `deploy/smoke_local.py` 줄 번호, editable 설치 커밋을 현재 측정값으로 고쳤다. 감사자는 3행의 기준 커밋이 `18bf70b`인지, 23행 근거 줄이 53인지, 42행 설치 커밋이 작업 시작 HEAD와 같은지 본다.
- `handoff/judge-qa-numbers-check.md`: 숫자·ID·SHA·루트 접두사 주장 24행과 판정. 감사자는 불일치가 1·17·24번뿐인지, 나머지 판정이 일치인지, S1~S3 접두 `27183bff` `5a57d162` `3f48bae7`과 `ROOTS 3/3 match`를 본다.
- `handoff/q611-report.md`: 시작 SHA, 핀 유지, 게이트 결과, 변이 검사 생략.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q611`, 브랜치는 `q611-judge-qa-numbers`, 시작점은 `integration/r21`이다. 동결일은 2026-12-09다. push하지 않았다.

## 범위

고친 본문은 `handoff/memory-split/judge-qa-evidence.md`다. 대조표는 `handoff/judge-qa-numbers-check.md`다. 제품 코드, 시험 기대값, 핀 파일, `security/properties.md`는 그대로다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. 시나리오 시험은 새로 두지 않았다. 같은 시드 두 번 실행은 `scripts/ci_scenario_roots.py`의 B3, B3-x402, M8, M8-kakao다.

## 측정

불일치 세 곳이다.

- 3행 기준 커밋 `09068e308e6a749feb67c44861b6fcb45cd580e0`은 기록 시점 값이다. 현재 기준 커밋은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다 (기준 커밋 18bf70b에서 측정).
- 23행 근거 줄 `deploy/smoke_local.py:52`는 기록 시점 값이다. `def check_demo`는 53행이다 (기준 커밋 18bf70b에서 측정).
- 42행 editable 설치 커밋 `09068e3`은 기록 시점 값이다. 작업 시작 때 설치 위치 `/workspace/kakao-gateway/wt-r21/gateway`의 HEAD는 `18bf70b`이다 (기준 커밋 18bf70b에서 측정).

`gateway/gateway` 트리 `82446495427cc4fc273c8bc48db9afc8b214167a`는 `09068e3`과 `18bf70b`에서 같다. 공식 도구 13개와 이름 목록, 속성 ID `SEC-C1-P01`, 시험 수집 8개와 1개, 근거 공백 줄 번호는 문서와 같다.

`PYTHONPATH="$PWD/gateway:$PWD" $PY scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`다. S1 접두 `27183bff` auto 7 held 1, S2 접두 `5a57d162` auto 2 held 0, S3 접두 `3f48bae7` auto 1 held 2다.

`scripts/ci_scenario_roots.py`의 M8, M8-kakao, B3, B3-x402는 `감사 루트 일치`다. B3 x402 v2 `mock:test` seed 42 JSON은 `audit_root` `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`, `verify` 1, `settle` 1, `headers_built` 1, `payment_required` 1, `status` 200, `payment_count` 0, `payment_amount` 40126, `personal_limit_exposures` 0이다. M8 `gateway-send` 접두는 `36e02b94`다.

공식 S1~S3 핀, M1 18단계 감사 루트, 기존 시험 기대값은 유지됐다. 측정이 핀과 같아 작업을 계속했다.

작업 시작 뒤에 `wt-r21`과 `wt-int21` HEAD는 `6282a0362a9b2b23e5841b12387804359aed6a58`가 되었다. 그 커밋의 `gateway/gateway` 트리도 `82446495427cc4fc273c8bc48db9afc8b214167a`다. 이 작업 사본은 `18bf70b`에서 갈라진 상태다.

## 검증

`DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 117개 수집, 종료 코드 0이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=/tmp/q611-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, 1507 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. 상세 로그는 `1507 passed, 1 skipped, 29 xfailed in 63.84s`다.

제품 코드 변경이 0건이다. `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다.

## 커밋

대조표와 본문 수정을 넣은 커밋은 `369192754aa13278e45610b0a70dc49f85932424`다. 이 SHA를 보고서에 적는 커밋은 그 다음이다.
