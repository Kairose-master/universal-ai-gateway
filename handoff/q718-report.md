보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/demo_bundle.py` | 증거 입력 범위, 바이트 재현성, 파일별 무결성 검사 |
| `gateway/tests/test_demo_bundle.py` | 재현성, 출력 디렉터리 거부, 변조 검출 |
| `security/properties.md` | LIVE-P559 정의와 시험 노드 |
| `handoff/demo-evidence-bundle.md` | 생성 및 검증 사용법 |
| `handoff/q718-report.md` | 기준과 실행 증거 |

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`였다. 이 커밋은 `f10a873`을 포함한다. 동결일은 2026-12-09다.

## 증거 항목

| 항목 | 출처와 수집 범위 |
| --- | --- |
| 런 이름과 시나리오 목록 | `scripts/ci_scenario_roots.py`의 M3~M9, M8-kakao, M9-2owner와 B3 결제 변형, `mesh.run_demo`의 M1, `scripts/ci_audit_roots.py`의 S1~S3을 연결한다. |
| 시나리오별 감사 루트 | `scripts/scenario_roots.json`의 노드별 전체 루트를 담는다. M3 거절 노드 및 M8 gateway-send도 포함한다. B3과 B3-x402는 녹화 순서표에서 나란히 대조하는 두 런이다. |
| M1 녹화 결과 | `handoff/memory-split/recording-order-r22-final.md`와 `handoff/memory-split/rerecord-shotlist.md`가 대조하는 `mesh/fixtures/m1-state.sample.json`에서 네 노드의 감사 루트와 레코드 수, 18단계의 번호와 판정을 고른다. `scripts/rerecord_scan.py`도 같은 M1 픽스처와 시나리오 핀을 읽는다. |
| 공식 녹화 요약 | `gateway/scripts/record_demo.py`의 시나리오, 성공 여부, 자동·보류 단계 수, 감사 루트 열에 대응하는 q94 기준값을 `scripts/ci_audit_roots.py`에서 읽는다. |
| 핀된 트리 해시 | `scripts/ci_gate.sh`와 `scripts/final4.sh`가 읽는 `.github/workflows/live-p23.yml`의 gateway 트리 핀은 `af48e4b05ca0`로 시작한다. 전체 값은 워크플로의 `expected_tree`와 묶음의 `tree-pin.json`에 있다. 새 gateway 시험 파일로 현재 트리는 달라지므로 묶음에는 워크플로의 지정값을 기록한다. |

묶음은 저장소의 녹화 기준과 결과 요약을 수집한다. 새 촬영, 서버 기동, 원본 로그 수집 없이 생성한다. 변이 검사 대상인 `gateway/gateway`의 제품 코드는 수정 범위에 없으므로 변이 검사는 필요하지 않다.

## 묶음 생성과 검증 기록

생성과 검증은 저장소 루트에서 `env -u PYTHONPATH python3 scripts/demo_bundle.py`로 실행했다. 결과는 `/tmp/q718-evidence.bQUUeo`에 있다.

| 실행 | 종료 코드 | 관측 결과 |
| --- | ---: | --- |
| `--out first` | 0 | `묶음을 생성했다.` |
| `--out second` | 0 | `묶음을 생성했다.` |
| `diff -r first second` | 0 | 출력 없음. 두 디렉터리의 파일 바이트가 같다. |
| 이미 생성한 `first`에 `--out` | 2 | `출력 디렉터리가 비어 있어야 한다.` |
| `--verify first` | 0 | `검증 일치` |
| `first`를 복사하고 `tree-pin.json`의 첫 바이트를 공백으로 바꾼 뒤 `--verify altered` | 1 | `불일치 tree-pin.json` |
| 두 묶음에 `rg -il --hidden` 자격 증명 패턴 검색 | 1 | 일치 파일 없음. 토큰 접두사, Bearer 값, 개인 키 PEM 표식, API 키 접두사 및 자격 증명 JSON 필드를 검색했다. |
| 두 묶음에 `rg -lF` 합성 토큰·키 문자열 검색 | 1 | 일치 파일 없음. 생성할 때 `GATEWAY_CONNECTION_TOKEN`과 `GATEWAY_SERVER_SECRET`에 부여한 합성값을 검색했다. |

`first/manifest.json`의 SHA-256은 `c04b2aea6078b92db686b6382b11ddd1b0d876a5db8ac5ad24a675bb39313fcd`다. manifest에는 깊이 없는 파일 이름 다섯 개가 이름순으로 있고, 각 항목은 이름, 크기, 해시를 담는다.

## 실행 기록

| 확인 | 결과 |
| --- | --- |
| 요청한 수용 시험 `cd gateway && python -m pytest tests/test_demo_bundle.py tests/test_scripts_help.py -q` | 지정 가상환경과 `env -u PYTHONPATH`에서 5개 통과, 종료 0. 시드 42로 실행한 M1 두 건의 18단계와 네 노드 감사 루트가 묶음의 M1 녹화 기준에 일치했다. |
| 수용 시험과 두 문서 속성 시험 `-q -n 4` | 수용 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정 가상환경에서 실행했다. 122개 통과, 종료 0. |
| 공식 S1~S3 감사 핀 | `gateway/`에서 `env -u PYTHONPATH /home/box/gate-venv-t/bin/python ../scripts/ci_audit_roots.py`를 실행했다. `ROOTS 3/3 match`, 종료 0. |
| 시나리오 감사 핀 전체 | `env -u PYTHONPATH /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py`에서 13개 런 모두 `감사 루트 일치`, 종료 0. 런별로 시드 42의 두 실행을 핀과 대조했다. |
| 시험 노드 연결 | 지정 가상환경에서 앞의 122개 시험과 `test_properties_nodes_exist.py`를 `-q -n 4`로 다시 실행했다. 123개 통과, 종료 0. |
| 기준 파일 대조 | M1 픽스처, q94 검사 스크립트, 시나리오 핀, 기존 도움말 시험, 트리 핀 워크플로의 기준 대비 diff가 비어 있다. `git diff --check 6e4bccb` 종료 0. |

구현과 사용법 커밋은 `29249e3`, `ddd5791`, `6f5c698`, `a38d305`다.

첫 전체 pytest 실행은 1614개 통과, 1개 실패, 1개 건너뜀, 29개 예상 실패였다. `test_report_commit_shas.py`가 보고서의 40자리 트리 해시를 커밋 객체로 조회했다. 보고서에는 트리 해시의 접두어와 원본 위치를 적었다. 전체 값은 묶음에 보존했다.

`8161b84015365fb38045a2cf66745e391a172365`에서 `env -u PYTHONPATH GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`를 다시 실행했다. 1615개 통과, 1개 건너뜀, 29개 예상 실패, 종료 0이다. 로그는 `/tmp/q718-gate.yW9Jzz/pytest.log`에 있다.

시연 묶음 생성·검증 코드의 마지막 변경은 `a38d305f7a908e4d9857d16f1b1cf5c48e37a486`이다. 시험 추가 후 브랜치의 gateway 트리는 `394c33afb8b6`로 시작한다. 통합 시에는 이 트리에 맞춰 P23 워크플로 핀을 갱신해야 한다.
