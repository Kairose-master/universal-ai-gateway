# x402 축소 선택지 비교표

12/6 저녁 판단의 입력이다. 결정은 적지 않는다. 구성요소 상태는 [x402 진행 상태표](x402-status-1206.md)(q597)에 있다.

기준은 `integration/r21` `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다. `6282a0362a9b2b23e5841b12387804359aed6a58`은 `787101640f838e22980512fb78e5495552ef1650`의 조상이다. 그 사이 병합은 q605, q607, q608, q609, q610이다. x402 관련 차이는 `web/x402view/tests/test_view.py`의 시험 이름 `test_live_p360_p361_p362_recording_view`와 `test_live_p450_p451_p361_p362_recording_view`, `web/x402view/README.md` 한 행이다. 동결일은 2026-12-09이다. 아래 사실은 2026-12-04에 `/workspace/kakao-gateway/wt-q696`에서 다시 확인했다.

## 공통 사실

- 시나리오 파일은 `gateway/scripts/scenario_b3_copurchase.py`이다. x402 런 세 개는 같은 파일의 옵션 조합이다. `scripts/ci_scenario_roots.py`의 `PAYMENT_RUNS`는 다음과 같다.
  - `B3-x402`: `--payment x402`
  - `B3-x402-v1`: `--payment x402 --x402-version 1 --x402-network eip155:84532`
  - `B3-x402-sepolia`: `--payment x402 --x402-version 2 --x402-network eip155:84532`
- `scripts/scenario_roots.json`의 gateway 핀: `B3`와 `B3-x402`는 `sha256:ef43fa5b…78e7d0`, `B3-x402-v1`과 `B3-x402-sepolia`는 `sha256:9bafb381…b72858`이다.
- `ci_scenario_roots.py`의 `RUN_NAMES`는 13개다(M3~M9 7개, M8-kakao, M9-2owner, B3, B3-x402, B3-x402-v1, B3-x402-sepolia). 인자 없이 실행하면 13개 런을 각각 두 번 실행한다(26회). 핀에만 있는 키는 `실행 목록에 없는 핀`으로 실패하고, 실행 목록에만 있는 런은 핀이 `None`이므로 `감사 루트 불일치`로 실패한다. 두 파일은 함께 바뀌어야 한다.
- `scripts/ci_gate.sh`의 `roots` 단계는 `ci_scenario_roots.py M9`만 실행한다. x402 런은 `pytest` 단계 안의 `gateway/tests/test_scenario_roots.py::test_live_p420_scenario_variant_roots_match_twice`가 `main(["B3-x402-v1", "B3-x402-sepolia", "M8-kakao"])`로 실행한다(3런, 6회).
- `gateway/` 아래 파일이 바뀌면 `git rev-parse HEAD:gateway`가 바뀐다. `ci_gate.sh --only p23`는 이 값을 `.github/workflows/live-p23.yml`의 `expected_tree`(현재 `c12e7acf525a14252a7625a07a883148ab331cb0`)와 비교한다. 따라서 `gateway/` 변경은 P23 재고정 작업 1건을 더한다.
- `docs/freeze-checklist.md` 22행(순서 9)은 `ci_scenario_roots.py` 전체 실행을 `12개 실행 항목`으로 적는다. `--help` 출력의 런 이름은 13개다. 이 차이는 세 선택지 모두에 남는다.

현재 상태 확인 명령과 출력:

| # | 명령 | 출력 |
| --- | --- | --- |
| 1 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/x402/test_properties.py tests/test_x402_binding.py tests/test_x402_b3_variants.py tests/test_scenario_roots.py tests/test_readme_run_list.py -q -n 4 --junitxml=/tmp/q696-run/reduction-junit.xml` | 종료 0. `tests=35 failures=0 errors=0 skipped=1` |
| 2 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests -q -n 4` | `10 passed in 4.01s` |
| 3 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py B3 B3-x402 B3-x402-v1 B3-x402-sepolia` | 종료 0. `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`, `B3-x402-v1 감사 루트 일치`, `B3-x402-sepolia 감사 루트 일치` |
| 4 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help`의 2행 | `런 이름: M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia` |

## 선택지 A. 현재 유지(v2 mock, v1, Sepolia 설정 모두)

| 항목 | 내용 |
| --- | --- |
| 영향받는 파일 | 없음 |
| 영향받는 핀 | 없음. `B3-x402`, `B3-x402-v1`, `B3-x402-sepolia` 세 키가 그대로 남는다. |
| 영향받는 속성 ID | 없음. X402-P1~X402-P6, P900~P909, LIVE-P420, LIVE-P450~LIVE-P452가 그대로 남는다. |
| 영향받는 시험 파일 | 없음. 확인 명령 1·2의 45건(건너뜀 1건 포함)이 그대로 돈다. |
| 영향받는 CI 단계 | 없음. `ci_scenario_roots.py` 전체 13런(26회), `pytest` 단계의 LIVE-P420 3런(6회), `roots` 단계의 M9 1런이 그대로다. |
| 녹화 순서 변화 | 없음. `recording-order-r22-final.md`의 `B3 공동구매 터미널`(65초), `B3 x402 화면`(B3 65초에 포함), `감사 루트 대조`(35초) 행과 5분 편집안의 `B3 터미널과 x402 화면` 60초·부록 5초가 그대로다. 녹화 순서표에는 v1·Sepolia 장면이 없다. v1 장면은 `handoff/memory-split/x402-demo-script.md` 14~16행(순서 6~8)에 있다. |
| 필요 작업 수 | 0건 |
| 한 줄 위험 | 동결까지 v1·Sepolia 경로의 시험 6건(P906~P909 4건, LIVE-P420 1건, X402-P3 v1 1건)과 핀 2개가 계속 유지 대상이다. |

## 선택지 B. v1과 Sepolia 설정 변형을 빼고 v2 mock만 유지

B는 범위에 따라 두 층으로 나뉜다. B1은 시나리오·핀·문서 층이다. B2는 B1에 더해 제품 코드(`gateway/gateway/x402/`)의 v1·`eip155:84532` 경로까지 빼는 층이다. 표는 두 층을 함께 적고 B2에만 해당하는 칸은 `B2:`로 표시한다.

| 항목 | 내용 |
| --- | --- |
| 영향받는 파일 | B1: `scripts/scenario_roots.json`, `scripts/ci_scenario_roots.py`(`PAYMENT_RUNS` 2행), `gateway/scripts/scenario_b3_copurchase.py`(`--x402-version`, `--x402-network`, `check_x402_options`, 10~13행 설명), `gateway/tests/test_x402_b3_variants.py`, `gateway/tests/test_scenario_roots.py`, `security/properties.md`, `.github/workflows/live-p23.yml`(`expected_tree`), `README.md`(62·68·70행), `mesh/README.md`(190행), `proposal/03_scenario_matrix.md`(80행 `13개`, 95·96행), `docs/glossary.md`(336행), `handoff/memory-split/x402-demo-script.md`(14~16행), `media/explainer/script-v2.md`(51행), `media/explainer/subtitles-v2.srt`(47행). `web/x402view/server.py`의 `ALLOWED_RECORDING_NETWORKS`는 `eip155:84532`를 허용 목록에 두고, 바꾸면 LIVE-P452 문장과 `web/x402view/tests/test_host_network.py`가 함께 바뀐다. B2: `gateway/gateway/x402/networks.py`(25·26행 `eip155:84532`, `base-sepolia`), v1 분기를 가진 `gateway/gateway/x402/` 파일(`client.py`, `codec.py`, `types.py`, `mock_merchant.py`, `mock_facilitator.py`), `gateway/gateway/x402_binding.py`, `gateway/gateway/x402/README.md`(54행), `gateway/tests/x402/test_properties.py`, `gateway/tests/test_x402_binding.py` |
| 영향받는 핀 | `B3-x402-v1`, `B3-x402-sepolia` 두 키 삭제. `B3`, `B3-x402`(`sha256:ef43fa5b…`)와 M1 18단계, S1~S3(q94), M3~M9 핀은 바뀌지 않는다. |
| 영향받는 속성 ID | B1: P906, P907, P908, P909 정의 행 삭제 또는 폐기 표시. LIVE-P420 문장(`B3-x402-v1, B3-x402-sepolia, M8-kakao`) 변경. LIVE-P204의 시험 기대 집합 변경. LIVE-P452는 서버 허용 목록을 바꿀 때만 변경. B2: X402-P1(v1 헤더 이름), X402-P3(v1 모드), X402-P5(허용 이름), P902(허용 이름 `eip155:84532`, `base-sepolia`) 문장 변경. |
| 영향받는 시험 파일 | B1: `gateway/tests/test_x402_b3_variants.py` 4건 삭제. `gateway/tests/test_scenario_roots.py` 2건의 기대값 변경(26행 기대 집합, 33행 런 인자). `gateway/tests/test_readme_run_list.py`는 코드 변경 없이 README와 `RUN_NAMES`를 대조한다. B2: `gateway/tests/x402/test_properties.py`의 `test_x402_p1_header_names_match_the_spec`, `test_x402_p3_v1_flow`, `test_x402_p5_supported_lists_only_allowed_networks`, `gateway/tests/test_x402_binding.py`의 `test_p902_rejects_mainnet_in_config`(175·177·180행 `eip155:84532`) |
| 영향받는 CI 단계 | `ci_scenario_roots.py` 전체 실행이 13런(26회)에서 11런(22회)으로 줄어든다. `pytest` 단계의 LIVE-P420 실행은 3런(6회)에서 M8-kakao 1런(2회)으로 줄어든다. `roots` 단계(M9)는 그대로다. `p23` 단계는 `gateway/` 트리 변경으로 재고정이 필요하다. B2는 `gateway/gateway` 변경이므로 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh` 변이 검사가 필요하다. 이 스크립트는 git 저장소 밖 경로에 있고 작업 사본 안의 `handoff/hr/mutlock2.sh`는 없다. |
| 녹화 순서 변화 | 없음. 녹화 순서표의 B3 명령은 `--payment x402`(v2, `mock:test` 기본값)만 쓴다. 녹화 순서표 밖의 `x402-demo-script.md` 14~16행(순서 6~8, v1 장면 3개)이 빠진다. |
| 필요 작업 수 | B1: 9건. (1) 핀 2키 삭제와 `PAYMENT_RUNS` 2행 삭제를 한 커밋으로, (2) 시나리오 스크립트 옵션 정리, (3) `test_x402_b3_variants.py` 삭제, (4) `test_scenario_roots.py` 기대값 변경, (5) `security/properties.md`의 P906~P909, LIVE-P420 정리, (6) README·mesh/README·proposal/03·glossary 갱신, (7) x402-demo-script·explainer 대본·자막 갱신, (8) P23 `expected_tree` 재고정, (9) `ci_gate.sh --only pytest`와 `ci_scenario_roots.py` 전체 재실행. B2: B1에 3건 추가. (10) `gateway/gateway/x402/`·`x402_binding.py` v1·Sepolia 경로 제거, (11) X402-P1·P3·P5, P902 문장과 시험 변경, (12) `mutlock2.sh` 변이 검사. |
| 한 줄 위험 | 기존 시험(`test_scenario_roots.py`)의 기대값을 바꿔야 하므로 공통 규칙 "기존 시험의 기대값은 바꾸지 않는다"와 충돌하고, 동결 3일 전 `gateway/` 트리와 속성 정의가 함께 바뀐다. |

