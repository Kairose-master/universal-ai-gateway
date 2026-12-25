# 범용 AI 게이트웨이 — 4차 확인: 히스토리 교체 뒤 (review-4)

- 확인 시각: 2026-12-01 22:58–23:15 KST
- **기준: GitHub `Kairose-master/kakao-ai-gateway` main `65ce07586b97cb096ca89698e30f8424e6c5ee31`.** 인용은 `파일:줄 @65ce075`이고, 경로는 저장소 루트 기준이다.
- **방법:**
  - GitHub API(읽기 전용) 조회.
  - `git ls-remote`.
  - `git clone --mirror`. `refs/pull/*`를 포함해 광고된 모든 ref를 받았다.
  - 옛 SHA 직접 fetch: 내 임시 bare 저장소로만 받았고 원격은 바꾸지 않았다.
- 원격에는 어떤 쓰기도 하지 않았다(push·브랜치·PR 조작 없음).
- 작업 파일은 `/tmp/gw-review6/`에 있다. 옛 개인키가 들어 있던 임시 fetch 사본(`old.git`)은 스캔 직후 지웠다.
- 비밀값은 적지 않는다. 건수·파일·커밋만 기록한다. `old-git.tar`는 열지 않았다.
- **로컬과 원격:**
  - 로컬 `/workspace/kakao-gateway/gateway` HEAD는 `원본 저장소 SHA (gateway, commit): 228d54e`(트리 `원본 저장소 SHA (gateway, tree): 34b16e5`)이다.
  - 원격 main의 `gateway/` 트리 `ce04764`과 다르다. 로컬이 앞서 있다.
  - 이 문서는 원격 main을 기준으로 한다.

## 1. 개발총괄 주장 대조

| 주장 | 확인 결과 | 일치 |
| --- | --- | --- |
| main = 루트 `53f3b9d` + 미디어 `65ce075` | main tip `65ce075`, 부모 `53f3b9d`. `53f3b9d`는 부모가 없다(`git cat-file`). main 커밋은 2개 | ✔ |
| 비공개 유지 | 익명 `github.com`·`api.github.com` 모두 404 | ✔ |
| `lua` 브랜치 삭제 | 브랜치는 `main` 하나, 태그 0개 | ✔ |
| 광고된 ref | `HEAD`, `refs/heads/main`(65ce075), `refs/pull/1/head`(`2334992`) 3개. `refs/pull/1/merge`는 없다 | — |
| 옛 커밋 5개가 **PR #1 ref 때문에** 아직 접근 가능 | **부분 불일치.** 5개 모두 API(`get_commit`)로 조회되고, `git fetch <full SHA>`로도 받아진다. 그러나 `refs/pull/1/head`·main 어디에서도 **도달할 수 없다**(mirror에 객체 없음). PR #1 head(26커밋, 루트 `a08c375`)는 옛 초기 히스토리에서 갈라진 문서·배포 브랜치다. 옛 키 커밋들은 그 뒤에 main에 쌓였다. 따라서 PR #1 ref와 무관하게 **참조되지 않은 객체로 남아 있는 상태**이고, PR ref를 지워도 사라지지 않는다 | ✘(원인) |

- **옛 SHA별 상태:**

| SHA | API 조회 | 광고된 ref로 도달 | 내용(파일명만) |
| --- | --- | --- | --- |
| `2b559be` | 가능 | 없음 | `gateway/fixtures/keys/owner-{A,B,C}.json` 추가 |
| `eac79cb` | 가능 | 없음 | `gateway/fixtures/keys/{demo-approver,orchestrator}.json` 추가 |
| `2ea78a2` | 가능 | 없음 | 키 4개 파일 수정(개인키 제거) |
| `c0cb2a7` | 가능 | 없음 | 키 1개 파일 수정(개인키 제거) |
| `429680b` | 가능 | 없음 | `gateway/gateway/types.py`(옛 토큰) |

- **옛 main tip을 SHA로 fetch:** 옛 main tip `0c4a06b`를 SHA로 받으면 **옛 main 전체 99커밋**이 그대로 내려온다. 위 5개는 모두 그 조상이다. 원격 쓰기 권한 없이, 읽기 권한만으로 옛 히스토리 전체를 복원할 수 있다는 뜻이다.
- **SHA가 이미 알려져 있다:** 새 main 안의 문서가 옛 SHA를 직접 적고 있다.
  - `security/history-replacement.md:21 @65ce075`
  - `gateway/docs/reviews/review-3.md @65ce075`
  - 저장소 접근 권한이 있는 사람이면 SHA를 따로 알아낼 필요가 없다.
