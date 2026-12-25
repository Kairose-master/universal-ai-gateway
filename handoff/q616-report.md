보안 감사 대상

# q616 보고서. x402 축소 선택지 비교표

## 변경 파일

- `handoff/x402-reduction-options-1206.md`(새 파일. 선택지 A, B, C 비교표)
- `handoff/q616-report.md`(이 보고서)

제품 코드(`gateway/gateway`), 핀, 시험, `security/properties.md`는 바꾸지 않았다. `git diff --name-only 6282a03 HEAD`의 출력은 위 두 파일뿐이다.

## 감사자가 봐야 할 지점

1. 선택지 B는 `gateway/tests/test_scenario_roots.py`의 기대 집합(26행)과 LIVE-P420 런 인자(33행)를 바꿔야 한다. 이는 공통 규칙 "기존 시험의 기대값은 바꾸지 않는다"와 충돌한다. 비교표의 B 위험 칸에 적었다.
2. `scripts/scenario_roots.json`의 키와 `scripts/ci_scenario_roots.py`의 `PAYMENT_RUNS`는 한쪽만 바뀌면 `실행 목록에 없는 핀` 또는 `감사 루트 불일치`로 실패한다. B의 작업 (1)은 두 파일을 한 커밋으로 묶는다.
3. B2는 `gateway/gateway/x402/`와 `gateway/gateway/x402_binding.py`의 허용 네트워크 목록(`eip155:84532`, `base-sepolia`)을 줄인다. 메인넷 거부(P902, X402-P5) 시험이 같은 함수에 있어 함께 바뀐다. 변이 검사가 필요하다.
4. `handoff/hr/mutlock2.sh`는 작업 사본에 없다. `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`(git 저장소 밖)에 있다. 비교표에 그 경로를 적었다.
5. 선택지 C는 재녹화 대상 장면 11(`감사 루트 대조`)의 판정 문장을 바꾼다.
6. `docs/freeze-checklist.md` 9행의 `12개 실행 항목`과 `ci_scenario_roots.py --help`의 런 13개는 서로 다르다. 기존 기록이며 이번 작업에서 고치지 않았다.

## 기준

- 작업 사본: `/workspace/kakao-gateway/wt-q616`, 브랜치 `q616-x402-reduction-options`. push하지 않았다.
- 분기 기준 `integration/r21`: `6282a0362a9b2b23e5841b12387804359aed6a58`(`6282a03 Repin the P23 tree after merging q597 to q604`).
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `787101640f838e22980512fb78e5495552ef1650`(feat/r21-multihost, `7871016`). `6282a03`은 그 조상이다. 사이의 x402 관련 차이는 `web/x402view/tests/test_view.py` 시험 이름과 `web/x402view/README.md` 한 행이며 비교표 머리에 적었다.

## 시험과 확인

시험 파일은 더하지 않았다. 속성 ID와 시나리오 재현 시험이 필요한 변경이 없다. 변이 검사는 `gateway/gateway` 변경이 없어 필요하지 않다.

| 명령 | 결과 |
| --- | --- |
| `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/x402/test_properties.py tests/test_x402_binding.py tests/test_x402_b3_variants.py tests/test_scenario_roots.py tests/test_readme_run_list.py -q -n 4` | 종료 0. junit `tests=35 failures=0 errors=0 skipped=1` |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests -q -n 4` | `3 passed` |
| `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py B3 B3-x402 B3-x402-v1 B3-x402-sepolia` | 종료 0. 네 런 모두 `감사 루트 일치` |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 1차 | FAIL. `1507 passed, 1 failed, 1 skipped`. 실패는 `tests/live/test_c4_session_split.py::test_p61_session_scope_survives_f5_lock_release`의 `first.result(timeout=10)` `TimeoutError`다. 부하 평균 약 4.1(8코어)이었다. |
| 같은 시험 단독 2회 | 2회 모두 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 2차 | PASS. `1508 passed, 0 failed, 1 skipped, 0 errors` |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23` | `OVERALL: PASS` |

