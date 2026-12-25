보안 감사 대상

# q750 감사 표 상세와 체인 연결 보기

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `web/harness/static/audit_view.js` | 새 파일. 순수 함수 `viewModel`, `renderPanel`과 감사 영역 부착 코드 |
| `web/harness/static/audit_view.css` | 새 파일. 필터, 판정 배지, 상세, 초점 표시 |
| `web/harness/tests/test_audit_view.py` | 새 파일. LIVE-P598 시험 9개와 strict xfail 2개 |
| `security/properties.md` | 파일 끝에 `## 하네스 감사 상세 보기` 절과 LIVE-P598 행 추가 |
| `handoff/q750-report.md` | 이 보고서 |
| `handoff/q750-audit-sample.json` | 실제 RunStore 전체 실행의 `GET /plaza/api/audit` 응답 바이트 |
| `handoff/q750-index-lines.patch` | index.html 불러오기 두 줄의 패치. 커밋에 적용하지 않았다(아래 "중단한 항목") |

`web/harness/static/index.html`은 바꾸지 않았다. `harness.js`, `harness.css`, `gateway/gateway`, 기존 시험 파일도 바꾸지 않았다.

## 감사자가 봐야 할 지점

1. **중단한 항목: index.html 불러오기 두 줄.** 기존 시험 `web/harness/tests/test_ui.py::test_live_p576_no_external_calls`가 index.html의 `href`·`src` 목록이 정확히 `["/plaza/static/harness.css", "/plaza/static/harness.js"]`인지 본다. 두 줄을 더하면 이 기존 시험이 실패하므로 기존 시험의 기대값을 바꿔야 한다. 브리프의 규칙(기존 시험의 기대값이 바뀌면 중단하고 이유를 적는다)에 따라 index.html 변경은 커밋하지 않았다. 따라서 수용 기준 중 "index.html의 불러오기 줄이 커밋에 있다"는 충족하지 못했다. 나머지 수용 기준은 충족했다. 그 시험 파일은 q735 소유이고 지금 q741이 `test_ui.py`와 index.html을 함께 고치고 있다(q741 작업 사본에서 `harness-tokens.css` 줄을 더하는 중). 통합 담당이 다음 두 가지를 같이 적용하면 연결된다.
   - `git apply handoff/q750-index-lines.patch` (harness.css 다음 줄에 `audit_view.css`, harness.js 다음 줄에 `audit_view.js`)
   - `test_ui.py::test_live_p576_no_external_calls`의 `urls` 기대 목록에 위 두 경로를 더한다(q735·q741 범위의 기대값 변경).
   패치를 임시로 적용했을 때 `test_live_p576_no_external_calls` 하나만 실패하고, 화면은 아래 "브라우저 확인"대로 동작했다.
2. **판정을 다시 계산하지 않는다.** `viewModel`은 응답의 `decision`, `summary.ok`, `summary.links`, `summary.rows`를 그대로 옮긴다. 필터는 보이는 행만 고른다. 연결 대상은 `peer8 == 다른 행의 hash8`인 행을 찾는 표시용 조회다. 체인 검증은 `mesh.verify_audit.verify_dir` 결과만 쓴다.
3. **읽는 필드는 아홉 개뿐이다.** `cleanRow`가 행에서 `n, node, seq, actor, op, decision, reason, hash8, peer8`만 꺼내고, 각 값은 harness.js와 같은 정규식(`[A-Za-z0-9_-]{1,32}`, `[a-z0-9._-]{1,64}`, `[0-9a-f]{8}` 등)을 통과해야 쓰인다. 정규식을 통과하지 못한 값은 빈 문자열이 된다. 이 검사가 첫 방어선이라 `esc`의 `<` 치환 한 줄을 빼도 시험이 통과한다. 반대로 `actor` 정규식을 풀면 `test_live_p598_no_raw_or_signature`가 실패한다(아래 "시험의 검출력").
4. **네트워크 호출은 `GET /plaza/api/audit` 하나다.** harness.js가 `#harness`를 매번 `innerHTML`로 다시 그리므로, audit_view.js는 `#harness`의 직계 자식 변화를 `MutationObserver`로 보고 `#audit` 안에 `#audit-view`를 다시 붙인 뒤 감사 응답을 다시 읽는다. harness.js의 내부 상태나 표 마크업은 읽지 않는다(q741이 harness.js를 고치고 있어 마크업을 해석하면 깨지기 쉽다). 응답이 늦게 도착해도 순번(`ticket`)이 최신인 응답만 반영한다.
5. **원래 감사 표를 숨긴다.** 응답을 처음 받은 뒤 `#audit`에 `av-on` 클래스를 붙이고, CSS `#audit.av-on > .table-wrap { display: none; }`으로 harness.js의 표를 숨긴다. harness.js의 요약 줄(체인 검증, 교차 연결, 행 수, 노드 루트)은 그대로 보인다. 응답을 못 받으면 원래 표가 남는다.
6. **CSP.** 인라인 스타일과 인라인 스크립트를 쓰지 않는다. `default-src 'self'` 아래에서 동작한다.

