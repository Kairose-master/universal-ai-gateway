# 12/6·12/7 결정 입력 출처: `handoff/x402-reduction-options-1206.md:3`, `handoff/m9-two-owner-switch-plan.md:3`, `handoff/security-audit-r22-request.md:3`

## 12/6 저녁 x402 축소 출처: `handoff/x402-reduction-options-1206.md:3`

질문: 12/6 저녁에 x402를 선택지 A(현재 유지. v2 mock, v1, Sepolia 설정 모두), 선택지 B(v1과 Sepolia 설정 변형을 빼고 v2 mock만 유지), 선택지 C(x402 시연을 녹화 순서에서 빼고 저장소 코드는 유지) 가운데 어디로 두는가. 출처: `handoff/x402-reduction-options-1206.md:3`, `handoff/x402-reduction-options-1206.md:28`, `handoff/x402-reduction-options-1206.md:41`, `handoff/x402-reduction-options-1206.md:55`

동결일은 2026-12-09이다. 출처: `handoff/x402-reduction-options-1206.md:5`

선택지 표의 기준은 `integration/r21` `6282a0362a9b2b23e5841b12387804359aed6a58`이다. 그 문서가 적은 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `787101640f838e22980512fb78e5495552ef1650`이다. 출처: `handoff/x402-reduction-options-1206.md:5`

### 선택지 A. 현재 유지(v2 mock, v1, Sepolia 설정 모두) 출처: `handoff/x402-reduction-options-1206.md:28`

영향받는 파일은 없음이다. 출처: `handoff/x402-reduction-options-1206.md:32`

삭제 핀 키는 0이다. 핀 키 `B3-x402`, `B3-x402-v1`, `B3-x402-sepolia` 세 키가 남는다. 출처: `handoff/x402-reduction-options-1206.md:33`, `handoff/x402-reduction-options-1206.md:73`

필요 작업 수는 0건이다. 출처: `handoff/x402-reduction-options-1206.md:38`, `handoff/x402-reduction-options-1206.md:81`

`gateway/` 트리 변경 칸은 아니오이다. 변이 검사 칸은 아니오이다. 출처: `handoff/x402-reduction-options-1206.md:78`, `handoff/x402-reduction-options-1206.md:79`

### 선택지 B. v1과 Sepolia 설정 변형을 빼고 v2 mock만 유지 출처: `handoff/x402-reduction-options-1206.md:41`

B는 B1과 B2 두 층이다. B1은 시나리오·핀·문서 층이다. B2는 B1에 더해 제품 코드 `gateway/gateway/x402/`의 v1·`eip155:84532` 경로까지 빼는 층이다. 출처: `handoff/x402-reduction-options-1206.md:43`

B1 영향받는 파일은 `scripts/scenario_roots.json`, `scripts/ci_scenario_roots.py`(`PAYMENT_RUNS` 2행), `gateway/scripts/scenario_b3_copurchase.py`, `gateway/tests/test_x402_b3_variants.py`, `gateway/tests/test_scenario_roots.py`, `security/properties.md`, `.github/workflows/live-p23.yml`(`expected_tree`), `README.md`, `mesh/README.md`, `proposal/03_scenario_matrix.md`, `docs/glossary.md`, `handoff/memory-split/x402-demo-script.md`, `media/explainer/script-v2.md`, `media/explainer/subtitles-v2.srt`이다. `web/x402view/server.py`의 `ALLOWED_RECORDING_NETWORKS`는 `eip155:84532`를 허용 목록에 둔다. 이 목록을 바꾸면 LIVE-P452 문장과 `web/x402view/tests/test_host_network.py`가 함께 바뀐다. 출처: `handoff/x402-reduction-options-1206.md:47`

B2 영향받는 파일은 B1에 더해 `gateway/gateway/x402/networks.py`, v1 분기를 가진 `gateway/gateway/x402/` 파일(`client.py`, `codec.py`, `types.py`, `mock_merchant.py`, `mock_facilitator.py`), `gateway/gateway/x402_binding.py`, `gateway/gateway/x402/README.md`, `gateway/tests/x402/test_properties.py`, `gateway/tests/test_x402_binding.py`이다. 출처: `handoff/x402-reduction-options-1206.md:43`, `handoff/x402-reduction-options-1206.md:47`

