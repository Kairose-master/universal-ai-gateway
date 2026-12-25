보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q883-before-guide-1440-dark.png` | 수정 전 1440×900 다크. 시드 42, 단계 9, 주인 C 확인 대기. |
| `handoff/ux-refs/after/q883-before-guide-1440-light.png` | 수정 전 1440×900 라이트. |
| `handoff/ux-refs/after/q883-before-guide-390-dark.png` | 수정 전 390×844 다크. |
| `handoff/ux-refs/after/q883-before-guide-390-light.png` | 수정 전 390×844 라이트. |
| `handoff/ux-refs/after/q883-before-guide-390x900-dark.png` | 수정 전 390×900 다크. |
| `handoff/ux-refs/after/q883-before-guide-390x900-light.png` | 수정 전 390×900 라이트. |
| `handoff/ux-refs/after/q883-guide-1440-dark.png` | 1440 비교. 왼쪽은 `omp-tui-run.png`, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q883-guide-1440-light.png` | 1440 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`, 오른쪽은 하네스. 2896×900. |
| `handoff/ux-refs/after/q883-guide-390-dark.png` | 390×844 다크. 측정 화면과 같다. |
| `handoff/ux-refs/after/q883-guide-390-light.png` | 390×844 라이트. 측정 화면과 같다. |
| `handoff/ux-refs/after/q883-guide-390x900-dark.png` | 390×900 다크. 측정 화면과 같다. |
| `handoff/ux-refs/after/q883-guide-390x900-light.png` | 390×900 라이트. 측정 화면과 같다. |
| `handoff/q883-report.md` | 측정, 시험, 커밋 SHA. |

감사자가 볼 지점: 안내 문구와 `안내 끄기` 단추의 겹침 면적은 0이고, 둘 다 `#guide` 안에 있다. 390에서 문구는 줄바꿈된다. 단추 높이는 44px이다. DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지했다. 안내 문구 원문과 끄기 단추 문구는 유지했다. q873 `placeChip`과 칩 장애물, q881 `plaza_layout.css`, q882 `audit_view.css`, q880 확인 카드 안내 문구, q879 `plaza_game.css`는 그대로다. `guide.css`도 그대로다. M1 18단계 감사 루트와 공식 S1~S3 핀은 유지했다. `gateway/gateway`는 그대로라 변이 검사는 필요하지 않다.

## 목표

시드 42 광장 화면의 안내 띠에서 긴 안내 문구와 `안내 끄기` 단추가 1440이나 390에서 서로 붙거나 겹칠 수 있다. 띠 안의 문구가 줄바꿈되고 단추(최소 높이 44px)와 겹침 면적이 0이며, 둘 다 띠 상자 안에 있게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f6e94ca328baacc8f9f686fc21bcdc8542bd98c3`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. `placeChip`은 로컬 `integration/r21`의 `guide.js`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q883`의 브랜치 `q883-guide-band-clears-toggle`는 `f6e94ca328baacc8f9f686fc21bcdc8542bd98c3`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 겹침과 넘침이 0이라 새 속성 행은 정의하지 않았다.

## 수정 전 측정

시드 42 재현. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 실행 m9. 단계 9가 현재 행이고 배지는 `⏳ 확인 대기`이다. 안내 단계는 `confirm`이고 안내는 켜져 있다. 문구는 `9번 단계가 주인 C의 확인을 기다리므로 주인 C 확인을 누른다.`이다. 단추 문구는 `안내 끄기`이다. 범례는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. 광장 이름표는 주인 A, 주인 B, 주인 C이다. 상태 줄 루트는 `d71b1f4a7`이다. 스크롤은 0이다. 다크와 라이트의 상자는 같다.

상자는 `left, top, width×height`이고 단위는 px다. 겹침은 문구 글자 상자와 단추 상자의 교집합 면적이다. 줄 겹침은 문구의 줄 상자와 단추 상자의 교집합이다. 메시지 간격은 `#guide-message` 상자와 단추 상자의 간격이고, 문구 간격은 `.guide-text` 상자와 단추 상자의 간격이다.

| 화면 | 띠 | 문구 | 줄 | 단추 | 겹침 | 줄 겹침 | 문구 간격 | 메시지 간격 | 띠 넘침 | 문서 가로 넘침 |
| --- | --- | --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 1440×900 | 330, 24, 1040×58 | 390.67, 43, 390.25×19 | 1 | 1267.67, 31, 89.33×44 | 0 | 0 | 486.75 | 12 | 0 | 0 |
| 390×844 | 16, 76, 358×62 | 29, 85, 222.92×43 | 2 | 271.67, 85, 89.33×44 | 0 | 0, 0 | 19.75 | 12 | 0 | 0 |
| 390×900 | 16, 76, 343×86 | 29, 85, 210.94×67 | 3 | 256.67, 97, 89.33×44 | 0 | 0, 0, 0 | 16.73 | 12 | 0 | 0 |

390×844는 `mobile` 뷰포트다. 390×900은 같은 너비의 데스크톱 뷰포트다. 세 화면에서 문구, 배지 `안내`, 메시지, 단추는 `#guide` 안에 있다. 단추 계산 높이는 44이고 `min-height`는 `44px`이다. 문구 `white-space`는 `normal`이고 띠 `flex-wrap`은 `wrap`, `gap`은 `12px`이다. 390×900의 세 줄 상자는 76.67, 85, 161.42×19와 29, 109, 210.94×19와 29, 133, 17.89×19이다. 셋째 줄은 단추 아래쪽과 세로로 걸치나 가로는 단추 왼쪽과 209.78px 떨어져 있다.

## 판정

겹침 면적과 띠 넘침, 문서 가로 넘침이 0이다. 390에서 문구는 두 줄 또는 세 줄로 줄바꿈된다. 단추 높이는 44px이고 문구와 단추는 띠 안에 있다. `web/harness/static/guide.css`는 그대로 두었다. `placeChip`과 칩 장애물 목록도 그대로다. 새 속성 행과 새 시험은 추가하지 않았다.

## 스크린샷

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. `q883-guide-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. `q883-guide-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 주인 C 확인 대기 화면이다. 390 파일은 뷰포트 전체다. 측정 화면과 이름 있는 390 파일의 바이트는 같다.

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 터치 대상 최소 44px, 인접 간격 8px 이상, 본문 대비 4.5:1, 내용이 뷰포트 너비 안에 있는 것, 다크와 라이트를 둘 다 보는 것이다. 기존 색 토큰과 글꼴은 유지했다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다.

## 시험

```text
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_chip_reason.py -q -n 2
```

- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. FAIL 0, ALLOW 15이다.
- `web/harness/tests/test_guide.py`는 7건 통과, 1건 xfail, 9.57초이다. xfail은 기존 `test_live_p597_done_points_to_visible_roots`이다. `LIVE-P597` 기대값은 바꾸지 않았다.
- `web/harness/tests/test_guide_chip_reason.py` 1건이 6.33초에 통과했다. `LIVE-P719`이다. 기대값은 바꾸지 않았다.

`guide.css`를 고치지 않아 새 속성 시험은 없다. `gateway/gateway` 제품 코드는 그대로다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. pytest 병렬은 `-n 2`로 두었고, 파일은 하나씩 실행했다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `825cf7179f8084723be5b53410d6f0b0c8638531` | 보고서 초안 |
| `96c6abd1194eabcbe9e73665f3e2feb704a311c4` | 측정과 비교 화면 |

보고서 본문 커밋은 `96c6abd1194eabcbe9e73665f3e2feb704a311c4`이다.
