보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/x402-decision-inputs-check.md` | v1과 `mock:test` 거부 행의 현재 판정 문장 |
| `handoff/x402-demo-script-check.md` | v1 기본 네트워크 행의 현재 판정 문장 |
| `handoff/x402-variants-run.md` | 순서 6 명령의 현재 표준 오류 문장 |
| `handoff/rehearsal-rerun-1204.md` | 2026-12-04 기록 원문과 현재 출력 절 |
| `gateway/tests/test_x402_check_docs_reject.py` | LIVE-P747. 네 문서의 현재 인용과 스크립트 출력 |
| `security/properties.md` | LIVE-P747 정의 |
| `handoff/q902-report.md` | 기준 SHA, 재실행 표, 커밋 |

감사자가 볼 지점: 네 문서가 현재 판정으로 인용하는 거부 문장이 `scenario_b3_copurchase.py`의 v1·`mock:test` 표준 오류 마지막 줄과 같은지. 2026-12-04 재실행 기록의 기대·실제·판정 원문이 영어 문장을 유지하는지. 현재 출력 절의 마지막 줄이 재실행 값과 같은지. 변경 목록에 `handoff/memory-split/x402-demo-script.md`가 있는지. 제품 코드 `gateway/gateway`와 `gateway/scripts/scenario_b3_copurchase.py`의 차이 유무. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값의 차이 유무.

## 목표

q890이 `--x402-version 1`과 `mock:test` 조합의 거부 문장을 한국어로 바꿨다. 작업 시작 때 `handoff/x402-decision-inputs-check.md`, `handoff/x402-demo-script-check.md`, `handoff/x402-variants-run.md`, `handoff/rehearsal-rerun-1204.md`는 옛 문장 `x402 v1 requires eip155:84532; mock:test has no v1 name`을 일치로 적고 있었다. 12/6 결정 전에 이 점검 기록을 현재 실행과 같게 다시 실행해 갱신한다. `handoff/memory-split/x402-demo-script.md`는 q901이 고치므로 이 작업에서 두지 않는다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `665508b2d5e9bafeb0aeaa074afe49edab8ed025`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 위 팁의 조상이다. q890 병합 `e2a9eebb`와 한국어 거부 문장은 그 조상에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q902`의 브랜치 `q902-x402-check-docs-new-reject`는 `665508b2d5e9bafeb0aeaa074afe49edab8ed025`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P747로 추가한다.

## 변경 예정 파일

- `handoff/q902-report.md`
- `handoff/x402-decision-inputs-check.md`
- `handoff/x402-demo-script-check.md`
- `handoff/x402-variants-run.md`
- `handoff/rehearsal-rerun-1204.md`
- `gateway/tests/test_x402_check_docs_reject.py`
- `security/properties.md`

코드는 고치지 않는다. `gateway/gateway` 변경이 없으면 변이 검사는 필요 없다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 확인할 항목

- 네 문서에서 옛 문장이 나오는 행을 표로 뽑는다.
- 각 행의 명령을 임시 폴더에서 다시 실행하고 종료 코드, 표준 출력 바이트, 표준 오류 마지막 줄을 기록한다.
- 날짜가 박힌 과거 기록은 원문을 두고 현재 출력 열에 새 값을 더한다. 현재 판정을 말하는 행은 새 문장으로 고친다.
- LIVE-P747 시험이 네 문서의 현재 인용과 스크립트 출력을 비교해 통과한다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 통과한다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로 둔다.

## 옛 문장 행과 재실행

네 문서에서 `x402 v1 requires eip155:84532; mock:test has no v1 name`이 나오는 행은 네 개다. 각 명령을 빈 임시 디렉터리에서 실행했다. 인터프리터는 `/home/box/gate-venv-t/bin/python`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q902`이다. 임시 디렉터리의 상위는 `/tmp/q902-run.sVw8Qw`이다. 모듈 실행의 `PYTHONPATH`는 작업 사본의 `gateway`이다. 스크립트 경로 실행의 `PYTHONPATH`는 `gateway`와 작업 사본 루트이다.

| 문서 | 줄 | 명령 | 종료 코드 | 표준 출력 바이트 | 표준 오류 마지막 줄 |
| --- | ---: | --- | ---: | ---: | --- |
| `handoff/x402-decision-inputs-check.md` | 21 | `python -m scripts.scenario_b3_copurchase --seed 42 --payment x402 --x402-version 1 --x402-network mock:test --json` | 2 | 0 | `scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.` |
| `handoff/x402-demo-script-check.md` | 16 | `gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --json` | 2 | 0 | `scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.` |
| `handoff/x402-variants-run.md` | 59 | `python -m scripts.scenario_b3_copurchase --seed 42 --payment x402 --x402-version 1 --json` | 2 | 0 | `scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.` |
| `handoff/rehearsal-rerun-1204.md` | 35 | `gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --json` | 2 | 0 | `scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.` |

네 행의 종료 코드는 2이고 표준 출력은 0바이트다. 표준 오류 마지막 줄은 같다. 표준 오류 본문은 usage 네 줄 다음에 그 한 줄이다. 표준 오류 크기는 385바이트다.

`handoff/x402-decision-inputs-check.md` 21행, `handoff/x402-demo-script-check.md` 16행, `handoff/x402-variants-run.md` 59행은 현재 판정이다. 그 문장을 위 마지막 줄로 고쳤다. `handoff/rehearsal-rerun-1204.md` 35행은 실행일 2026-12-04의 기록이다. 기대·실제·판정의 원문을 두고 현재 출력 절을 더했다.

## 시험 결과

대상 시험은 `/home/box/gate-venv-t/bin/python -m pytest <대상> -q -n 2`로 한 번에 하나씩 실행했다. 종료 코드는 모두 0이다.

| 대상 | 종료 코드 |
| --- | ---: |
| `gateway/tests/test_x402_check_docs_reject.py` | 0 |
| `gateway/tests/test_docs_property_ids_defined.py` | 0 |
| `gateway/tests/test_design_docs_property_refs.py` | 0 |
| `gateway/tests/test_properties_table_format.py` | 0 |
| `gateway/tests/test_properties_nodes_exist.py` | 0 |
| `gateway/tests/test_x402_v1_mock_reject.py` | 0 |

`gateway/gateway`와 `gateway/scripts/scenario_b3_copurchase.py`의 차이는 없다. 변이 검사는 필요 없다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

거부 경로는 감사 루트를 만들기 전에 종료 코드 2로 끝난다. LIVE-P747은 시드 42를 두 번 실행해 종료 코드와 표준 오류 마지막 줄이 같은지 본다. `--x402-network mock:test`를 붙인 실행의 마지막 줄도 같다.

## 커밋

- `ef825ccb637eb7d50da71bf67577c8911612cc02` 보고서 초안
- `9a975eb5aa65ccb6d956c3585bce88b3595da592` 재실행 표
- `add306525050b4445ef0d3b3cdefc2ad02c746d9` 네 문서의 현재 문장
- `863a73855a2ba113bf06b8264ef8df509a9880c8` LIVE-P747 정의와 시험
- `6328e18711ff191336f882b79df4c77ec5a8033b` 시험 결과
