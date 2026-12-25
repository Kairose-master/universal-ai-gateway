# 테스트 목록

이 문서는 테스트 목록이다. r10 커밋 `98abf68478b041f2c0253f79847deabce5937054`에서 전체 602개가 통과했다고 적혀 있다. `tests/live/`에서 326개를 수집했다. 공유 변이 러너는 별도로 실행해 90개 중 88개를 검출했다. 이 문서를 2026-12-02 05:24(Asia/Seoul, UTC+9)에 확인할 때 정본 main tip은 r11 `c670abbee10912879162b38c4f51d9dc7233e03e`였다. 아래 「정리 작업 당시의 기준」표 합계 275는 이전 기준 커밋 `9ff2b6ed…`의 분류이며, 그 위의 602는 r10 커밋의 전체 수집 수다.

분류는 Codex 초안을 검토한 뒤 확정했다. 속성 ID가 없고 해당 행동을 이 테스트만 보는 경우에는 docstring에 ID를 붙이고 남겼다.

## 테스트 정리 당시의 기준

정리 작업의 기준 커밋은 `9ff2b6edb20552c7fb2e21bb3f3b9f059d8b9603`이다.

| 갈래 | 수집 수 | 설명 |
| --- | --- | --- |
| 보안 속성 | 221 | `SEC-*`, `S1-P*`/`S2-P*`/`S3-P*`, `CHK-*`, `SEC-S144-*` 등 `security/properties.md`에 묶인 집행 검사 |
| 변이(mutation) | 24 | `tests/test_mutations.py`. 보안 검사가 실제로 막아 주는지를 본다 |
| 재현성 | 21 | S1–S3 v3 `audit_root`, 10회 동일 결과, `steps_auto`/`steps_held`, 공식 렌더·기록 스크립트 바이트 |
| 계약 픽스처·도구 이름 | 9 | 공식 IR·캘린더·승인 픽스처, 도구 이름, OpenAI 별칭, `/demo/run`의 S2b 거부 |
| 합계 | 275 | |

재현성 21개는 공식 `/demo/run` 시나리오 3개와 10회 반복 3개, `scripts.record_demo`, `scripts.demo_flow`, 서버 비밀 없는 S1 루트, public trace 해시 재계산 3개, SQLite 저장소의 S1–S3 루트 대조 3개, MCP S3 시세 10회, S1-P19·S2-P15·S3-P16, 캐시 바이트(SEC-AM1-P02)·기동 워밍업 바이트(SEC-AM1-P08)다. 같은 파일이 보안 속성도 겸하면 위 표에서는 재현성으로만 세었다.

## 범용 경로 테스트

| 파일 | 확인하는 속성 |
| --- | --- |
| `tests/live/test_generic_path_p0.py` | MCP 진입점, 봉투 서명과 코어 해시 바인딩, 만료·nonce, 외부 결과와 LOW→T2 차단, 공식 루트 |
| `tests/live/test_live_gateway.py`, `test_live_review.py` | 다중 레인 서명, MCP 호출 계약, LIVE 기동 조건과 공식 도구 목록 |
| `tests/live/test_live_review2.py`, `test_live_validator.py` | IR 허용 키, url 일치, 봉투 수명, 코어 서명 거부 시 nonce 보존, LIVE 감사 |
| `tests/live/test_live_owner_flow.py`, `test_live_judge_flow.py` | 오너 서명, 심사 환경 설정, MCP에서 견적·결제·발신 완료 |
| `tests/live/test_live_summary_view.py` | 서명된 의미 필드와 HTML 바이트 재현 |
| `tests/live/test_live_endorse.py` | 오너의 외부 금액 보증, 다른 금액 승인 거부, 키 유형 제한, 오너 CLI의 JSON 검사 |
| `tests/live/test_live_p01_p18.py` | 같은 IR의 해시·요약 재현(P01), 판정 추적(P18) |
| `tests/live/test_official_roots.py` | LIVE-P13의 S1~S3 10회 실행과 감사 체인 검증 |

