보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `proposal/02_impl_status.md` | `브라우저 경로 — Chromium` 행. 확인 명령은 `scripts/harness_browser_smoke.py`를 가리키고 보고서 경로는 `handoff/q900-report.md`이다. 금액·통화·비활성 상태는 아래 기동 기록과 같다. |
| `gateway/tests/test_impl_status_browser_refs.py` | LIVE-P745. 그 행의 스크립트, 보고서, `q900-` 스크린샷 경로가 저장소에 있는지만 본다. 제품 코드를 가져오지 않는다. |
| `security/properties.md` | 파일 끝의 LIVE-P745 행. 열은 세 개다. 기존 행은 그대로다. |
| `handoff/q900-report.md` | 이 보고서. |
| `handoff/ux-refs/after/q900-mock-quote-1440.png` | 1440×900. `#quote` 문구 `30,000원`, 결제 버튼이 화면에 있다. |
| `handoff/ux-refs/after/q900-mock-quote-390.png` | 390×844. 제목부터 결제 버튼까지 잘리지 않는다. |
| `handoff/ux-refs/after/q900-playwright-quote-1440.png` | Playwright `set_content` 1440×900. 금액 `30,000원`, 결제 버튼이 화면에 있다. |

감사자가 볼 곳:

- `proposal/02_impl_status.md`의 Chromium 행 근거 칸. 명령의 스크립트와 이 보고서 경로가 백틱으로 적혀 있는지, 금액 `30000` `KRW`와 비활성 상태가 기동 기록과 같은지.
- 시험 `test_live_p745_browser_row_refs_exist`. 파일을 읽고 경로의 존재만 확인한다. 브라우저를 띄우지 않는다.
- 스크린샷 세 장. 1440 두 장은 견적 문구와 결제 버튼이 보이고, 390 장은 가로 390이다.
- 제품 코드 `gateway/gateway`와 `gateway/adapters/browser.py`는 이 브랜치에서 바뀌지 않았다.

## 목표

`handoff/freeze-status-r22.md` 30행은 `proposal/02_impl_status.md`의 브라우저 기동 확인 행이 브라우저를 기동한 확인 기록을 더 필요로 한다고 적는다. 현재 그 문장은 `브라우저 경로 — Chromium` 행이다. 그 행의 화면을 Chromium으로 기동해 확인하고, 명령·종료 코드·DOM·스크린샷 경로를 이 보고서에 남긴다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `48ee7f71f9ba059fe3c4f71f9b0ff9b06640c40b`이다. 브랜치는 `feat/r21-multihost`이고 `f10a873`의 후손이다.
- 같은 시각 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 작업 사본은 이 커밋에서 브랜치 `q900-impl-status-browser-evidence`로 만들었다. 경로 `/workspace/kakao-gateway/wt-q900`. push하지 않는다.
- 동결일은 2026-12-09이다.
- 속성 ID는 LIVE-P745이다. 시험 모듈 머리의 추가 속성 ID는 (속성 ID 없음)이다.
- 이 행은 감사 루트 시나리오를 말하지 않는다. 같은 시드의 감사 루트 시험은 추가하지 않았다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드를 고치지 않았다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 기동 기록

Chromium은 한 번에 하나만 띄웠다. 정적 서버는 `127.0.0.1`의 19090, 19091, 19092, 19093 중 해당 실행의 포트로 새 프로세스 그룹에 띄우고, 끝나면 그 그룹에만 TERM을 보냈다. 서버 종료 코드는 -15이다. `pkill`은 쓰지 않았다.

화면 실행 파일은 `scripts/harness_browser_smoke.py`의 `find_chromium()`이 돌려준 `/usr/bin/google-chrome`이다. 버전은 Google Chrome 156.0.8078.47이다. 기동 인자는 그 모듈의 `Chromium`이 넣는 `--headless --remote-debugging-pipe --no-sandbox --disable-gpu --disable-dev-shm-usage`이다.

