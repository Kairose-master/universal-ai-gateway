보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.css` | 800px 이상에서 행 `tr[data-av-key]`와 `.av-open`의 `scroll-margin-top`이 `var(--guide-band-h, 58px)`이다. q904의 op·사유 줄바꿈, 열 제목, DOM id, `#audit`, `#audit-view`, 안내 띠 문구는 그대로다. |
| `web/harness/static/audit_view.js` | `select()`가 상세 포커스 뒤에 행을 `scrollIntoView({ block: 'nearest' })`로 맞추고, 상세 닫기가 상태 표시줄 아래로 내려가면 띠 아래 여유만큼만 `#harness`를 되돌린다. `go()`, 안내 문구, DOM id는 그대로다. |
| `web/harness/tests/test_guide_band_audit_rows.py` | `LIVE-P740`. 1440×810, 1920×1080, 1440×900의 다크와 라이트에서 첫 행 보기 단추 클릭 뒤 해시·사유의 교차와 잘린 높이가 0이다. `#audit` 이동과 `.av-table-wrap` 스크롤 경로의 기존 판정도 통과한다. 시드 42 감사 루트 재현은 기존 시험 그대로다. |
| `security/properties.md` | `LIVE-P740` 문장에 보기 클릭 경로와 세 크기를 보강한다. 새 속성 ID는 없다. |
| `handoff/ux-refs/after/q906-*.png` | 수정 전후 화면과 1440 레퍼런스 비교. |
| `handoff/q906-report.md` | 기준 SHA, 측정, 시험, 커밋. |

