보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/static/plaza_game_logic.js` | 공개 감사 행의 actor가 gateway이고 연출 from이 비어 있으면 단계 표 라벨의 비서 글자를 요청 주인으로 둔다. 단계 표의 나머지 문장, summary_ko, texts_seen은 연출 명령에 넣지 않는다. |
| `web/harness/static/plaza_game.js` | `#plaza-demo-caption`이 있으면 `demoCaption` 결과를 textContent로 넣는다. |
| `web/harness/static/plaza_game_demo.html` | 안내 문장에 `plaza-demo-caption`을 붙인다. 정적 기본 문장은 데모 JSON과 같은 세 주인·18단계다. JSON의 주인과 단계 목록은 그대로다. |
| `web/harness/tests/test_plaza_game_two_owners.py` | 시드 42, 주인 두 명. 19단계 공개 행 actor는 gateway이고 연출 from과 ✕ 대상은 owner-B다. |
| `web/harness/tests/test_plaza_game.py` | 3인 1–18단계 고정 시드 서명, 19단계 owner-B, 안내 문장, 개인 원문 부재. |
| `security/properties.md` | LIVE-P661 행. 기존 행의 문장과 시험 노드는 그대로다. |
| `handoff/ux-refs/after/q814-*.png` | 2인·3인 19단계. 1440×810·390×810, 다크·라이트. 1440 다크에 hero. |
| `handoff/q814-report.md` | 재현 명령, 측정, 화면 비교. |

`gateway/gateway`, `mesh/harness_plaza.py`, `mesh/harness_audit.py`는 고치지 않았다. 서버 판정과 공개 감사 행의 actor는 읽기만 한다.

## 기준