삭제 핀 키는 B1과 B2 모두 2이다. 삭제 키는 `B3-x402-v1`, `B3-x402-sepolia`이다. `B3`, `B3-x402`와 M1 18단계, S1~S3(q94), M3~M9 핀은 바뀌지 않는다. 출처: `handoff/x402-reduction-options-1206.md:48`, `handoff/x402-reduction-options-1206.md:73`

B1 필요 작업 수는 9건이다. (1) 핀 2키 삭제와 `PAYMENT_RUNS` 2행 삭제를 한 커밋으로 한다. (2) 시나리오 스크립트 옵션을 정리한다. (3) `test_x402_b3_variants.py`를 삭제한다. (4) `test_scenario_roots.py` 기대값을 변경한다. (5) `security/properties.md`의 P906~P909, LIVE-P420을 정리한다. (6) README·mesh/README·proposal/03·glossary를 갱신한다. (7) x402-demo-script·explainer 대본·자막을 갱신한다. (8) P23 `expected_tree`를 재고정한다. (9) `ci_gate.sh --only pytest`와 `ci_scenario_roots.py` 전체를 재실행한다. 출처: `handoff/x402-reduction-options-1206.md:53`, `handoff/x402-reduction-options-1206.md:81`

B2 필요 작업 수는 12건이다. B1의 9건에 (10) `gateway/gateway/x402/`·`x402_binding.py`의 v1·Sepolia 경로 제거, (11) X402-P1·P3·P5, P902 문장과 시험 변경, (12) `mutlock2.sh` 변이 검사를 더한다. 출처: `handoff/x402-reduction-options-1206.md:53`, `handoff/x402-reduction-options-1206.md:81`

