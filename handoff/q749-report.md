보안 감사 대상

# q749 하네스 광장 심사위원 안내 모드 보고서

## 변경 파일

| 파일 | 내용 | 커밋 |
| --- | --- | --- |
| `web/harness/static/guide.js` | 새 파일. 순수 함수 `nextAction(state)`, 안내 띠 그리기 `renderBand`, 화면 연결 `start` | 0c33e3e |
| `web/harness/static/guide.css` | 새 파일. 안내 띠, "다음" 글자 배지, 밝은·어두운 화면 색, 초점, 움직임 줄이기, 강제 색 | 0c33e3e |
| `web/harness/tests/test_guide.py` | 새 파일. LIVE-P597 시험 여섯 개와 결함 표시 xfail 두 개 | 3001513 |
| `security/properties.md` | `LIVE-P597` 정의와 시험 노드 여덟 개 | 3001513 |
| `handoff/q749-report.md` | 이 보고서 | cd39ce3, 마지막 커밋 |
| `web/harness/static/index.html` | **커밋하지 않았다.** 아래 "중단 사항" 참고 | 없음 |

`harness.js`, `harness.css`, `api.py`, `mesh/*`, `gateway/gateway`는 고치지 않았다.

## 중단 사항: index.html 불러오기 두 줄

index.html에 두 줄을 넣으면 기존 시험 `web/harness/tests/test_ui.py::test_live_p576_no_external_calls`가 실패한다. 이 시험은 index.html의 `href`·`src` 목록이 정확히 `["/plaza/static/harness.css", "/plaza/static/harness.js"]`이기를 요구한다(`test_ui.py:666`). 브리프는 기존 시험의 기대값을 바꾸지 말고, 바뀌면 중단하고 이유를 적으라고 한다. 그래서 두 줄은 커밋하지 않았다. 이 때문에 수용 기준의 "index.html의 불러오기 줄"은 충족되지 않았다.

재현(작업 사본에서 두 줄을 넣고 돌린 결과):

```
$ git apply /tmp/q749-index.patch   # 아래 패치
$ /home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4
FAILED web/harness/tests/test_ui.py::test_live_p576_no_external_calls - AssertionError:
  assert ['/plaza/stat...tic/guide.js'] == ['/plaza/stat...c/harness.js']
1 failed, 23 passed
$ git checkout web/harness/static/index.html
```

결정이 필요한 패치(통합 담당이나 q735/LIVE-P576 소유자가 `test_ui.py:666`의 목록에 guide 두 경로를 더하는 결정을 함께 해야 한다):

```diff
--- a/web/harness/static/index.html
+++ b/web/harness/static/index.html
@@ -5,6 +5,7 @@
   <meta name="viewport" content="width=device-width, initial-scale=1">
   <title>하네스 광장</title>
   <link rel="stylesheet" href="/plaza/static/harness.css">
+  <link rel="stylesheet" href="/plaza/static/guide.css">
 </head>
 <body>
   <main id="harness">
@@ -106,5 +107,6 @@
     </section>
   </main>
   <script src="/plaza/static/harness.js" defer></script>
+  <script src="/plaza/static/guide.js" defer></script>
 </body>
 </html>
```

함께 바꿀 시험 줄(이 브리프에서는 바꾸지 않았다): `test_ui.py:666`의 기대 목록을 `["/plaza/static/harness.css", "/plaza/static/guide.css", "/plaza/static/harness.js", "/plaza/static/guide.js"]`로 바꾼다.

따옴표를 홑따옴표로 바꾸어 `test_ui.py`의 정규식을 피하는 방법은 시험의 의도(화면이 읽는 자원 목록 고정)를 우회하므로 쓰지 않았다. CSP가 `default-src 'self'`이므로 인라인 스크립트로 불러오는 방법도 없다.

## 감사자가 봐야 할 지점

