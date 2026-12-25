보안 감사 대상

## 변경 파일

- `scripts/ci_scenario_roots.py`
- `scripts/scenario_roots.json`
- `gateway/tests/test_scenario_roots.py`
- `security/properties.md`의 LIVE-P204·LIVE-P420 정의 행
- `handoff/q520-report.md`

## 감사 지점

- `B3-x402-v1`은 x402 v1을, `B3-x402-sepolia`는 x402 v2를 사용한다. 두 런의 네트워크 인자는 `eip155:84532`다. 시드 42로 각 런을 두 번 실행한 게이트웨이 루트는 모두 q506의 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`과 같다.
- `M8-kakao`는 기본 런 ID `m8`과 `--channel mock-kakao`를 넘겨 `mesh-run-m8-kakao.json`을 읽는다. 발신 게이트웨이 루트 `sha256:36e02b946c6804c8ad8c39a0fe03a0f10d654738b3f9ac0a4f52e5141d5b7d7c`는 q504의 값과 일치한다. q504는 노드별 루트의 재현 여부를 기록했다. 노드별 핀 네 개는 이번 두 실행의 값을 대조해 기록했다.
- LIVE-P204는 시나리오 모듈에서 기본 런을 찾고, 명시된 B3 런과 카카오 런을 더한 집합을 핀 및 게이트 목록과 대조한다. M9는 기본 런에 포함된다. LIVE-P420 시험 한 건은 새 런 세 개를 같은 시드로 각각 두 번 실행해 핀과 대조한다.
- `scripts/ci_gate.sh`의 roots 단계는 감사 루트 게이트에서 M9를 지정해 호출한다. 새 런은 `scripts/ci_scenario_roots.py`의 기본 실행과 pytest의 LIVE-P420에서 확인한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`와 `integration/r21`은 모두 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이었다. 작업 사본은 `/workspace/kakao-gateway/wt-q520`이고 브랜치는 `q520-scenario-roots-variants`다.

## 검증

- `scripts/ci_scenario_roots.py`를 인자 없이 실행해 M9와 새 런 세 개를 포함한 12개 런의 핀이 모두 일치했다. 기존 핀 아홉 개의 값을 기준 파일과 대조해 동일함을 확인했다.
- 지정 Python으로 LIVE-P204·LIVE-P420과 두 속성 ID 문서 시험을 `-q -n 4`로 실행해 통과했다.
- `mesh/tests/test_conductor.py` 1건이 통과했다. M1 18단계 감사 루트가 기존 핀과 일치했다.
- `scripts/ci_audit_roots.py`에서 공식 S1~S3 q94 핀과 3건 모두 일치했다.
- 첫 전체 pytest 실행에서 LIVE-P19의 서명 프로세스 종료 대기가 20초를 넘겨 한 건이 실패했다. 로그는 `/tmp/q520-ci/pytest.log`에 있다. 다른 검증 실행이 끝난 뒤 `scripts/ci_gate.sh --only pytest`를 다시 실행해 1477건 통과, 1건 건너뜀, 29건 예상 실패로 게이트를 통과했다. 재실행 로그는 `/tmp/q520-ci-retry/pytest.log`에 있다.
- 제품 코드 `gateway/gateway`의 변경이 없어 변이 검사는 생략했다.

## 커밋

구현과 검증 결과를 담은 커밋은 `463d01b2ea0fa033c5505de1018d83d95cf0b00c`다.