## 1. 기존 코드 정리

### 감사 표를 그리는 코드 (`web/harness/static/harness.js`)

- `renderAudit(audit)`가 `#audit` 영역 전체를 만든다. 요약 `dl`(체인 검증 `ok|fail`, 교차 연결 `summary.links`, 행 수 `summary.rows`), 노드 루트 목록(`root16`이 16진수 16~64자인 값만 앞 16자 표시), 9열 표(`n node seq actor op decision reason hash8 peer8`)다.
- `renderRow`는 각 필드를 정규식으로 거르고 실패하면 빈 칸으로 둔다. 판정은 텍스트만 있고 색 구분이 없다. 필터, 상세, 연결 이동은 없다.
- `pullAudit()`가 꽂기·실행·확인·처음부터 뒤에 `GET /plaza/api/audit`를 부르고, `paint()`가 `#harness`의 `innerHTML`을 통째로 바꾼다.

### `/plaza/api/audit` 응답 (`web/harness/api.py`)

- `GET`만 허용. 본문은 `{"rows": store.audit_rows(), "summary": store.audit_summary()}`를 `sort_keys=True`, 구분자 `(",", ":")`로 만든 UTF-8 JSON이다.
- `RunStore.audit_rows()`와 `audit_summary()`는 `mesh.harness_audit.rows`, `summary`를 실행의 `audit_dir()`에 적용한다.

### 행 필드 (`mesh/harness_audit.py`)

| 필드 | 출처 |
| --- | --- |
| `n` | `mesh.common.NODE_IDS`에서 1부터 센 체인 순서 번호 |
| `node`, `seq`, `actor`, `op`, `decision` | 레코드 값 그대로 |
| `reason` | 레코드의 `reason_code` |
| `hash8` | `chain_hash(record)`의 `sha256:` 다음 16진수 8자 |
| `peer8` | `peer_record_hash`의 16진수 8자, 없으면 null |

- 정렬은 `(n, node, seq)`. 체인 검증에 실패한 노드의 레코드는 행에서 빠진다.
- `summary`: `ok`(verify_dir의 ok), `nodes`(노드별 감사 루트 앞 16자), `links`(verify_dir의 links), `rows`(행 수).
- `decision` 값의 범위는 `mesh.common.DECISIONS = ("allow", "deny", "pending")`이다.

## 2~3. 구현

### `viewModel(auditJson, filter)`

