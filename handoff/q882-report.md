보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.css` | 1440×810에서 peer8 머리글 전문과 peer 해시가 칸·표 영역 안에 보이고, assistant-A가 한 줄이다. 긴 사유는 칸 안에서 줄바꿈하고 말줄임하지 않는다. 열 제목, DOM id, `#audit`, `#audit-view`는 유지한다. |
| `web/harness/tests/test_audit_peer_header_1440.py` | `LIVE-P728`. 시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다. |
| `security/properties.md` | `LIVE-P728` 정의와 시험 노드. |
| `handoff/q882-report.md` | 측정, 시험, 커밋 SHA. |
| `handoff/ux-refs/after/q882-*.png` | 수정 전·후 1440×810·1440×900 다크·라이트와 1440 레퍼런스 비교. |

감사자가 볼 지점: 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지한다. q863 사유 칸 줄바꿈과 한글 앞·영문 뒤, q866 공개 단계 번호, q861 거부 필터 높이는 유지한다. `audit_view.js`의 단계 연결, q881 `plaza_layout.css`, q878 단계 목록, q876 `harness.js`는 변경하지 않는다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지한다. `gateway/gateway` 제품 코드는 변경 예정이 없어 변이 검사는 통합 담당 범위 밖으로 둔다.

## 목표

HT_데모영상이 `6f0e143e`로 다시 찍은 장면 13의 1440×810 감사 표에서, 사유 칸이 넓어진 뒤 오른쪽 peer8 머리글이 `pee`로 잘리고 peer 해시 일부가 화면 밖으로 나간다. assistant-A도 두 줄로 나뉜다. 같은 폭에서 peer8 머리글 전문, peer 해시(보이는 짧은 16진수), assistant-A가 한 줄에 들어가게 한다. 긴 사유는 칸 안에서 줄바꿈하고 말줄임하지 않는다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `93e85996ed32dfcea8ba9fbb69a2e79fa0257384`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

q877 병합 커밋 `c543a880`은 이 팁의 조상이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q877의 `audit_view.css`와 `LIVE-P723`은 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q882`의 브랜치 `q882-audit-peer-header-fits-1440x810`는 `93e85996ed32dfcea8ba9fbb69a2e79fa0257384`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P728`이다. 시험 노드는 `web/harness/tests/test_audit_peer_header_1440.py::test_live_p728_same_seed_audit_root`이다.

## 변경 예정

`web/harness/static/audit_view.css`만 레이아웃을 고친다. 1440×810에서 peer8 머리글과 peer 해시가 칸과 `.av-table-wrap` 안에 보이고, actor 칸의 assistant-A가 한 줄이다. 열 제목, DOM id, `#audit`, `#audit-view`는 유지한다. `audit_view.js`의 단계 연결은 바꾸지 않는다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 단계 13은 `waiting_confirm`, 확인 주인은 주인 A, 감사 행 36, 교차 연결 12, 체인 검증 통과, 상태 줄 루트 `17496893e`이다. `#audit`로 `#harness`를 스크롤하고 `.av-table-wrap`의 `scrollLeft`와 `scrollTop`은 0이다. 다크와 라이트의 칸 너비, 넘침, assistant-A 줄 수는 같다. 문서 가로 넘침은 0이다. 표 안 가로 넘침이 있다.

표 영역은 `.av-table-wrap`이다. `scrollW`는 표 내용 너비, `clientW`는 보이는 너비다. 1920×1080도 표 영역 너비는 1440과 같다.

| 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 | 세로 scrollH / clientH |
| --- | --- | ---: | ---: | ---: | --- |
| 1440×810 | 347, 446.2, 991, 520 | 1077 | 974 | 103 | 3484 / 503 |
| 1440×900 | 347, 446.2, 991, 520 | 1077 | 974 | 103 | 3484 / 503 |
| 1920×1080 | 587, 446.2, 991, 520 | 1077 | 974 | 103 | 3484 / 503 |

열 너비는 세 뷰포트가 같다. 단위는 px다. 머리 줄은 글자 상자의 줄 수다.

| 열 | 너비 | 머리 줄 | 1440×810에서 표 안에 보이는 머리 글자 |
| --- | ---: | ---: | --- |
| 상세 | 56 | 1 | 상세 |
| 전체 순번 | 39.7 | 2 | 전체 순번 |
| 단계 | 39.7 | 1 | 단계 |
| 노드 | 80 | 1 | 노드 |
| 노드 내 순번 | 39.7 | 3 | 노드 내 순번 |
| actor | 80 | 1 | actor |
| op | 138.1 | 1 | op |
| decision | 112.7 | 1 | decision |
| reason | 300 | 1 | reason |
| hash8 | 88.8 | 1 | hash8 |
| peer8 | 102.8 | 1 | 없음 |