| 항목 | 값 |
| --- | --- |
| 작업 사본을 만든 `integration/r21` | `dba74ed9d3d694996c343c6ce6055492e0eeba97` |
| 보고서 작성 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` | `32b47d332e84c4bc8dfc3153c3dbdb70f6c5dd31` |
| 같은 브랜치의 앞선 커밋 | `9077bc51bd90f1e4e8e4d474680650bb76637d33`. 위 HEAD의 조상이다. |
| `f10a873` | `f10a87364a1d8675483d64fc48c9004e0a211f36`. `integration/r21`의 조상이다. |
| 작업 브랜치 | `q814-plaza-game-step19-target-fix` |
| 연출 커밋 | `88db1fc82363fec7897d4eef77059c707e4e3470` |
| 시험·속성 커밋 | `6614ac9d74a986ed129a7cfe4b4521642e1519c9` |
| 화면 커밋 | `e76354bda33129b6f0511c45e4c85456ac993522` |
| 보고서 본문 커밋 | `54e449c9c5511d8de7a515a335cf244b2172b2a9`. 이 줄은 그 SHA를 적는 뒤 커밋이다. |
| 동결 | 2026-12-09 |

## 재현

q811 작업 사본에서 19단계 기대가 strict xfail인 것을 먼저 실행했다.

```
cd /workspace/kakao-gateway/wt-q811
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_two_owners.py::test_live_p658_step19_deny_on_owner_b -q
```

종료 코드 0. `1 xfailed in 35.55s`.

같은 입력의 공개 기록은 다음과 같다. 2인 `hash8` `4c8e110a`, 3인 `hash8` `a7541534`. 둘 다 actor `gateway`, op `shared.commit`, decision `deny`, reason `not_owner`. 실행 결과 op는 `shared.revoke`, reason_code는 `not_owner`다. 단계 표 라벨은 `비서 B가 주인 A의 공용 항목 철회를 시도`다. 수정 전 연출은 from과 ✕ 대상이 비어 주인 B 머리 위에 ✕가 없었다. 배지 `✕ 거부`, 말풍선 `주인이 아니라 거부`, 사유 코드 `not_owner`는 그 상태에서도 보였다.

## 수정

`requesterFromStepTable`은 단계 표에서 해당 번호의 라벨이 `비서 A`, `비서 B`, `비서 C`로 시작할 때 그 글자를 owner-A, owner-B, owner-C로 읽는다. `eventsFromState`는 연출 from이 비어 있고 연결된 공개 행의 actor가 gateway일 때만 그 주인을 from에 넣는다. `scriptFor`의 거부 명령은 그 from을 ✕ 대상으로 쓴다. to는 비워 두어 이동 경로는 추가하지 않는다. 말풍선 문장은 사유 코드 `not_owner`의 한국어 `주인이 아니라 거부`다. 공개 행의 actor 값은 gateway로 남긴다.

`demoCaption`은 `ownersFromState`의 길이와 `state.steps`의 길이로 문장을 만든다. 1·2·3은 한 주인, 두 주인, 세 주인이다. 2인 재현의 단계 표 길이는 15이고 마지막 번호는 19다. 3인 재현의 단계 표 길이는 19다. `plaza_game.js`의 `update`가 데모 안내 요소에 그 문장을 넣는다. HTML에 적힌 기본 문장은 `세 주인의 합성 실행 · 18단계`이고, 데모 JSON은 주인 세 명과 18단계를 유지한다. LIVE-P647의 기대와 같다.

## 화면

Chromium은 `scripts/harness_browser_smoke.py`의 원격 디버깅 파이프다. 정적 디렉터리에서 `plaza_game_demo.html?freeze=`를 연 뒤 마운트가 끝난 다음 `window.PlazaGame.update`에 재현 상태를 넣었다. 테마는 캡처 전에 `html[data-theme]`와 `localStorage` 키 `kg-theme`를 맞췄다. `prefers-reduced-motion`은 reduce다. 데모 HTML은 `theme.js`를 로드하지 않는다. 토큰은 `plaza_game.css`의 `.pg-demo-theme`에 있고 규격 §2와 같다. 2인 말풍선 구간은 틱 434–453이라 freeze 444를 썼다. 3인 구간은 552–571이라 freeze 562를 썼다.

| 파일 | 크기 | 안내 | DOM |
| --- | --- | --- | --- |
| `q814-plaza-1440-dark-owners2-step19-hero.png` | 1440×810 | 두 주인의 합성 실행 · 15단계 | 배지 `✕ 거부`, `deny`, 말풍선 `주인이 아니라 거부`, `not_owner`, `19단계`, 아바타 2, 주인 B만 `✕`, scroll 1425 = client 1425, `kg-theme` dark |
| `q814-plaza-1440-light-owners2-step19.png` | 1440×810 | 두 주인의 합성 실행 · 15단계 | 위와 같은 판정·대상. `kg-theme` light. scroll 1425 = client 1425 |
| `q814-plaza-390-dark-owners2-step19.png` | 390×810 | 두 주인의 합성 실행 · 15단계 | 위와 같은 판정·대상. scroll 390 = client 390 |
| `q814-plaza-390-light-owners2-step19.png` | 390×810 | 두 주인의 합성 실행 · 15단계 | 위와 같은 판정·대상. scroll 390 = client 390 |
| `q814-plaza-1440-dark-owners3-step19-hero.png` | 1440×810 | 세 주인의 합성 실행 · 19단계 | 배지 `✕ 거부`, `deny`, 말풍선 `주인이 아니라 거부`, `not_owner`, `19단계`, 아바타 3, 주인 B만 `✕`, scroll 1425 = client 1425, `kg-theme` dark |
| `q814-plaza-1440-light-owners3-step19.png` | 1440×810 | 세 주인의 합성 실행 · 19단계 | 위와 같은 판정·대상. `kg-theme` light. scroll 1425 = client 1425 |
| `q814-plaza-390-dark-owners3-step19.png` | 390×810 | 세 주인의 합성 실행 · 19단계 | 위와 같은 판정·대상. scroll 390 = client 390 |
| `q814-plaza-390-light-owners3-step19.png` | 390×810 | 세 주인의 합성 실행 · 19단계 | 위와 같은 판정·대상. scroll 390 = client 390 |

직접 연 이미지는 1440 다크 2인·3인, 1440 라이트 3인, 390 다크 2인이다. 2인 화면의 게시판은 3건, 3인 화면의 게시판은 4건이다. 1440 캡처에는 세로 스크롤바가 있고 가로 넘침은 없다. 390 캡처의 clientWidth는 390이다.

## 레퍼런스 비교

열어 본 파일은 `handoff/ux-refs/omp/omp-tui-run.png`, `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`, `handoff/ux-refs/current/plaza-mesh-split-step5-1440.png`다. 배지 글자는 규격 §3의 `✕ 거부`와 같다.

| 레퍼런스 | 같은 점 | 다른 점 |
| --- | --- | --- |
| OMP `omp-tui-run.png` | 어두운 바탕, 카드 테두리, 하단 상태 글자, 모노스페이스에 가까운 보조 정보 | OMP는 도구 출력 프레임과 모델·경로·비용 막대다. 이 화면은 격자 지도, 아바타, 말풍선이다. |
| ChatGPT 계열 `assistant-ui-chatgpt-clone-light.png` | 라이트 배경, 가운데 정렬, 둥근 말풍선, 본문과 보조 글자의 대비 | 환영 문구와 하단 입력창이 있다. 이 화면은 입력창 없이 광장 카드만 둔다. |
| 개편 전 `plaza-mesh-split-step5-1440.png` | 주인 표기, 허용·거부 구분, 공용에 올라간 건수 | 메모리 지도는 노드 상자와 단계 목록이다. 이 화면은 아바타와 중앙 게시판이다. |

## UI 문제 목록

| 번호 | 확인 |
| --- | --- |
| 6 | 안내 문장이 상태의 주인 수와 단계 표 길이를 따른다. 2인은 `두 주인의 합성 실행 · 15단계`, 3인은 `세 주인의 합성 실행 · 19단계`다. 이름표는 주인 A, 주인 B이고 3인에는 주인 C가 있다. 데모 JSON은 세 주인과 18단계를 유지한다. |
| 2 | 이 화면의 19단계 배지는 `✕ 거부`이고 `data-status`는 `deny`다. 하네스 단계 목록의 done 표기는 수정 범위 밖이다. |
| 3 | 배지 글자는 `✕ 거부`다. 한국어 문장 `주인이 아니라 거부`와 사유 코드 `not_owner`가 함께 보인다. |
| 4 | 중앙 게시판에 건수가 보인다. 연 2인 화면은 3건, 연 3인 화면은 4건이다. |
| 1, 5, 7, 8, 9–13 | 수정 범위 밖이다. |

## 검증

| 명령 | 결과 |
| --- | --- |
| q811 xfail 재현. 위 명령 | 종료 코드 0. `1 xfailed in 35.55s` |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game.py web/harness/tests/test_plaza_game_two_owners.py web/harness/tests/test_plaza_game_polish.py -q -n 4` | 종료 코드 0. `10 passed, 1 xfailed in 17.42s`. xfail은 `test_live_p650_step_19_public_actor`다. 공개 행 actor가 gateway인 기대는 유지한다. |
| 같은 파이썬으로 `gateway/tests/test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_report_headers.py` `test_properties_test_paths.py` `test_properties_nodes_exist.py` `test_properties_table_format.py` `test_docs_whitespace.py` `test_ui_spec_check.py` `test_ui_xss_lint.py`와 위 광장 시험 세 파일 `-q -n 4` | 종료 코드 0. 진행 표시 143개 통과, 1개 xfail. |
| 보고서 본문을 쓴 뒤 `gateway/tests/test_report_headers.py` `test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `-q` | 종료 코드 0. 진행 표시 119개 통과. |
| `GATE_VENV=/home/box/gate-venv-t bash scripts/ci_gate.sh --only pytest` | 종료 코드 0. `pytest PASS`, `1791 passed, 0 failed, 1 skipped, 0 errors`, 176초. pytest 로그는 `1791 passed, 1 skipped, 35 xfailed in 174.62s`. `OVERALL: PASS`. mutants 단계는 SKIP이다. 이 단계는 `gateway`의 `testpaths`만 수집한다. |
| 변이 검사 | `gateway/gateway` 변경이 없다. 필요 없다. `run_mutants.py`와 `ci_mutants_sharded.py`는 실행하지 않았다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3`이다. |

M1 18단계 감사 루트, 공식 S1–S3 핀, 기존 시험 기대값은 바꾸지 않았다. 3인 연출의 1–18단계 발신 주인, 동작, 종류, 사유, 거부 대상은 LIVE-P661 시험에 고정해 두었고 그 시험이 통과했다. 19단계 from과 ✕ 대상만 owner-B로 바뀌었다. 같은 입력의 연출 명령 JSON은 두 번 같다. 2인 파일의 같은 시드 감사 루트 시험은 하나이고, 3인 쪽의 기존 LIVE-P637 시험은 그대로다.

공개 감사 행의 actor는 gateway로 남는다. LIVE-P650의 `test_live_p650_step_19_public_actor`는 strict xfail이다. 계약 모듈에서 새로 재현한 결함은 없다.