- **`refs/pull/1/head`(`2334992`)에 남은 내용(아래 §2 수치):** 옛 연결 토큰 4개가 `qa/video-storyboard.md:138`에 있다(커밋 `2b2d7d9`, PR 브랜치 전용, main에는 없음).

## 2. R3b-1 수정 검증 — `gateway/.gitleaks.toml @65ce075`

- **설정 확인:**
  - `[extend] useDefault = true`가 있다(`:3-4`). 기본 규칙 상속 ✔.
  - 키 규칙은 `(?i)private_key_hex["']?\s*[:=]\s*["'][0-9a-f]{64}["']`(`:9`)로 대소문자와 JSON·Python 형식을 잡는다 ✔.
  - 토큰 규칙은 `tok_(?:[A-Za-z0-9_]{12,}|TEST_CANARY\b)`(`:15`)로 카나리 길이도 포함한다 ✔.
  - 옛 토큰 정규식 allowlist는 **제거됐다** ✔.
  - 남은 예외는 값과 경로가 **둘 다** 맞아야 하는 2개뿐이다(`condition = "AND"`). 공개 카나리 1개(지정 경로 4묶음)와 합성 retired 테스트 값(1개 테스트 파일)이다(`:18-33`).
  - 전역 allowlist는 캐시·venv 경로만 있다(`:35-42`) ✔.
- **합성 샘플(랜덤 값) 결과:**
  - JSON(들여쓰기·압축·대문자), Python 상수(`PRIVATE_KEY_HEX = '…'`, `private_key_hex = "…"` 대문자): 모두 검출.
  - `tok_` 토큰 5개와 지정 경로 밖의 카나리: 검출.
  - PEM 개인키(`private-key`), GitHub PAT(`github-pat`): 기본 규칙으로 검출.
  - 미검출은 이름 없는 `bytes.fromhex('…')` 1건이다. 규칙 범위 밖이고 낮음.