1440×810 다크에서 peer8 머리 상자는 1322.6, 503.2, 102.8×89.3이다. 표의 보이는 오른쪽 끝은 약 1322이다. 머리글 `peer8`의 글자 상자는 그 끝 밖에 있어 보이는 글자와 걸친 글자가 없다. peer 해시 `d99b4671`의 코드 상자는 1335.6, 956.5, 76.8×21이고 칸 상자는 1322.6, 938.8, 102.8×105이다. 해시 글자도 표의 보이는 가로 영역 밖에 있다. 첫 행 hash8 `0ab59d14`의 코드 상자는 1239.8, 599, 76.8×25.6이고 표 안에 전문이 보인다. `assistant-A` 칸은 603, 679, 80×86.6이고 글자는 두 줄이다. 보이는 글자는 `assistant-A` 전문이다. 긴 사유 `pending_owner_approval` 칸은 933.8, 1130.4, 300×86.6이고 `text-overflow`는 clip이다.

수정 전 화면은 `handoff/ux-refs/after/q882-before-audit-1440x810-dark.png`, `q882-before-audit-1440x810-light.png`, `q882-before-audit-1440x900-dark.png`, `q882-before-audit-1440x900-light.png`, `q882-before-audit-1920x1080-dark.png`, `q882-before-audit-1920x1080-light.png`이다.

## 수정

`web/harness/static/audit_view.css`만 바꿨다. 커밋은 `a2eeca776c397c33bdc6620f08e8c4f26cc099c8`이다.

사유 칸 `#audit .av-table td:nth-child(9)`의 너비는 auto, 최소 8em, 최대 22em이다. 접힘 `.av-fold`의 너비는 100%이다. 사유 본문, 한글 설명, 영문 코드의 `overflow-wrap`은 anywhere이다. 한글 설명은 `order: -1`, 16px이고 영문 코드는 12px이다.

너비 600px 이상에서 `#audit .av-table`의 너비는 100%이다. actor 칸은 `white-space: nowrap`, `min-width: max-content`이다. peer8 머리글은 `white-space: nowrap`이다.

`@media (max-width: 599px)` 블록은 그 뒤에 있다. 거부 필터 규칙 `.av:has(#av-decision option[value="deny"]:checked) .av-table-wrap { max-height: none; }`은 그대로다. 열 제목, `#audit`, `#audit-view`, `audit_view.js`는 그대로다.

## 수정 후 측정

재현 조건은 수정 전과 같다. 단계 13, 확인 주인 A, 행 36, 교차 연결 12, 체인 통과, 상태 줄 루트 `17496893e`이다. `#audit`로 `#harness`를 스크롤하고 `.av-table-wrap`의 `scrollLeft`와 `scrollTop`은 0이다. 다크와 라이트의 칸 너비와 넘침은 같다. 문서 가로 넘침은 0이다. 표 가로 넘침은 0이다. 가로 스크롤막대가 사라져 보이는 세로 높이는 503에서 518이 되었다. `scrollH`는 3484이다.

| 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 | 세로 scrollH / clientH |
| --- | --- | ---: | ---: | ---: | --- |
| 1440×810 | 347, 446.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |
| 1440×900 | 347, 446.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |
| 1920×1080 | 587, 446.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |

열 너비는 세 뷰포트가 같다. 단위는 px다.

| 열 | 너비 | 머리 줄 | 1440×810에서 표 안에 보이는 머리 글자 |
| --- | ---: | ---: | --- |
| 상세 | 56 | 1 | 상세 |
| 전체 순번 | 43.4 | 2 | 전체 순번 |
| 단계 | 39.7 | 1 | 단계 |
| 노드 | 80 | 1 | 노드 |
| 노드 내 순번 | 45.5 | 3 | 노드 내 순번 |
| actor | 122.5 | 1 | actor |
| op | 138.1 | 1 | op |
| decision | 112.7 | 1 | decision |
| reason | 133 | 1 | reason |
| hash8 | 94.5 | 1 | hash8 |
| peer8 | 108.6 | 1 | peer8 |

1440×810에서 peer8 머리 상자는 1213.4, 503.2, 108.6×89.3이다. 보이는 글자는 `peer8` 전문이고 걸친 글자는 없다. 줄 수는 1이다. 1920×1080에서 같은 머리 상자는 1453.4, 503.2, 108.6×89.3이고 보이는 글자도 `peer8` 전문이다.

첫 행들의 peer 칸은 비어 있다. peer 코드가 있는 첫 행을 표 영역 위쪽에 두고 글자 상자를 재면 해시 `d99b4671`의 코드 상자는 1440에서 1226.4, 너비 76.8이고 1920에서 1466.4, 너비 76.8이다. 보이는 글자는 `d99b4671` 전문이고 걸친 글자는 없다. 이때 가로 넘침은 0이고 peer8 머리도 `peer8` 전문이 보인다.