B1의 `gateway/` 트리 변경 칸은 예이다. B1의 변이 검사 칸은 아니오이다. B2의 `gateway/` 트리 변경 칸은 예이다. B2의 변이 검사 칸은 예이다. 변이 검사 스크립트 경로는 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`이다. 출처: `handoff/x402-reduction-options-1206.md:51`, `handoff/x402-reduction-options-1206.md:78`, `handoff/x402-reduction-options-1206.md:79`

### 선택지 C. x402 시연을 녹화 순서에서 빼고 저장소 코드는 유지 출처: `handoff/x402-reduction-options-1206.md:55`

영향받는 파일은 `handoff/memory-split/recording-order-r22-final.md`이다. 대상 위치는 25행 `B3 공동구매 터미널`, 26행 `B3 x402 화면`, 27행 `감사 루트 대조`, `촬영 준비`의 B3 명령 블록, 감사 명령의 `"$TAKES/b3-x402.json"`, 5분 편집안의 `B3 터미널과 x402 화면` 행(본편 60초, 부록 5초), 합계 문장이다. 코드·핀·시험 파일은 바뀌지 않는다. `handoff/memory-split/x402-demo-script.md`와 `web/x402view/README.md`는 저장소 기록으로 남는다. 출처: `handoff/x402-reduction-options-1206.md:60`

삭제 핀 키는 0이다. 영향받는 핀 칸은 없음이다. 출처: `handoff/x402-reduction-options-1206.md:61`, `handoff/x402-reduction-options-1206.md:73`

필요 작업 수는 3건이다. (1) 녹화 순서표 25~27행과 촬영 준비 명령을 수정한다. (2) 5분 편집안 초를 재배정한다. (3) 재녹화 대상 장면 11의 터미널·자막 범위를 재확인한다. 출처: `handoff/x402-reduction-options-1206.md:66`, `handoff/x402-reduction-options-1206.md:81`

녹화 본편 초 변화는 −60이다. 본편 합계는 65+45+35+30+30+60+35=300초에서 B3 60초를 빼면 240초다. 부록 합계는 55초에서 B3 5초를 빼면 50초다. 출처: `handoff/x402-reduction-options-1206.md:65`, `handoff/x402-reduction-options-1206.md:80`

`gateway/` 트리 변경 칸은 아니오이다. 변이 검사 칸은 아니오이다. 출처: `handoff/x402-reduction-options-1206.md:78`, `handoff/x402-reduction-options-1206.md:79`

### 현재 상태 출처: `handoff/x402-status-1206.md:3`

상태표의 기준 커밋은 feat/r21-multihost `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`이다. 동결일은 2026-12-09이다. 출처: `handoff/x402-status-1206.md:3`

`B3-x402` 게이트웨이 핀은 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `B3-x402-v1`과 `B3-x402-sepolia` 게이트웨이 핀은 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. 출처: `handoff/x402-status-1206.md:7`

`cloud/x402-adapter` X402-P1 상태는 끝남이다. 근거 속성 ID는 X402-P1이다. 출처: `handoff/x402-status-1206.md:13`

`cloud/x402-adapter` X402-P2 상태는 끝남이다. 근거 속성 ID는 X402-P2이다. 출처: `handoff/x402-status-1206.md:14`

`cloud/x402-adapter` X402-P3 상태는 끝남이다. 근거 속성 ID는 X402-P3이다. 출처: `handoff/x402-status-1206.md:15`

`cloud/x402-adapter` X402-P4 상태는 끝남이다. 근거 속성 ID는 X402-P4이다. 출처: `handoff/x402-status-1206.md:16`

`cloud/x402-adapter` X402-P5 상태는 끝남이다. 근거 속성 ID는 X402-P5이다. 허용 이름은 `eip155:84532`와 `mock:test`이다. 출처: `handoff/x402-status-1206.md:17`

`cloud/x402-adapter` X402-P6 상태는 끝남이다. 근거 속성 ID는 X402-P6이다. 출처: `handoff/x402-status-1206.md:18`

`gateway/gateway/x402_binding.py` 상태는 끝남이다. 근거 속성 ID는 P900, P901, P902, P903, P904, P905이다. 출처: `handoff/x402-status-1206.md:19`

`gateway/gateway/enforce.py` 결제 분기 상태는 끝남이다. 근거 속성 ID는 P900이다. 출처: `handoff/x402-status-1206.md:20`

`gateway/scripts/scenario_b3_copurchase.py` `--payment x402` 상태는 끝남이다. 근거 속성 ID는 P904이다. 기본값은 v2와 `mock:test`이다. 핀 이름은 B3-x402이다. 출처: `handoff/x402-status-1206.md:21`

같은 스크립트의 `--payment x402 --x402-version 1 --x402-network eip155:84532` 상태는 끝남이다. 근거 속성 ID는 P906, P909이다. 핀 이름은 B3-x402-v1이다. 출처: `handoff/x402-status-1206.md:22`

같은 스크립트의 `--payment x402 --x402-version 2 --x402-network eip155:84532` 상태는 끝남이다. 근거 속성 ID는 P908이다. 핀 이름은 B3-x402-sepolia이다. 출처: `handoff/x402-status-1206.md:23`

`web/x402view` 상태는 일부이다. 근거 속성 ID는 LIVE-P450, LIVE-P451, LIVE-P452이다. `web/x402view/README.md`와 `test_view.py`가 적은 LIVE-P360, LIVE-P361, LIVE-P362는 `security/properties.md`에 정의 행이 없다. `index.html`의 네트워크 문구는 `mock:test`이다. `base-mainnet` 기록은 종료 코드 2이다. 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`인 `eip155:84532` 기록도 종료 코드 2이다. 출처: `handoff/x402-status-1206.md:24`

`handoff/memory-split/x402-demo-script.md` 상태는 끝남이다. 근거 속성 ID는 (속성 ID 없음)이다. 장면 표는 8행이다. v2 루트 접두사 `ef43fa5b`와 v1 루트 접두사 `9bafb381`이 본문에 있다. 출처: `handoff/x402-status-1206.md:25`

실제 Base Sepolia 상태는 연결 안 함이다. 출처: `handoff/x402-status-1206.md:49`

지갑 키 상태는 연결 안 함이다. 출처: `handoff/x402-status-1206.md:50`

외부 퍼실리테이터 상태는 연결 안 함이다. 출처: `handoff/x402-status-1206.md:51`

## 12/7 24:00 M9 2인 대체안 출처: `handoff/m9-two-owner-switch-plan.md:3`, `handoff/m9-fallback-decision.md:11`

질문: 2026-12-07 24:00(Asia/Seoul)에 M9 촬영을 주인 A·B 두 명으로 정하는가. 출처: `handoff/m9-two-owner-switch-plan.md:3`, `handoff/m9-fallback-decision.md:11`