- 입력: 응답 JSON 그대로, `{node, decision}`. 노드는 `all, gateway, shared, private-A, private-B, private-C`, 판정은 `all, allow, deny, pending`. 목록에 없는 값은 `all`.
- 결과 키: `filter`, `rows`(보일 행), `total`(정제된 전체 행 수), `counts.node`, `counts.decision`(필터와 무관하게 전체 행에서 셈, 키 순서 고정), `verdict`(`ok|fail`), `unresolved`(peer8이 있으나 표에서 대상을 못 찾은 행 수), `chainText`, `emptyText`.
- 보일 행 각각에 `key`(`노드-seq`), 아홉 필드, `peer`(연결 대상 `{key, node, seq, visible}` 또는 null), `linkedFrom`(이 행을 가리키는 행 목록)을 붙인다.
- 문구
  - 통과: `체인 검증 통과. 노드 N개, 교차 연결 L건, 행 R개.`
  - 실패: `체인 검증 실패. 노드 N개, 교차 연결 L건, 행 R개. 검증에 실패한 노드 체인의 행은 표에서 빠진다.`
  - 대상 못 찾은 연결이 있으면 끝에 `연결 대상을 표에서 찾지 못한 행 K개.`
  - 빈 표: `감사 기록이 없다.`, 필터 결과가 비면 `고른 필터에 맞는 행이 없다.`
- 시각, 무작위, DOM을 읽지 않는다. 같은 키가 두 번 오면 앞의 것만 쓴다.

### 화면

- 체인 요약 줄: `ok|fail` 배지와 문구. 실패는 빨간 테두리, 통과는 초록 테두리이고 글자로도 구분한다.
- 필터: `<label for>`가 붙은 `select` 두 개. 선택지마다 개수(`gateway (31)`). 옆에 `49행 중 3행 표시`(`role="status"`).
- 표: 첫 열 `보기` 버튼(`aria-controls="av-detail"`, `aria-expanded`). 판정은 `allow 허용`, `deny 거부`, `pending 대기` 글자와 색, 테두리 모양(deny 굵게, pending 점선)을 함께 쓴다. peer8 칸은 연결 대상이 있으면 이동 버튼이다.
- 상세(`section#av-detail`, `tabindex="-1"`): 노드, seq, 행위자, 동작, 판정, 사유, 해시 앞 8자, 연결 대상 해시 앞 8자(없으면 "없음"). "연결 대상: X 행으로 이동", "이 행을 가리키는 행: …" 버튼, "상세 닫기" 버튼.
- 키보드: Tab으로 필터, 표 영역, 보기 버튼, 상세 버튼을 오간다. 보기 버튼에서 ↑/↓는 이웃 행 버튼으로 초점 이동, Enter·Space로 상세를 열면 초점이 상세로 간다. Esc는 상세를 닫고 그 행의 보기 버튼으로 초점을 돌린다. 연결 이동 버튼은 대상 행이 필터에 가려져 있으면 필터를 전체로 풀고(`aria-label`에 "(필터를 풀고 이동)") 대상 행을 골라 그 보기 버튼에 초점을 둔다.
- 개인 원문과 서명값은 응답에 없고, 아홉 필드 밖 값은 읽지 않으므로 화면에도 없다.

### 브라우저 확인 (headless Chrome 156, CDP, 실제 `web.harness.server`, 모의 없음)

index.html에 패치를 임시 적용해 확인한 뒤 되돌렸다. 띄운 서버와 Chrome은 내 PID만 종료했다. 결과(밝은 화면, 어두운 화면 같음, 콘솔 오류 0건):

| 확인 | 결과 |
| --- | --- |
| 첫 화면 | `#audit-view` 부착, 원래 표 숨김, "감사 기록이 없다." |
| 세 주인 꽂기 후 끝까지 실행 | 49행, "49행 중 49행 표시", 체인 요약은 fail(아래 결함 1) |
| 판정 select에 초점 후 ↓ 두 번 | 값 `deny`, "49행 중 3행 표시", 초점 유지 |
| 보기 버튼에서 ↓ | 초점이 다음 행(`gateway-1`) 버튼으로 이동 |
| Enter | 초점 `av-detail`, 제목 "행 상세 gateway seq 1" |
| Esc | 상세 닫힘, 초점이 `gateway-1` 보기 버튼으로 복귀 |
| 노드 필터 private-A에서 연결 버튼 Enter | 필터가 all로 풀리고 `gateway-3` 선택, 초점이 그 보기 버튼 |
| `gateway-3` 상세 | "연결 대상: shared seq 0 행으로 이동", "이 행을 가리키는 행: private-A seq 3" |
| `#audit-view`에서 sign·token·password·원문 검색 | 사유 코드 `missing_owner_signature`만 걸림(서명값 아님) |