1. `guide.js`의 네트워크 호출은 `fetch(STATE_PATH, { method: "GET" })` 한 곳이고 `STATE_PATH`는 `"/plaza/api/state"`다. POST 경로 문자열이 파일에 없다(`test_live_p597_no_storage_no_external`).
2. 안내는 버튼을 누르지 않는다. `.click(`, `dispatchEvent`, `submit(`가 0건이다. 강조는 대상 요소에 `data-guide-next="true"`와 `aria-describedby="guide-message"`(기존 값이 없을 때만)를 붙이고 다시 그릴 때 떼는 것뿐이다. `disabled`, `data-enabled`, 이벤트 처리기는 건드리지 않는다.
3. 판정은 계산하지 않는다. 거부 단계 번호 `REJECT_STEPS = [15, 17, 18]`은 문구 선택에만 쓰고, 문구는 감사 표의 decision·reason 칸에서 서버 판정을 읽으라고 안내한다. 시험이 이 목록을 `mesh/scenarios/m9_plaza.py` STEPS의 기대 판정 deny 단계와 대조한다.
4. 끈 상태는 `start()` 안의 지역 변수 `enabled`에만 둔다. `localStorage`, `sessionStorage`, `indexedDB`, `cookie`, `caches`가 0건이다. 새로 고치면 다시 켜진다.
5. 안내 띠는 `main#harness` 밖(`#guide-root`, main 바로 앞)에 그린다. `harness.js`의 `paint()`가 `main.innerHTML`을 바꾸어도 띠가 지워지지 않는다. `MutationObserver(main, {childList: true})`로 다시 그림을 알아채 상태를 다시 읽는다. 속성 변경은 관찰하지 않으므로 강조 표시가 다시 관찰을 부르는 고리는 없다.
6. 상태 읽기 응답은 순번(`ticket`)으로 마지막 요청의 응답만 반영한다. `harness.js`가 busy 상태로 한 번, 끝난 뒤 한 번 그리므로 늦게 보낸 읽기가 최종 상태를 반영한다.
7. 안내 띠 문구는 `esc()`로 이스케이프한다. 문구에 상태 JSON의 문자열(label 등)을 넣지 않고 단계 번호(정수 검사 통과)와 주인 글자(허용 목록 검사 통과)만 넣는다.

## 1. 화면 상태와 다음 버튼 규칙

읽은 파일: `web/harness/static/index.html`, `harness.js`(`renderHarness`, `renderHeader`·`renderOwners`·`renderSteps`·`renderConfirms`·`renderAudit`, 활성 규칙 `attachEnabled`·`advanceEnabled`·`confirmEnabled`, 호출 경로 `onClick → doAttach/doAdvance/doConfirm/doReset → callRoute → paint`), `harness.css`, `mesh/harness_plaza.py`(`state()`, `_CONFIRMERS`), 설계 메모 §6.

규칙은 위에서 아래로 처음 맞는 행을 쓴다. "꽂힘"은 `attached[owner].attach_hash`가 16진수 8자로 시작하는 경우다(harness.js `hash8`과 같은 판단).

| 순위 | 상태 조건 | step | target(다음 버튼) | 안내 문구 | 설계 메모 |
| --- | --- | --- | --- | --- | --- |
| 0 | 상태가 객체가 아니거나 steps가 빈 목록 | `loading` | 없음 | 상태를 불러오는 중이다. | H-0 |
| 1 | `done === true` | `done` | `#audit-title` | 모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다. | H-7 |
| 2 | 꽂힌 주인 0명 | `attach-none` | 주인 A `꽂기` | 주인 A 열에서 어댑터를 고르고 꽂기를 누른다. | H-1 |
| 3 | 꽂힌 주인 1~2명 | `attach-partial` | 꽂히지 않은 첫 주인(A→B→C)의 `꽂기` | 주인 X 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 k/3). | H-1 |
| 4 | waiting_confirm 단계가 15·17·18 | `reject` | `confirm_by` 주인의 `확인` | N번 단계는 거부를 보이는 단계이므로 주인 X 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다. | H-5, H-6 |
| 5 | waiting_confirm 단계(그 밖) | `confirm` | `confirm_by` 주인의 `확인` | N번 단계가 주인 X의 확인을 기다리므로 주인 X 확인을 누른다. | H-2, H-3, H-4 |
| 6 | ready 단계가 있고 마지막 done 단계가 15·17·18 | `reject` | `실행` | N번 단계의 서버 판정을 감사 표의 decision·reason 칸에서 본 뒤 실행을 누른다. | H-5 |
| 7 | ready 단계가 있고 done 단계가 없음 | `advance` | `실행` | 세 주인이 모두 꽂혔으므로 실행을 누른다. | H-1→H-2 |
| 8 | ready 단계가 있음(그 밖) | `advance` | `실행` | N번 단계부터 이어 가도록 실행을 누른다. | H-2~H-4 |
| 9 | waiting_confirm인데 confirm_by가 주인 목록 밖, 또는 진행할 단계 없음 | `stuck` | `처음부터` | (원인) 처음부터를 눌러 다시 시작한다. | 없음 |

