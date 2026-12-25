"""LIVE-P598 감사 영역의 필터, 행 상세, 교차 연결 이동, 결정성을 확인한다.

실제 샘플은 RunStore 전체 실행의 GET /plaza/api/audit 응답이다. 모의 샘플은 deny만, 체인 깨짐, 빈 표 세 개다.
"""

import json
import re
import shutil
import subprocess
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import pytest

from mesh.scenarios.m9_plaza import PRIVATE_TEXTS
from web.harness.api import RunStore, handle


_STATIC = Path(__file__).resolve().parents[1] / "static"
_JS = _STATIC / "audit_view.js"
_CSS = _STATIC / "audit_view.css"
_NODE = shutil.which("node")
_NODE_FILTERS = ("all", "gateway", "shared", "private-A", "private-B", "private-C")
_DECISION_FILTERS = ("all", "allow", "deny", "pending")
_OWNERS = ("owner-A", "owner-B", "owner-C")
_AUTO_ADAPTERS = ("openai", "anthropic", "mcp")
_RUNNER = r"""
const api = require(process.argv[1]);
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const out = input.jobs.map((job) => {
  const model = api.viewModel(job.audit, job.filter);
  return job.panel ? api.renderPanel(model, job.selected) : model;
});
process.stdout.write(JSON.stringify(out));
"""
_SECRET_MARKERS = {
    "text": "q750원문표식",
    "body": "q750bodymark",
    "signature": "q750sigvalue",
    "sig": "q750sigshort",
    "token": "q750tokenval",
    "private_text": "q750privtext",
}

pytestmark = pytest.mark.skipif(_NODE is None, reason="node가 없다")


def _run(jobs):
    payload = json.dumps({"jobs": jobs}, ensure_ascii=False).encode("utf-8")
    raw = subprocess.check_output([_NODE, "-e", _RUNNER, str(_JS)], input=payload, timeout=60)
    return raw, json.loads(raw.decode("utf-8"))


def _model(audit, node="all", decision="all"):
    return _run([{"audit": audit, "filter": {"node": node, "decision": decision}}])[1][0]


def _panel(audit, node="all", decision="all", selected=None):
    job = {"audit": audit, "filter": {"node": node, "decision": decision}, "panel": True, "selected": selected}
    return _run([job])[1][0]


