보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/ux-refs/after/q884-before-wait-1440-dark.png` | 수정 전 1440×900 다크. 시드 42, 단계 9, 주인 C 확인 대기. 뷰포트. |
| `handoff/ux-refs/after/q884-before-wait-1440-light.png` | 수정 전 1440×900 라이트. 상자는 다크와 같다. |
| `handoff/ux-refs/after/q884-before-wait-390-dark.png` | 수정 전 390×844 다크. `.workspace` 스크롤 953. |
| `handoff/ux-refs/after/q884-before-wait-390-light.png` | 수정 전 390×844 라이트. |
| `handoff/ux-refs/after/q884-before-other-1440-dark.png` | 수정 전 1440×900 다크. `다른 주인이 대신 확인 시도` 뒤. |
| `handoff/ux-refs/after/q884-before-other-1440-light.png` | 수정 전 1440×900 라이트. 대신 확인 뒤. |
| `handoff/ux-refs/after/q884-before-other-390-dark.png` | 수정 전 390×844 다크. 대신 확인 뒤. |
| `handoff/ux-refs/after/q884-before-other-390-light.png` | 수정 전 390×844 라이트. 대신 확인 뒤. |
| `handoff/ux-refs/after/q884-wait-1440-dark.png` | 1440 비교. 왼쪽은 `omp-tui-run.png`, 간격 16px, 오른쪽은 대기 화면. 2896×900. |
| `handoff/ux-refs/after/q884-wait-1440-light.png` | 1440 비교. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`, 오른쪽은 대기 화면. 2896×900. |
| `handoff/ux-refs/after/q884-wait-390-dark.png` | 390×844 다크 대기. `q884-before-wait-390-dark.png`와 바이트가 같다. |
| `handoff/ux-refs/after/q884-wait-390-light.png` | 390×844 라이트 대기. 수정 전 파일과 바이트가 같다. |
| `handoff/ux-refs/after/q884-other-1440-dark.png` | 1440 비교. 대신 확인 뒤. 2896×900. |
| `handoff/ux-refs/after/q884-other-1440-light.png` | 1440 비교. 대신 확인 뒤. 2896×900. |
| `handoff/ux-refs/after/q884-other-390-dark.png` | 390×844 다크. 대신 확인 뒤. 수정 전 파일과 바이트가 같다. |
| `handoff/ux-refs/after/q884-other-390-light.png` | 390×844 라이트. 대신 확인 뒤. 수정 전 파일과 바이트가 같다. |
| `handoff/ux-refs/after/q884-confirm-1440-dark.png` | `q884-other-1440-dark.png`와 바이트가 같다. |
| `handoff/ux-refs/after/q884-confirm-1440-light.png` | `q884-other-1440-light.png`와 바이트가 같다. |
| `handoff/ux-refs/after/q884-confirm-390-dark.png` | `q884-other-390-dark.png`와 바이트가 같다. |
| `handoff/ux-refs/after/q884-confirm-390-light.png` | `q884-other-390-light.png`와 바이트가 같다. |
| `handoff/q884-report.md` | 기준 SHA, 상자, 44px, 겹침, 검사, 커밋. |

