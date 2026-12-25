"""(속성 ID 없음) LIVE-P714. 시드 42 세 주인 재현의 노드별 감사 루트를 확인한다."""

import json
import shutil
import subprocess
from pathlib import Path

from web.harness import api


ROOT = Path(__file__).resolve().parents[3]
JS = ROOT / "web/harness/static/audit_view.js"
NODES = ("gateway", "shared", "private-A", "private-B", "private-C")
ADAPTERS = ("openai", "anthropic", "mcp")
ROOTS = {
    "gateway": "sha256:f96a81c38",
    "shared": "sha256:a7541534e",
    "private-A": "sha256:59f50bcb1",
    "private-B": "sha256:dff166413",
    "private-C": "sha256:f33bd93fc",
}
_MARKUP = r"""
const api = require(process.argv[1]);
const audit = {
  rows: [
    {n: 6, node: "harness", seq: 0, actor: "assistant-A", op: "private.write",
     decision: "deny", reason: "live_ai_unavailable", hash8: "698b4ea5", peer8: null,
     text: "q868-secret-text"},
    {n: 1, node: "gateway", seq: 1, actor: "assistant-A", op: "memory.write",
     decision: "deny", reason: "no_write_down", hash8: "96fe5518", peer8: null}
  ],
  summary: {ok: true, nodes: {gateway: "sha256:f96a81c38"}, links: 0, rows: 2},
  audit_steps: {"harness:0": 1, "gateway:1": 17},
  decisions: {"1": {
    decision: "deny",
    reason: "live_ai_unavailable",
    live_ai_attempts: {count: 3, errors: ["timeout", "http_503", "http_503", "http_401", "q868-secret-text"]},
    prompt: "도구를 한 번 제안한다"
  }}
};
const model = api.viewModel(audit, {node: "all", decision: "deny"});
const row = model.rows.find((item) => item.node === "harness");
const other = model.rows.find((item) => item.node === "gateway");
process.stdout.write(JSON.stringify({
  errors: row.providerErrors,
  reason: row.reason,
  hash8: row.hash8,
  otherErrors: Object.hasOwn(other, "providerErrors"),
  markup: api.renderPanel(model, null),
}));
"""


def _shown():
    node = shutil.which("node")
    assert node
    raw = subprocess.check_output([node, "-e", _MARKUP, str(JS)], text=True, timeout=20)
    body = json.loads(raw)
    assert body["reason"] == "live_ai_unavailable"
    assert body["hash8"] == "698b4ea5"
    assert body["errors"] == ["timeout", "http_503", "http_401"]
    assert body["otherErrors"] is False
    markup = body["markup"]
    assert "q868-secret-text" not in markup
    assert "도구를 한 번 제안한다" not in markup
    assert '<span class="reason-code">timeout</span> <span class="reason-ko">AI 응답 시간이 초과됐다.</span>' in markup
    assert '<span class="reason-code">http_503</span> <span class="reason-ko">AI 서비스를 일시적으로 사용할 수 없다.</span>' in markup
    assert '<span class="reason-line"><span class="reason-code">http_401</span></span>' in markup
    assert markup.count("http_503") == 1


def _request(store, operation, **fields):
    body = json.dumps(fields).encode() if fields else b""
    status, _, data = api.handle("POST", f"/plaza/api/{operation}", body, store)
    assert status == 200, data
    return json.loads(data)


def _roots(directory):
    store = api.RunStore(directory)
    try:
        state = store.state()
        assert state["seed"] == 42
        assert state["owners"] == ["owner-A", "owner-B", "owner-C"]
        for owner, adapter in zip(state["owners"], ADAPTERS, strict=True):
            _request(store, "attach", owner=owner, adapter=adapter)
        state = _request(store, "advance")["state"]
        while not state["done"]:
            current = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = current.get("confirm_by")
            update = _request(store, "confirm", owner=owner) if owner else _request(store, "advance")
            assert update["ok"] is True
            state = update["state"]
        checked = store.verify()
        assert checked["ok"] is True
        assert checked["pin"] == {"owners": 3, "matches": True}
        status, _, raw = api.handle("GET", "/plaza/api/audit", b"", store)
        assert status == 200
        summary = json.loads(raw)["summary"]
        assert summary["rows"] == 55
        assert summary["links"] == 17
        return {name: checked["chains"][name]["root"] for name in NODES}
    finally:
        store.close()


def test_live_p714_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42의 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    _shown()
    first = _roots(tmp_path / "first")
    second = _roots(tmp_path / "second")
    assert first == second == ROOTS