`assistant-A` 칸은 1440에서 612.5, 679, 122.5×86.6이고 글자는 한 줄이다. 1920에서 x는 852.5이고 너비와 줄 수는 같다.

긴 사유 `pending_owner_approval` 칸은 1440에서 985.9, 1130.4, 133×86.6이고 `text-overflow`는 clip이다. `reasons.js`의 TEXT에 이 코드의 한글 설명이 없어 영문 코드만 보인다. 1440×810 다크에서 그 행을 표 안에 두면 코드가 칸 안에서 `pending_owner_ap`와 `proval`로 두 줄이 된다. 한글 설명이 있는 코드의 `p`는 `order: -1`, 16px이고 영문 코드는 12px이다.

열 제목은 상세, 전체 순번, 단계, 노드, 노드 내 순번, actor, op, decision, reason, hash8, peer8이다. `#audit`와 `#audit-view`가 있다.

수정 후 화면은 `q882-audit-1440x810-dark.png`, `q882-audit-1440x810-light.png`, `q882-audit-1440x900-dark.png`, `q882-audit-1440x900-light.png`, `q882-audit-1920x1080-dark.png`, `q882-audit-1920x1080-light.png`이다. peer 행을 표 위에 둔 화면은 `q882-audit-peer-1440x810-dark.png`, `q882-audit-peer-1440x810-light.png`, `q882-audit-peer-1440x900-dark.png`, `q882-audit-peer-1440x900-light.png`, `q882-audit-peer-1920x1080-dark.png`, `q882-audit-peer-1920x1080-light.png`이다.

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. `q882-audit-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. `q882-audit-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 감사 화면이다.

## 시험

```text
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_peer_header_1440.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_table_fit_390.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_step_blank_rows.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest \
  gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_nodes_exist.py \
  gateway/tests/test_properties_test_paths.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view_declutter.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_reason_korean_first.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
```

- `test_audit_peer_header_1440.py` 1건이 12.81초에 통과했다. 두 실행의 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다.
- `test_audit_table_fit_390.py` 1건이 12.60초에 통과했다. `LIVE-P723`이다. 노드 루트는 위와 같다.
- `test_audit_step_blank_rows.py` 1건이 12.86초에 통과했다. `LIVE-P712`이다. 노드 루트는 위와 같다.
- 속성 문서 시험 다섯 파일은 120건 통과, 종료 코드 0이다.
- `test_audit_view.py`는 13건 통과, 1건 xfail, 10.78초이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. `test_live_p707_deny_filter_rows_visible`, `test_live_p709_reason_cell_full_text`, `test_live_p701_audit_step_column`이 포함되어 통과했다. 기대값은 바꾸지 않았다.
- `test_audit_view_declutter.py` 1건이 14.89초에 통과했다.
- `test_reason_korean_first.py` 2건이 16.05초에 통과했다.
- M1 18단계 핀 `test_live_p325_m1_twice_matches_pin` 1건은 4.35초에 통과했다. 공식 S1~S3 q94 루트 시험 `test_s1_p19_q94_roots_unchanged_by_c16`은 종료 코드 0이다. 기대값은 바꾸지 않았다.
- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. FAIL 0, ALLOW 15이다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `ad72339420acdf95315a549b4cdba94fe9fcb685` | 보고서 초안 |
| `4c5fb4c5dac6663bce6f7c7f5e355d78caca6545` | 수정 전 측정과 화면 |
| `a2eeca776c397c33bdc6620f08e8c4f26cc099c8` | 1440×810 peer8·해시·assistant-A |
| `13785fcd40db205f8998b7bd80824e6c2f831110` | 수정 후 화면과 측정 |
| `0add82fdfeaf79210851c4ab3a614cfbe724700d` | LIVE-P728과 시드 42 시험 |
| `c9e517ea9e1e999512adbe6260c8adda8b3a47d5` | 보고서 본문 |

보고서 본문 커밋은 `c9e517ea9e1e999512adbe6260c8adda8b3a47d5`이다.

## 레퍼런스

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용할 규칙은 내용이 뷰포트 너비 안에 들어가 가로로 잘리지 않는 것, 본문 대비 4.5:1, 다크와 라이트를 둘 다 보는 것, 1440에서 표가 가로로 넘치지 않는 것이다. 긴 사유는 말줄임 없이 칸 안에서 줄바꿈한다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 비교 그림의 다크 왼쪽은 `omp-tui-run.png`, 라이트 왼쪽은 `assistant-ui-chatgpt-clone-light.png`로 둔다.
