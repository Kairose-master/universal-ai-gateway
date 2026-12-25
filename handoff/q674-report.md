보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/run_demo.py` | 실행 결과의 단계 해시를 노드 감사 체인에 연결하고 16진수 앞 12자리만 표시한다. 마지막 줄에는 게이트웨이 체인의 전체 루트를 표시한다. |
| `mesh/scenarios/a2_decision.py`, `mesh/scenarios/a4_protect.py`, `mesh/scenarios/b1_handoff.py`, `mesh/scenarios/b2_deal.py`, `mesh/scenarios/b4_care.py`, `mesh/scenarios/b5_notice.py`, `mesh/scenarios/m9_plaza.py` | 기존 실행 결과로 요약을 만들며, 옵션이 없으면 기존 출력 분기를 사용한다. M3은 수락과 거절의 요약을 각각 출력한다. |
| `mesh/tests/test_run_summary.py`, `security/properties.md` | LIVE-P525 시험 하나가 M9 주인 3명 실행 두 건의 요약 바이트를 비교하고, 마지막 줄을 CI가 같은 런에서 계산한 게이트웨이 루트와 대조한다. 추가 속성 ID는 (속성 ID 없음)이다. |
| `mesh/README.md`, `handoff/q674-report.md` | 옵션 사용법과 실행 증거를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과와 작업 사본의 `integration/r21` 기준은 `5b03e78718635c438800cd586cceb6ba482e3154`다. 이 기준은 `f10a873`을 포함한다. 동결일은 2026-12-09다.

시험과 속성 정의를 추가한 커밋은 `33290319d2cf1aa2c38ea9ee556dead1e0a2425b`다. CLI와 사용법 커밋은 `2fd631c86028a53469fab6dd5ab02da278c2070b`다. 구현 완료 커밋은 `c18f19f2232e27f8669f49dae00b9884b7f178fa`다. 작업 브랜치는 `q674-mesh-run-summary`다.

## 루프백 실행

시드 42를 매회 사용했다. 런 ID는 각각 `m9`, `m9-2owner`, `m1`이다. 시나리오 실행기의 빈 포트 할당만 검증용 호출에서 대체했다. 각 포트를 `127.0.0.1`에서 확인한 뒤 별도 디렉터리로 실행했고, 실행기가 시작한 자식 프로세스만 종료했다. M9는 private-A, gateway, shared, private-B, private-C를 사용했다. M9-2owner와 M1은 private-A, gateway, shared, private-B를 사용했다.

| 런 | 회차 | 포트 | 단계 수 | 요약 바이트 수 | 요약 SHA-256 | 최종 게이트웨이 감사 루트 |
| --- | --- | --- | --- | --- | --- | --- |
| M9 | 1 | 19400, 19401, 19402, 19403, 19404 | 18 | 1007 | `769963654cf1cb8a1c60e7233ccd64161009657be8a07caa64450912e87217ed` | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| M9 | 2 | 19405, 19406, 19407, 19408, 19409 | 18 | 1007 | `769963654cf1cb8a1c60e7233ccd64161009657be8a07caa64450912e87217ed` | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| M9-2owner | 1 | 19410, 19411, 19412, 19413 | 14 | 819 | `95d848ded80bc5a5ec7302945c958ce7d9f9da1ebf726cb16054442d6588811c` | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| M9-2owner | 2 | 19414, 19415, 19416, 19417 | 14 | 819 | `95d848ded80bc5a5ec7302945c958ce7d9f9da1ebf726cb16054442d6588811c` | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| M1 | 1 | 19418, 19419, 19420, 19421 | 18 | 1007 | `c13e9e6a22980cd8980ac163cd9385f4c8392db73de0c856b9008264b1385bd1` | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| M1 | 2 | 19422, 19423, 19424, 19425 | 18 | 1007 | `c13e9e6a22980cd8980ac163cd9385f4c8392db73de0c856b9008264b1385bd1` | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |

각 런에서 두 회차의 표준 출력을 바이트로 직접 비교해 일치를 확인했다. 요약 함수를 기존 실행 모듈로 옮긴 뒤 같은 포트에서 여섯 번 다시 실행해 표의 SHA-256과 일치함을 확인했다. 여섯 실행 모두 종료 코드가 0이었으며 노드별 루트는 M9와 M9-2owner의 `scripts/scenario_roots.json` 또는 M1의 `mesh/fixtures/m1-state.sample.json`과 일치했다. 요약에는 실행 시각과 소요 시간이 없다.

## 검사

시험은 `/home/box/gate-venv-t/bin/python`으로 실행했다.

- `python -m pytest mesh -q -n 4`에서 100개가 통과했다.
- `scripts/ci_gate.sh --only pytest`가 통과했다. 게이트 집계는 통과 1609개, 건너뜀 1개, 실패와 오류 0개다.

- `python scripts/ci_scenario_roots.py M9 M9-2owner`가 두 런을 각각 두 번 실행해 핀과 대조했다.
- `PYTHONPATH=gateway python scripts/ci_audit_roots.py`에서 공식 S1~S3 루트 3개가 모두 일치했다.
- `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`가 통과했다.
- M3~M8의 기본 시나리오 명령도 요약 모드로 각각 실행해 최종 루트 출력과 정상 종료를 확인했다.
- M1 픽스처, 기존 시나리오 핀, 공식 S1~S3 핀 및 `mesh/tests/test_rules_registry.py`에 기준 커밋 대비 차이가 없음을 확인했다.
- 시드 42에서 `--summary` 없는 M1과 M9 주인 3명의 표준 출력을 기준 커밋과 대조했다. 각각 1095바이트와 1298바이트가 일치했다.
- 첫 전체 게이트 실행에서 도움말 시험이 요약 전용 모듈을 독립 스크립트로 분류했다. 요약 함수를 기존 실행 모듈로 옮긴 뒤 전체 게이트를 다시 실행했다.
- 변이 검사는 불필요하다. `gateway/gateway` 제품 코드 변경이 없다.