@contextmanager
def _completed_run(workdir: Path):
    """세 주인이 꽂고 모든 단계를 끝낸 실행을 제공한다."""
    store = RunStore(workdir)

    def call(method, path, body=None):
        data = b"" if body is None else json.dumps(body).encode("utf-8")
        status, _, raw = handle(method, path, data, store)
        return status, json.loads(raw)

    try:
        for owner, adapter in zip(_OWNERS, _AUTO_ADAPTERS):
            assert call("POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})[0] == 200
        for _ in range(60):
            state = call("GET", "/plaza/api/state")[1]
            if state["done"] or state["next"] is None:
                break
            step = next(item for item in state["steps"] if item["n"] == state["next"])
            if step["status"] == "waiting_confirm":
                call("POST", "/plaza/api/confirm", {"owner": step["confirm_by"]})
            else:
                call("POST", "/plaza/api/advance")
        assert call("GET", "/plaza/api/state")[1]["done"] is True
        yield store
    finally:
        store.close()


def _full_run(workdir: Path) -> bytes:
    with _completed_run(workdir) as store:
        status, _, raw = handle("GET", "/plaza/api/audit", b"", store)
        assert status == 200
        return raw


@pytest.fixture(scope="module")
def completed_run(tmp_path_factory):
    with _completed_run(tmp_path_factory.mktemp("q750-run")) as store:
        yield store


@pytest.fixture(scope="module")
def real_audit_bytes(completed_run):
    status, _, raw = handle("GET", "/plaza/api/audit", b"", completed_run)
    assert status == 200
    return raw


@pytest.fixture(scope="module")
def real_audit(real_audit_bytes):
    return json.loads(real_audit_bytes)


def _row(node, seq, decision, reason="ok", hash8=None, peer8=None, n=1, op="state.read", actor="viewer"):
    return {
        "n": n, "node": node, "seq": seq, "actor": actor, "op": op, "decision": decision,
        "reason": reason, "hash8": hash8 or f"{seq:08x}", "peer8": peer8,
    }


def _deny_only():
    rows = [
        _row("gateway", 3, "deny", "missing_owner_signature", "aaaa0003", op="meetup.propose", actor="assistant-A"),
        _row("gateway", 5, "deny", "no_write_down", "aaaa0005", op="memory.write", actor="assistant-A"),
        _row("shared", 1, "deny", "no_write_down", "bbbb0001", peer8="aaaa0005", n=2, op="shared.commit", actor="gateway"),
    ]
    return {"rows": rows, "summary": {"ok": True, "nodes": {"gateway": "1" * 16, "shared": "2" * 16}, "links": 1, "rows": 3}}


def _chain_broken():
    rows = [
        _row("gateway", 0, "allow", hash8="cccc0000"),
        _row("gateway", 1, "pending", "awaiting_owner", "cccc0001", op="meetup.propose", actor="assistant-B"),
        _row("private-A", 0, "allow", hash8="dddd0000", peer8="eeee9999", n=3, op="private.write", actor="assistant-A"),
    ]
    return {"rows": rows, "summary": {"ok": False, "nodes": {"gateway": "3" * 16}, "links": 0, "rows": 3}}


def _empty():
    return {"rows": [], "summary": {"ok": True, "nodes": {}, "links": 0, "rows": 0}}


def _samples(real):
    return {"real": real, "deny_only": _deny_only(), "chain_broken": _chain_broken(), "empty": _empty()}


def test_live_p598_filter_rows(real_audit):
    """노드와 판정 필터의 행 수는 응답 행에서 그 값을 가진 행 수와 같다."""
    raw = real_audit["rows"]
    jobs = [
        {"audit": real_audit, "filter": {"node": node, "decision": decision}}
        for node in _NODE_FILTERS for decision in _DECISION_FILTERS
    ]
    models = _run(jobs)[1]
    for job, model in zip(jobs, models):
        node, decision = job["filter"]["node"], job["filter"]["decision"]
        expected = [
            row for row in raw
            if (node == "all" or row["node"] == node) and (decision == "all" or row["decision"] == decision)
        ]
        assert [(row["node"], row["seq"]) for row in model["rows"]] == [(row["node"], row["seq"]) for row in expected]
        assert model["filter"] == {"node": node, "decision": decision}
        assert model["total"] == len(raw)
    deny = _model(_deny_only(), decision="allow")
    assert deny["rows"] == []
    assert deny["emptyText"] == "고른 필터에 맞는 행이 없다."
    assert _model(real_audit, node="nope", decision="DROP")["filter"] == {"node": "all", "decision": "all"}


def test_live_p598_counts(real_audit):
    """노드별, 판정별 개수는 필터와 무관하게 전체 행에서 센다."""
    for audit in _samples(real_audit).values():
        raw = audit["rows"]
        nodes = Counter(row["node"] for row in raw)
        decisions = Counter(row["decision"] for row in raw)
        for node, decision in (("all", "all"), ("gateway", "deny"), ("private-C", "pending")):
            model = _model(audit, node, decision)
            assert list(model["counts"]["node"]) == list(_NODE_FILTERS)
            assert list(model["counts"]["decision"]) == list(_DECISION_FILTERS)
            assert model["counts"]["node"] == {"all": len(raw), **{name: nodes[name] for name in _NODE_FILTERS[1:]}}
            assert model["counts"]["decision"] == {"all": len(raw), **{name: decisions[name] for name in _DECISION_FILTERS[1:]}}


def test_live_p598_chain_text(real_audit):
    """체인 검증 문구는 응답 summary의 ok, 노드 수, links, rows를 그대로 옮긴다."""
    broken = _model(_chain_broken())
    assert broken["verdict"] == "fail"
    assert broken["chainText"] == (
        "체인 검증 실패. 노드 1개, 교차 연결 0건, 행 3개. 검증에 실패한 노드 체인의 행은 표에서 빠진다."
        " 연결 대상을 표에서 찾지 못한 행 1개."
    )
    assert broken["unresolved"] == 1
    whole = _model(_deny_only())
    assert whole["verdict"] == "ok"
    assert whole["chainText"] == "체인 검증 통과. 노드 2개, 교차 연결 1건, 행 3개."
    real = _model(real_audit)
    summary = real_audit["summary"]
    assert real["verdict"] == ("ok" if summary["ok"] else "fail")
    head = "체인 검증 통과." if summary["ok"] else "체인 검증 실패."
    assert real["chainText"].startswith(f"{head} 노드 {len(summary['nodes'])}개, 교차 연결 {summary['links']}건, 행 {summary['rows']}개.")
    markup = _panel(_chain_broken())
    assert '<p class="av-chain" data-verdict="fail"><span class="av-decision" data-decision="deny">✕ 거부</span> 체인 검증 실패.' in markup


def test_live_p598_empty_text():
    """빈 표는 '감사 기록이 없다.'를 표 본문에 보인다."""
    model = _model(_empty())
    assert model["rows"] == [] and model["total"] == 0
    assert model["emptyText"] == "감사 기록이 없다."
    assert model["counts"]["node"] == {name: 0 for name in _NODE_FILTERS}
    assert model["chainText"] == "체인 검증 통과. 노드 0개, 교차 연결 0건, 행 0개."
    markup = _panel(_empty())
    assert '<td colspan="11" class="av-empty">감사 기록이 없다.</td>' in markup
    assert "0행 중 0행 표시" in markup
    assert _model({})["emptyText"] == "감사 기록이 없다."
    assert _model(None)["verdict"] == "fail"


def test_live_p598_deterministic(real_audit):
    """네 샘플을 필터마다 두 번씩 처리한 viewModel과 마크업 바이트가 같다."""
    jobs = []
    for audit in _samples(real_audit).values():
        for node in _NODE_FILTERS:
            for decision in _DECISION_FILTERS:
                jobs.append({"audit": audit, "filter": {"node": node, "decision": decision}})
        first = audit["rows"][0] if audit["rows"] else None
        selected = f"{first['node']}-{first['seq']}" if first else None
        jobs.append({"audit": audit, "filter": {}, "panel": True, "selected": selected})
    first_raw, _ = _run(jobs)
    second_raw, _ = _run(jobs)
    assert first_raw == second_raw


def test_live_p598_markup_regions(real_audit):
    """필터 두 개, 행 보기 버튼, 상세 영역, 교차 연결 이동 버튼이 마크업에 있다. 판정은 색 속성과 글자를 함께 쓴다."""
    model = _model(real_audit)
    linked = next(row for row in model["rows"] if row["peer"])
    peer_hash = next(
        row["hash8"] for row in real_audit["rows"] if f"{row['node']}-{row['seq']}" == linked["peer"]["key"]
    )
    assert peer_hash == linked["peer8"]
    markup = _panel(real_audit, selected=linked["key"])
    assert '<div class="av-filters" role="group" aria-label="감사 필터">' in markup
    assert '<label for="av-node">노드</label><select id="av-node" data-av-filter="node">' in markup
    assert '<label for="av-decision">판정</label><select id="av-decision" data-av-filter="decision">' in markup
    for name in _NODE_FILTERS[1:] + _DECISION_FILTERS[1:]:
        assert f'<option value="{name}">' in markup or f'<option value="{name}" selected>' in markup
    assert markup.count('class="av-open"') == len(real_audit["rows"])
    assert f'data-av-open="{linked["key"]}" aria-controls="av-detail" aria-expanded="true"' in markup
    assert f'<section id="av-detail" class="av-detail" aria-labelledby="av-detail-title" tabindex="-1" data-av-key="{linked["key"]}">' in markup
    for label in ("노드", "seq", "행위자", "동작", "판정", "사유", "해시 앞 8자", "연결 대상 해시 앞 8자"):
        assert f"<dt>{label}</dt>" in markup
    assert f'class="av-link" data-av-go="{linked["peer"]["key"]}"' in markup
    assert '<span class="av-decision" data-decision="allow">' in markup
    deny = _panel(_deny_only())
    assert '<span class="av-decision" data-decision="deny">' in deny
    pending = _panel(_chain_broken())
    assert '<span class="av-decision" data-decision="pending">' in pending
    back = _panel(_deny_only(), selected="gateway-5")
    assert "이 행을 가리키는 행:" in back and 'data-av-go="shared-1"' in back
    hidden = _panel(_deny_only(), node="shared", selected="shared-1")
    assert 'aria-label="gateway seq 5 행으로 이동 (필터를 풀고 이동)"' in hidden
    css = _CSS.read_text(encoding="utf-8")
    assert "focus-visible" in css and "prefers-reduced-motion" in css
    for decision in ("allow", "deny", "pending"):
        assert f'.av-decision[data-decision="{decision}"]' in css


def test_live_p598_no_raw_or_signature(real_audit):
    """응답 행의 아홉 필드 밖 값과 개인 원문은 viewModel과 마크업에 없다."""
    audit = json.loads(json.dumps(_deny_only()))
    for row in audit["rows"]:
        row.update(_SECRET_MARKERS)
    audit["summary"]["signature"] = _SECRET_MARKERS["signature"]
    audit["rows"][0]["actor"] = '<img src=x onerror="alert(1)">'
    raw, _ = _run([
        {"audit": audit, "filter": {}},
        {"audit": audit, "filter": {}, "panel": True, "selected": "gateway-3"},
        {"audit": real_audit, "filter": {}, "panel": True, "selected": "gateway-3"},
    ])
    text = raw.decode("utf-8")
    for marker in _SECRET_MARKERS.values():
        assert marker not in text
    assert "<img" not in text
    for private in PRIVATE_TEXTS.values():
        assert private not in text
    js = _JS.read_text(encoding="utf-8")
    for path_text in (js, _CSS.read_text(encoding="utf-8")):
        assert re.search(r"\b(?:https?|wss?):", path_text) is None
        assert "//" not in path_text
    assert js.count("fetch(") == 1 and '"/plaza/api/audit"' in js


def test_live_p598_peer_links(real_audit):
    """연결 대상은 hash8이 peer8과 같은 행이고, 찾은 연결 수는 요약의 links와 같다."""
    model = _model(real_audit)
    by_key = {f"{row['node']}-{row['seq']}": row for row in real_audit["rows"]}
    resolved = [row for row in model["rows"] if row["peer"]]
    for row in resolved:
        assert by_key[row["peer"]["key"]]["hash8"] == row["peer8"]
        target = next(item for item in model["rows"] if item["key"] == row["peer"]["key"])
        assert row["key"] in [ref["key"] for ref in target["linkedFrom"]]
    assert len(resolved) == real_audit["summary"]["links"]
    with_peer = sum(1 for row in real_audit["rows"] if row["peer8"])
    assert model["unresolved"] == with_peer - len(resolved)


def test_live_p598_same_seed_same_roots(real_audit_bytes, tmp_path):
    """같은 시드 42로 두 번 실행한 감사 응답 바이트와 노드 루트가 같다."""
    again = _full_run(tmp_path)
    assert again == real_audit_bytes
    assert json.loads(again)["summary"]["nodes"] == json.loads(real_audit_bytes)["summary"]["nodes"]


def test_live_p598_full_run_chain_ok(real_audit):
    assert real_audit["summary"]["ok"] is True
    assert any(row["node"] == "private-C" for row in real_audit["rows"])


@pytest.mark.xfail(
    strict=True,
    reason=(
        "q750 결함 2: mesh.harness_audit.summary의 nodes 값이 'sha256:' 접두사를 포함한 앞 16자라 "
        "harness.js root16의 16진수 16자 규칙에 맞지 않아 화면에 노드 루트가 하나도 보이지 않는다."
    ),
)
def test_live_p598_node_roots_hex16(real_audit):
    roots = real_audit["summary"]["nodes"]
    assert roots
    for value in roots.values():
        assert len(value) == 16 and all(ch in "0123456789abcdef" for ch in value)


def test_live_p707_deny_filter_rows_visible(tmp_path):
    """(속성 ID 없음) LIVE-P707. 시드 42 거부 행은 표 높이와 뷰포트 안에 있다."""
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    from scripts.harness_browser_smoke import Chromium, find_chromium

    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")

    rows = [
        _row("shared", 8, "deny", "not_owner", "a7541534", "5a2a5801", op="shared.commit", actor="gateway"),
        _row("gateway", 22, "deny", "missing_owner_signature", "d5374834", op="meetup.propose", actor="assistant-A"),
        _row("gateway", 26, "deny", "no_write_down", "96fe5518", op="memory.write", actor="assistant-A"),
        _row("gateway", 28, "deny", "no_write_down", "110fa613", op="meetup.propose", actor="assistant-A"),
    ]
    audit = {
        "rows": rows,
        "summary": {
            "ok": True,
            "nodes": {
                "gateway": "sha256:f96a81c38",
                "private-A": "sha256:59f50bcb1",
                "private-B": "sha256:dff166413",
                "private-C": "sha256:f33bd93fc",
                "shared": "sha256:a7541534e",
            },
            "links": 17,
            "rows": 55,
        },
        "audit_steps": {"shared:8": 19, "gateway:22": 15, "gateway:26": 17, "gateway:28": 18},
    }
    markup = _panel(audit, decision="deny")
    assert 'id="av-decision"' in markup
    assert 'value="deny" selected' in markup
    site = tmp_path / "site"
    site.mkdir()
    for name in ("harness.css", "harness-tokens.css", "audit_view.css"):
        (site / name).symlink_to(_STATIC / name)
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"ko\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<link rel=\"stylesheet\" href=\"harness-tokens.css\">"
        "<link rel=\"stylesheet\" href=\"harness.css\">"
        "<link rel=\"stylesheet\" href=\"audit_view.css\"></head><body>"
        "<div id=\"app\" class=\"app\"><nav id=\"sidebar\"></nav><div class=\"workspace\"><main id=\"harness\">"
        "<section id=\"audit\" class=\"av-on\"><h2 id=\"audit-title\">감사</h2>"
        f"<div id=\"audit-view\" class=\"av\">{markup}</div></section></main></div></div></body></html>",
        encoding="utf-8",
    )
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    measure = r"""
    (async () => {
      document.documentElement.setAttribute('data-theme', %s);
      document.querySelector('.av-filters').scrollIntoView({block: 'start'});
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const wrap = document.querySelector('.av-table-wrap');
      const box = wrap.getBoundingClientRect();
      const vh = window.innerHeight;
      const rows = [...document.querySelectorAll('.av-table tbody tr[data-av-key]')];
      return {
        maxHeight: getComputedStyle(wrap).maxHeight,
        scrollHeight: wrap.scrollHeight,
        clientHeight: wrap.clientHeight,
        docWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
        vw: window.innerWidth,
        rows: rows.map((row) => {
          const rect = row.getBoundingClientRect();
          return {
            key: row.dataset.avKey,
            height: rect.height,
            inView: rect.top >= -1 && rect.bottom <= vh + 1,
            inWrap: rect.top >= box.top - 1 && rect.bottom <= box.bottom + 1,
            step: row.children[2].textContent,
            decision: row.querySelector('.av-decision').textContent,
          };
        }),
      };
    })()
    """
    expected = {
        "shared-8": "19",
        "gateway-22": "15",
        "gateway-26": "17",
        "gateway-28": "18",
    }
    try:
        with Chromium(executable, tmp_path).open() as browser:
            browser.call("Page.enable")
            url = f"http://127.0.0.1:{server.server_port}/index.html"
            if browser.call("Page.navigate", url=url).get("errorText"):
                raise AssertionError("감사 표를 열 수 없다")
            browser.wait(
                "document.querySelectorAll('.av-table tbody tr[data-av-key]').length === 4",
                check_alert=False,
            )
            for theme in ("dark", "light"):
                for width, height, mobile in ((1440, 900, False), (1920, 1080, False), (390, 844, True)):
                    browser.call(
                        "Emulation.setDeviceMetricsOverride",
                        width=width, height=height, deviceScaleFactor=1, mobile=mobile,
                    )
                    seen = browser.evaluate(measure % json.dumps(theme), await_promise=True)
                    assert seen["maxHeight"] == "none", (theme, width, seen["maxHeight"])
                    assert seen["scrollHeight"] <= seen["clientHeight"] + 1, (theme, width, seen)
                    assert seen["docWidth"] <= seen["vw"] + 1, (theme, width, seen["docWidth"], seen["vw"])
                    assert [row["key"] for row in seen["rows"]] == list(expected)
                    for row in seen["rows"]:
                        assert row["inView"] and row["inWrap"], (theme, width, row)
                        assert row["decision"] == "✕ 거부"
                        assert row["step"] == expected[row["key"]]
    finally:
        server.shutdown()
        worker.join(timeout=5)


