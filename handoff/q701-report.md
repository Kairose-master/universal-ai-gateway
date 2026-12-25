보안 감사 대상

- `scripts/ci_scenario_roots.py`의 목록 출력, JSON 직렬화, 감사 루트 비교와 종료 코드를 확인한다.
- `gateway/tests/test_scenario_roots_json.py`의 핀 이름 집합과 출력 재현성 검증을 확인한다.
- `security/properties.md`의 LIVE-P542 정의와 시험 노드 연결을 확인한다.
- `handoff/q701-report.md`에 실행 증거와 변경 커밋을 기록한다.

작업 시작 기준 `integration/r21`은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `80f10e647a1397b111598bdbd3335bd6ab253bb1`이다. 동결일은 2026-12-09다.

제품 코드 변경이 없어 변이 검사는 필요하지 않다.

구현 커밋은 `bfbe5664dfc4b04d911e87ae66ba699efa447c8b`이다.

## 실행 결과

런 CLI 실행에는 `env -u PYTHONPATH /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py`를 사용했다. JSON의 `expected`와 `actual`은 노드 이름별 루트 문자열의 처음 16자를 담는다. 실제 값에는 첫 번째 성공 표본을 사용한다. 성공 표본이 없으면 `actual`은 `null`이다. 판정은 시드 42로 얻은 두 표본과 핀의 전체 루트로 계산한다.

| 실행 | 결과 |
| --- | --- |
| `--list` 및 `--list B3` | 두 명령 모두 종료 코드 0이다. 핀 키 13개를 정렬해 출력했으며 두 출력이 바이트 단위로 일치했다. |
| `--json` 두 번 | 두 실행 모두 종료 코드 0이다. 일치 13개와 불일치 0개를 기록했다. `cmp`에서 3916바이트가 일치했다. SHA-256은 `8191b95cb82ec0bd083b1ff26ea85c7b920072a32da5d06a879058cacadf877e`이다. |
| `--json B3 M8-kakao` 두 번 | 두 실행 모두 종료 코드 0이다. 일치 2개와 불일치 0개를 기록했다. `cmp`에서 567바이트가 일치했다. SHA-256은 `479eef714581f59d0260a5f8d83bbf1f614dfa246e6ec3b3927b1ac065bf70e6`이다. |
| 기본 출력 `B3 M8-kakao` | 시작 기준과 구현본 모두 종료 코드 0이다. 두 출력 스트림이 기준과 바이트 단위로 일치했으며 표준 출력의 감사 루트 일치 줄은 2개다. |
| 같은 접두사를 가진 전체 루트 불일치 | 메모리에서 서로 다른 두 전체 루트를 반환하도록 주입했다. JSON의 기대와 실제 접두사가 같아도 일치 0개와 불일치 1개를 기록하고 종료 코드 1을 반환했다. |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scenario_roots.py tests/test_scenario_roots_json.py -q -n 4` | 3개 통과, 종료 코드 0이다. |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py -q -n 4` | 117개 통과, 종료 코드 0이다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1610개 통과, 1개 건너뜀, 29개 예상 실패, 종료 코드 0이다. |

기준과 변경 커밋의 파일 차이를 검사했다. 보고서를 포함한 요청 파일 4개만 변경됐으며, 기존 시험의 기대값과 시나리오 루트 핀의 파일 차이는 0이다.

## 전체 런의 JSON 원문

