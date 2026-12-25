"""(속성 ID 없음) LIVE-P705 확인 배너가 열린 광장 카드의 뷰포트와 시드 42 감사 루트를 확인한다."""

import json
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import ADAPTERS, Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"
BANNER = "이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라."
SIZES = ((1920, 1080), (1440, 900), (1440, 810))

MEASURE = r"""(() => {
  const clips = (style) => /(auto|hidden|scroll|clip)/.test(style.overflow + style.overflowY + style.overflowX);
  const seen = (node) => {
    if (!node) return null;
    const box = node.getBoundingClientRect();
    let top = box.top;
    let bottom = box.bottom;
    let left = box.left;
    let right = box.right;
    let parent = node.parentElement;
    while (parent) {
      const style = getComputedStyle(parent);
      if (clips(style)) {
        const frame = parent.getBoundingClientRect();
        top = Math.max(top, frame.top);
        bottom = Math.min(bottom, frame.bottom);
        left = Math.max(left, frame.left);
        right = Math.min(right, frame.right);
      }
      parent = parent.parentElement;
    }
    const vt = Math.max(top, 0);
    const vb = Math.min(bottom, window.innerHeight);
    const vl = Math.max(left, 0);
    const vr = Math.min(right, window.innerWidth);
    return {
      t: box.top,
      b: box.bottom,
      h: box.height,
      visH: vb - vt,
      visW: vr - vl,
      vis: vb - vt > 8 && vr - vl > 8,
    };
  };
  const titleNode = document.querySelector("#plaza-game .pg-heading h2");
  const title = seen(titleNode);
  const hit = (selector) => {
    if (!titleNode) return false;
    const sample = titleNode.getBoundingClientRect();
    const x = Math.min(Math.max(sample.left + 4, 0), window.innerWidth - 1);
    const y = Math.min(Math.max(sample.top + sample.height / 2, 0), window.innerHeight - 1);
    const top = document.elementFromPoint(x, y);
    const bar = document.querySelector(selector);
    return Boolean(top && bar && (top === bar || bar.contains(top)));
  };
  const scrolls = {};
  for (const selector of [".workspace", "#harness", "#plaza-game"]) {
    const node = document.querySelector(selector);
    scrolls[selector] = node ? node.scrollTop : null;
  }
  return {
    vh: window.innerHeight,
    vw: window.innerWidth,
    scrolls,
    title,
    plaza: seen(document.querySelector("#plaza-game")),
    banner: seen(document.querySelector(".confirm-card .banner")),
    bannerText: document.querySelector(".confirm-card .banner")?.textContent || "",
    bannerInCard: Boolean(document.querySelector(".confirm-card .banner")),
    headingText: titleNode ? titleNode.textContent : "",
    cover: {guide: hit("#guide"), header: hit(".page-header"), status: hit("#statusbar")},
    plazaGame: Boolean(window.PlazaGame && typeof window.PlazaGame.mount === "function" && typeof window.PlazaGame.update === "function"),
    plazaId: Boolean(document.getElementById("plaza-game")),
    confirmTitle: Boolean(document.getElementById("confirm-card-title")),
    badges: [...document.querySelectorAll("#steps .status-legend .badge")].map((node) => node.textContent),
    owners: [...document.querySelectorAll('.confirm-card button[data-action="confirm"]')].map((node) => node.getAttribute("aria-label")),
    confirmCount: document.querySelectorAll(".confirm-card button[data-action=confirm]").length,
  };
})()"""


def _reset_scroll(browser):
    browser.evaluate("""(() => {
      for (const node of document.querySelectorAll('.workspace, #harness, #steps, .step-scroll, #plaza-game')) {
        node.scrollTop = 0;
      }
      window.scrollTo(0, 0);
      return true;
    })()""")


def _open_banner(browser, url):
    browser.navigate(url)
    closed = browser.evaluate(
        "(() => { const toggle = document.querySelector('#setup-toggle');"
        " return Boolean(toggle && toggle.getAttribute('aria-expanded') === 'false'); })()"
    )
    if closed:
        browser.press("#setup-toggle", False)
        browser.wait("document.querySelector('#setup-controls') && !document.querySelector('#setup-controls').hidden")
    for owner, adapter in ADAPTERS.items():
        browser.choose(owner, adapter, False)
        browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
        browser.wait(
            "Boolean(document.querySelector("
            + json.dumps(f'.owner-column[data-owner="{owner}"] [data-state=attached]')
            + "))"
        )
    browser.press("#advance", False)
    browser.wait("Boolean(document.querySelector('#confirm-other'))", check_alert=False)
    browser.press("#confirm-other", False)
    browser.wait("Boolean(document.querySelector('.confirm-card .banner'))", check_alert=False)
    browser.evaluate("""(() => {
      const toggle = document.querySelector('#setup-toggle');
      if (toggle && toggle.getAttribute('aria-expanded') === 'true') toggle.click();
      return true;
    })()""")
    browser.wait("document.querySelector('#setup-controls')?.hidden === true", check_alert=False)


def test_live_p705_plaza_stays_in_viewport(tmp_path):
    """확인 배너가 열린 1920×1080과 1440 화면에서 광장 카드와 제목이 뷰포트에 남는다."""
    audit = (STATIC / "audit_view.css").read_text(encoding="utf-8")
    layout = (STATIC / "plaza_layout.css").read_text(encoding="utf-8")
    harness_js = (STATIC / "harness.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert audit.startswith('@import url("plaza_layout.css");\n')
    assert "@media (min-width: 800px)" in layout
    assert "#plaza-game" in layout and "grid-column: 2" in layout
    assert "이 확인은 대기 중인 주인의 차례가 아니다." in harness_js
    assert "대기 중인 주인의 확인 버튼을 눌러라." in harness_js
    assert 'id="plaza-game"' in html
    assert "window.PlazaGame" in (STATIC / "plaza_game.js").read_text(encoding="utf-8")

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        _open_banner(browser, url)
        for width, height in SIZES:
            browser.call(
                "Emulation.setDeviceMetricsOverride",
                width=width, height=height, deviceScaleFactor=1, mobile=False,
            )
            for theme in ("dark", "light"):
                browser.evaluate(
                    "document.documentElement.dataset.theme = "
                    + json.dumps(theme)
                    + "; localStorage.setItem('kg-theme', "
                    + json.dumps(theme)
                    + "); true"
                )
                _reset_scroll(browser)
                measured = browser.evaluate(MEASURE)
                title = measured["title"]
                plaza = measured["plaza"]
                banner = measured["banner"]
                assert measured["vw"] == width and measured["vh"] == height
                assert measured["scrolls"] == {".workspace": 0, "#harness": 0, "#plaza-game": 0}
                assert title and title["h"] > 0 and title["vis"] and title["visH"] + 0.5 >= title["h"]
                assert title["t"] >= 0 and title["b"] <= height
                assert plaza and plaza["t"] >= 0 and plaza["t"] < height and plaza["vis"] and plaza["visH"] > 80
                assert measured["cover"] == {"guide": False, "header": False, "status": False}
                assert measured["bannerText"] == BANNER
                assert measured["bannerInCard"] is True
                assert banner and banner["vis"] and banner["visH"] + 0.5 >= banner["h"]
                assert measured["headingText"] == "광장"
                assert measured["plazaGame"] is True
                assert measured["plazaId"] is True and measured["confirmTitle"] is True
                assert measured["badges"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]
                assert measured["owners"] == ["주인 A 확인", "주인 B 확인", "주인 C 확인"]
                assert measured["confirmCount"] == 3


def test_live_p705_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