H-0(endpoint_check)과 H-8(재현 스크립트)은 화면 밖 단계라 안내 대상이 아니다. 17번 단계는 확인이 필요 없어 16번과 함께 한 번의 `실행`으로 끝나므로, 6행의 "15번 단계 판정 확인 뒤 실행" 안내가 17번을 포함한 실행을 이끈다.

각 행의 target이 그 상태에서 활성인지 harness.js `renderHarness` 마크업으로 확인했다(아래 4절 마지막 열, 시험 `test_live_p597_six_situations`).

## 2. 구현

- `nextAction(state) → {step, target, message}`: 입력만 읽고 바깥 상태를 쓰지 않는다. 시각·무작위·전역 변수 의존이 없다. target은 harness.js가 그리는 버튼의 CSS 선택자다.
- `renderBand(action, enabled)`: `<aside id="guide" aria-label="심사 안내">` 안에 `role="status"` 문단(글자 배지 "안내" + 한 문장)과 `<button type="button" id="guide-toggle">안내 끄기</button>`를 둔다. 끈 상태에서는 문구가 "안내가 꺼져 있다."이고 버튼 글자가 "안내 켜기"다.
- 강조: 대상 버튼에 점선 테두리와 CSS 생성 글자 배지 "다음"을 붙이고 `aria-describedby`로 안내 문장을 연결한다. 색만으로 표시하지 않는다. 강제 색 모드에서는 `Highlight` 테두리를 쓴다.
- ui-ux-pro-max 규칙 반영: 글자 대비 4.5 이상(밝은 화면 `#2b2100`/`#fff6d6`, 어두운 화면 `#fff3cf`/`#3a2f0e`, 배지 글자/배지 바탕도 4.5 이상), 강조 테두리와 바탕 대비 3 이상, 끄기 버튼 48px 이상과 `cursor: pointer`, `focus-visible` 초점 테두리, `prefers-reduced-motion`에서 전환 효과 없음, 이모지 아이콘 0개.

## 3. 대리 클릭, 판정·서명 생성, 외부 주소

| 확인 | 결과 | 근거 |
| --- | --- | --- |
| 기존 버튼 대리 클릭 | 0건 | `.click(`·`dispatchEvent`·`submit(` 0건(정적 검사), 최소 DOM 대역 실행에서 강조 외 동작 없음 |
| 판정·서명 생성 | 0건 | POST 경로·`sign`·`approve` 문자열 0건, 호출은 GET 상태 하나 |
| 외부 주소 호출 | 0건 | guide.js·guide.css에 `http://`, `https://`, `ws://`, `wss://`, `//`, `url(`, `@import` 0건 |
| 저장소 API | 0건 | `localStorage`, `sessionStorage`, `indexedDB`, `cookie`, `caches`, `openDatabase` 0건 |

## 4. 상태 샘플 여섯 개의 두 번 실행

node v24.22.1로 `guide.js`의 `nextAction`을 두 번(두 번째는 키를 정렬해 다시 직렬화한 입력) 실행하고, 같은 규칙의 파이썬 구현(`test_guide.py::py_next_action`)으로 두 번 실행했다. 값은 결과 JSON(키 정렬)의 SHA-256 앞 12자다.