동결일은 2026-12-09다. 절차서의 기준 커밋은 `integration/r21` `6282a0362a9b2b23e5841b12387804359aed6a58`이다. 출처: `handoff/m9-two-owner-switch-plan.md:3`

### 선택지 3명 핀 출처: `handoff/m9-fallback-decision.md:9`

순서표의 M9 행은 3명 핀이다. 축소 시한은 2026-12-07 24:00(Asia/Seoul)이고 대상은 주인 A·B, 포트 9111/9112이다. 출처: `handoff/m9-fallback-decision.md:11`

기본 `--owners`는 3이다. `OWNERS`는 owner-A, owner-B, owner-C이다. 포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112, private-C 9113이다. 출처: `handoff/m9-fallback-decision.md:10`

핀 키는 `M9`이다. 핀 노드는 다섯 개다. private-A 레코드 6 `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833`, gateway 31 `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44`, shared 8 `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95`, private-B 4 `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb`, private-C 4 `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9`. 교차 연결은 16건이다. 출처: `handoff/m9-fallback-decision.md:9`, `handoff/m9-two-owner-switch-plan.md:19`

q500 문장은 2026-12-07 24:00(Asia/Seoul)까지 이 런이 integration/r21에 들어가지 않으면 `PROFILE_SLOTS`와 `OWNERS`에서 C를 빼고 서명 누락을 주인 B로 바꾸며 핀과 픽스처를 다시 만든다는 것이다. 출처: `handoff/m9-fallback-decision.md:9`

### 선택지 2명 전환, 변형 B 출처: `handoff/m9-two-owner-switch-plan.md:7`, `handoff/m9-two-owner-switch-plan.md:184`

q565가 `--owners 2` 옵션(`mesh/scenarios/m9_plaza.py:400`)과 `M9-2owner` 핀을 더했다. 전환에서 바뀌는 것은 녹화 문서 두 개, 판단 시트 한 줄, 새 픽스처 한 개다. 출처: `handoff/m9-two-owner-switch-plan.md:7`

영향 파일은 `handoff/memory-split/recording-order-r22-final.md`(16~24행, 44~52행, 80행, 84행), `handoff/memory-split/m9-plaza-scene.md`(1~51행), `web/mesh/fixtures/m9-2owner-state.json`(새 파일), `handoff/m9-fallback-decision.md`(62줄 뒤에 결정 절)이다. 출처: `handoff/m9-two-owner-switch-plan.md:11`, `handoff/m9-two-owner-switch-plan.md:12`, `handoff/m9-two-owner-switch-plan.md:13`, `handoff/m9-two-owner-switch-plan.md:15`, `handoff/m9-two-owner-switch-plan.md:16`, `handoff/m9-two-owner-switch-plan.md:17`

`handoff/memory-split/recording-order-r22-final.md`의 121행과 127~153행은 변경 없음이다. `web/mesh/fixtures/m9-state.json`, `scripts/scenario_roots.json`, `README.md`는 변경 없음이다. 출처: `handoff/m9-two-owner-switch-plan.md:11`, `handoff/m9-two-owner-switch-plan.md:14`, `handoff/m9-two-owner-switch-plan.md:18`, `handoff/m9-two-owner-switch-plan.md:19`, `handoff/m9-two-owner-switch-plan.md:20`

핀 키 `M9`(49~55줄)와 `M9-2owner`(62~67줄)는 유지다. 출처: `handoff/m9-two-owner-switch-plan.md:19`

8단계 기대 출력은 `4 files changed`이다. 출처: `handoff/m9-two-owner-switch-plan.md:158`

복제본에서 판단 시트 기록을 빼고 커밋한 출력은 `3 files changed, 769 insertions(+), 48 deletions(-)`이다. 출처: `handoff/m9-two-owner-switch-plan.md:158`, `handoff/m9-two-owner-switch-plan.md:192`

변형 B는 새 픽스처 `web/mesh/fixtures/m9-2owner-state.json`이다. `ci_scenario_roots.py M9 M9-2owner`는 두 줄 일치, 종료 코드 0이다. 시험 대상 pytest는 12건 통과이다. 출처: `handoff/m9-two-owner-switch-plan.md:16`, `handoff/m9-two-owner-switch-plan.md:184`, `handoff/m9-two-owner-switch-plan.md:185`