```json
{"runs": [{"name": "M3", "expected": {"gateway": "sha256:d3f2c4952", "private-A": "sha256:116582664", "private-B": "sha256:f4a036ab3", "reject/gateway": "sha256:aa9305a15", "reject/private-A": "sha256:d951ffe0f", "reject/private-B": "sha256:9495e8821", "reject/shared": "sha256:48fe08dba", "shared": "sha256:dd0b5f89a"}, "actual": {"gateway": "sha256:d3f2c4952", "private-A": "sha256:116582664", "private-B": "sha256:f4a036ab3", "reject/gateway": "sha256:aa9305a15", "reject/private-A": "sha256:d951ffe0f", "reject/private-B": "sha256:9495e8821", "reject/shared": "sha256:48fe08dba", "shared": "sha256:dd0b5f89a"}, "matched": true}, {"name": "M4", "expected": {"gateway": "sha256:e3f40d902", "private-A": "sha256:7c816e870", "private-B": "sha256:000000000", "shared": "sha256:e352a1e59"}, "actual": {"gateway": "sha256:e3f40d902", "private-A": "sha256:7c816e870", "private-B": "sha256:000000000", "shared": "sha256:e352a1e59"}, "matched": true}, {"name": "M5", "expected": {"gateway": "sha256:51e6853bb", "private-A": "sha256:ac1279b9c", "private-B": "sha256:ffc3749c3", "shared": "sha256:9b524dd05"}, "actual": {"gateway": "sha256:51e6853bb", "private-A": "sha256:ac1279b9c", "private-B": "sha256:ffc3749c3", "shared": "sha256:9b524dd05"}, "matched": true}, {"name": "M6", "expected": {"gateway": "sha256:63e50e3b1", "private-A": "sha256:63f0d94c1", "private-B": "sha256:64147d976", "shared": "sha256:8b32fb057"}, "actual": {"gateway": "sha256:63e50e3b1", "private-A": "sha256:63f0d94c1", "private-B": "sha256:64147d976", "shared": "sha256:8b32fb057"}, "matched": true}, {"name": "M7", "expected": {"gateway": "sha256:c66091995", "private-A": "sha256:079ad407c", "private-B": "sha256:000000000", "shared": "sha256:26ef323b8"}, "actual": {"gateway": "sha256:c66091995", "private-A": "sha256:079ad407c", "private-B": "sha256:000000000", "shared": "sha256:26ef323b8"}, "matched": true}, {"name": "M8", "expected": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "actual": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "matched": true}, {"name": "M9", "expected": {"gateway": "sha256:5a2a58010", "private-A": "sha256:59f50bcb1", "private-B": "sha256:dff166413", "private-C": "sha256:f33bd93fc", "shared": "sha256:fa06a9254"}, "actual": {"gateway": "sha256:5a2a58010", "private-A": "sha256:59f50bcb1", "private-B": "sha256:dff166413", "private-C": "sha256:f33bd93fc", "shared": "sha256:fa06a9254"}, "matched": true}, {"name": "M8-kakao", "expected": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "actual": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "matched": true}, {"name": "M9-2owner", "expected": {"gateway": "sha256:0461797c5", "private-A": "sha256:98a38bf42", "private-B": "sha256:fe13c2265", "shared": "sha256:a5ce3fd7d"}, "actual": {"gateway": "sha256:0461797c5", "private-A": "sha256:98a38bf42", "private-B": "sha256:fe13c2265", "shared": "sha256:a5ce3fd7d"}, "matched": true}, {"name": "B3", "expected": {"gateway": "sha256:ef43fa5b1"}, "actual": {"gateway": "sha256:ef43fa5b1"}, "matched": true}, {"name": "B3-x402", "expected": {"gateway": "sha256:ef43fa5b1"}, "actual": {"gateway": "sha256:ef43fa5b1"}, "matched": true}, {"name": "B3-x402-v1", "expected": {"gateway": "sha256:9bafb3814"}, "actual": {"gateway": "sha256:9bafb3814"}, "matched": true}, {"name": "B3-x402-sepolia", "expected": {"gateway": "sha256:9bafb3814"}, "actual": {"gateway": "sha256:9bafb3814"}, "matched": true}], "summary": {"matched": 13, "mismatched": 0}}
```

## B3와 M8-kakao의 JSON 원문

```json
{"runs": [{"name": "B3", "expected": {"gateway": "sha256:ef43fa5b1"}, "actual": {"gateway": "sha256:ef43fa5b1"}, "matched": true}, {"name": "M8-kakao", "expected": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "actual": {"gateway": "sha256:86360f57c", "gateway-send": "sha256:36e02b946", "private-A": "sha256:392f4a904", "private-B": "sha256:000000000", "shared": "sha256:a9397fff7"}, "matched": true}], "summary": {"matched": 2, "mismatched": 0}}
```