## 선택지 C. x402 시연을 녹화 순서에서 빼고 저장소 코드는 유지

| 항목 | 내용 |
| --- | --- |
| 영향받는 파일 | `handoff/memory-split/recording-order-r22-final.md`. 26행 `B3 공동구매 터미널`(명령이 `--payment x402` 실행의 HTTP 402 상태 줄과 `b3-x402.json`을 쓴다), 27행 `B3 x402 화면`, 28행 `감사 루트 대조`(두 B3 루트 중 x402 루트), `촬영 준비`의 B3 명령 블록과 감사 명령의 `"$TAKES/b3-x402.json"`, 5분 편집안의 `B3 터미널과 x402 화면` 행(본편 60초, 부록 5초)과 합계 문장. 코드·핀·시험 파일은 바뀌지 않는다. `handoff/memory-split/x402-demo-script.md`, `web/x402view/README.md`는 저장소 기록으로 남는다. |
| 영향받는 핀 | 없음 |
| 영향받는 속성 ID | 없음. 정의 행과 시험은 그대로다. |
| 영향받는 시험 파일 | 없음 |
| 영향받는 CI 단계 | 없음. 13런, LIVE-P420 3런, `roots` M9 1런, `p23` 값이 그대로다. |
| 녹화 순서 변화 | 26·27행이 빠지고 28행의 판정 문장에서 B3 x402 루트가 빠진다. 본편 합계는 65+45+35+30+30+60+35=300초에서 B3 60초를 빼면 240초다. 부록 합계는 55초에서 B3 5초를 빼면 50초다. 빈 60초의 재배정은 순서표에 없다. 28행은 q513 재녹화 대상(장면 11, 03:06.58–03:24.79)이다. |
| 필요 작업 수 | 3건. (1) 녹화 순서표 26~28행과 촬영 준비 명령 수정, (2) 5분 편집안 초 재배정, (3) 재녹화 대상 장면 11의 터미널·자막 범위 재확인 |
| 한 줄 위험 | 장면 11(감사 루트 대조)은 이미 재녹화 대상이고, 그 판정 문장이 바뀌면 재녹화 내용과 순서표가 다시 어긋날 수 있다. |

