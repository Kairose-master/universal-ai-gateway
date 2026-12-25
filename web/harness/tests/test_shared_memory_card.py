"""(속성 ID 없음) LIVE-P715 공용 메모리 카드 가시성과 시드 42 감사 루트를 확인한다."""

import json
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import ADAPTERS, Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"
BANNER = "이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라."
SIZES = ((1920, 1080), (1440, 900), (390, 844))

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
    return {
      t: box.top,
      b: box.bottom,
      h: box.height,
      visH: vb - vt,
      vis: vb - vt > 8,
    };
  };
  const inside = (inner, outer) => Boolean(
    inner && outer && inner.t >= outer.t - 0.5 && inner.b <= outer.b + 0.5 && inner.h > 8
  );
  const mem = document.querySelector("#shared-memory");
  const cards = [...document.querySelectorAll("#shared-memory .memory-card")];
  const titleNode = document.querySelector("#plaza-game .pg-heading h2");
  const sharedTitle = document.querySelector("#shared-title");
  const hit = (selector) => {
    if (!titleNode) return false;
    const sample = titleNode.getBoundingClientRect();
    const x = Math.min(Math.max(sample.left + 4, 0), window.innerWidth - 1);
    const y = Math.min(Math.max(sample.top + sample.height / 2, 0), window.innerHeight - 1);
    const top = document.elementFromPoint(x, y);
    const bar = document.querySelector(selector);
    return Boolean(top && bar && (top === bar || bar.contains(top)));
  };
  const style = mem ? getComputedStyle(mem) : null;
  return {
    vw: window.innerWidth,
    vh: window.innerHeight,
    maxHeight: style ? style.maxHeight : "",
    clientHeight: mem ? mem.clientHeight : 0,
    scrollHeight: mem ? mem.scrollHeight : 0,
    scrollTop: mem ? mem.scrollTop : null,
    cardCount: cards.length,
    firstSummary: cards[0] ? cards[0].querySelector("dd")?.textContent || "" : "",
    mem: seen(mem),
    card: seen(cards[0]),
    second: seen(cards[1]),
    sharedTitle: seen(sharedTitle),
    sharedTitleText: sharedTitle ? sharedTitle.textContent : "",
    cardInRegion: inside(seen(cards[0]), seen(mem)),
    titleInRegion: inside(seen(sharedTitle), seen(mem)),
    secondInRegion: inside(seen(cards[1]), seen(mem)),
    plaza: seen(document.querySelector("#plaza-game")),
    title: seen(titleNode),
    banner: seen(document.querySelector(".confirm-card .banner")),
    bannerText: document.querySelector(".confirm-card .banner")?.textContent || "",
    bannerInCard: Boolean(document.querySelector(".confirm-card .banner")),
    headingText: titleNode ? titleNode.textContent : "",
    seed: document.querySelector("#statusbar")?.textContent || "",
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
      for (const node of document.querySelectorAll('.workspace, #harness, #steps, .step-scroll, #plaza-game, #shared-memory')) {
        node.scrollTop = 0;
      }
      window.scrollTo(0, 0);
      return true;
    })()""")


def _open_ready(browser, url):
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


def _next_action(browser):
    return browser.wait(
        """(() => {
          const cards = document.querySelectorAll('#shared-memory .memory-card').length;
          const other = document.querySelector('#confirm-other:enabled');
          if (cards >= 2 && other) return 'banner';
          const confirm = document.querySelector('.confirm-card button[data-action=confirm]:enabled');
          if (confirm) return 'confirm:' + confirm.dataset.owner;
          if (document.querySelector('#advance:enabled')) return 'advance';
          return '';
        })()""",
        check_alert=False,
    )


def _open_banner_with_cards(browser, url):
    _open_ready(browser, url)
    action = "advance"
    for _ in range(24):
        if action == "advance":
            browser.press("#advance", False)
        elif action.startswith("confirm:"):
            owner = action.split(":", 1)[1]
            browser.press(f'button[data-action=confirm][data-owner="{owner}"]', False)
        elif action == "banner":
            browser.press("#confirm-other", False)
            browser.wait("Boolean(document.querySelector('.confirm-card .banner'))", check_alert=False)
            break
        else:
            raise AssertionError("공용 메모리 카드가 있는 확인 배너에 도달하지 못했다.")
        action = _next_action(browser)
    else:
        raise AssertionError("공용 메모리 카드가 있는 확인 배너에 도달하지 못했다.")
    browser.evaluate("""(() => {
      const toggle = document.querySelector('#setup-toggle');
      if (toggle && toggle.getAttribute('aria-expanded') === 'true') toggle.click();
      return true;
    })()""")
    browser.wait("document.querySelector('#setup-controls')?.hidden === true", check_alert=False)


def _fits(box, height):
    return box and box["h"] > 8 and box["vis"] and box["visH"] + 0.5 >= box["h"] and box["t"] >= -0.5 and box["b"] <= height + 0.5


def test_live_p715_memory_card_visible(tmp_path):
    """확인 배너가 열린 화면에서 공용 메모리 카드 한 장이 영역 안에 남는다."""
    layout = (STATIC / "plaza_layout.css").read_text(encoding="utf-8")
    assert "@media (min-width: 800px)" in layout
    assert "grid-template-rows: minmax(0, 1fr) 240px;" in layout
    assert "max-height: 240px;" in layout
    assert "max-height: 112px" not in layout
    assert 'id="shared-memory"' in (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="plaza-game"' in (STATIC / "index.html").read_text(encoding="utf-8")
    assert "window.PlazaGame" in (STATIC / "plaza_game.js").read_text(encoding="utf-8")

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        _open_banner_with_cards(browser, url)
        for width, height in SIZES:
            browser.call(
                "Emulation.setDeviceMetricsOverride",
                width=width, height=height, deviceScaleFactor=1, mobile=width < 800,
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
                assert measured["vw"] == width and measured["vh"] == height
                assert "seed 42" in measured["seed"]
                assert measured["cardCount"] >= 2
                assert measured["firstSummary"] == "보드게임 관심 있음"
                assert measured["sharedTitleText"] == "하네스 공용 메모리"
                assert measured["cardInRegion"] is True
                assert measured["titleInRegion"] is True
                assert measured["scrollTop"] == 0
                assert measured["bannerText"] == BANNER
                assert measured["bannerInCard"] is True
                assert measured["headingText"] == "광장"
                assert measured["plazaGame"] is True
                assert measured["plazaId"] is True and measured["confirmTitle"] is True
                assert measured["badges"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]
                assert measured["owners"] == ["주인 A 확인", "주인 B 확인", "주인 C 확인"]
                assert measured["confirmCount"] == 3
                card = measured["card"]
                assert card and card["h"] > 140
                if width >= 800:
                    assert measured["maxHeight"] == "240px"
                    assert measured["scrollHeight"] > measured["clientHeight"] + 40
                    assert measured["secondInRegion"] is False
                    assert _fits(card, height)
                    assert _fits(measured["sharedTitle"], height)
                    title = measured["title"]
                    plaza = measured["plaza"]
                    assert title and title["h"] > 0 and title["vis"] and title["visH"] + 0.5 >= title["h"]
                    assert title["t"] >= 0 and title["b"] <= height
                    assert plaza and plaza["t"] >= 0 and plaza["t"] < height and plaza["vis"] and plaza["visH"] > 80
                    assert measured["cover"] == {"guide": False, "header": False, "status": False}
                    assert measured["banner"] and measured["banner"]["vis"] and measured["banner"]["visH"] + 0.5 >= measured["banner"]["h"]
                else:
                    assert measured["maxHeight"] == "none"
                    browser.evaluate(
                        "document.querySelector('#shared-memory .memory-card').scrollIntoView({block:'center', inline:'nearest'}); true"
                    )
                    shown = browser.evaluate(MEASURE)
                    assert shown["cardInRegion"] is True
                    assert _fits(shown["card"], height)
                    assert _fits(shown["sharedTitle"], height)


def test_live_p715_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
