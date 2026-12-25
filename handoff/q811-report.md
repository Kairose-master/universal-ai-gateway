보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/tests/test_plaza_game_two_owners.py` | 실제 `RunStore`·`handle`로 시드 42 주인 두 명을 두 번 실행한다. 감사 요약·체인·기존 `owners2` 핀, 연출의 아바타 2개, 주인 C 부재, 말풍선·게시·거부 표시를 본다. 19단계 아바타 표시만 `strict` xfail이다. |
| `security/properties.md` | `LIVE-P658` 정의와 시험 노드 세 개. 기존 행의 문구는 그대로다. |
| `handoff/ux-refs/after/q811-plaza-game-*.png` | 2인 상태를 `plaza_game_demo.html`에 넣어 1440×810·390×810, 다크·라이트, 확인 대기·게시·거부·19단계를 찍었다. |
| `handoff/q811-report.md` | 재현 명령, 화면 비교, 고치지 않은 결함. |

제품 코드 `gateway/gateway`, `mesh/harness_plaza.py`, `web/harness/static/plaza_game*.js`는 고치지 않았다. 보안 판정 값과 기존 핀은 유지한다.

## 기준

| 항목 | 값 |
| --- | --- |
| 작업 시작 `integration/r21` | `711246797726f0bf910ad8354354ee2b4148900d` |
| `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` | `0fc23f7a3ca68a53e697d6a6f4378d7b7c92e092` |
| `f10a873` | `f10a87364a1d8675483d64fc48c9004e0a211f36`. `integration/r21`의 조상이다. |
| 작업 브랜치 | `q811-plaza-game-two-owners-check` |
| 시험·화면 커밋 | `3608daee4f3278515c20267fdb11d506444da469` |
| 보고서 커밋 | `f18af003db5728f5a51c359b0a1e08a31b2a3839` |

## 점검 결과

시드 42, `RunStore(..., owners=2)`, `run_id` `m9-2owner`. 단계 7·8·9·12는 없고 1–6, 10, 11, 13–19가 있다. 공개 상태·감사 행·연출 명령에서 `주인 C`, `owner-C`, `assistant-C`, `private-C`는 0건이다.

| 항목 | 관측 |
| --- | --- |
| 아바타 | `ownersFromState`가 `owner-A`, `owner-B`. DOM `.pg-avatar` 2개. 이름표 `주인 A`, `주인 B`. 자리는 (72,252), (288,252). |
| 말풍선 | 확인 대기 `주인 확인을 기다림`, 게시 `내 관심사를 공용에 올릴게요`, 15단계 `주인 서명이 없어 거부`. |
| 중앙 게시판 | 라벨 `공용 게시판`. 허용 게시 연출 3건(단계 3·6·13). 거부 틱에서 건수 `3건`. |
| 거부 | 15·17·18단계는 주인 A에 `✕`와 배지 `✕ 거부`. 15단계 사유 코드 `missing_owner_signature`. 다른 주인 확인은 `not_your_confirmation`이고 주인 B에 `✕`. |
| 감사 | 두 실행의 요약이 같다. `ok` true, `links` 13, `rows` 43. 노드 앞부분은 gateway `sha256:0670220c6`, private-A `sha256:98a38bf42`, private-B `sha256:fe13c2265`, shared `sha256:4c8e110a1`. `pin`은 `{"owners": 2, "matches": true}`. |
| 고정 시드 | 연출 시드 `20261204`. 같은 입력의 명령 JSON은 두 번 같다. 두 실행의 내보내기 바이트가 같다. |

## 고치지 않은 결함

19단계 `shared.revoke` / `deny` / `not_owner`의 공개 감사 행 `hash8` `4c8e110a`는 `actor`가 `gateway`이고 `op`가 `shared.commit`이다. 연출의 `from`과 `✕` 대상은 null이다. 배지 `✕ 거부`, 말풍선 `주인이 아니라 거부`, 사유 코드 `not_owner`는 보이고, 말풍선은 게시판 위에 뜬다. 주인 B 머리 위 `✕`는 없다. 3인 기준의 같은 감사 기록 한계이며 이 브리프에서 모듈을 고치지 않는다.

재현:

```
cd /workspace/kakao-gateway/wt-q811
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_two_owners.py::test_live_p658_step19_deny_on_owner_b -q
```

기대는 `xfailed`(strict)이다. 시험은 `from`과 거부 대상을 `owner-B`로 요구한다.

`plaza_game_demo.html`의 안내 문장은 상태와 무관하게 `세 주인의 합성 실행 · 18단계`다. 2인 상태에서도 그 문장이 남는다. `LIVE-P647`이 데모 JSON의 주인을 세 명으로 고정하므로 데모 파일은 수정 범위 밖이다. 지도 SVG는 남쪽 길과 나무 네 그루를 그대로 그린다. 세 번째 아바타는 없다.

## 화면

Chromium은 `scripts/harness_browser_smoke.py`의 원격 디버깅 파이프와 같은 방식이다. 정적 디렉터리에서 `plaza_game_demo.html?freeze=`를 연 뒤 `window.PlazaGame.update`에 2인 상태를 넣었다. 테마는 캡처 전에 `html[data-theme]`와 `localStorage` 키 `kg-theme`를 맞췄다. `prefers-reduced-motion`은 reduce다. 데모 HTML의 스크립트 목록에 `theme.js`가 없다. 토큰은 `plaza_game.css`의 `.pg-demo-theme`에 있고 규격 §2 값과 같다.

| 장면 | freeze | 1440 다크 | 확인한 DOM |
| --- | --- | --- | --- |
| 확인 대기 | 8 | `q811-plaza-game-1440-dark.png` | 아바타 2, 이름표 주인 A·B, 말풍선 `주인 확인을 기다림`, 배지 `⏳ 확인 대기`, `waiting_confirm`, 게시판 `0건`, 주인 A 아이콘 `⏳` |
| 게시 | 140 | `q811-plaza-game-1440-dark-publish.png` | 배지 `✓ 허용`, 말풍선 `내 관심사를 공용에 올릴게요`, 게시판 `1건` |
| 서명 누락 거부 | 355 | `q811-plaza-game-1440-dark-deny.png`, 대표 `q811-plaza-game-1440-dark-hero.png` | 배지 `✕ 거부`, 말풍선 `주인 서명이 없어 거부`, `missing_owner_signature`, 게시판 `3건`, 주인 A 아이콘 `✕` |
| 19단계 | 440 | `q811-plaza-game-1440-dark-step19.png` | 배지 `✕ 거부`, 말풍선 `주인이 아니라 거부`, `not_owner`, 아바타 `✕` 0개 |

같은 세 장면의 1440 라이트, 390 다크, 390 라이트가 `q811-plaza-game-*-light.png`, `q811-plaza-game-390-*.png`에 있다. 모두 1440×810 또는 390×810이다. 본문 텍스트에 `주인 C`와 `owner-C`는 없다.

## 레퍼런스 비교

열어 본 파일: `handoff/ux-refs/omp/omp-tui-run.png`, `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`, `handoff/ux-refs/current/plaza-mesh-split-step5-1440.png`. 규격 §2 토큰과 §3 배지 어휘를 화면 CSS·배지 글자와 맞춰 보았다.

| 레퍼런스 | 같은 점 | 다른 점 |
| --- | --- | --- |
| OMP `omp-tui-run.png` | 어두운 바탕, 카드 테두리, 하단의 상태 글자, 모노스페이스 사유 코드 | OMP는 도구 출력 프레임과 모델·경로·비용 막대다. 이 화면은 격자 지도, 아바타, 말풍선이다. |
| ChatGPT 계열 `assistant-ui-chatgpt-clone-light.png` | 라이트 배경, 가운데 정렬, 둥근 말풍선, 본문과 보조 글자의 대비 | 환영 문구와 하단 입력창이 있다. 이 화면은 입력창 없이 광장 카드만 둔다. |
| 개편 전 `plaza-mesh-split-step5-1440.png` | 주인 표기, 허용·거부·확인 대기, 공용에 올라간 건수 | 메모리 지도는 노드 상자와 단계 목록이다. 이 화면은 아바타 두 명과 중앙 게시판이다. |

## UI 문제 목록

수정 범위가 시험·스크린샷·속성·보고서라 3인 기준 화면 파일은 고치지 않았다. 2인 광장 연출에서 확인한 몫만 적는다.

| 번호 | 확인 |
| --- | --- |
| 2 | 15단계 배지는 `✕ 거부`이고 `data-status`는 `deny`다. |
| 3 | 배지는 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`다. 사유 코드와 한국어 문장이 함께 보인다. |
| 4 | 중앙 게시판에 건수가 보인다. 게시 원문 문장은 말풍선에 넣지 않는다. 2인 허용 게시는 3건이다. |
| 6 | 이름표와 대기 줄은 `주인 A`, `주인 B`다. 데모 안내 문장만 세 주인·18단계로 남아 있다. |
| 1, 5, 7, 8, 9–13 | 이 브리프의 파일 밖이다. 변경하지 않았다. |

## 검증

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_two_owners.py -q -n 4` | 종료 코드 0. `2 passed, 1 xfailed in 19.73s` |
| 같은 파이썬으로 `gateway/tests/test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_report_headers.py` `-q -n 4` | 종료 코드 0. junitxml 119 tests, failures 0, errors 0, skipped 0 |
| `GATE_VENV=/home/box/gate-venv-t bash scripts/ci_gate.sh --only pytest` | 종료 코드 0. `pytest PASS`, `1787 passed, 0 failed, 1 skipped, 0 errors`, 175초. pytest 로그는 `1787 passed, 1 skipped, 34 xfailed in 174.16s`. `OVERALL: PASS`. 이 단계는 `gateway`의 `testpaths`만 수집한다. |
| 변이 검사 | `gateway/gateway` 변경이 없다. 필요 없다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3`이다. 이 브리프에서 `run_mutants.py`와 `ci_mutants_sharded.py`는 돌리지 않았다. |

M1 18단계 감사 루트, 공식 S1–S3 핀, 기존 시험 기대값은 바꾸지 않았다. 새 시험이 읽는 `owners2` 핀은 기존 값과 일치했다.