속성 ID와 테스트 함수의 대응은 [범용 계획 경로](live-flow.md#p0-규칙과-테스트)에 있다.

## 지운 테스트

함수를 통째로 지운 것과, 같은 분기의 인자만 줄인 것을 모았다. 수집 수 기준으로 46개가 줄었다.

| 테스트 | 개수 | 이유 |
| --- | --- | --- |
| `test_sec_m3_p01_official_s2_still_revokes_observed_lineage` | 1 | 수집 목록에서만 뺐다. 함수는 `official_s2_still_revokes_observed_lineage`로 남겨 `MU-29`가 호출한다 |
| `test_official_demo_roots_without_server_secret`의 S2·S3 | 2 | 비밀 환경 경계는 S1 한 경로로 남겼고, S2·S3 루트는 공식 `/demo/run` 테스트가 고정한다 |
| `test_gateway_requires_sqlite_outside_official_demo`의 공백만 있는 경로 | 2 | 빈 문자열과 같은 `strip()` 분기이다. 미설정·빈 값·`:memory:`는 남겼다 |
| `test_lc_*_rejects_invalid_env`의 `yes`, `2`, `1 `, `on`, `False` | 10 | `'0'`/`'1'` 이외 값은 같은 파서 분기이다. `""`, `"true"`, `" 1"`만 남겼다 |
| `test_s2_p02_merge_label_is_join_of_selected_sections`의 나머지 절 조합 | 4 | N1을 읽은 세션에서는 고른 절과 관계없이 결과가 LOW다. 게이트웨이 경로의 `[C1, C2]` 한 경우를 남겼다 |
| `test_s2_p03_send_not_in_plan`의 병합 이후 경우 | 1 | 공식 S2 `s2.send_denied`가 병합 이후를 본다. 병합 전 marking `0x0002` 경우를 남겼다 |
| `test_mcp_s2_p03_message_send_not_in_plan`의 병합 이후 경우 | 1 | 위와 같고, 집행 경로만 MCP다 |
| `test_s3_p02_direct_browser_denied`의 `browser.click`, `browser.submit_form` | 2 | `browser.` 접두사는 `browser.open`과 같다 |
| `test_s3_p03_direct_aliases_denied_on_tool_path`의 `http.post`, `browser.click`, `browser.submit_form` | 3 | 남긴 별칭이 각 접두사(`http.`, `socket.`, `fetch.`, `net.`, `browser.`)와 거부 코드를 이미 본다 |
| `test_sec_s144_p03_low_session_selecting_high_sections_gets_low`의 `[C1]`, `[C2]` | 2 | `[C1, C2]`가 예전 「고른 절의 join」 규칙과 갈리는 대표 경우이다 |
| `test_sec_s144_p03_label_is_exact_join_of_read_sections` 인자 15개를 한 테스트의 루프로 합침 | 14 | 읽은 섹션 부분집합 전부는 그대로 검사하고, 수집 항목만 하나로 모았다 |
| `test_sec_s144_p03_merge_label_function` | 1 | `merge_preview` 검사가 같은 라벨 규칙을 이미 본다 |
| `test_sec_n2_p02_stdio_connection_token_unit`의 거부 경우 3개 | 3 | 실제 stdio 서브프로세스 거부가 같은 입력(없음, 표 경로, 없는 토큰)을 이미 본다 |

공식 `/demo/run` 테스트 안에 있던 README 문구 검사도 빼 두었다. 문서 문자열 검사이고, `scripts.record_demo`의 v3 출력 테스트가 그 경로를 본다.

## 남기며 ID를 붙인 테스트

속성 목록에 없거나 이름에 ID가 없던 테스트 가운데, 해당 행동을 이 테스트만 보는 것에는 ID를 붙이고 `security/properties.md`에 한 줄을 추가했다.

- `SEC-COMMIT-P01` — 커밋 예외 시 marking·capability 롤백
- `SEC-ISO-P02` — 공개 `/demo/run`이 공유 SQLite를 쓰지 않음
- `SEC-PLAN-P01` — 서명한 오너 또는 오케스트레이터만 계획 최초 적재
- `SEC-SQLITE-P01` — 공식 데모 밖의 파일 SQLite 필수
- `SEC-MCP-HEALTH-P01` — 인증 없는 MCP HTTP 상태 조회가 상태를 바꾸지 않음
- `SEC-MCP-AUTH-P01` — MCP HTTP 토큰 없는 요청을 401로 거부
- `SEC-S14-P02` — 서버 비밀 없는 공식 감사 루트
- `SEC-DEMO-FLOW-P01` — 데모 렌더 출력 바이트
- `SEC-CONTRACT-P03`–`P06` — IR·캘린더·승인 픽스처와 S2b 거부
- `CHK-IDEM`, `CHK-EGRESS`, `SEC-N5-P04`, `SEC-R35-P01`, `SEC-C1-P04`, `SEC-LC-P01`, `SEC-S16-P02` — 기존 ID를 이름·docstring에 명시

## 판단을 남기며 둔 테스트

- `SEC-S16-P01` 세 테스트. S1·S3 정상 경로와 겹치지만, 승인 해시 없음·보류 단계 집계·대기열 길이를 이 속성만 본다.
- `SEC-RET-P01` 현재 키가 차단 목록에 없다는 검사와 `SEC-RET-P02` 새 토큰 표 적재. 거부 검사의 양성 대조이며, 현재 키를 목록에 넣으면 거부 검사만으로는 바로 드러나지 않을 수 있다.
- `SEC-CONTRACT-P04` S1 캘린더 픽스처. 공식 S1 실행도 슬롯이 바뀌면 실패하지만, 바쁜 칸 마스크를 직접 고정하는 테스트는 이것이다.
- `SEC-DEMO-FLOW-P01` 터미널 렌더 바이트. 제출 영상·데모 스크립트가 이 출력에 의존한다.
- `S3-P05`의 수취인(`payee`) 변경. 거부 코드는 금액 변경과 같지만, 서명된 상수 필드가 다르다.
- `SEC-S144-P02`의 L2 세션·L3 섹션 경우. L1 세션 경우와 등급 경계가 다르다.
- SQLite 경로 빈 문자열, `DEMO_MODE` 빈 문자열, `GATEWAY_STDIO_TOKEN` 공백·앞뒤 공백 허용. 미설정과 다른 입력이다.
- `SEC-MCP-HEALTH-P01` 인증 없는 상태 조회. 경계는 얇지만, 조회가 상태를 바꾸지 않음을 보는 테스트는 이것이다.
- `S3-P07` 만료가 감사 일련번호를 따른다는 세 경우. `MU-17`이 같은 함수를 호출하므로 수집 대상에서도 유지했다.

## r10 LIVE 테스트 수집

`gateway/`에서 `.venv/bin/python -m pytest -o addopts="" --co -q tests/live`로 수집했다. 매개변수별 항목도 각각 셌다.

| 파일 | 수집 수 |
| --- | ---: |
| `tests/live/test_generic_path_p0.py` | 25 |
| `tests/live/test_live_endorse.py` | 56 |
| `tests/live/test_live_gateway.py` | 5 |
| `tests/live/test_live_judge_flow.py` | 3 |
| `tests/live/test_live_owner_flow.py` | 3 |
| `tests/live/test_live_p01_p18.py` | 11 |
| `tests/live/test_live_p21_memory.py` | 1 |
| `tests/live/test_live_review.py` | 36 |
| `tests/live/test_live_review2.py` | 54 |
| `tests/live/test_live_summary_view.py` | 113 |
| `tests/live/test_live_validator.py` | 13 |
| `tests/live/test_official_roots.py` | 3 |
| `tests/live/test_p19_isolation.py` | 3 |
| 합계 | 326 |

## r11 전체 테스트 수집

기준 커밋 대비 전체 수집 수를 627개에서 436개로 줄였다. 12개 매개변수 그리드를 각각 하나의 테스트 함수 안에서 반복 실행해 수집 항목 191개(30.5%)를 줄였다. 승인 HTML 이스케이프의 104개 조합, S1 탐지기 대조의 16개 사례, CLI JSON 파서의 20개 조합을 포함해 기존 입력과 단언을 모두 유지했다. 단독 변이 킬러와 속성·계약 검사, 공식 감사 루트 재현성 검사를 유지했다.

## r12 전체 테스트 수집

`integration/r12`(`e9d2e5e`) 기준 수집 수는 676개다. r11에서 합친 12개 그리드에, 감사 영속·외부 MCP의 그리드 3개(체인 변조 4종, 등록 메타데이터 7종, 외부 거부 영속 4종)를 더해 내부 루프로 합쳤다. 입력 사례와 단언은 유지했다. 수집 수는 473개다.