| 대상(`gitleaks git`, 새 설정) | 결과 |
| --- | --- |
| **양성 대조: 옛 main 99커밋**(SHA로 fetch) | 35건. 키 규칙 **5건 = 고유 개인키 5개**(`2b559be` owner-A/B/C, `eac79cb` demo-approver/orchestrator). 유도한 공개키 5/5가 retired 목록과 일치. 토큰 규칙 30건, 고유 8개 중 **retired 해시 일치 4개**, 나머지 4개는 합성 값(`tok_synthetic_`)·테스트 값(`tok_test_`) |
| 같은 대상, 규칙 allowlist 제거 | 52건, 고유 토큰 11개 중 **retired 일치 5개(카나리 포함)** → 키 5·토큰 5 모두 탐지 가능 ✔ |
| **새 main 전체 히스토리**(`refs/heads/main`, 2커밋) | **0건** ✔ |
| **mirror 전체**(`--all`: main + `refs/pull/1/head`) | **4건**, 모두 `gateway-connection-token`. `qa/video-storyboard.md:138` @`2b2d7d9`(PR #1 head에서만 도달). 고유 4개 모두 retired 토큰 해시와 일치, 현재 운영 토큰 일치 0 |
| `refs/pull/1/head`만 | 위와 같은 4건 |
| 새 main 작업 트리 236개 파일(+ IR deck pptx 압축 해제) 값 대조 | 현재 운영 토큰·서명키·서버 비밀 **0건**, `private_key_hex`+64hex 0건. retired 해시와 일치하는 문자열 12개 파일 = 모두 공개 마스킹 카나리(설계상, allowlist 대상) |

- 판정: **R3b-1 해결.** 새 설정은 옛 키 5개와 옛 토큰 5개를 모두 잡고, 새 main은 0건이다.

## 3. 낮음 항목

| 항목 | 결과 | 판정 |
| --- | --- | --- |
| R3b-2 conftest 운영 토큰표 차단 | 이제 `resolve()`로 판정한다(`gateway/tests/conftest.py:33-53 @65ce075`). 정확한 경로, `keys/../tokens.json`, `/tmp` 심볼릭 링크는 모두 **합성표로 대체**된다(재시도 확인). 다만 운영 표를 **다른 곳에 복사한 파일**과 **인라인 JSON**(런타임 `gateway/gateway/types.py:30`이 허용)은 그대로 운영 토큰으로 테스트가 돈다 | 부분(낮음) — 환경 변수와 무관하게 항상 합성표를 쓰기를 권고 |
| R3b-3 새 retired 토큰 해시 고정 | `gateway/tests/test_retired_and_official_keys.py:20-25`가 교체분 해시 4개를 포함 검사로 고정한다. `retired.py`는 0c4a06b와 바이트 동일(토큰 9, 공개키 5) | 해결 |
| R3b-4 `/tmp` 임시 키 정리 | 임시 루트를 `pytest_sessionfinish`에서 지운다(`conftest.py:93-96`). 격리 실행 뒤 `.signing-keys`·`private_key_hex` 파일 0개. 남는 것은 pytest 기본 `tmp_path`(최근 3회 보존)의 테스트별 합성 토큰표·SQLite뿐이다 | 해결 |
| R3b-5 DEMO 레지스트리가 Gateway의 `fixtures/keys`를 신뢰 | 그대로다(`gateway/gateway/enforce.py:167-168`). 공식 데모는 `use_env=False`로 환경 변수 키를 막도록 좁혔다. 운영 경로는 `fixtures` 인자를 넘기지 않는다 | 미변경(낮음, 실해 없음) |
| 테스트 | 격리 환경(비밀 디렉터리·`/home/box` 숨김, `/tmp` 격리, `env -i`)에서 junit 기준 **319 tests / 0 failures** | — |

## 4. 남은 위험

| ID | 등급 | 내용 |
| --- | --- | --- |
| R4-1 | **비공개 유지 시 낮음 / 공개·외부 공유 시 중간** | 옛 키 커밋을 포함한 옛 main 히스토리 99커밋이 SHA로 계속 조회·fetch된다. 원인은 PR ref가 아니라 참조되지 않은 객체다. 새 main 문서가 그 SHA를 적고 있다. 노출되는 것은 **옛** 개인키 5개와 **옛** 토큰 5개다. 개인키 5개는 현재 서명키와 0/5 일치(교체됨)하고, 공개키 5/5가 retired 목록에 있어 현재 코드는 레지스트리·검증·환경 변수 경로에서 모두 거부한다. 토큰 5개도 현재 운영 토큰과 0 일치하고 retired 목록에 있어 기동이 거부된다. 그래서 **현재 시스템에 쓸 수 있는 비밀은 없다.** 남는 위험은 두 가지다. 첫째, 그 옛 커밋의 코드를 받아 돌리면 옛 키로 "유효한" 서명을 만들 수 있다(데모 위조·혼동). 둘째, 저장소를 공개하거나 심사위원을 협업자로 넣으면 "개인키가 커밋된 이력"이 그대로 보인다(평판·심사 인상) |
| R4-2 | 낮음 | `refs/pull/1/head`에 옛 토큰 4개(`qa/video-storyboard.md:138` @`2b2d7d9`). 모두 retired이고 현재 토큰이 아니다. 닫힌 PR의 ref는 사용자가 지울 수 없다 |
| R4-3 | 낮음 | conftest가 복사본·인라인 JSON 운영 토큰표는 막지 못한다(§3) |
| R4-4 | 낮음 | DEMO 레지스트리의 픽스처 디렉터리 신뢰(§3, 미변경) |

## 5. 권고(제출 저장소 main 쓰기 금지 기간을 고려한 순서)

1. **12/11 15:00 전에는 main을 그대로 둔다.** 저장소를 비공개로 유지하고, 협업자 추가나 공개 전환을 하지 않으면 R4-1은 낮음에 머문다.
2. **심사위원에게 저장소를 공유하거나 공개해야 한다면, 그 전에 다음 중 하나를 사용자가 결정한다.**
   - (a) 새 저장소를 만들고 `65ce075` 트리를 부모 없는 커밋 하나로 올린다. PR·옛 객체가 없는 가장 깨끗한 방법이다. 제출 링크가 바뀐다.
   - (b) GitHub Support에 참조되지 않은 객체 정리와 PR #1 ref 제거를 요청한다(사용자는 요청하지 않기로 함).
   - (c) 위험을 받아들이고 `security/history-replacement.md`에 "옛 객체가 SHA로 조회 가능하며, 키·토큰은 모두 교체·차단됨"을 명시한다.
   - PR ref를 지워도 R4-1은 해결되지 않는다(§1).
3. 다음 쓰기가 허용되면 문서의 옛 SHA 인용(`security/history-replacement.md:21`, `review-3.md:159-161` 등)을 SHA 없는 서술로 바꾸는 것도 고려한다. 기록에서 원인 서술("PR #1 때문")은 이 문서 §1에 맞게 고친다.
4. R4-3: 테스트는 환경 변수와 상관없이 항상 합성 토큰표를 쓰게 한다.
