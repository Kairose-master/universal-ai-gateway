# 새 복제본에서 M1~M8·B3 재현

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `ad92f5a80781da73b04e2deac4e961f146a32e7e`이다. 복제 명령은 `git clone /workspace/kakao-gateway/wt-int21 /tmp/q514-clone`이다. 체크아웃 명령은 `git -C /tmp/q514-clone checkout integration/r21`이고, 출력은 `Already on 'integration/r21'`이다. 복제본 HEAD는 같은 커밋이다. 인터프리터는 `/tmp/q514-venv/bin/python`, CPython 3.13.5이다.

실행이 끝난 뒤 `/tmp/q514-clone`과 `/tmp/q514-venv`를 지웠다. M1 출력 디렉터리 `/tmp/q514-m1-1`, `/tmp/q514-m1-2`와 이 세션의 설치·실행 로그도 지웠다.

## 설치

| 순서 | 명령 | 종료 코드 | 소요(초) | 막힘 |
| --- | --- | ---: | ---: | --- |
| 1 | `git clone /workspace/kakao-gateway/wt-int21 /tmp/q514-clone` | 0 | 0.200 | 없음 |
| 2 | `git -C /tmp/q514-clone checkout integration/r21` | 0 | 0.063 | 없음 |
| 3 | `python3 -m venv /tmp/q514-venv` | 0 | 1.705 | 없음 |
| 4 | `/tmp/q514-venv/bin/python -m pip install --no-deps -r /tmp/q514-clone/deploy/requirements.lock` | 0 | 5.230 | 없음 |
| 5 | `/tmp/q514-venv/bin/python -m pip install --no-deps -e /tmp/q514-clone/gateway` | 0 | 1.695 | 없음 |
| 6 | `/tmp/q514-venv/bin/python -m pip check` | 0 | 0.251 | 없음 |

막힌 단계는 없다. `pip check` 출력은 `No broken requirements found.`이다. 잠금 설치 로그의 휠 표시는 `Using cached`이다. 휠은 이 머신의 pip 캐시에서 왔다. 버전은 `deploy/requirements.lock`의 `==` 핀이다.

`pip freeze`의 kakao-gateway 줄은 `git+file:///workspace/kakao-gateway/wt-int21@ad92f5a80781da73b04e2deac4e961f146a32e7e#egg=kakao_gateway&subdirectory=gateway`이다. 복제본 루트에서 빈 `PYTHONPATH`로 읽은 `gateway.demo.__file__`은 `/tmp/q514-clone/gateway/gateway/demo.py`이다.

## 실행

작업 디렉터리는 `/tmp/q514-clone`이다. `PATH` 앞에 `/tmp/q514-venv/bin`을 두었다. 시나리오 게이트와 감사 루트는 `PYTHONPATH`를 비운 뒤 실행했다. M1은 `PYTHONPATH=gateway:.`이다.

`scripts/ci_scenario_roots.py`는 호출 한 번 안에서 M3, M4, M5, M6, M7, M8, B3, B3-x402를 시드 42로 각각 두 프로세스 실행한다. 그 스크립트를 두 번 호출했다.

| 호출 | 시작 | 명령 | 종료 코드 | 소요(초) | 결과 |
| --- | --- | --- | ---: | ---: | --- |
| scenario-1 | 2026-12-04T01:56:01+09:00 | `python scripts/ci_scenario_roots.py` | 0 | 28.584 | stdout 8줄이 모두 `감사 루트 일치`. stderr는 비어 있다 |
| scenario-2 | 2026-12-04T01:56:30+09:00 | `python scripts/ci_scenario_roots.py` | 0 | 24.969 | stdout 8줄이 모두 `감사 루트 일치`. stderr는 비어 있다 |
| audit-1 | 2026-12-04T01:56:55+09:00 | `python scripts/ci_audit_roots.py` | 0 | 2.001 | `ROOTS 3/3 match`. stderr는 비어 있다 |
| m1-1 | 2026-12-04T01:56:57+09:00 | `env PYTHONPATH=gateway:. python -m mesh.run_demo --dir /tmp/q514-m1-1 --seed 42 --run-id m1` | 0 | 1.808 | 마지막 줄 `ok` |
| m1-2 | 2026-12-04T01:56:59+09:00 | `env PYTHONPATH=gateway:. python -m mesh.run_demo --dir /tmp/q514-m1-2 --seed 42 --run-id m1` | 0 | 1.842 | 마지막 줄 `ok` |

