"""UI-P01: 조회 화면 응답 헤더. 변이 재측정(r14 V-M1 수정 뒤)에서 살아남은 N-U61j·N-U61k를 직접 검증한다."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from gateway.api import create_app

PAGES = ["/demo/ui", "/demo/ui/approval", "/demo/ui/plan", "/demo/ui/session", "/demo/ui/audit", "/demo/ui/mcp"]
FONT_DIR = Path(__file__).resolve().parents[1] / "gateway" / "assets" / "fonts"


@pytest.mark.parametrize("path", PAGES)
def test_ui_p01_html_pages_are_not_cached(path):
    """UI-P01: 조회 화면 HTML은 Cache-Control: no-store로 응답한다(N-U61k)."""
    with TestClient(create_app(warmup=False)) as client:
        assert client.get(path).headers["cache-control"] == "no-store"


def test_ui_p01_font_assets_are_nosniff():
    """UI-P01: 글꼴 응답은 woff2 형식과 nosniff 헤더를 함께 낸다(N-U61j)."""
    fonts = sorted(FONT_DIR.glob("*.woff2"))
    assert fonts
    with TestClient(create_app(warmup=False)) as client:
        response = client.get(f"/demo/ui/assets/fonts/{fonts[0].name}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("font/woff2")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "public, max-age=86400"
