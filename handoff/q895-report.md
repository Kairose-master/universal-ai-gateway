보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/guide.css` | `:root`에 `--guide-band-h: 58px`만 추가했다. 끄기 단추 44px, 세로 패딩 12px, 테두리 2px의 합이다. 안내 문구, 끄기 단추, 색, q873 `placeChip`과 칩 장애물은 그대로다. |
| `web/harness/static/audit_view.css` | `@media (min-width: 800px)`에서 `#audit`와 `.av-table thead th`의 `scroll-margin-top`을 `var(--guide-band-h, 58px)`로 두고 머리글 `top`은 0이다. q894 op 칸 규칙(`td:nth-child(7)`)은 그대로다. |
| `web/harness/tests/test_guide_band_audit_rows.py` | `LIVE-P740`. 겹침과 scroll-margin, 시드 42 감사 루트 재현. 시험 문서의 속성 ID는 (속성 ID 없음)이다. |
| `security/properties.md` | `LIVE-P740` 정의와 시험 노드. |
| `handoff/ux-refs/after/q895-*.png` | 수정 전후 화면과 1440 레퍼런스 비교. |
| `handoff/q895-report.md` | 기준 SHA, 측정, 시험, 커밋. |

감사자가 볼 지점: 1440×810과 1920×1080의 다크와 라이트에서 `#audit`로 이동한 직후 표 머리글과 첫 행이 `#guide` 아래에 있고 교차 면적이 0인지. `.av-table-wrap`을 `#harness` 위에 맞춘 뒤 wrap scrollTop을 160으로 둔 뒤 머리글 교차가 0이고 첫 행의 보이는 교차가 0인지. 1440×810 스크롤에서 첫 행 레이아웃 상자의 교차 8324.66이 남는지. 그 상자는 표 감싸개 overflow 밖에 있고 그려진 교차는 0이다. 800px 이상에서 `#audit`와 머리글의 scroll-margin-top이 58px이고 머리글 sticky top이 0인지. 안내 문구, 끄기 단추, q873 `placeChip`과 칩 장애물, q883 측정, q894 op 칸, 판정 배지(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`이 그대로인지. 시드 42 재현 시험이 기존 `ROOTS`와 같은지.

## 목표

HT_데모영상 `d7845102` 장면 13에서 감사 표를 스크롤하면 위에 고정된 안내 띠(`#guide`)가 표의 첫 행을 가린다. 1440×810과 1920×1080에서 감사로 이동하거나 표를 스크롤해도 표 머리글과 첫 행이 안내 띠 아래에 보이게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `337402261033b1285b70a85ab49e9a166b2f2f10`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다. 보고서 본문을 쓰는 시점의 `wt-r21` HEAD는 `d3cc029ea04d6474f89f1f58f51688a0a7d05249`이다. 작업 사본은 `337402261033b1285b70a85ab49e9a166b2f2f10`에 두고 다시 얹지 않았다.

q894 병합 `b9e85027`, q873 `placeChip`, q883 안내 띠 측정은 `33740226`의 조상이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q873 `placeChip`, q883 측정, q894 `audit_view.css` op 칸은 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q895`의 브랜치 `q895-guide-band-clears-audit-rows`는 `337402261033b1285b70a85ab49e9a166b2f2f10`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P740`이다.

## 수정

안내 띠는 `#guide-root` 안에 있고 `main#harness`의 앞 형제이다. 800px 이상에서 `#guide-root`는 줄어들지 않고 `#harness`가 스크롤된다. 띠의 테두리 상자는 58px이고 `#harness`의 위와 맞닿는다. 표의 스크롤포트는 `.av-table-wrap`이다. 머리글 sticky의 기준 상자는 그 감싸개라 `top`은 0으로 두었다. 띠 높이는 `#audit`와 머리글의 `scroll-margin-top`에 넣었다. `#harness`의 `scroll-padding-top` 12px와 더해 `#audit`로 이동하면 구역 위가 스크롤포트 위보다 70px 아래에 온다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다.

## 수정 전 측정

시드 42, 다음 단계 13, 완료 아님. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 감사 행 36, 연결 12, 체인 검증 ok. 노드 루트는 gateway `sha256:17496893e`, private-A `sha256:cbbfce973`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:43384baa3`. 이 값은 장면 13의 루트이다. M1 18단계 루트와 공식 S1~S3 핀은 시험 기대값 그대로 두었다.

안내 문구는 `안내 13번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다.` 끄기 단추는 `안내 끄기`. 띠는 1040×58이다. 1440×810과 1920×1080에서 띠의 위는 24, 아래 끝은 82이고 `#harness`의 위는 82이다. 1440×900에서 띠의 위는 0, 아래 끝은 58이고 `#harness`의 위는 58이다. 데스크톱 `#audit`의 scroll-margin-top은 0px이고 머리글 sticky top은 0px이다.

좌표는 뷰포트 기준 px이다. 레이아웃 겹침은 `#guide`와 대상 `getBoundingClientRect`의 교차 면적이다. 보이는 겹침은 overflow로 잘린 상자의 교차 면적이다. 스크롤은 wrap scrollTop을 0으로 두고 표 위가 `#harness` 위에 오게 맞춘 뒤 wrap scrollTop을 160으로 둔 값이다.

| 화면 | 시점 | 머리글 y | 첫 행 y | 레이아웃 겹침 머리글 | 레이아웃 겹침 첫 행 | 보이는 겹침 |
| --- | --- | --- | --- | --- | --- | --- |
| 1440×810 다크 | 이동 | 407.6 | 496.9 | 0 | 0 | 0 |
| 1440×810 다크 | 스크롤 | 88.2 | 73.5 | 0 | 8324.66 | 0 |
| 1440×810 라이트 | 이동 | 447.2 | 536.5 | 0 | 0 | 0 |
| 1440×810 라이트 | 스크롤 | 88.2 | 73.5 | 0 | 8324.66 | 0 |
| 1920×1080 다크 | 이동 | 407.6 | 496.9 | 0 | 0 | 0 |
| 1920×1080 다크 | 스크롤 | 358.2 | 343.5 | 0 | 0 | 0 |
| 1920×1080 라이트 | 이동 | 515.2 | 604.5 | 0 | 0 | 0 |
| 1920×1080 라이트 | 스크롤 | 358.2 | 343.5 | 0 | 0 | 0 |
| 1440×900 다크 | 이동 | 491.2 | 580.5 | 0 | 0 | 0 |
| 1440×900 다크 | 스크롤 | 178.2 | 163.5 | 0 | 0 | 0 |
| 1440×900 라이트 | 이동 | 491.2 | 580.5 | 0 | 0 | 0 |
| 1440×900 라이트 | 스크롤 | 178.2 | 163.5 | 0 | 0 | 0 |

1440×810 스크롤에서 첫 행 위는 73.5, 띠 아래 끝은 82, 표 감싸개 위는 87.2, 머리글 위는 88.2이다. 첫 행의 보이는 높이는 72.9이고 보이는 겹침은 0이다. 1920×1080 스크롤에서 표 감싸개 위는 357.2라 첫 행이 띠 아래에 남는다.

화면은 `q895-before-arrive-audit-*`와 `q895-before-scroll-audit-*`이다.

## 수정 후 측정

같은 시드 42, 단계 13, 같은 노드 루트, 같은 안내 문구, 같은 끄기 단추이다. scroll-margin-top은 58px, 머리글 sticky top은 0px이다. 첫 행 높이는 86.6이다.

| 화면 | 시점 | `#audit` y | 머리글 y | 첫 행 y | 첫 행 아래 | 레이아웃 겹침 머리글 | 레이아웃 겹침 첫 행 | 보이는 겹침 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×810 다크·라이트 | 이동 | 152.0 | 573.2 | 662.5 | 749.0 | 0 | 0 | 0 |
| 1440×810 다크·라이트 | 스크롤 | -277.0 | 88.2 | 73.5 | 160.0 | 0 | 8324.66 | 0 |
| 1920×1080 다크 | 이동 | 152.0 | 573.2 | 662.5 | 749.0 | 0 | 0 | 0 |
| 1920×1080 라이트 | 이동 | 84.0 | 505.2 | 594.5 | 681.0 | 0 | 0 | 0 |
| 1920×1080 다크·라이트 | 스크롤 | -7.0 | 358.2 | 343.5 | 430.0 | 0 | 0 | 0 |
| 1440×900 다크·라이트 | 이동 | 128.0 | 549.2 | 638.5 | 725.0 | 0 | 0 | 0 |
| 1440×900 다크·라이트 | 스크롤 | -187.0 | 178.2 | 163.5 | 250.0 | 0 | 0 | 0 |

1440×810과 1920×1080 다크의 이동에서 `#audit` 위 152는 띠 아래 끝 82, `#harness` scroll-padding 12, scroll-margin 58의 합과 같다. 1440×900의 128은 띠 아래 끝 58에 같은 12와 58을 더한 값이다. 1920×1080 라이트 이동의 `#audit` 위는 84이고 띠 아래 끝 82보다 아래이다. 첫 행 아래는 681이라 1080 뷰포트 안에 있다. 1440×810 이동의 첫 행 아래는 749이라 810 뷰포트 안에 있다.

1440×810 스크롤의 첫 행 레이아웃 겹침 8324.66은 수정 전과 같다. 머리글 겹침과 보이는 겹침은 0이다. 머리글 위 88.2는 띠 아래 끝 82보다 아래이다. wrap scrollTop 160은 첫 행 상자를 감싸개 위로 올려 두고, 감싸개가 그 상자를 잘라 띠와 그려진 교차는 없다.

화면은 `q895-arrive-audit-*`와 `q895-scroll-audit-*`이다. 1440 비교 그림은 2896×900이고 가운데 간격은 16px이다. `q895-audit-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. `q895-audit-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 이동 직후 감사 화면이다.

## 시험

명령은 `/home/box/gate-venv-t/bin/python -m pytest`이다. Chromium이 들어 있는 파일은 한 프로세스에서 순서대로 돌렸다. 속성 문서 시험만 `-n 2`를 썼다.

| 명령 | 결과 |
| --- | --- |
| `web/harness/tests/test_guide_band_audit_rows.py -q` | 2 passed in 13.46s |
| `web/harness/tests/test_guide.py web/harness/tests/test_guide_chip_reason.py -q` | 8 passed, 1 xfailed in 14.18s |
| `web/harness/tests/test_audit_op_column_full.py -q` | 2 passed in 13.45s |
| `gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_table_format.py -q -n 2` | 종료 코드 0 |
| `scripts/ui_spec_check.py` | 종료 코드 0, chat·harness·mesh FAIL 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0, FAIL 0 |

`test_guide.py`의 xfail은 `test_live_p597_done_points_to_visible_roots`이다. q749 보고서 결함 2로 등록된 strict xfail이고 이번 수정 기대값과 무관하다. `LIVE-P597`, `LIVE-P719`, `LIVE-P739` 시험은 통과했다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다.

## 커밋

브랜치 `q895-guide-band-clears-audit-rows`. push하지 않았다.

| SHA | 내용 |
| --- | --- |
| `e3acef1057d68ecaf3a5a87791d98aaacf156913` | 보고서 초안 |
| `d606e83e3b43cb8c91e88f0d816fe22e89b29006` | 수정 전 측정과 화면 |
| `4e4394a095c240d9e1795553027de46800863365` | `--guide-band-h`와 scroll-margin |
| `095d52dd4dd51fb940cbba8d3406479ac4b483cc` | `LIVE-P740` 정의와 시험 |
| `f206f4b89766ca862692733faf167b9f30f8e21c` | 수정 후 화면과 1440 비교 |

| `2efd43f56cc4db13de08bb31de809eb7228816aa` | 보고서 본문 |

이 표를 담은 커밋의 SHA는 `git -C /workspace/kakao-gateway/wt-q895 log -1 --format=%H`로 본다.