## 4. 샘플별 viewModel 두 번 실행

실제 샘플: RunStore에서 세 주인이 `openai, anthropic, mcp`로 꽂고 모든 확인을 차례로 한 전체 실행의 응답이다. `handoff/q750-audit-sample.json`(sha256 `2bb66c9817cd99e731f0b3db89afc68500f5bf4fafc4640e7e1855921c5d6a18`). 같은 절차를 네 번 실행해 바이트가 모두 같았다(`cmp` 일치).
모의 샘플: deny만(3행, ok true, links 1), 체인 깨짐(3행, ok false, 대상 없는 peer8 1개), 빈 표(0행, ok true).

각 칸의 해시는 `JSON.stringify(viewModel(...))`의 sha256 앞 16자다. 1회와 2회를 별도 호출로 냈다.

| 샘플 | 필터 | 보일/전체 | verdict | 노드별 개수 (all, gw, shared, A, B, C) | 판정별 개수 (all, allow, deny, pending) | emptyText | 1회 | 2회 | 같음 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 실제 | 전체 | 49/49 | fail | 49, 31, 8, 6, 4, 0 | 49, 41, 3, 5 | - | be2c6410ccd85646 | be2c6410ccd85646 | 같음 |
| 실제 | deny | 3/49 | fail | 같음 | 같음 | - | 7ee27d3d2ff2b66f | 7ee27d3d2ff2b66f | 같음 |
| 실제 | gateway + pending | 0/49 | fail | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | f44ceaabb29f0dc4 | f44ceaabb29f0dc4 | 같음 |
| 실제 | private-C | 0/49 | fail | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | 92d47f9f582a202d | 92d47f9f582a202d | 같음 |
| deny만 | 전체 | 3/3 | ok | 3, 2, 1, 0, 0, 0 | 3, 0, 3, 0 | - | 95c7487b84c7ee64 | 95c7487b84c7ee64 | 같음 |
| deny만 | deny | 3/3 | ok | 같음 | 같음 | - | 0823fe2280864bca | 0823fe2280864bca | 같음 |
| deny만 | gateway + pending | 0/3 | ok | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | aeeb630ffdaf94c5 | aeeb630ffdaf94c5 | 같음 |
| deny만 | private-C | 0/3 | ok | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | 5ba9c8f3ce627bbf | 5ba9c8f3ce627bbf | 같음 |
| 체인 깨짐 | 전체 | 3/3 | fail | 3, 2, 0, 1, 0, 0 | 3, 2, 0, 1 | - | 0e1acb57cdc4a811 | 0e1acb57cdc4a811 | 같음 |
| 체인 깨짐 | deny | 0/3 | fail | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | e4f8fd3f2243d7a4 | e4f8fd3f2243d7a4 | 같음 |
| 체인 깨짐 | gateway + pending | 1/3 | fail | 같음 | 같음 | - | d0ba0b2641990730 | d0ba0b2641990730 | 같음 |
| 체인 깨짐 | private-C | 0/3 | fail | 같음 | 같음 | 고른 필터에 맞는 행이 없다. | 8b22364a3d2cf44b | 8b22364a3d2cf44b | 같음 |
| 빈 표 | 전체 | 0/0 | ok | 0, 0, 0, 0, 0, 0 | 0, 0, 0, 0 | 감사 기록이 없다. | e05b27a51dc9c133 | e05b27a51dc9c133 | 같음 |
| 빈 표 | deny | 0/0 | ok | 같음 | 같음 | 감사 기록이 없다. | fc8e2b85a2d370ca | fc8e2b85a2d370ca | 같음 |
| 빈 표 | gateway + pending | 0/0 | ok | 같음 | 같음 | 감사 기록이 없다. | 02ab321dba13b316 | 02ab321dba13b316 | 같음 |
| 빈 표 | private-C | 0/0 | ok | 같음 | 같음 | 감사 기록이 없다. | 257a93d2a81c3501 | 257a93d2a81c3501 | 같음 |

체인 문구:

