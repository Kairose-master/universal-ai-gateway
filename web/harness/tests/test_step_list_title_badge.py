"""(속성 ID 없음) LIVE-P724 단계 목록 제목과 판정 배지의 겹침, 시드 42 감사 루트를 확인한다."""

import json
import time
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"
SIZES = ((1440, 900, False), (390, 844, True))
BADGES = ("✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘", "✕ 거부", "ℹ 마침")

MEASURE = r"""(() => {
  const box = (node) => {
    if (!node) return null;
    const rect = node.getBoundingClientRect();
    return {l: rect.left, t: rect.top, r: rect.right, b: rect.bottom, w: rect.width, h: rect.height};
  };
  const area = (a, b) => {
    if (!a || !b) return 0;
    const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l));
    const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
    return w * h;
  };
  const parse = (value) => {
    const match = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)/.exec(value || "");
    if (!match) return null;
    return [Number(match[1]), Number(match[2]), Number(match[3])];
  };
  const lin = (channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  };
  const lum = (rgb) => 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
  const ratio = (foreground, background) => {
    if (!foreground || !background) return 0;
    const high = Math.max(lum(foreground), lum(background));
    const low = Math.min(lum(foreground), lum(background));
    return (high + 0.05) / (low + 0.05);
  };
  const opaque = (node) => {
    let current = node;
    while (current) {
      const style = getComputedStyle(current);
      const rgb = parse(style.backgroundColor);
      const alpha = /rgba\([\d.]+,\s*[\d.]+,\s*[\d.]+,\s*([\d.]+)\)/.exec(style.backgroundColor);
      if (rgb && (!alpha || Number(alpha[1]) >= 0.99)) return style.backgroundColor;
      current = current.parentElement;
    }
    return getComputedStyle(document.body).backgroundColor;
  };
  const phraseTogether = (label) => {
    const text = label.textContent || "";
    const target = text.indexOf("있음");
    if (target < 0) return false;
    const walker = document.createTreeWalker(label, NodeFilter.SHOW_TEXT);
    let offset = 0;
    let node = walker.nextNode();
    while (node) {
      if (offset + node.length > target) {
        const range = document.createRange();
        range.setStart(node, target - offset);
        range.setEnd(node, target - offset + 2);
        const tops = new Set([...range.getClientRects()].map((rect) => Math.round(rect.top)));
        return range.toString() === "있음" && tops.size === 1;
      }
      offset += node.length;
      node = walker.nextNode();
    }
    return false;
  };
  const rows = [...document.querySelectorAll(".step-list .step-row")].map((row) => {
    const label = row.querySelector(".step-label");
    const badge = row.querySelector(".badge");
    const labelBox = box(label);
    const badgeBox = box(badge);
    const range = document.createRange();
    if (label) range.selectNodeContents(label);
    const lineOverlap = label && badgeBox
      ? [...range.getClientRects()].reduce((sum, rect) => sum + area(
        {l: rect.left, t: rect.top, r: rect.right, b: rect.bottom}, badgeBox
      ), 0)
      : 0;
    const labelStyle = label ? getComputedStyle(label) : null;
    const badgeStyle = badge ? getComputedStyle(badge) : null;
    return {
      n: row.dataset.n,
      current: row.dataset.current,
      label: label ? label.textContent : "",
      badge: badge ? badge.textContent : "",
      mark: badge ? badge.dataset.mark : "",
      status: badge ? badge.dataset.status : "",
      overlap: lineOverlap,
      boxOverlap: area(labelBox, badgeBox),
      clipped: badge ? badge.scrollWidth - badge.clientWidth > 1 : true,
      labelContrast: label ? ratio(parse(labelStyle.color), parse(opaque(label))) : 0,
      badgeContrast: badge ? ratio(parse(badgeStyle.color), parse(opaque(badge))) : 0,
      wordBreak: labelStyle ? labelStyle.wordBreak : "",
      phrase: label && (label.textContent || "").includes("커피 관심 있음") ? phraseTogether(label) : null,
      vgap: labelBox && badgeBox ? badgeBox.t - labelBox.b : null,
      hgap: labelBox && badgeBox ? badgeBox.l - labelBox.r : null,
    };
  });
  return {
    vw: innerWidth,
    vh: innerHeight,
    legend: [...document.querySelectorAll("#steps .status-legend .badge")].map((node) => node.textContent),
    confirm: document.querySelector("button[data-action=confirm]:enabled")?.getAttribute("aria-label") || "",
    owners: [...document.querySelectorAll("#plaza-game .pg-name")].map((node) => node.textContent),
    plaza: Boolean(window.PlazaGame && typeof window.PlazaGame.mount === "function" && typeof window.PlazaGame.update === "function" && document.getElementById("plaza-game")),
    rows,
  };
})()"""


def _rule(css: str, selector: str) -> str:
    start = css.index(selector + " {")
    return css[start:css.index("}", start)]


