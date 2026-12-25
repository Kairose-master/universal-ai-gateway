보안 감사 대상

- `mesh/scenarios/__main__.py`에서 목록과 JSON 출력이 이름순이고 시각을 포함하지 않는지 확인한다.
- `mesh/tests/test_scenarios_list.py`에서 실행 가능한 모듈과 목록 이름의 일치 및 출력 재현성을 확인한다.
- `mesh/README.md`에서 목록 명령의 사용법을 확인한다.
- `security/properties.md`에서 LIVE-P545 정의와 시험 노드 연결을 확인한다.
- `handoff/q704-report.md`에 실행 결과와 구현 커밋을 기록한다.

작업 시작 시 `integration/r21`은 `7711c44c2818654315bcb226cf920002f5461f1f`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b725dbc8b5d7aa02f86767234a83cd8fbce6eef3`이다.

기준 커밋의 `mesh.scenarios`는 개별 실행 모듈 일곱 개를 담은 패키지다. 패키지 진입점은 없으며 LIVE-P525는 개별 모듈과 `mesh.run_demo`에서 처리한다.

구현 커밋은 `41d711b8b441c3fc899dda181e9e46827e352310`이며 브랜치는 `q704-mesh-scenarios-list`다. 새 패키지 명령은 `--list`를 요구한다. M1은 별도 진입점 `mesh.run_demo`에서 실행하고, M8의 카카오 발송과 M9의 주인 2명 구성은 각각 기존 모듈의 옵션으로 선택한다.

| 확인 | 실행 결과 |
| --- | --- |
| `python -m mesh.scenarios --list` 두 번 | 둘 다 종료 코드 0이다. 표준 오류는 비었고 표준 출력은 527바이트로 일치했다. SHA-256은 `3e223c439288c5de08e2c2c39a9031a1678d0890eb477baf6030b3495d469aab`이다. |
| `python -m mesh.scenarios --list --json` 두 번 | 둘 다 종료 코드 0이다. 표준 오류는 비었고 표준 출력은 745바이트로 일치했다. SHA-256은 `d35cd6e157ab11d6a97162206abd545dab39406f02eafbccfc1e0a8b59ff7e72`이다. LIVE-P545 시험에서 텍스트와 JSON의 이름과 설명이 일치했다. |
| 기준 시나리오 이름 집합과 정렬 | 기준 커밋에서 실행 진입점이 있는 일곱 모듈을 찾아 각각 `--help`의 종료 코드 0을 확인했다. 목록의 이름 집합이 일치했다. 출력 순서는 `a2_decision`, `a4_protect`, `b1_handoff`, `b2_deal`, `b4_care`, `b5_notice`, `m9_plaza`다. |
| `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4` | 107개 통과, 종료 코드 0이다. LIVE-P545 목록, LIVE-P525 요약, M1 18단계와 감사 루트, 공식 S1~S3 핀, 규칙 레지스트리 시험을 포함한다. LIVE-P325에서 시드 42의 M1 감사 루트가 두 번 모두 핀과 일치했다. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 두 파일의 시험이 통과했고 종료 코드는 0이다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1,608개 통과, 1개 실패, 1개 건너뜀, 29개 예상 실패이며 종료 코드는 1이다. 실패 시험은 `tests/test_docs_whitespace.py::test_live_p519_docs_whitespace`다. `handoff/builder-deploy-checklist-run.md` 63행과 68행의 줄 끝 공백을 기준 커밋에서 확인했다. 로그는 `/tmp/tmp.8WrSd6aRbz/pytest.log`에 있다. |
| 변경 범위와 공백 | 기준 커밋과 대조해 시나리오 진입점, 새 시험, README, 속성 정의, 이 보고서의 변경을 확인했다. `git diff --check`를 통과했다. |

`gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요하지 않다.
