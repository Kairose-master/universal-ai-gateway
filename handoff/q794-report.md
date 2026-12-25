보안 감사 대상

| 변경 파일 | 감사자가 확인할 지점 |
| --- | --- |
| `scripts/ui_spec_check.py` | 정적 검사 범위, 대비비, 종료 코드 |
| `handoff/ui-spec-check-baseline.md` | 통합 기준 화면의 실행 결과 |
| `gateway/tests/test_ui_spec_check.py` | LIVE-P641 시험 |
| `security/properties.md` | LIVE-P641 정의와 시험 노드 |
| `handoff/q794-report.md` | 검증 명령과 범위 |

- 작업 시작 시 integration/r21 `344f705a07cebe9f242cffe7235921fc64ec7d4f`
- 작업 시작 시 wt-r21 HEAD `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`

## 검사 범위

- `ui-overhaul-spec.md` §2·§3, 통합 설계 메모, UI 문제 목록 13건과 세 화면의 CSS·HTML·JS를 검토했다. 이 브리프의 화면 문제 목록 담당은 6·9번에 해당하는 주인 표기의 정적 검출이다.
- 색 토큰은 진입 문서가 연결한 로컬 스타일시트의 명시적 다크·라이트 루트 선언과 비교한다. 공통 토큰은 공용 루트 선언도 읽는다. §2의 간격 표기는 기본 `8px` 선언 또는 `8px 12px 16px 24px` 목록으로 해석했다. 대비는 본문과 muted 각각을 네 배경 토큰에 대조한다. [W3C WCAG 대비 공식](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- 44px 이상 최소 높이 선언과 움직임 설정 미디어 규칙의 존재를 점검한다. 요소별 최종 렌더링 크기, CSS 캐스케이드 전체, 동적으로 조립되는 문구와 URL은 브라우저 검증 범위다. 16진 색 경고에는 정적 디렉터리의 CSS와 HTML의 인라인 스타일을 포함한다.
- 화면 정적 파일은 읽기 전용으로 검토했다. 규격 §5의 캡처 대상인 변경 화면은 0개다. 결과는 [기준 표](ui-spec-check-baseline.md)에 기록했다.

| 레퍼런스 | 기준 화면과 공통점 | 기준 화면에서 관찰한 차이 |
| --- | --- | --- |
| OMP `omp-tui-run.png`, `readme-advisor-poster.png` | 도구 결과와 단계 정보를 구획해 표시한다. | OMP는 모노스페이스 프레임과 한 줄 상태 표시줄을 쓴다. 기준 하네스는 웹 카드, 단계 배지, 감사 표를 쓴다. |
| ChatGPT 계열 `openai-canvas-hero.png`, `assistant-ui-chatgpt-clone-light.png` | 채팅에 왼쪽 탐색 영역과 중앙 대화 영역이 있다. | 기준 채팅의 상세 영역에는 세션·감사 정보가 있고 현재 테마 설정 키는 `chat-theme`다. 공통 `theme.js`가 세 진입 문서에서 누락됐다. |
| 개편 전 `chat-W2-1440.png`, `chat-W2-390.png`, `plaza-mesh-split-step5-1440.png` | 채팅은 확인 대기를 대화 흐름에 배치하고 메모리 지도는 단계와 노드 상태를 함께 보여 준다. | 이 브리프의 기준은 통합 커밋 `344f705`의 소스다. 비교 이미지는 `6e4bccb`에서 캡처했다. |

## 실제 하네스 확인

`/home/box/gate-venv-t/bin/python scripts/harness_browser_smoke.py --keyboard`는 감사 53행, 교차 연결 16개, 체인 검증 `ok`로 종료했다. 노드 다섯 개의 화면 루트 접두사가 API 요약과 일치했다. 실제 코어, SDK 어댑터, 감사 모듈, API와 빌더 연결은 기존 통합 시험으로 확인했다. 기존 보안 판정·게이트웨이 코드를 수정하지 않았다. 변이 검사 필요 없음.

문제 목록 6번은 기준 하네스에서 재현됐다. `harness.js`의 `renderConfirms`가 상태에서 꺼낸 주인 키를 화면에 출력한다. 정적 리터럴 검사는 이 동적 문구를 검출하지 않는다. 다음 명령에서 안내 문구 두 줄이 각각 `owner-A 차례예요`로 나온다. 기존 화면 결함으로 보고하고 해당 화면 파일은 읽기 전용으로 두었다.

```bash
/home/box/gate-venv-t/bin/python - <<'PY'
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.harness_browser_smoke import ADAPTERS, Chromium, find_chromium, serve

with TemporaryDirectory() as temp:
    directory = Path(temp)
    with serve(directory) as url, Chromium(find_chromium(), directory).open() as browser:
        browser.navigate(url)
        for owner, adapter in ADAPTERS.items():
            browser.choose(owner, adapter, False)
            browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
            selector = f'.owner-column[data-owner="{owner}"] [data-state=attached]'
            browser.wait(f'Boolean(document.querySelector({json.dumps(selector)}))')
        browser.press("#advance", False)
        browser.wait("Boolean(document.querySelector('.confirm-reason'))")
        print(browser.evaluate("[...document.querySelectorAll('.confirm-reason')].map(el => el.textContent)"))
PY
```

| 산출물 | 커밋 SHA |
| --- | --- |
| 보고서 초안 | `37eca79bf4ba651b78c6385c1401fb3d968eec11` |
| 정적 점검기 | `f0d5b0cd4063ebb6532454c49e0dca101a783fef` |
| LIVE-P641 정의와 시험 | `550e2d119e34cf087c4d1e7cc49eef77f116e8a5` |
| 게이트 실행 경로와 인라인 스타일 검사 보완 | `74a92ce97027540a54e73b25cba36bd23372a16f` |
| 기본 실행 결과 | `ac1517bc680c92e8ab1d6e033faed192dedf0424` |
| 화면 비교와 하네스 재현 기록 | `ef1600cda7fc5dafb599b9ff108f86aa6bd69f73` |

## 검증 결과

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_spec_check.py -q` | 4건 통과 |
| `/home/box/gate-venv-t/bin/python -m pytest -o addopts='' -q -n 4`에 아래 대상 전달 | 199건 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest` | PASS, 1717건 통과, 기존 skip 1건, 기존 xfail 34건 |
| `git diff --check 344f705` | 통과 |

```text
gateway/tests/test_ui_spec_check.py
gateway/tests/test_docs_property_ids_defined.py
gateway/tests/test_design_docs_property_refs.py
gateway/tests/test_harness_plaza_pin.py
gateway/tests/test_doc_roots_are_pinned.py
gateway/tests/live/test_official_roots.py
gateway/tests/test_harness_plaza_rehearsal.py
mesh/tests/test_harness_plaza.py
mesh/tests/test_harness_audit.py
sdk/tests/test_plaza_attach.py
web/harness/tests/test_api.py
web/harness/tests/test_ui.py
deploy/tests/test_builder_plaza.py
mesh/tests/test_rules_registry.py
```

첫 전체 게이트는 `gateway/`에서 새 시험이 점검기 모듈을 찾지 못해 수집 오류 1건이 났다. 시험이 파일 경로로 점검기를 읽도록 수정했고, 같은 게이트를 다시 실행해 통과했다.