### 선택지 2명 전환, 변형 A 출처: `handoff/m9-two-owner-switch-plan.md:187`

변형 A는 `web/mesh/fixtures/m9-state.json`을 2명 결과로 덮어쓴다. 출처: `handoff/m9-two-owner-switch-plan.md:7`, `handoff/m9-two-owner-switch-plan.md:187`

`ci_scenario_roots.py M9 M9-2owner`는 두 줄 일치, 종료 코드 0이다. 이 스크립트는 픽스처를 읽지 않는다. 출처: `handoff/m9-two-owner-switch-plan.md:187`

시험 대상 pytest는 4건 실패이다. 실패 이름은 `test_live_p338_gate_runs_m9_twice`, `test_live_p330_p334_m9_same_seed`, `test_live_p480_p481_m9_owner_roots`, `test_live_p461_meetup_multisign_reason_display`이다. 출처: `handoff/m9-two-owner-switch-plan.md:188`

### 현재 상태. 같은 시트의 2인 런 값 출처: `handoff/m9-fallback-decision.md:21`, `handoff/m9-fallback-decision.md:45`

시트 갱신 확인 커밋은 `58ea131cbb3d9dc979042f99842c1c06ccfb85b8`이다. 출처: `handoff/m9-fallback-decision.md:1`, `handoff/m9-fallback-decision.md:47`

q565 실행은 `"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports`이다. 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다. 런 ID `m9`는 주인 2명 옵션에서 `m9-2owner`로 매핑된다. 출처: `handoff/m9-fallback-decision.md:23`

private-A 고정 포트 9111, 감사 레코드 6, 감사 루트 `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5`. 출처: `handoff/m9-fallback-decision.md:39`

gateway 고정 포트 9100, 감사 레코드 25, 감사 루트 `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362`. 출처: `handoff/m9-fallback-decision.md:40`

shared 고정 포트 9101, 감사 레코드 6, 감사 루트 `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5`. 출처: `handoff/m9-fallback-decision.md:41`

private-B 고정 포트 9112, 감사 레코드 4, 감사 루트 `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19`. 출처: `handoff/m9-fallback-decision.md:42`

private-C는 미기동, 감사 레코드 0, 감사 루트 없음. 출처: `handoff/m9-fallback-decision.md:43`

`58ea131cbb3d9dc979042f99842c1c06ccfb85b8`에서 같은 명령을 빈 디렉터리 두 곳에 실행했다. 두 실행의 종료 코드는 0이고 아래 값이 같다. 출처: `handoff/m9-fallback-decision.md:47`

포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112이다. 출처: `handoff/m9-fallback-decision.md:51`

프로필 건수는 2이다. 키는 owner-A, owner-B이다. `profiles_seen`은 true이다. 출처: `handoff/m9-fallback-decision.md:52`

`signed_by`는 `["owner-A", "owner-B"]`이다. 출처: `handoff/m9-fallback-decision.md:53`

런은 시드 42, 런 ID `m9-2owner`, 교차 연결 12이다. 출처: `handoff/m9-fallback-decision.md:55`

`scripts/ci_scenario_roots.py M9 M9-2owner`의 종료 코드는 0이다. 표준 출력은 `M9 감사 루트 일치`, `M9-2owner 감사 루트 일치`이다. 출처: `handoff/m9-fallback-decision.md:57`, `handoff/m9-fallback-decision.md:60`, `handoff/m9-fallback-decision.md:61`

q565 루트 `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5`의 출현은 순서표 1건, 장면 대본 0건이다. 출처: `handoff/m9-fallback-decision.md:15`

## 12/7 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:3`

경로 `handoff/security-audit-r22-request.md`. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/freeze-checklist-1209.md:20`

P23 핀 위치 두 곳. 출처: `handoff/freeze-checklist-1209.md:15`, `handoff/freeze-checklist-1209.md:17`

1. `.github/workflows/live-p23.yml`의 `expected_tree=`. 출처: `handoff/freeze-checklist-1209.md:19`, `handoff/security-audit-r22-request.md:193`

2. `handoff/security-audit-r22-request.md` 266행 `expected=`와 267행 `actual=`. 출처: `handoff/freeze-checklist-1209.md:20`, `handoff/security-audit-r22-request.md:266`, `handoff/security-audit-r22-request.md:267`