| 샘플 | step | target | 안내 | node 1 | node 2 | py 1 | py 2 | 넷과 기대값 일치 | 대상 버튼 활성 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| attach-none | `attach-none` | `button[data-action="attach"][data-owner="owner-A"]` | 주인 A 열에서 어댑터를 고르고 꽂기를 누른다. | 9d0c656fd319 | 9d0c656fd319 | 9d0c656fd319 | 9d0c656fd319 | True | True |
| attach-partial | `attach-partial` | `button[data-action="attach"][data-owner="owner-B"]` | 주인 B 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 2/3). | be3e8a572227 | be3e8a572227 | be3e8a572227 | be3e8a572227 | True | True |
| advance(모두 꽂힘) | `advance` | `#advance` | 세 주인이 모두 꽂혔으므로 실행을 누른다. | 0c1ec8da1219 | 0c1ec8da1219 | 0c1ec8da1219 | 0c1ec8da1219 | True | True |
| confirm(주인 B 지정) | `confirm` | `button[data-action="confirm"][data-owner="owner-B"]` | 6번 단계가 주인 B의 확인을 기다리므로 주인 B 확인을 누른다. | 96dfb13c4619 | 96dfb13c4619 | 96dfb13c4619 | 96dfb13c4619 | True | True |
| done | `done` | `#audit-title` | 모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다. | 4ac927d4bb4d | 4ac927d4bb4d | 4ac927d4bb4d | 4ac927d4bb4d | True | True |
| reject(15번 대기) | `reject` | `button[data-action="confirm"][data-owner="owner-A"]` | 15번 단계는 거부를 보이는 단계이므로 주인 A 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다. | d9d3e36d60fd | d9d3e36d60fd | d9d3e36d60fd | d9d3e36d60fd | True | True |

여섯 샘플 모두 두 번 실행 결과가 같고 node와 파이썬 결과가 같다.

### 실제 모듈로 안내만 따라 끝까지 진행

`api.RunStore`와 `api.handle`(모의 없음, 시드 42)로 GET `/plaza/api/state` → `nextAction` → 안내가 가리킨 버튼에 해당하는 경로 호출을 반복했다. 어댑터는 화면 기본값 anthropic이다. 20번 누르면 `done`에 닿는다. 두 번 실행한 안내 순서가 같고 GET `/plaza/api/audit` 응답 바이트가 같다(SHA-256 `2bb66c9817cd99e731f0b3db89afc68500f5bf4fafc4640e7e1855921c5d6a18`).

| 순서 | step | target | 안내 |
| --- | --- | --- | --- |
| 0 | `attach-none` | 주인 A 꽂기 | 주인 A 열에서 어댑터를 고르고 꽂기를 누른다. |
| 1 | `attach-partial` | 주인 B 꽂기 | 주인 B 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 1/3). |
| 2 | `attach-partial` | 주인 C 꽂기 | 주인 C 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 2/3). |
| 3 | `advance` | 실행 | 세 주인이 모두 꽂혔으므로 실행을 누른다. |
| 4 | `confirm` | 주인 A 확인 | 3번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다. |
| 5 | `advance` | 실행 | 4번 단계부터 이어 가도록 실행을 누른다. |
| 6 | `confirm` | 주인 B 확인 | 6번 단계가 주인 B의 확인을 기다리므로 주인 B 확인을 누른다. |
| 7 | `advance` | 실행 | 7번 단계부터 이어 가도록 실행을 누른다. |
| 8 | `confirm` | 주인 C 확인 | 9번 단계가 주인 C의 확인을 기다리므로 주인 C 확인을 누른다. |
| 9 | `advance` | 실행 | 10번 단계부터 이어 가도록 실행을 누른다. |
| 10 | `confirm` | 주인 A 확인 | 13번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다. |
| 11 | `confirm` | 주인 B 확인 | 13번 단계가 주인 B의 확인을 기다리므로 주인 B 확인을 누른다. |
| 12 | `confirm` | 주인 C 확인 | 13번 단계가 주인 C의 확인을 기다리므로 주인 C 확인을 누른다. |
| 13 | `advance` | 실행 | 14번 단계부터 이어 가도록 실행을 누른다. |
| 14 | `reject` | 주인 A 확인 | 15번 단계는 거부를 보이는 단계이므로 주인 A 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다. |
| 15 | `reject` | 주인 B 확인 | 15번 단계는 거부를 보이는 단계이므로 주인 B 확인을 누르고 … |
| 16 | `reject` | 실행 | 15번 단계의 서버 판정을 감사 표의 decision·reason 칸에서 본 뒤 실행을 누른다. |
| 17 | `reject` | 주인 A 확인 | 18번 단계는 거부를 보이는 단계이므로 주인 A 확인을 누르고 … |
| 18 | `reject` | 주인 B 확인 | 18번 단계는 거부를 보이는 단계이므로 주인 B 확인을 누르고 … |
| 19 | `reject` | 주인 C 확인 | 18번 단계는 거부를 보이는 단계이므로 주인 C 확인을 누르고 … |
| 20 | `done` | 감사 제목 | 모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다. |