## M1

1차와 2차의 `mesh-run.json` 바이트는 같다. SHA-256은 `288bb823e678d0a4e587827ebacc06bfe881ac99039ea6b3ce2dedf073993c23`이다. 노드 루트와 기록 수는 `mesh/fixtures/m1-state.sample.json`과 같다. `checks.steps_ok`, `checks.chains_ok`, `checks.meeting_confirmed`는 참이다.

18단계 판정은 1차와 2차가 같다. 순서는 allow, allow, deny, pending, allow, allow, allow, deny, deny, deny, deny, allow, allow, deny, pending, allow, allow, deny이다.

앞 8자리는 `sha256:` 다음 8자이다.

| 노드 | 1차 | 2차 | 기록 수 |
| --- | --- | --- | ---: |
| private-A | 084e23a8 | 084e23a8 | 9 |
| gateway | 38b467e1 | 38b467e1 | 30 |
| shared | b9f0cec9 | b9f0cec9 | 7 |
| private-B | 2e6bdeba | 2e6bdeba | 7 |

## M3~M8·B3

두 호출의 stdout은 런마다 `감사 루트 일치`이다. 아래 8자리는 그 판정이 가리킨 `scripts/scenario_roots.json` 값이다. `sha256:` 다음 8자이다.

| 런 | 노드 | 앞 8자리 |
| --- | --- | --- |
| M3 | gateway | d3f2c495 |
| M3 | private-A | 11658266 |
| M3 | private-B | f4a036ab |
| M3 | reject/gateway | aa9305a1 |
| M3 | reject/private-A | d951ffe0 |
| M3 | reject/private-B | 9495e882 |
| M3 | reject/shared | 48fe08db |
| M3 | shared | dd0b5f89 |
| M4 | gateway | e3f40d90 |
| M4 | private-A | 7c816e87 |
| M4 | private-B | 00000000 |
| M4 | shared | e352a1e5 |
| M5 | gateway | 51e6853b |
| M5 | private-A | ac1279b9 |
| M5 | private-B | ffc3749c |
| M5 | shared | 9b524dd0 |
| M6 | gateway | 63e50e3b |
| M6 | private-A | 63f0d94c |
| M6 | private-B | 64147d97 |
| M6 | shared | 8b32fb05 |
| M7 | gateway | c6609199 |
| M7 | private-A | 079ad407 |
| M7 | private-B | 00000000 |
| M7 | shared | 26ef323b |
| M8 | gateway | 86360f57 |
| M8 | gateway-send | 36e02b94 |
| M8 | private-A | 392f4a90 |
| M8 | private-B | 00000000 |
| M8 | shared | a9397fff |
| B3 | gateway | ef43fa5b |
| B3-x402 | gateway | ef43fa5b |

## S1~S3

`scripts/ci_audit_roots.py`가 한 번 출력한 값이다. 앞 8자리는 `sha256:` 다음 8자이다. 이 값과 auto, held는 그 스크립트의 `EXPECTED`와 같다.

| 시나리오 | 결과 | 앞 8자리 | auto | held |
| --- | --- | --- | ---: | ---: |
| S1 | OK | 27183bff | 7 | 1 |
| S2 | OK | 5a57d162 | 2 | 0 |
| S3 | OK | 3f48bae7 | 1 | 2 |