- 실제: `체인 검증 실패. 노드 4개, 교차 연결 14건, 행 49개. 검증에 실패한 노드 체인의 행은 표에서 빠진다. 연결 대상을 표에서 찾지 못한 행 1개.`
- deny만: `체인 검증 통과. 노드 2개, 교차 연결 1건, 행 3개.`
- 체인 깨짐: `체인 검증 실패. 노드 1개, 교차 연결 0건, 행 3개. 검증에 실패한 노드 체인의 행은 표에서 빠진다. 연결 대상을 표에서 찾지 못한 행 1개.`
- 빈 표: `체인 검증 통과. 노드 0개, 교차 연결 0건, 행 0개.`

참고로 실제 RunStore의 초기 상태 응답은 `{"rows":[],"summary":{"links":0,"nodes":{4개 노드: "sha256:000000000"},"ok":true,"rows":0}}`이고, 문구는 `체인 검증 통과. 노드 4개, 교차 연결 0건, 행 0개.`가 된다.

## 5. 시험과 속성

`web/harness/tests/test_audit_view.py` (LIVE-P598). node로 `audit_view.js`를 그대로 불러 실행한다. node가 없으면 기존 `web/chat` 시험처럼 건너뛴다. 실제 샘플은 모듈 범위 고정값으로 RunStore 전체 실행을 한 번 해서 만든다(약 3초).

| 시험 | 확인 |
| --- | --- |
| `test_live_p598_filter_rows` | 6×4 필터 조합 전부에서 보일 행이 응답 행을 같은 조건으로 거른 결과와 순서까지 같다. 모르는 필터 값은 all |
| `test_live_p598_counts` | 네 샘플에서 노드별·판정별 개수가 전체 행의 Counter와 같고 키 순서가 고정 |
| `test_live_p598_chain_text` | 깨짐·통과 문구 전문, 실제 샘플 문구가 summary 값과 일치, 마크업의 fail 배지 |
| `test_live_p598_empty_text` | 빈 표 문구와 `0행 중 0행 표시`, 입력이 `{}`나 null이어도 동작 |
| `test_live_p598_deterministic` | 네 샘플 × 24필터 + 상세 마크업을 node 프로세스 두 번으로 돌려 출력 바이트가 같다 |
| `test_live_p598_markup_regions` | 필터 두 개와 label, 보기 버튼 수 = 행 수, 상세 영역과 여덟 항목, 연결 이동 버튼 대상의 hash8 = peer8, 역방향 연결, 필터에 가려진 대상의 안내, 판정 색 속성 + 글자, CSS 초점·감속 규칙 |
| `test_live_p598_no_raw_or_signature` | 행과 요약에 넣은 원문·서명·토큰 표식이 결과와 마크업에 0건, `<img` 주입 차단, M9 개인 원문 세 개 0건, 외부 주소 0건, fetch는 `/plaza/api/audit` 하나 |
| `test_live_p598_peer_links` | 연결 대상 행의 hash8이 peer8과 같고 역방향 목록에 들어 있다. 찾은 연결 수 = `summary.links`(14) |
| `test_live_p598_same_seed_same_roots` | 시나리오 시험. 시드 42로 두 번 실행한 감사 응답 바이트와 노드 루트가 같다 |
| `test_live_p598_full_run_chain_ok` | strict xfail, 결함 1 |
| `test_live_p598_node_roots_hex16` | strict xfail, 결함 2 |

`security/properties.md` 끝에 `## 하네스 감사 상세 보기` 절을 새로 만들고 LIVE-P598 행에 위 11개 시험 노드를 연결했다. 다른 절과 겹치지 않게 파일 끝에 두었다.

### 시험의 검출력 (화면 스크립트를 일부러 바꿔 실행한 뒤 되돌림)