_REASON_KO = {
    "waiting_confirm": "주인 확인을 기다림",
    "missing_owner_signature": "주인 서명이 없어 거부",
    "not_your_confirmation": "다른 주인의 확인 차례라 거부",
    "no_write_down": "더 낮은 등급에는 쓸 수 없어 거부",
    "not_owner": "주인이 아니라 거부",
}
_HEADERS = (
    "상세", "전체 순번", "단계", "노드", "노드 내 순번", "actor", "op",
    "decision", "reason", "hash8", "peer8",
)
_BADGE_TEXT = {"allow": "✓ 허용", "pending": "⏳ 확인 대기", "deny": "✕ 거부"}
_REASON_MEASURE = r"""
(async () => {
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const hexOf = (color) => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 1;
    const context = canvas.getContext("2d", {willReadFrequently: true});
    context.fillStyle = color;
    context.fillRect(0, 0, 1, 1);
    const pixel = context.getImageData(0, 0, 1, 1).data;
    return "#" + [...pixel.subarray(0, 3)].map((value) => value.toString(16).padStart(2, "0")).join("");
  };
  const background = (element) => {
    for (let node = element; node; node = node.parentElement) {
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 1;
      const context = canvas.getContext("2d", {willReadFrequently: true});
      context.fillStyle = getComputedStyle(node).backgroundColor;
      context.fillRect(0, 0, 1, 1);
      const pixel = context.getImageData(0, 0, 1, 1).data;
      if (pixel[3] === 255) return hexOf(`rgb(${pixel[0]}, ${pixel[1]}, ${pixel[2]})`);
    }
    return "";
  };
  const rows = [...document.querySelectorAll(".av-table tbody tr[data-av-key]")].map((row) => {
    const cell = row.children[8];
    const fold = cell.querySelector(".av-fold");
    if (!fold) return {key: row.dataset.avKey, folded: false, text: cell.textContent};
    const summary = fold.querySelector("summary");
    const code = fold.querySelector("div > code");
    const ko = fold.querySelector("p");
    const summaryBox = summary.getBoundingClientRect();
    const codeStyle = getComputedStyle(code);
    const koStyle = ko ? getComputedStyle(ko) : null;
    const codeBox = code.getBoundingClientRect();
    const koBox = ko ? ko.getBoundingClientRect() : null;
    const cellBox = cell.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(code);
    const textBox = range.getBoundingClientRect();
    const content = getComputedStyle(fold, "::details-content");
    return {
      key: row.dataset.avKey,
      folded: true,
      summaryText: summary.textContent,
      summaryW: summaryBox.width,
      summaryH: summaryBox.height,
      full: code.textContent,
      ko: ko ? ko.textContent : "",
      koSize: koStyle ? parseFloat(koStyle.fontSize) : 0,
      codeSize: parseFloat(codeStyle.fontSize),
      koWeight: koStyle ? parseInt(koStyle.fontWeight, 10) : 0,
      codeWeight: parseInt(codeStyle.fontWeight, 10),
      koColor: koStyle ? hexOf(koStyle.color) : "",
      codeColor: hexOf(codeStyle.color),
      koBg: ko ? background(ko) : "",
      codeBg: background(code),
      koFirst: ko ? koBox.top < codeBox.top - 1 || (Math.abs(koBox.top - codeBox.top) <= 1 && koBox.left <= codeBox.left) : null,
      ellipsis: codeStyle.textOverflow === "ellipsis" || Boolean(koStyle && koStyle.textOverflow === "ellipsis"),
      codeOverflow: code.scrollWidth > code.clientWidth + 1 || code.scrollHeight > code.clientHeight + 1,
      inside: textBox.width > 0 && textBox.left >= cellBox.left - 1 && textBox.right <= cellBox.right + 1
        && textBox.top >= cellBox.top - 1 && textBox.bottom <= cellBox.bottom + 1,
      contentVisibility: content.contentVisibility,
    };
  });
  return {
    theme: document.documentElement.dataset.theme,
    width: window.innerWidth,
    docWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
    vw: window.innerWidth,
    headers: [...document.querySelectorAll(".av-table thead th")].map((cell) => cell.textContent),
    badges: [...document.querySelectorAll(".av-table .av-decision")].map((badge) => [badge.dataset.decision, badge.textContent]),
    ids: ["audit", "av-decision", "av-node", "audit-view"].map((id) => Boolean(document.getElementById(id))),
    rows,
  };
})()
"""