def _reveal(browser) -> None:
    browser.evaluate("""(() => {
      const toggle = document.querySelector('#setup-toggle');
      if (toggle && toggle.getAttribute('aria-expanded') === 'true') toggle.click();
      const steps = document.querySelector('#steps');
      const scrollParent = (node) => {
        let current = node && node.parentElement;
        while (current) {
          const style = getComputedStyle(current);
          if (/(auto|scroll)/.test(style.overflowY) && current.scrollHeight > current.clientHeight + 1) return current;
          current = current.parentElement;
        }
        return document.scrollingElement;
      };
      const parent = scrollParent(steps);
      if (steps && parent) parent.scrollTop += steps.getBoundingClientRect().top - parent.getBoundingClientRect().top - 8;
      const row = document.querySelector('.step-row.is-current');
      const scroller = document.querySelector('.step-scroll');
      if (row && scroller) scroller.scrollTop += row.getBoundingClientRect().top - scroller.getBoundingClientRect().top - 4;
      return true;
    })()""")


def _action(browser):
    return browser.evaluate("""(() => {
      if (document.querySelector('#reset:disabled')) return '';
      const confirm = document.querySelector('button[data-action=confirm]:enabled');
      if (confirm) return confirm.dataset.owner;
      const advance = document.querySelector('#advance');
      if (advance && !advance.disabled) return 'advance';
      return '';
    })()""")


def _wait_action(browser):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        found = _action(browser)
        if found:
            return found
        time.sleep(0.05)
    raise AssertionError("다음 조작이 나타나지 않았다")


def test_live_p724_title_badge_clear(tmp_path):
    """단계 09 제목과 판정 배지는 1440과 390에서 겹치지 않는다."""
    css = (STATIC / "harness.css").read_text(encoding="utf-8")
    harness = (STATIC / "harness.js").read_text(encoding="utf-8")
    plaza = (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    row = _rule(css, ".step-row")
    label = _rule(css, ".step-label")
    assert "grid-template-columns: auto auto minmax(0, 1fr) auto" in row
    assert "font-size: 16px" in row
    assert "word-break: keep-all" in label
    assert "overflow-wrap: break-word" in label
    assert ".step-row > .badge { justify-self: end; }" in css
    assert "grid-column: 1 / -1" in css
    assert '<span class="step-ellipsis">…</span>' in harness
    for badge in ("✓ 허용", "⏳ 확인 대기", "✕ 거부", "ℹ 막힘", "ℹ 준비"):
        assert badge in harness
    assert "주인 ${letter} 확인" in harness
    assert 'id="plaza-game"' in harness
    assert "window.PlazaGame = { mount, update };" in plaza

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setEmulatedMedia",
            features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
        )
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        browser.navigate(url)
        if browser.evaluate("""(() => { const t = document.querySelector('#setup-toggle'); return Boolean(t) && t.getAttribute('aria-expanded') === 'false'; })()"""):
            browser.press("#setup-toggle", False)
            browser.wait("document.querySelector('#setup-controls') && !document.querySelector('#setup-controls').hidden")
        for owner, adapter in (("owner-A", "gemini"), ("owner-B", "mcp"), ("owner-C", "openai")):
            browser.choose(owner, adapter, False)
            browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
            browser.wait(
                "Boolean(document.querySelector("
                + json.dumps(f'.owner-column[data-owner="{owner}"] [data-state=attached]')
                + "))"
            )
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            found = _wait_action(browser)
            current = browser.evaluate("""(() => {
              const row = document.querySelector('.step-row.is-current');
              return row ? row.dataset.n : '';
            })()""")
            if found == "owner-C" and current == "9":
                break
            if found.startswith("owner-"):
                browser.press(f'button[data-action=confirm][data-owner="{found}"]', False)
                continue
            assert found == "advance"
            browser.press("#advance", False)
        else:
            raise AssertionError("주인 C 확인 대기에 도달하지 못했다")
        for width, height, mobile in SIZES:
            browser.call(
                "Emulation.setDeviceMetricsOverride",
                width=width, height=height, deviceScaleFactor=1, mobile=mobile,
            )
            for theme in ("dark", "light"):
                browser.evaluate(
                    "document.documentElement.dataset.theme = "
                    + json.dumps(theme)
                    + "; localStorage.setItem('kg-theme', "
                    + json.dumps(theme)
                    + "); true"
                )
                _reveal(browser)
                measured = browser.evaluate(MEASURE)
                assert measured["vw"] == width and measured["vh"] == height
                assert measured["legend"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]
                assert measured["confirm"] == "주인 C 확인"
                assert measured["owners"] == ["주인 A", "주인 B", "주인 C"]
                assert measured["plaza"] is True
                current_row = next(row for row in measured["rows"] if row["n"] == "9")
                assert current_row["current"] == "true"
                assert current_row["badge"] == "⏳ 확인 대기"
                assert "커피 관심 있음" in current_row["label"]
                assert current_row["phrase"] is True
                assert current_row["wordBreak"] == "keep-all"
                assert current_row["labelContrast"] >= 4.5
                assert current_row["badgeContrast"] >= 4.5
                for row in measured["rows"]:
                    assert row["badge"] in BADGES
                    assert row["overlap"] == 0
                    assert row["boxOverlap"] == 0
                    assert row["clipped"] is False
                    if row["current"] == "true":
                        assert row["labelContrast"] >= 4.5
                        assert row["badgeContrast"] >= 4.5
                    if width < 800:
                        assert row["vgap"] >= 8
                    elif row["hgap"] is not None and row["vgap"] is not None and row["vgap"] < 0:
                        assert row["hgap"] >= 12


def test_live_p724_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