Playwright 읽기는 캐시에 있던 Playwright 1.65.3을 저장소 밖 `/tmp/q900-venv`에 설치한 인터프리터로 했다. 브라우저는 `/home/box/.cache/ms-playwright/chromium-1255`의 Chrome for Testing 159.0.8154.6이다. `PLAYWRIGHT_BROWSERS_PATH`는 그 디렉터리이다. 시험용 `/home/box/gate-venv-t/bin/python`에는 `playwright` 패키지가 없다.

| 항목 | 명령 | 종료 코드 | 확인한 상태 | 스크린샷 |
| --- | --- | --- | --- | --- |
| 로컬 모의 견적 1440×900 | 아래 화면 절차. 포트 19090. `Emulation.setDeviceMetricsOverride` 너비 1440, 높이 900, `mobile=False` | 0 | HTTP 200, `Content-Type: text/html`, 본문 909바이트가 `gateway/fixtures/forms/mock-payment.html`과 같다. `title` `Mock Merchant Checkout (local fixture)`. `h1` `Mock Merchant 01`. 소개 문구 `로컬 모의 결제 폼입니다. 실제 결제는 일어나지 않습니다.`. `#payee`와 `data-payee`는 `mock-merchant-01`. `#quote` 문구 `30,000원`, `data-amount` `30000`, `data-currency` `KRW`. `#pay.disabled` 참, `input[name=card].disabled` 참. `form` `action` `about:blank`. `readyState` `complete`. CSP `default-src 'none'; style-src 'unsafe-inline'; form-action 'none'`. 주소 `http://127.0.0.1:19090/mock-payment.html` | `handoff/ux-refs/after/q900-mock-quote-1440.png` 1440×900, 22172바이트 |
| 로컬 모의 견적 390×844 | 같은 절차. 포트 19093. 너비 390, 높이 844, `mobile=False` | 0 | `innerWidth` 390, `innerHeight` 844. `#quote` 문구 `30,000원`, `data-amount` `30000`, `data-currency` `KRW`. `#pay.disabled` 참, 카드 입력 비활성. `#pay` 오른쪽 317.859375, 아래 277.4375로 390 안에 있다. `mobile=True`로 둔 앞선 시도의 `innerWidth`는 980이었다. 저장한 390 화면은 `mobile=False`이다 | `handoff/ux-refs/after/q900-mock-quote-390.png` 390×844, 17106바이트 |
| 환경 변수를 주지 않은 포트 | 아래 포트 절차. `/home/box/gate-venv-t/bin/python`, `GATEWAY_BROWSER` 없음 | 0 | 표준 출력 `MockBrowserPort`, `env None` | 없음. 브라우저를 띄우지 않는다 |
| `GATEWAY_BROWSER=playwright`, 패키지 없음 | 같은 포트 절차. `/home/box/gate-venv-t/bin/python` | 0 | 선택 타입 `PlaywrightBrowserPort`. `act("open", "mock://merchant/quote")`와 `act("read_quote", "https://example.invalid/quote")`는 `ValueError` `PlaywrightBrowserPort only reads the local mock quote`. `act("read_quote", "mock://merchant/quote")`는 `RuntimeError` `Install Playwright and its Chromium browser to use GATEWAY_BROWSER=playwright` | 없음. Chromium 기동 전에 임포트가 끝난다 |
| `GATEWAY_BROWSER=playwright`, Playwright 1.65.3 | 같은 포트 절차. `/tmp/q900-venv/bin/python`. 이어서 같은 호출을 한 프로세스에서 두 번 | 0 | 첫 호출 `{'amount': 30000, 'currency': 'KRW'}`. 두 번째 실행의 두 호출도 각각 `{'amount': 30000, 'currency': 'KRW'}`. 다른 동작과 다른 주소는 위와 같은 `ValueError` | 읽기 호출은 화면 파일을 남기지 않는다 |
| Playwright `set_content` 1440×900 | 포트와 같은 플래그. `offline=True`, `java_script_enabled=False`, 모든 라우트 abort, `viewport` 1440×900, `mock-payment.html`을 `set_content` | 0 | `#quote` `data-amount` `30000`, `data-currency` `KRW`, 문구 `30,000원`. `#pay`와 카드 입력은 비활성. 표준 오류는 Node의 `NO_COLOR` 경고이고 종료 코드는 0 | `handoff/ux-refs/after/q900-playwright-quote-1440.png` 1440×900, 21529바이트 |