def test_live_p709_reason_cell_full_text(real_audit, tmp_path, monkeypatch):
    """(속성 ID 없음) LIVE-P709. 긴 사유 전문이 보이고 한글 설명이 앞에 있다."""
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    from scripts.harness_browser_smoke import Chromium, find_chromium

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3] / "scripts"))
    from ui_spec_check import contrast_ratio

    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")

    found = dict(re.findall(r'^    (\w+): "([^"]+)",$', (_STATIC / "reasons.js").read_text(encoding="utf-8"), re.M))
    assert found == _REASON_KO
    css = _CSS.read_text(encoding="utf-8")
    assert '.av:has(#av-decision option[value="deny"]:checked) .av-table-wrap' in css
    assert "max-height: none" in css
    assert "content-visibility: visible" in css
    harness_css = (_STATIC / "harness.css").read_text(encoding="utf-8")
    assert "float: left" in harness_css
    assert ".reason-ko" in harness_css and ".reason-code" in harness_css

    audit = json.loads(json.dumps(real_audit))
    long_reasons = sorted({row["reason"] for row in audit["rows"] if len(row["reason"]) > 14})
    assert "missing_owner_signature" in long_reasons
    if not any(row["reason"] == "live_ai_unavailable" for row in audit["rows"]):
        seq = max(row["seq"] for row in audit["rows"]) + 1
        audit["rows"].append(_row(
            "gateway", seq, "deny", "live_ai_unavailable", "ab12cd34",
            op="meetup.propose", actor="assistant-A",
        ))
    markup = _panel(audit)
    assert 'id="av-decision"' in markup
    assert "<th scope=\"col\">reason</th>" in markup
    site = tmp_path / "site"
    site.mkdir()
    for name in ("harness.css", "harness-tokens.css", "audit_view.css"):
        (site / name).symlink_to(_STATIC / name)
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"ko\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<link rel=\"stylesheet\" href=\"harness-tokens.css\">"
        "<link rel=\"stylesheet\" href=\"harness.css\">"
        "<link rel=\"stylesheet\" href=\"audit_view.css\"></head><body>"
        "<div id=\"app\" class=\"app\"><nav id=\"sidebar\"></nav><div class=\"workspace\"><main id=\"harness\">"
        "<section id=\"audit\" class=\"av-on\"><h2 id=\"audit-title\">감사</h2>"
        f"<div id=\"audit-view\" class=\"av\">{markup}</div></section></main></div></div></body></html>",
        encoding="utf-8",
    )
    expected_rows = markup.count('<tr id="av-row-')
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with Chromium(executable, tmp_path).open() as browser:
            browser.call("Page.enable")
            url = f"http://127.0.0.1:{server.server_port}/index.html"
            if browser.call("Page.navigate", url=url).get("errorText"):
                raise AssertionError("감사 표를 열 수 없다")
            browser.wait(
                f"document.querySelectorAll('.av-table tbody tr[data-av-key]').length === {expected_rows}",
                check_alert=False,
            )
            for theme in ("dark", "light"):
                for width, height, mobile in ((1440, 900, False), (390, 844, True)):
                    browser.call(
                        "Emulation.setDeviceMetricsOverride",
                        width=width, height=height, deviceScaleFactor=1, mobile=mobile,
                    )
                    browser.evaluate(f"document.documentElement.dataset.theme = {json.dumps(theme)}")
                    seen = browser.evaluate(_REASON_MEASURE, await_promise=True)
                    assert seen["theme"] == theme and seen["width"] == width
                    assert seen["docWidth"] <= seen["vw"] + 1, (theme, width, seen["docWidth"], seen["vw"])
                    assert tuple(seen["headers"]) == _HEADERS
                    assert seen["ids"] == [True, True, True, True]
                    assert {text for _, text in seen["badges"]} == set(_BADGE_TEXT.values())
                    for decision, text in seen["badges"]:
                        assert text == _BADGE_TEXT[decision]
                    folded = [row for row in seen["rows"] if row["folded"]]
                    assert any(row["full"] == "missing_owner_signature" and row["ko"] for row in folded)
                    assert any(row["full"] == "live_ai_unavailable" and row["ko"] == "" for row in folded)
                    for row in folded:
                        preview = row["full"][:13] + "…" if len(row["full"]) > 14 else row["full"]
                        assert row["summaryText"] == preview, row
                        assert row["summaryW"] <= 2 and row["summaryH"] <= 2, row
                        assert "…" not in row["full"]
                        assert row["inside"] is True, (theme, width, row["key"], row["full"])
                        assert row["ellipsis"] is False
                        assert row["codeOverflow"] is False, (theme, width, row)
                        assert row["contentVisibility"] == "visible"
                        assert row["codeSize"] < 16
                        if row["ko"]:
                            assert row["ko"] == _REASON_KO[row["full"]]
                            assert row["koFirst"] is True, (theme, width, row["key"])
                            assert row["koSize"] >= 16
                            assert row["codeSize"] < row["koSize"]
                            assert row["koWeight"] > row["codeWeight"]
                            assert contrast_ratio(row["koColor"], row["koBg"]) >= 4.5
                            assert contrast_ratio(row["codeColor"], row["codeBg"]) >= 4.5
                        else:
                            assert row["full"] not in _REASON_KO
                            assert contrast_ratio(row["codeColor"], row["codeBg"]) >= 4.5
    finally:
        server.shutdown()
        worker.join(timeout=5)


def test_live_p701_audit_step_column(completed_run, real_audit):
    status, _, raw = handle("GET", "/plaza/api/presentation", b"", completed_run)
    assert status == 200
    steps = json.loads(raw)["audit_steps"]
    expected = {}
    decisions = set()
    for row in real_audit["rows"]:
        if row["decision"] in {"allow", "deny"}:
            step = steps[f"{row['node']}:{row['seq']}"]
            assert type(step) is int and 1 <= step <= 19
            expected[f"{row['node']}-{row['seq']}"] = str(step)
            decisions.add(row["decision"])
    assert decisions == {"allow", "deny"}

    markup = _panel({**real_audit, "audit_steps": steps})
    displayed = dict(re.findall(
        r'<tr [^>]*data-av-key="([^"]+)"><td>.*?</td><td>[^<]*</td><td>([^<]*)</td>', markup,
    ))
    assert {key: displayed[key] for key in expected} == expected