모든 호출이 200이고 `ok: false` 응답이 없었다(`not_your_confirmation` 0건). 감사 루트는 `python -m mesh.harness_plaza --auto`와 같다(gateway `sha256:5a2a5801…`, shared `sha256:fa06a925…`).

## 5. 시험

`web/harness/tests/test_guide.py`(LIVE-P597):

| 시험 | 내용 |
| --- | --- |
| `test_live_p597_six_situations` | 여섯 샘플의 결과가 기대값과 같다(파이썬, node). 대상 버튼이 harness.js 마크업에서 활성이다. 거부 단계 목록이 m9 STEPS의 deny 단계와 같다. |
| `test_live_p597_deterministic` | 여섯 샘플과 경계 입력 네 개(null, 빈 객체, 빈 steps, 15번 직후)의 두 번 실행 결과 바이트가 같다(파이썬, node). |
| `test_live_p597_band_markup_and_toggle` | 안내 띠, 글자 배지, 끄기 버튼 마크업. 최소 DOM 대역에서 `start()`를 돌려 끄기 → 화면 다시 그림 → 꺼짐 유지, 강조 0개, 상태 읽기 추가 0건 → 켜기 → 상태 다시 읽고 `#advance` 강조 |
| `test_live_p597_no_storage_no_external` | 저장소 API, 쿠키, 외부 주소, 대리 클릭, POST, 상태 읽기 밖의 경로 0건. harness.js·harness.css에 guide 문자열 0건 |
| `test_live_p597_contrast` | 밝은·어두운 화면의 글자 대비 4.5 이상, 강조 테두리 대비 3 이상 |
| `test_live_p597_guided_run_reproducible` | 실제 RunStore로 안내만 따라 두 번 끝까지 진행. 정적 경로 `/plaza/static/guide.js`·`guide.css`가 200과 올바른 형식으로 제공된다. 이 브리프의 시나리오 재현 시험은 이것 하나다. |
| `test_live_p597_done_points_to_passing_chain` | xfail(strict=True), 결함 1 |
| `test_live_p597_done_points_to_visible_roots` | xfail(strict=True), 결함 2 |

실행 결과:

```
$ /home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4
30 passed, 2 xfailed in 9.97s
$ /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py web/harness -q -n 4
통과(xfail 2개는 위 결함 표시)
$ /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_report_headers.py gateway/tests/test_reviews_dir_format.py gateway/tests/test_ui_review_exposure.py gateway/tests/test_doc_commands_dryrun.py -q -n 4
통과(기존 xfail만 있음)
```

`scripts/ci_gate.sh --only pytest` 결과는 아래 "전체 확인"에 적는다.

## 6. 발견한 결함(고치지 않음)

### 결함 1: harness_audit가 3주인 M9의 private-C 체인을 빼고 ok=false를 낸다