1차 실패 시험은 변경 파일과 관계없는 동시성 시간 초과다. 이번 변경은 `handoff/` 문서 두 개뿐이다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바뀌지 않았다.

## 존재 확인 목록

비교표에 적은 경로, 핀 키, 속성 ID, 시험 함수, 인용 문자열을 `/workspace/kakao-gateway/wt-q616`에서 확인했다. `rg -c`의 값은 일치한 줄 수다.

| 명령 | 결과 |
| --- | --- |
| `test -e handoff/x402-status-1206.md` | 있음 |
| `test -e handoff/memory-split/recording-order-r22-final.md` | 있음 |
| `test -e handoff/memory-split/x402-demo-script.md` | 있음 |
| `test -e gateway/scripts/scenario_b3_copurchase.py` | 있음 |
| `test -e scripts/scenario_roots.json` | 있음 |
| `test -e scripts/ci_scenario_roots.py` | 있음 |
| `test -e scripts/ci_gate.sh` | 있음 |
| `test -e .github/workflows/live-p23.yml` | 있음 |
| `test -e docs/freeze-checklist.md` | 있음 |
| `test -e security/properties.md` | 있음 |
| `test -e README.md` | 있음 |
| `test -e mesh/README.md` | 있음 |
| `test -e proposal/03_scenario_matrix.md` | 있음 |
| `test -e docs/glossary.md` | 있음 |
| `test -e media/explainer/script-v2.md` | 있음 |
| `test -e media/explainer/subtitles-v2.srt` | 있음 |
| `test -e web/x402view/server.py` | 있음 |
| `test -e web/x402view/README.md` | 있음 |
| `test -e web/x402view/tests/test_host_network.py` | 있음 |
| `test -e web/x402view/tests/test_view.py` | 있음 |
| `test -e gateway/gateway/x402/networks.py` | 있음 |
| `test -e gateway/gateway/x402/client.py` | 있음 |
| `test -e gateway/gateway/x402/codec.py` | 있음 |
| `test -e gateway/gateway/x402/types.py` | 있음 |
| `test -e gateway/gateway/x402/mock_merchant.py` | 있음 |
| `test -e gateway/gateway/x402/mock_facilitator.py` | 있음 |
| `test -e gateway/gateway/x402/README.md` | 있음 |
| `test -e gateway/gateway/x402_binding.py` | 있음 |
| `test -e gateway/tests/x402/test_properties.py` | 있음 |
| `test -e gateway/tests/test_x402_binding.py` | 있음 |
| `test -e gateway/tests/test_x402_b3_variants.py` | 있음 |
| `test -e gateway/tests/test_scenario_roots.py` | 있음 |
| `test -e gateway/tests/test_readme_run_list.py` | 있음 |
| `test -e handoff/hr/mutlock2.sh` | 없음 |
| `rg -c '^  "B3": {' scripts/scenario_roots.json` | 1 |
| `rg -c '^  "B3-x402": {' scripts/scenario_roots.json` | 1 |
| `rg -c '^  "B3-x402-v1": {' scripts/scenario_roots.json` | 1 |
| `rg -c '^  "B3-x402-sepolia": {' scripts/scenario_roots.json` | 1 |
| `rg -c '^    "B3-x402": (' scripts/ci_scenario_roots.py` | 1 |
| `rg -c '^    "B3-x402-v1": (' scripts/ci_scenario_roots.py` | 1 |
| `rg -c '^    "B3-x402-sepolia": (' scripts/ci_scenario_roots.py` | 1 |
| `rg -c '^\| X402-P1 \|' security/properties.md` | 1 |
| `rg -c '^\| X402-P3 \|' security/properties.md` | 1 |
| `rg -c '^\| X402-P5 \|' security/properties.md` | 1 |
| `rg -c '^\| P902 \|' security/properties.md` | 1 |
| `rg -c '^\| P906 \|' security/properties.md` | 1 |
| `rg -c '^\| P907 \|' security/properties.md` | 1 |
| `rg -c '^\| P908 \|' security/properties.md` | 1 |
| `rg -c '^\| P909 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P204 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P420 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P450 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P451 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P452 \|' security/properties.md` | 1 |
| `rg -c '^\| LIVE-P23 \|' security/properties.md` | 1 |
| `rg -c '^def test_p906_v1_headers_after_all_lanes_and_t2(' gateway/tests/test_x402_b3_variants.py` | 1 |
| `rg -c '^def test_p907_v1_rejects_raised_amount(' gateway/tests/test_x402_b3_variants.py` | 1 |
| `rg -c '^def test_p908_sepolia_config_stays_on_loopback(' gateway/tests/test_x402_b3_variants.py` | 1 |
| `rg -c '^def test_p909_v1_sepolia_same_seed_repeats_the_audit_root(' gateway/tests/test_x402_b3_variants.py` | 1 |
| `rg -c '^def test_live_p204_scenario_root_pins_cover_run_list(' gateway/tests/test_scenario_roots.py` | 1 |
| `rg -c '^def test_live_p420_scenario_variant_roots_match_twice(' gateway/tests/test_scenario_roots.py` | 1 |
| `rg -c '^def test_x402_p1_header_names_match_the_spec(' gateway/tests/x402/test_properties.py` | 1 |
| `rg -c '^def test_x402_p3_v1_flow(' gateway/tests/x402/test_properties.py` | 1 |
| `rg -c '^def test_x402_p5_supported_lists_only_allowed_networks(' gateway/tests/x402/test_properties.py` | 1 |
| `rg -c '^def test_p902_rejects_mainnet_in_config(' gateway/tests/test_x402_binding.py` | 1 |
| `rg -c '^def test_live_p360_p361_p362_recording_view(' web/x402view/tests/test_view.py` | 1 |
| `rg -c 'ALLOWED_RECORDING_NETWORKS = \("mock:test", "eip155:84532"\)' web/x402view/server.py` | 1 |
| `rg -c 'expected_tree=5caaf0fbdfdee308ad5273b15276baf4506736f6' .github/workflows/live-p23.yml` | 1 |
| `rg -c 'ci_scenario_roots.py" M9' scripts/ci_gate.sh` | 1 |
| `rg -c '12개 실행 항목' docs/freeze-checklist.md` | 1 |
| `rg -c '^\| B3 공동구매 터미널 \|' handoff/memory-split/recording-order-r22-final.md` | 1 |
| `rg -c '^\| B3 x402 화면 \|' handoff/memory-split/recording-order-r22-final.md` | 1 |
| `rg -c '^\| 감사 루트 대조 \|' handoff/memory-split/recording-order-r22-final.md` | 2 |
| `rg -c '^\| B3 터미널과 x402 화면 \| 60 \| 5 \|' handoff/memory-split/recording-order-r22-final.md` | 1 |

`handoff/hr/mutlock2.sh`만 없음이다. `test -e /workspace/kakao-gateway/handoff/hr/mutlock2.sh`는 있음이다. `감사 루트 대조` 행 2건은 촬영 순서 표 27행과 5분 편집안 120행이다.

## 커밋

| 커밋 | 내용 |
| --- | --- |
| `f1e9d09` | 보고서 초안 |
| `3ea98da` | 비교표 추가 |
| `2d51139` | B2 파일 목록에서 `__init__.py` 제거(v1 분기 문자열 0건) |
| `b684d06` | `mutlock2.sh` 위치 기재 |
| `d26e98c` | 보고서 작성. 비교표 최종 내용이 들어 있는 커밋은 `b684d06`이다. |

이 표를 더한 커밋의 SHA는 `git log -1 q616-x402-reduction-options`로 확인한다.