감사자가 볼 지점: 시드 42 주인 C 확인 대기와 `다른 주인이 대신 확인 시도` 뒤, 390×844에서 확인 단추 네 개가 두 줄로 카드 테두리 안에 있고 각 단추의 가로·세로는 44px 이상이다. 1440×900에서는 한 줄이다. 점선 강조와 단추 글자의 겹침 면적은 0이다. DOM id, data-action, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`, q873 칩 규칙, q876 한글 사유 순서는 유지했다. q880 안내 문구 스타일, q881 `plaza_layout.css`, q882 `audit_view.css`, q883 안내 띠는 이 브랜치 diff에 없다. 제품 코드를 바꾸지 않아 새 속성 행은 없다.

## 목표

시드 42에서 주인 C 확인 대기와 `다른 주인이 대신 확인 시도` 뒤의 확인 단추 네 개가 390×844에서 한 줄에 붙어 높이가 44px보다 작아지거나 카드 밖으로 나가면, 확인 단추 줄 스타일만 고쳐 카드 안에서 줄바꿈되고 각 단추의 가로·세로가 44px 이상이 되게 한다. 1440×900의 한 줄 배치는 유지한다. 점선 강조와 겹쳐도 단추 문구가 읽히게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d7845102060a607eadd3eacadd65936f7f1bca46`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `feat/r21-multihost` 팁의 조상이다. q880 확인 카드 안내 문구, q881 `plaza_layout.css`, q882 `audit_view.css`, q883 안내 띠는 그 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q884`의 브랜치 `q884-confirm-buttons-wrap-390`는 `d7845102060a607eadd3eacadd65936f7f1bca46`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 제품 코드를 바꾸지 않아 `security/properties.md`에 새 속성 행을 넣지 않았다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 터치 대상 최소 44×44px, 인접 간격 8px 이상, 본문 대비 4.5:1, 내용이 뷰포트 너비 안에 있는 것, 다크와 라이트를 둘 다 보는 것이다. 기존 색 토큰과 글꼴은 유지했다. 새 16진 색과 외부 URL은 넣지 않았다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 실행은 재현. 설정을 펼쳐 꽂은 뒤 접었다. `GET /plaza/api/state`의 `seed`는 42, `next`는 9, `done`은 false, 대기 단계는 9번, `confirm_by`는 `owner-C`, 상태는 `waiting_confirm`, 라벨은 `주인 C 서명 → 공용에 '커피 관심 있음'`이다. 상태 줄은 `재현`, `하네스`, `주인 3/3 꽂힘`, `단계 9/19`, `감사 체인 ✓ d71b1f4a`, `seed 42`, `루트 d71b1f4a7`이다. 카드 제목은 `⏳ 확인 대기`이다. 단계 범례는 `✓ 허용`, `ℹ 준비`, `⏳ 확인 대기`, `ℹ 막힘`이다. `#plaza-game`과 `window.PlazaGame`이 있다. 안내는 `9번 단계가 주인 C의 확인을 기다리므로 주인 C 확인을 누른다.`이다.

대기 화면에는 배너와 사유 줄이 없다. 대신 확인 뒤 배너는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. 사유는 `다른 주인의 확인 차례라 거부` 다음 `not_your_confirmation`이다. 켜진 확인 단추는 `주인 C 확인`이다. `confirm-other`의 `data-owner`는 `owner-A`이고 켜져 있다. 주인 A·B 확인 단추는 꺼져 있고 크기는 같다.

390×844는 `mobile` 뷰포트이고 1440×900은 데스크톱 뷰포트다. 1440 스크롤은 0이다. 390은 카드가 뷰포트 위에 있어 `.workspace`를 953만큼 내렸다. 좌표는 뷰포트 기준 px이고 `left, top, width×height`이다. 다크와 라이트의 상자는 같다. 겹침은 글자 상자와 대상 상자의 교집합 면적이다. 점선은 `outline` 3px, `outline-offset` 3px, `dashed`이고 대상은 주인 C 확인 단추이다. 점선 겹침은 글자 상자가 바깥 테두리 띠와 만나는 면적이다.

`.confirm-actions`는 `display: flex`, `flex-wrap: wrap`, `gap: 8px`이다. 단추 계산 값은 `min-width: 44px`, `min-height: 44px`, `white-space: normal`, `flex: 0 1 auto`, `overflow: visible`이다. 문서 `scrollWidth`와 `clientWidth`는 1440에서 1440, 390에서 390이다.

| 화면 | 줄 | 카드 테두리 | 단추 | 카드 밖 | 글자-점선 | 글자-칩 |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| 1440 대기 | 1 | 330, 662.81, 633×153.19 | A 350, 755, 103.67×44. B 461.67, 755, 103.25×44. C 572.92, 755, 104.44×44. 다른 주인 685.36, 755, 198.17×44 | 0 | 0 | 0 |
| 1440 대신 확인 | 1 | 330, 559.63, 633×256.38 | 같은 가로·세로. y는 717.41. 다른 주인 오른쪽 883.53, 카드 오른쪽 963 | 0 | 0 | 0 |
| 390 대기 | 2 | 16, 72.2, 358×205.19 | 첫째 줄 y 164.39에 A 36, 103.67×44와 B 147.67, 103.25×44. 둘째 줄 y 216.39에 C 36, 104.44×44와 다른 주인 148.44, 198.17×44 | 0 | 0 | 0 |
| 390 대신 확인 | 2 | 16, 72.2, 358×353.38 | 같은 가로·세로. 첫째 줄 y 255.58, 둘째 줄 y 307.58. 다른 주인 오른쪽 346.61, 카드 오른쪽 374 | 0 | 0 | 0 |

