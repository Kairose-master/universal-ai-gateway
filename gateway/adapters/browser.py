"""브라우저 포트. 계약 5.4·plan 16.

- `BrowserPort`: 게이트웨이 도구 `gw.browser.act`가 쓰는 프로토콜.
- `MockBrowserPort`: DEMO_MODE 기본 바인딩. `MockFormEndpoint`의 화면만 읽는다. 네트워크 없음.
- `PlaywrightBrowserPort`: 로컬 HTML 모의 폼을 읽는 선택적 Chromium 포트.

HQ가 게이트웨이를 거치지 않고 여는 브라우저(`browser.*`)는 집행점에서 `no_direct_browser`이다.
포트가 돌려준 값은 집행점이 출처 EXTERNAL/LOW 봉투로 라벨링한다.
"""

from __future__ import annotations

import asyncio
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from gateway.connectors import MockFormEndpoint


@runtime_checkable
class BrowserPort(Protocol):
    def act(self, action: str, url: str) -> dict[str, Any]:
        """화면 동작 결과. 키: `amount`(정수 KRW), `currency`."""
        ...


class MockBrowserPort:
    """모의 폼 화면을 읽는 포트(메모리 전용)."""

    ACTIONS = frozenset({"read_quote"})

    def __init__(self, form: MockFormEndpoint | None = None) -> None:
        self.form = form or MockFormEndpoint()
        self.calls = 0

    def act(self, action: str, url: str) -> dict[str, Any]:
        if action not in self.ACTIONS:
            raise ValueError(f"unsupported mock browser action: {action}")
        if not url.startswith("mock://"):
            raise ValueError("MockBrowserPort only opens mock:// pages")
        self.calls += 1
        page = self.form.page(url)
        return {"amount": page["amount"], "currency": page["currency"]}


class PlaywrightBrowserPort:
    """Read the local mock quote with Chromium. Playwright is an optional dependency."""

    QUOTE_URL = "mock://merchant/quote"
    QUOTE_FORM = Path(__file__).resolve().parents[1] / "fixtures" / "forms" / "mock-payment.html"
    TIMEOUT_MS = 10_000

    def act(self, action: str, url: str) -> dict[str, Any]:
        if action != "read_quote" or url != self.QUOTE_URL:
            raise ValueError("PlaywrightBrowserPort only reads the local mock quote")

        # MCP can call the synchronous port from an event-loop thread.
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return self._read_quote()
        with ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(self._read_quote).result()

    def _read_quote(self) -> dict[str, Any]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError("Install Playwright and its Chromium browser to use GATEWAY_BROWSER=playwright") from exc

        html = self.QUOTE_FORM.read_text(encoding="utf-8")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(timeout=self.TIMEOUT_MS)
            try:
                context = browser.new_context(
                    offline=True, java_script_enabled=False, accept_downloads=False, service_workers="block",
                )
                context.route("**/*", lambda route: route.abort())
                context.set_default_timeout(self.TIMEOUT_MS)
                page = context.new_page()
                page.set_content(html, wait_until="domcontentloaded")
                quote = page.locator("#quote")
                amount = quote.get_attribute("data-amount") or ""
                currency = quote.get_attribute("data-currency")
            finally:
                browser.close()
        if not re.fullmatch(r"[0-9]{1,12}", amount) or currency != "KRW":
            raise ValueError("local quote must contain an integer amount in KRW")
        return {"amount": int(amount), "currency": currency}


def browser_port_from_env(form: MockFormEndpoint) -> BrowserPort:
    if os.environ.get("GATEWAY_BROWSER") == "playwright":
        return PlaywrightBrowserPort()
    return MockBrowserPort(form)