`mesh/harness_audit.py`의 `rows`·`summary`와 `mesh/verify_audit.verify_dir`는 `mesh.common.NODE_IDS = ('gateway', 'shared', 'private-A', 'private-B')`만 읽는다. 하네스 단계기는 `owner_c=True`로 `m9.NODE_ORDER`의 다섯 노드를 띄운다. 그래서 private-C 행 4개가 감사 표에서 빠지고, gateway 12번 레코드의 peer_record_hash가 private-C를 가리켜 해석되지 않아 `ok: false`가 된다. 화면의 체인 검증 칸이 `fail`로 보이므로 설계 메모 H-7의 판정 기준("체인 검증 ok")을 막는다. `python -m mesh.harness_plaza --auto`의 출력은 `m9.verify_nodes`를 써서 ok이고 errors가 비어 있어 두 결과가 다르다. 소유: q734(`mesh/harness_audit.py`).

```
cd /workspace/kakao-gateway/wt-q749
d=$(mktemp -d)
/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir $d/run --auto --json > /dev/null
/home/box/gate-venv-t/bin/python -m mesh.harness_audit $d/run --json > $d/audit.json; echo $?   # 1
/home/box/gate-venv-t/bin/python -c "import json,sys; b=json.load(open(sys.argv[1])); print(b['summary'], sum(r['node']=='private-C' for r in b['rows']))" $d/audit.json
# {'ok': False, 'nodes': {...4개...}, 'links': 14, 'rows': 49} 0
/home/box/gate-venv-t/bin/python -c "import sys; sys.path.insert(0,'.'); from mesh.verify_audit import verify_dir; print(verify_dir(sys.argv[1])['errors'])" $d/run
# ['gateway#12: peer_record_hash does not resolve']
```

시험: `test_live_p597_done_points_to_passing_chain`을 xfail(strict=True)로 둔다. 고쳐지면 XPASS가 실패로 나오므로 표시를 뗀다.

### 결함 2: summary의 노드 루트 형식이 화면 규칙과 맞지 않는다

`harness_audit.summary`는 `audit_root[:16]`을 내고 audit_root는 `sha256:` 접두사를 포함하므로 값이 `sha256:5a2a58010`(16진수 9자)이다. `harness.js`의 `root16`은 `^[0-9a-f]{16,64}$`만 받으므로 모든 노드 루트를 버리고 "노드 루트가 없다"를 보인다. 설계 메모 3.3의 "루트 앞 16자"가 접두사 포함 여부를 정하지 않아 두 브리프(q734, q735)가 다르게 읽었다.

```
cd /workspace/kakao-gateway/wt-q749
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide.py -q -k visible_roots --runxfail
# E AssertionError: assert ({'gateway': 'sha256:5a2a58010', 'private-A': 'sha256:59f50bcb1', 'private-B': 'sha256:dff166413', 'shared': 'sha256:fa06a9254'} and False)
# 1 failed, 7 deselected
```

시험: `test_live_p597_done_points_to_visible_roots`를 xfail(strict=True)로 둔다.

### 결함 3: RunStore.reset이 이전 실행의 노드 프로세스를 닫지 않는다

`web/harness/api.py`의 `RunStore.reset`은 새 실행을 만든 뒤 이전 실행 디렉터리를 지우지만 이전 `HarnessPlazaRun.close()`를 부르지 않는다. 실행 뒤 `처음부터`를 누를 때마다 루프백 노드 프로세스 다섯 개가 디렉터리 없이 남는다. RunStore에는 닫기 메서드도 없어 시험은 `store._run.close()`를 직접 부른다. 소유: q732.

```
cd /workspace/kakao-gateway/wt-q749
cat > /tmp/q749_reset_probe.py <<'EOF'
import tempfile
from pathlib import Path
from web.harness import api
store = api.RunStore(Path(tempfile.mkdtemp()))
for o in ("owner-A", "owner-B", "owner-C"):
    store.attach(o, "anthropic")
store.advance()
old = store._run
procs = list(old._nodes.processes.values())
print("before reset alive:", sum(p.poll() is None for p in procs), "of", len(procs))
store.reset()
print("after reset alive:", sum(p.poll() is None for p in procs), "of", len(procs))
old.close()
EOF
PYTHONPATH=. /home/box/gate-venv-t/bin/python /tmp/q749_reset_probe.py
# before reset alive: 5 of 5
# after reset alive: 5 of 5
```