감사자가 볼 지점: 시드 42 감사 화면에서 해시 `c46b063c`, 사유 `ok`, 동작 `private.write` 행의 보기 단추를 누른 뒤 안내 띠가 그 행의 해시·사유·행 상자를 가리는 보이는 면적이 0인지. 1440×810, 1920×1080, 1440×900의 다크와 라이트에서 같은지. q895의 `#audit` 이동과 `.av-table-wrap` 160px 스크롤도 보이는 겹침이 0인지. 판정 배지(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지한다.

## 목표

HT_데모영상이 `665508b2` 영상에서 q895의 가림이 남은 것을 확인했다. 증거는 `media/harness-plaza/v2/work/6655-inspect/qa/banner-check.png`이다. 녹화는 첫 행(해시 `c46b063c`, 사유 `ok`, 동작 `private.write`)의 보기 단추를 클릭하고, 그 클릭으로 표가 스크롤된다. 이때 안내 띠가 그 행의 해시와 사유 `ok` 윗부분 절반을 가린다. q895는 `#audit`와 표 머리글에만 `scroll-margin-top`을 주었다. `LIVE-P740` 시험은 `#audit`로 이동하거나 `.av-table-wrap`을 스크롤할 때만 잰다. `audit_view.js`의 `go()`는 행에 `scrollIntoView({ block: 'nearest' })`를 쓰고, 단추 포커스 경로도 같다. 이 경로에는 여유가 없다. 행과 보기 단추에 안내 띠 높이만큼 `scroll-margin-top`을 주어 고친다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `46226e7f621c4f0fe91a011390e10e01389e6704`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

q895 병합 `0f88419f`, q904 병합 `6f8a71a9`, q894 병합 `b9e85027`는 이 팁의 조상이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q895의 `#audit` scroll-margin, `LIVE-P740`, q904의 op·사유 줄바꿈은 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q906`의 브랜치 `q906-guide-band-view-click-clear`는 `46226e7f621c4f0fe91a011390e10e01389e6704`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P740`이다.

## 변경

`web/harness/static/audit_view.css`의 800px 이상 구간에 행 `tr[data-av-key]`와 `.av-open`의 `scroll-margin-top: var(--guide-band-h, 58px)`를 더했다. q904의 op·사유 줄바꿈, 열 제목, DOM id, `#audit`, `#audit-view`, 안내 띠 문구, 끄기 단추, q894의 op 전문 표시는 그대로다.

행과 단추의 계산된 scroll-margin-top은 58px가 되었다. 보기 클릭은 `select()`가 `#av-detail`에 포커스를 주고, 그 포커스의 스크롤 대상은 행이 아니다. 여백을 넣은 뒤에도 1440×810 클릭의 해시 위는 68.36, 해시 보이는 높이는 11.95로 수정 전과 같았다. `select()`는 상세 포커스 다음에 그 행을 `scrollIntoView({ block: 'nearest' })`로 맞춘다. 이 호출이 행의 scroll-margin-top을 쓴다. 이어서 상세 닫기 단추의 아래가 `#statusbar`의 위보다 아래이면, 행 위와 안내 띠 아래 끝의 차이 안에서만 `#harness.scrollTop`을 올려 닫기 단추를 상태 표시줄 위로 둔다. `go()`의 호출과 안내 문구는 그대로다.

## 수정 전 측정

시드 42, 단계 19/19, 완료. 어댑터는 주인 A openai, 주인 B anthropic, 주인 C mcp이다. 감사 행 55, 교차 연결 17, 체인 검증 ok. 노드 루트는 gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`이다. 필터 없음의 첫 행은 gateway seq 0 `state.read` 해시 `0ab59d14`이다. 해시 `c46b063c`는 private-A seq 0 `private.write`, 사유 `ok`, 판정 허용이다. 증거 화면은 이 행이 순번 1이다. 노드 필터를 private-A로 두면 표시 6행의 첫 행이 그 해시이다. 안내 문구는 `안내 모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다.` 끄기 단추는 `안내 끄기`이다. 배지는 ✓ 허용, ⏳ 확인 대기이다. `#plaza-game`이 있고 `window.PlazaGame`는 object이다. 문서 가로 넘침은 0이다. 다크와 라이트의 상자 값은 같다. `#audit`와 머리글의 scroll-margin-top은 58px이고 행과 `.av-open`은 0px이다. 머리글 sticky top은 0px이다.

좌표는 뷰포트 기준 px이다. 레이아웃 겹침은 `#guide`와 대상 `getBoundingClientRect`의 교차 면적이다. 잘린 교차는 overflow로 자른 상자의 교차 면적이다. 보이는 높이는 그 자른 상자의 높이이다.

보기 클릭은 첫 행 `.av-open`의 `click()`이다. `go()` 경로는 표 감싸개를 맨 아래로 둔 뒤 그 행에 `scrollIntoView({ block: 'nearest' })`를 호출한 값이다.

| 화면 | 시점 | 띠 아래 | 행 위 | 해시 위 | 해시 높이 | 해시 보이는 높이 | 사유 위 | 사유 높이 | 사유 보이는 높이 | 행 레이아웃 겹침 | 해시 레이아웃 겹침 | 잘린 교차 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1440×810 | 보기 클릭 | 82 | 61.86 | 68.36 | 25.59 | 11.95 | 73.36 | 17 | 8.36 | 19616.97 | 1047.77 | 0 |
| 1920×1080 | 보기 클릭 | 82 | 331.86 | 338.36 | 25.59 | 25.59 | 343.36 | 17 | 17 | 0 | 0 | 0 |
| 1440×900 | 보기 클릭 | 58 | 151.86 | 158.36 | 25.59 | 25.59 | 163.36 | 17 | 17 | 0 | 0 | 0 |
| 1440×810 | 이동 | 82 | 662.86 | 669.36 | 25.59 | 25.59 |  |  |  | 0 | 0 | 0 |
| 1920×1080 | 이동 | 82 | 662.86 | 669.36 | 25.59 | 25.59 |  |  |  | 0 | 0 | 0 |
| 1440×900 | 이동 | 58 | 638.86 | 645.36 | 25.59 | 25.59 |  |  |  | 0 | 0 | 0 |
| 1440×810 | 스크롤 | 82 | 73.86 | 80.36 | 25.59 | 18.38 |  |  |  | 7928.97 | 126.02 | 0 |
| 1920×1080 | 스크롤 | 82 | 343.86 | 350.36 | 25.59 | 18.38 |  |  |  | 0 | 0 | 0 |
| 1440×900 | 스크롤 | 58 | 163.86 | 170.36 | 25.59 | 18.38 |  |  |  | 0 | 0 | 0 |

1440×810 보기 클릭에서 `#harness` 위는 82이고 행 위는 61.86이다. 해시와 사유 코드의 보이는 위는 82라 띠 아래 끝과 같다. 해시 보이는 높이는 11.95, 사유 코드 보이는 높이는 8.36이다. 글자 윗부분이 띠 경계에서 잘린다. 머리글 위는 -27.42이고 보이는 높이는 0이다. 1920×1080과 1440×900의 보기 클릭은 해시와 사유가 띠 아래에 있고 보이는 높이가 상자 높이와 같다.

1440×810 스크롤에서 행 레이아웃 겹침 7928.97은 감싸개가 행 상자를 자른 값이다. 머리글 위는 88.58이고 띠 아래 끝 82보다 아래이다. 머리글 겹침과 잘린 교차는 0이다. `go()`의 nearest 경로에서 1440×810 해시 위는 100.36이고 레이아웃 겹침은 0이다.

수정 전 화면은 `handoff/ux-refs/after/q906-before-view-*`, `q906-before-arrive-*`, `q906-before-scroll-*`이다.

## 수정 후 측정

같은 시드 42 완료 화면이다. 노드 루트는 수정 전과 같다. 노드 필터 private-A, 첫 표시 행 해시 `c46b063c`, 사유 `ok`, 동작 `private.write`이다. 안내 문구와 끄기 단추, 배지, `#plaza-game`, `window.PlazaGame`, 문서 가로 넘침 0은 유지된다. 행과 `.av-open`의 scroll-margin-top은 58px이다. 포커스는 `av-detail`이다. 다크와 라이트의 클릭 상자 값은 같다.

| 화면 | 시점 | 띠 아래 | 행 위 | 해시 위 | 해시 높이 | 해시 보이는 높이 | 사유 위 | 사유 높이 | 사유 보이는 높이 | 행 레이아웃 겹침 | 해시 레이아웃 겹침 | 잘린 교차 | 닫기 아래 | 상태 줄 위 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1440×810 | 보기 클릭 | 82 | 119.86 | 126.36 | 25.59 | 25.59 | 131.36 | 17 | 17 | 0 | 0 | 0 | 782.55 | 782.81 |
| 1920×1080 | 보기 클릭 | 82 | 331.86 | 338.36 | 25.59 | 25.59 | 343.36 | 17 | 17 | 0 | 0 | 0 | 994.55 | 1052.81 |
| 1440×900 | 보기 클릭 | 58 | 151.86 | 158.36 | 25.59 | 25.59 | 163.36 | 17 | 17 | 0 | 0 | 0 | 814.55 | 872.81 |

세 크기에서 해시와 사유 코드의 위는 안내 띠 아래 끝보다 아래이고, 보이는 높이는 상자 높이와 같고, 레이아웃 겹침과 잘린 교차는 0이다. 상세 닫기 단추의 아래는 상태 표시줄의 위 이하이다.

1440×810 보기 클릭에서 머리글 위는 30.58, 레이아웃 겹침은 2879.63, 보이는 높이는 37.86, 잘린 교차는 0이다. 행·해시·사유의 겹침은 0이다. 1920×1080과 1440×900의 보기 클릭에서 머리글 위는 띠 아래 끝보다 아래이고 머리글 레이아웃 겹침은 0이다.

이동과 160px 스크롤의 상자 값은 수정 전 표와 같다. 1440×810 이동의 행 위는 662.86, 1920×1080 이동은 662.86, 1440×900 이동은 638.86이다. 1440×810 스크롤의 행 레이아웃 겹침은 7928.97이고 잘린 교차는 0이며 머리글 위는 88.58이다. 같은 파일의 첫 뷰포트인 다크 1440×810 이동만 클릭 전에 행 위 560.86으로 잡혔고, 이어진 라이트 1440×810 이동은 662.86이다. 두 값 모두 띠 아래이며 레이아웃 겹침은 0이다.

수정 후 화면은 `q906-view-*`, `q906-arrive-*`, `q906-scroll-*`이다. 1440 비교 그림은 2896×900이고 가운데 간격은 16px이다. `q906-audit-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. `q906-audit-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 보기 클릭 화면이다.

## 시험

pytest는 `-n 1`로 한 파일씩 돌렸다. 박스 규칙에 따라 `-n 4` 표기는 `-n 2` 이하로 읽고, 이 파일의 Chromium 시험이 겹치지 않게 `-n 1`을 썼다.

| 대상 | 결과 |
| --- | --- |
| `web/harness/tests/test_guide_band_audit_rows.py` | 3 passed |
| `gateway/tests/test_docs_property_ids_defined.py` `test_design_docs_property_refs.py` `test_properties_test_paths.py` `test_properties_table_format.py` `test_properties_nodes_exist.py` | 통과 |
| `scripts/ui_spec_check.py` | chat, harness, mesh PASS |
| `scripts/ui_xss_lint.py` | 종료 0, ALLOW 목록 |
| `web/harness/tests/test_audit_view.py` `test_audit_op_column_full.py` `test_audit_op_reason_break.py` `test_audit_view_declutter.py` `test_guide.py` `test_audit_step_blank_rows.py` | 26 passed, 2 xfailed |

`test_live_p740_view_click_clears_first_row`는 `select()`에서 행 스크롤을 빼면 1440×810 다크에서 실패한다. 그때 해시 위는 42.78, 띠 아래는 82, 해시 레이아웃 겹침은 1965.92이다. 확인 뒤 그 삭제는 되돌렸다.

M1 18단계 감사 루트와 공식 S1~S3 핀은 건드리지 않았다. 측정된 시드 42 노드 루트는 `test_audit_step_blank_rows.py`의 `ROOTS`와 같다. `gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `0d610580` | 보고서 초안 |
| `fd60cb8e` | 수정 전 측정과 화면 |
| `f97e732a` | 행과 보기 단추 scroll-margin-top |
| `f0af6fd1` | 보기 클릭 뒤 행을 띠 아래로 되돌림 |
| `e02e4b1a` | LIVE-P740 문장과 시험 |
| `f874f0ae` | 수정 후 화면과 측정 |

기준 팁 `46226e7f621c4f0fe91a011390e10e01389e6704`. 브랜치 `q906-guide-band-view-click-clear`. push 하지 않았다.

## 레퍼런스

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용할 규칙은 고정 요소가 내용을 가리지 않는 것, 포커스 이동 시 대상이 가려지지 않는 것, 다크와 라이트를 둘 다 보는 것, 1440에서 가로로 넘치지 않는 것이다. 기존 배지 문구, 색, 글꼴, DOM 계약은 유지한다.

작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 1440 비교 그림의 다크 왼쪽은 `omp-tui-run.png`, 라이트 왼쪽은 `assistant-ui-chatgpt-clone-light.png`로 둔다.