이웃 단추 간격은 가로 8px이고, 390의 두 줄 간격도 8px이다. 네 단추의 글자 상자는 각 단추 테두리 안에 있다. 점선 바깥 상자의 오른쪽은 390에서 146.44이고 옆 단추 `다른 주인이 대신 확인 시도`의 왼쪽은 148.44이다. 그 단추 글자는 163.44에서 시작한다.

대기 화면의 다음 칩은 `dx` 0, `dy` 52이다. 1440 칩 상자는 573.92, 808, 48×24이고 카드 아래 16px까지 이어진다. 390 칩 상자는 37, 269.39, 48×24이고 카드 아래 16px까지 이어진다. 대신 확인 1440의 칩은 `dx` 811.08, `dy` 0, 상자 1385, 718.41, 48×24이다. 카드 `scrollWidth`는 1099이고 `clientWidth`는 628이다. 대신 확인 390의 칩은 `dx` 0, `dy` 116, 상자 37, 424.58, 48×24이다. 네 화면에서 칩과 단추 글자의 겹침 면적은 0이다. 화면에서 사유 글자는 칩 위에 있다. `guide.js`의 `placeChip`과 칩 장애물 목록은 그대로다.

## 판정

390×844에서 확인 단추 네 개는 두 줄로 줄바꿈되고 카드 테두리 안에 있다. 각 단추의 가로는 103.25px 이상, 세로는 44px이다. 1440×900은 한 줄이다. 점선과 단추 글자의 겹침 면적은 0이고 문구가 읽힌다. 문서 가로 넘침은 0이다. `web/harness/static/harness.css`는 그대로 두었다. 새 속성 행과 새 시험은 추가하지 않았다.

## 스크린샷

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. 다크 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png` 1440×900이고 간격은 흰색이다. 오른쪽은 하네스 1440×900이다. 390 파일은 390×844 뷰포트이다. `q884-confirm-*`는 `q884-other-*`와 바이트가 같다. 390의 `q884-wait-*`와 `q884-other-*`는 같은 이름의 `q884-before-*`와 바이트가 같다.

## 시험

```text
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_confirm_banner.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_chip.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_chip_reason.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_confirm_reason_order.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui_overhaul.py -q -n 2
```

- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다. dark `--text`/`--bg` 15.80:1, light `--text`/`--bg` 19.42:1이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. ALLOW 15이다.
- `web/harness/tests/test_confirm_banner.py`는 3건 통과, 6.62초이다.
- `web/harness/tests/test_guide_chip.py`는 1건 통과, 0.29초이다.
- `web/harness/tests/test_guide_chip_reason.py`는 1건 통과, 6.68초이다. `LIVE-P719`이다.
- `web/harness/tests/test_confirm_reason_order.py`는 1건 통과, 6.54초이다. `LIVE-P722`이다.
- `web/harness/tests/test_ui.py`는 9건 통과, 1.17초이다.
- `web/harness/tests/test_ui_overhaul.py`는 5건 통과, 0.48초이다.

기존 시험의 기대값은 바꾸지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `gateway/gateway` 제품 코드는 그대로다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. pytest 병렬은 `-n 2`로 두었고, 파일은 하나씩 실행했다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `adc108f8245651f7eed9526ec8ebf1a0ace770c5` | 보고서 초안 |
| `1c4a27573bf58a36039f8740695ccca4d21a7384` | 390·1440 측정 화면과 1440 비교 그림 |

push 하지 않았다. 측정 서버는 스크립트가 종료되며 자기 프로세스 그룹을 거뒀다.

## 보고서 커밋

보고서 본문 커밋은 `490627f58d6971a8cb0ee1b3e43942b08d1ab1e7`이다.
