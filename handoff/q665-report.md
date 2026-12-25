보안 감사 대상

- `gateway/tests/test_step_counts_docs.py`에서 실행 단계 수와 문서 서술을 대조한다.
- `security/properties.md`에서 `LIVE-P516`과 시험 노드를 연결한다.
- `handoff/q665-report.md`에 대조 결과와 검증 기록을 남긴다.

동결일은 2026-12-09다. 작업 시작 시점의 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `dca18b1b47f6fb3371cf4b1e44eff404504c8265`다.

시험과 속성 정의를 담은 커밋은 `970f0fa1dcbcaa11b09f8597a9f1e5bf358589b0`이다. `LIVE-P516`의 시험 노드는 `gateway/tests/test_step_counts_docs.py::test_live_p516_step_counts_match_docs`다.

| 시나리오 | 단계 수 출처 | 실행 기준 | 검사 줄 수 | 불일치 |
| --- | --- | ---: | ---: | ---: |
| M1 | `mesh/fixtures/m1-state.sample.json`의 `steps` 및 `mesh/run_demo.py`의 `STEPS` | 18 | 15 | 0 |
| M9 | `mesh/scenarios/m9_plaza.py`의 기본 3인 `STEPS` | 18 | 1 | 0 |
| B3 | 시드 42로 실행한 `gateway/scripts/scenario_b3_copurchase.py` 기본 모의 결제의 `steps` | 12 | 0 | 0 |

문서 39개를 검사했다. 검사 하한은 M1 10줄과 M9 1줄이다. 개별 단계 번호, 단계 범위, 타임코드는 전체 단계 수 집계에서 제외했다. B3는 현재 검사 범위에 전체 단계 수 서술이 없어 하한을 두지 않았다. 어긋난 줄 목록은 비어 있다.

| 격리 문서에서 실행한 검증 | 종료 코드 | 결과 |
| --- | ---: | --- |
| 임시 `README.md:76`에 B3 12단계 서술을 추가 | 0 | 1건 통과 |
| `mesh/README.md:17`의 M1 18을 19로 변경 | 1 | 문서 19단계, 실행 18단계 출력 |
| `handoff/memory-split/rehearsal-m9-x402.md:9`의 M9 18을 19로 변경 | 1 | 문서 19단계, 실행 18단계 출력 |
| 임시 `README.md:76`의 B3 12를 13으로 변경 | 1 | 문서 13단계, 실행 12단계 출력 |

`gateway/gateway` 제품 코드 변경은 0건이다. 제품 코드 변이 검사는 필요하지 않다.

| 회귀 확인 | 종료 코드 | 실제 결과 |
| --- | ---: | --- |
| 신규 시험, 문서 속성 ID 두 검사, M1 감사 루트, 공식 S1~S3 q94 루트에 `pytest -q -n 4` 실행 | 0 | 120건 통과. M1은 시드 42로 두 번 실행한 노드별 감사 루트가 픽스처 핀과 일치했다. 공식 S1~S3의 실행 루트가 q94 핀과 일치했다. |
| 기준 커밋 대비 M1 픽스처와 감사 루트 핀의 `git diff --exit-code` | 0 | 차이 0건 |
| `scripts/ci_gate.sh --only pytest` 최초 실행 | 1 | 1600건 통과, 1건 실패, 1건 건너뜀, 29건 예상 실패. LIVE-P19 서명기 시험 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`에서 서명기 정상 종료 대기가 30초를 초과했다. |
| 기준 커밋의 작업 사본에서 LIVE-P19 실패 시험 단독 재실행 | 0 | 1건 통과. 종료 대기 시간 초과는 재현되지 않았다. |
| `scripts/ci_gate.sh --only pytest` 재실행 | 0 | 1601건 통과, 1건 건너뜀, 29건 예상 실패. 게이트 결과는 PASS다. |

최초 게이트 로그는 `/tmp/q665-gate.eVOQcR/pytest.log`에 있고 재실행 로그는 `/tmp/q665-gate-retry.ebWBER/pytest.log`에 있다.