### 화면 절차

작업 사본 루트에서 서버를 새 세션으로 띄운다. 예시는 포트 19090이다. 390 화면의 저장 실행은 19093이었다.

```
setsid /home/box/gate-venv-t/bin/python -m http.server 19090 --bind 127.0.0.1 --directory gateway/fixtures/forms
```

서버 PID가 프로세스 그룹 리더이다. 본문이 픽스처와 같은지 본 뒤 `scripts/harness_browser_smoke.py`의 `Chromium`으로 연다.

```
/home/box/gate-venv-t/bin/python -c 'import sys; sys.path.insert(0, "."); import scripts.harness_browser_smoke as smoke; print(smoke.find_chromium())'
```

이 명령의 출력은 `/usr/bin/google-chrome`이다. 뷰포트와 DOM 읽기, 스크린샷은 같은 모듈의 `Chromium.open`, `Emulation.setDeviceMetricsOverride`, `Page.navigate`, `Runtime.evaluate`, `Page.captureScreenshot`이다. 끝나면 서버 그룹만 종료한다.

```
kill -TERM -서버PID
```

### 포트 절차

작업 사본 루트에서 `PYTHONPATH`는 `gateway`이다.

```
PYTHONPATH=gateway GATEWAY_BROWSER=playwright /home/box/gate-venv-t/bin/python -c 'import os; from adapters.browser import browser_port_from_env, PlaywrightBrowserPort; from gateway.connectors import MockFormEndpoint; selected = browser_port_from_env(MockFormEndpoint()); print(type(selected).__name__); print("env", os.environ.get("GATEWAY_BROWSER")); value = selected.act("read_quote", "mock://merchant/quote"); print(value)'
```

패키지가 없으면 이 명령은 `RuntimeError`로 끝난다. Playwright 1.65.3을 넣은 인터프리터와 `PLAYWRIGHT_BROWSERS_PATH=/home/box/.cache/ms-playwright`로 같은 명령을 실행하면 표준 출력 마지막 줄은 `{'amount': 30000, 'currency': 'KRW'}`이다.

## 행에 반영한 내용

`브라우저 경로 — Chromium` 행의 상태는 `선택 포트 구현 확인`으로 유지한다. 근거 칸에 위 명령의 스크립트 `scripts/harness_browser_smoke.py`, 보고서 `handoff/q900-report.md`, 스크린샷 세 경로를 붙인다. `GATEWAY_BROWSER=playwright`일 때 포트가 견적 `30000` `KRW`를 읽는 문장은 Playwright 1.65.3 실행 결과와 같다. 패키지가 없을 때의 `RuntimeError`도 그 설치 문장과 같다. 기동 기록 문장으로 바꾸며 해당 행의 `[근거 필요]`는 지운다.

## 시험

작업 사본에서 `/home/box/gate-venv-t/bin/python -m pytest`로 실행했다. 병렬은 `-n 2`이다. 브라우저 스모크와 서버 기동 시험은 이 목록에 없다. 전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 실행하지 않았다.

| 명령 | 결과 |
| --- | --- |
| `gateway/tests/test_impl_status_browser_refs.py -q -n 2` | 종료 코드 0. 수집 1, 진행 표시 1개 완료 |
| `gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py -q -n 2` | 종료 코드 0. 수집 2, 진행 표시 2개 완료 |
| `gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 2` | 종료 코드 0. 수집 117, 진행 표시 117개 완료 |

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다. 제품 코드와 픽스처를 고치지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `1c569baa64a8c19b43567006eec3d3a069b4f78c` | 보고서 초안 |
| `7a08e0ae8fcd9361e21d6da6129a43e0f2c4c223` | 기동 기록과 스크린샷 |
| `c639a50627142a02d599aa726cc828d6b11056dc` | Chromium 행에 근거를 붙임 |
| `2d4bd78493ddf167708b9e19a66d9e56d702de89` | LIVE-P745 정의와 경로 시험 |
| `1eb9596ce2d834446f75bb4048e88f4712ab4927` | 시험 결과. 이 SHA를 표에 넣는 커밋이 그 뒤에 있다 |