이 브리프의 시험은 reset 경로를 쓰지 않으므로 xfail 줄이 없다.

### 관찰: 이미지에 하네스 파일이 없다

`deploy/Dockerfile`의 COPY 목록에 `web/harness`, `mesh`, `sdk`가 없다. `deploy/builder_app.py`는 `web.harness.api`를 가져오지 못하면 `/plaza/*`를 404로 낸다. 배포 이미지에서는 하네스 화면과 안내 모드가 열리지 않는다. 설계 메모 3.6이 q733에 맡긴 점검 항목이다. 재현: `grep -nE "web/harness|mesh/|sdk/" deploy/Dockerfile` 출력 0줄.

## 7. 그 밖의 규칙

- 변이 검사: 불필요하다. `gateway/gateway` 제품 코드를 바꾸지 않았다. 변이 단계를 직접 돌리지 않았다.
- M1 18단계 감사 루트, S1~S3 핀(q94 루트), 기존 시험의 기대값: 관련 파일을 바꾸지 않았다. 기준 대비 변경 파일은 위 표의 다섯 개다.
- 속성 ID: 브리프 지정대로 `LIVE-P597`을 새로 정의했다. `grep -rn LIVE-P597`로 기준 브랜치에서 겹침 0건을 확인했다.
- 띄운 자식 프로세스: 시험과 확인 스크립트가 띄운 노드는 모두 `close()`로 닫았다. 실행 뒤 이 작업의 임시 경로를 쓰는 `mesh.node` 프로세스는 0개다. 다른 작업의 `/tmp/hp-*`, `/tmp/harness-plaza-*` 노드 프로세스가 떠 있으나 건드리지 않았다.

## 기준과 커밋

- 기준: `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`(integration/r21 최신과 같다, f10a873 포함)
- 브랜치: `q749-harness-judge-guide`(push 안 함)
- 커밋: cd39ce3(보고서 초안), 0c33e3e(guide.js, guide.css), 3001513(시험, LIVE-P597), 1cbee74(보고서 본문), 0d68a94(안내 띠 재삽입 생략). 이 줄을 담은 마지막 커밋의 SHA는 `git -C /workspace/kakao-gateway/wt-q749 log -1 --format=%H q749-harness-judge-guide`로 본다.

## 전체 확인

`GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`(0d68a94 직전 트리, 0d68a94는 guide.js 안내 띠 재삽입 생략만 바꾸었고 `web/harness`를 다시 돌려 30 passed, 2 xfailed):

```
pytest    | FAIL   | 1628 passed, 1 failed, 1 skipped, 0 errors
FAILED tests/test_rec_day_check.py::test_live_p554_occupied_port - RuntimeError: 점검에 쓸 빈 포트를 열지 못했다
```

이 실패는 이 브리프의 변경과 관계없다. `gateway/tests/test_rec_day_check.py::bind_port`는 127.0.0.1의 19171~19190번에서 빈 포트를 찾는데, 이 범위는 `mesh/harness_plaza._ports`(19100~19999)가 노드에 쓰는 범위 안에 있다. 같은 기계에서 다른 브리프의 시험과 남은 `mesh.node` 프로세스가 이 포트들을 잡고 있던 순간에 실패했다. 단독으로 다시 돌리면 결과가 갈린다.

```
cd /workspace/kakao-gateway/wt-q749/gateway
/home/box/gate-venv-t/bin/python -m pytest tests/test_rec_day_check.py -q   # 1회차 4 passed, 2회차 1 failed, 이후 3회 연속 4 passed
```

이 브리프는 `gateway/`를 바꾸지 않았다(`git diff --stat ff2b3fa HEAD`는 위 다섯 파일만 보인다). 포트 범위가 겹치는 문제는 q554 소유 시험과 하네스 단계기 사이의 경합이라 고치지 않고 적어 둔다.