| 바꾼 내용 | 결과 |
| --- | --- |
| 판정 필터 조건을 항상 참으로 | 1 실패 |
| 전체 개수를 0으로 | 1 실패 |
| 대상 못 찾은 연결 세기를 뺌 | 2 실패 |
| 보기 버튼의 `aria-controls` 제거 | 1 실패 |
| `actor` 정규식 검사를 문자열 통과로 완화 | 1 실패 |
| 보일 행에 원본 행 객체를 붙임 | 1 실패 |
| `esc`에서 `<` 치환만 제거 | 통과(정규식이 먼저 막는다. 위 감사 지점 3) |

## 발견한 모듈 결함 (고치지 않음)

### 결함 1: 3주인 실행의 감사 요약이 private-C를 빼서 ok false

- 위치: `mesh/common.py`의 `NODE_IDS = ("gateway", "shared", "private-A", "private-B")`, `mesh/verify_audit.py`의 `NODE_DIRS`(private-C 없음). `mesh/harness_audit.py`가 이 둘을 쓴다. `mesh/scenarios/m9_plaza.py`의 `NODE_ORDER`에는 private-C가 있다.
- 현상: 실행이 모든 단계를 끝내도(`done: true`) `summary.ok`가 false이고 `verify_dir`의 오류는 `gateway#12: peer_record_hash does not resolve`다. 감사 디렉터리에는 `machine-C/private-C/audit.jsonl`이 있지만 행에 private-C가 0개다. 설계 메모 H-7의 "체인 검증 `ok`" 기대와 어긋난다. 화면은 이 값을 그대로 보여 "체인 검증 실패"와 "연결 대상을 표에서 찾지 못한 행 1개"가 나온다.
- 재현:
  ```
  cd /workspace/kakao-gateway/wt-q750
  /home/box/gate-venv-t/bin/python - <<'EOF'
  import tempfile
  from pathlib import Path
  from mesh.harness_plaza import HarnessPlazaRun
  from mesh.verify_audit import verify_dir
  with tempfile.TemporaryDirectory() as tmp:
      run = HarnessPlazaRun(Path(tmp), seed=42, owners=3)
      for owner, adapter in zip(("owner-A", "owner-B", "owner-C"), ("openai", "anthropic", "mcp")):
          run.attach(owner, adapter)
      for _ in range(40):
          state = run.state()
          if state["done"] or state["next"] is None:
              break
          step = next(s for s in state["steps"] if s["n"] == state["next"])
          run.confirm(step["confirm_by"]) if step["status"] == "waiting_confirm" else run.advance()
      result = verify_dir(run.audit_dir())
      print(result["ok"], result["links"], result["errors"])
      run.close()
  EOF
  ```
  출력: `False 14 ['gateway#12: peer_record_hash does not resolve']`
- 시험: `test_live_p598_full_run_chain_ok`를 strict xfail로 표시했다. 고쳐지면 XPASS로 실패하므로 그때 xfail 표시를 지운다.
- 범위: `mesh/common.py`의 `NODE_IDS`는 M1 감사 루트와 2주인 시나리오에 넓게 쓰인다. 고치려면 `harness_audit`/`verify_audit`가 m9의 `NODE_ORDER`를 받도록 하는 방향이 M1 루트를 건드리지 않는다. q734(`mesh/harness_audit.py`) 또는 후속 브리프 범위다.

### 결함 2: 노드 루트 형식이 화면 규칙과 맞지 않아 노드 루트가 하나도 보이지 않는다

- 위치: `mesh/harness_audit.py` `summary()`의 `info["audit_root"][:16]`. 값이 `sha256:5a2a58010`처럼 접두사 7자와 16진수 9자다. `harness.js`의 `root16`은 `^[0-9a-f]{16,64}$`만 받는다.
- 현상: 실제 응답에서 화면의 노드 루트 목록이 항상 "노드 루트가 없다"이다(위 스크린숏 확인). LIVE-P575 문구("루트 앞 16자")와 LIVE-P576 화면 규칙이 서로 다른 형식을 전제한다.
- 재현: `/home/box/gate-venv-t/bin/python -c "import json; print(json.load(open('handoff/q750-audit-sample.json'))['summary']['nodes'])"` → `{'gateway': 'sha256:5a2a58010', ...}`
- 시험: `test_live_p598_node_roots_hex16` strict xfail. 이 화면(audit_view)은 노드 루트 값을 쓰지 않고 노드 수만 센다.