## 선택지별 요약 수치

| 항목 | A | B1 | B2 | C |
| --- | ---: | ---: | ---: | ---: |
| 삭제 핀 키 | 0 | 2 | 2 | 0 |
| `ci_scenario_roots.py` 전체 런 | 13 | 11 | 11 | 13 |
| LIVE-P420 시험 런 | 3 | 1 | 1 | 3 |
| 바뀌는 속성 정의 행 | 0 | 5(P906~P909, LIVE-P420) | 9(B1 + X402-P1, X402-P3, X402-P5, P902) | 0 |
| 삭제·변경 시험 함수 | 0 | 6 | 10 | 0 |
| `gateway/` 트리 변경(P23 재고정) | 아니오 | 예 | 예 | 아니오 |
| 변이 검사(`mutlock2.sh`) | 아니오 | 아니오 | 예 | 아니오 |
| 녹화 본편 초 변화 | 0 | 0 | 0 | −60 |
| 필요 작업 수 | 0 | 9 | 12 | 3 |

시험 함수 수의 근거: B1은 `test_x402_b3_variants.py` 4건과 `test_scenario_roots.py` 2건이다. B2는 여기에 `test_x402_p1_header_names_match_the_spec`, `test_x402_p3_v1_flow`, `test_x402_p5_supported_lists_only_allowed_networks`, `test_p902_rejects_mainnet_in_config` 4건을 더한다.