## 시험 실행 결과

- `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py -q -n 4`: 9 passed, 2 xfailed
- `/home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4`: 33 passed, 2 xfailed. `-n` 없이 `python -m pytest web/harness -q`도 33 passed, 2 xfailed
- 문서·속성 시험 10개 파일(`test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_properties_table_format.py`, `test_report_headers.py`, `test_reviews_dir_format.py`, `test_record_demo_offline.py`, `test_ui_review_exposure.py`, `test_doc_commands_dryrun.py`): 374개 중 실패 0. 기준 커밋 ff2b3fa의 분리 작업 사본에서도 374개 중 실패 0
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: 세 번 모두 FAIL이다. 실패한 시험은 매번 포트를 쓰는 시험이고 실행마다 바뀌었다.
  - 1회: 1628 passed, 1 failed. `tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener`(재시작한 서명 서버가 30초 안에 끝나지 않음, `OSError: [Errno 98] Address already in use`)
  - 2회: 1628 passed, 1 failed. `tests/test_rec_day_check.py::test_live_p554_occupied_port`(`점검에 쓸 빈 포트를 열지 못했다`)
  - 3회: 1627 passed, 2 failed. `test_live_p554_occupied_port`, `test_live_p554_json_items`
  - 비교: 기준 커밋 ff2b3fa를 같은 깊이의 임시 작업 사본(`/workspace/kakao-gateway/wt-q750-base`, 확인 뒤 제거)에서 돌린 게이트도 FAIL이다. 1627 passed, 2 failed(`test_p19_signer_recovers_stale_socket_and_preserves_live_listener`, `test_live_p554_occupied_port`). `/tmp` 아래 사본에서는 21개가 건너뛰어져 PASS였으므로 비교 기준으로 쓰지 않았다.
  - 원인: `test_rec_day_check.bind_port`는 19171~19190만 쓰고, 그 범위에 TIME-WAIT 소켓이 104개 남아 있는 것을 `ss -tan`으로 확인했다(harness_plaza의 노드 포트 탐색이 19100부터 시작한다). 몇 분 뒤 단독 실행은 통과했다. p19 시험도 단독으로는 내 브랜치와 기준 모두 세 번씩 통과했다.
  - 게이트는 `gateway/` 아래에서 `gateway/tests`만 돌리므로 새 시험 `web/harness/tests/test_audit_view.py`는 게이트에 들어가지 않는다. 이 브랜치는 `gateway/`, `scripts/`, `tests/` 아래 파일을 바꾸지 않았다. 게이트가 읽는 변경은 `security/properties.md` 추가 절과 handoff 파일이고, 이를 읽는 문서 시험은 위 10개 파일에서 통과했다.

## 바꾸지 않은 것

- M1 18단계 감사 루트, S1~S3 핀(q94 루트), 기존 시험의 기대값: 건드리지 않았다. 바꾼 파일은 정적 화면 파일 두 개, 새 시험 파일, properties.md 추가 절, handoff 파일뿐이다.
- `mesh/rules/*.py`, 공용 키: 바꾸지 않았다.

## 변이 검사

필요 없다. 제품 코드 `gateway/gateway`를 바꾸지 않았다. 바꾼 코드는 `web/harness/static`의 화면 파일과 시험이다. 변이 검사를 직접 돌리지 않았다.

## 기준과 커밋

- 기준: integration/r21 = feat/r21-multihost = `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480` (f10a873의 후손임을 `git merge-base --is-ancestor`로 확인)
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`
- 브랜치: `q750-harness-audit-detail`. push하지 않았다.
- 커밋: b0bf21f(초안·샘플), 657a061(화면 파일), 4bad10c(문구·CSS), 5b71c2a(시험), c3c1525(LIVE-P598), 마지막 보고서 커밋은 아래 줄
- 보고서 커밋 SHA: 877f5863d9a02371c3c49f7578dc33b59dcaff08 (이 SHA 줄만 더한 커밋이 그 다음에 하나 있다)
