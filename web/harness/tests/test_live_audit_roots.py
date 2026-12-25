"""(속성 ID 없음) 재현 모드와 실제 AI 모드의 공개 감사 루트를 확인한다."""

import json
import re
import subprocess
from itertools import count

import pytest

from mesh.scenarios.m9_plaza import PRIVATE_TEXTS
from scripts.fake_openai_server import NOTICE, OWNERS, Handler
from web.harness.api import RunStore
from web.harness.tests.test_plaza_game import STATIC, call
from web.harness.tests.test_plaza_game_live_bubbles import live_provider, node  # noqa: F401

NODES = {"gateway", "private-A", "private-B", "private-C", "shared"}
PRIVATE_NODES = {"private-A", "private-B", "private-C"}


@pytest.mark.parametrize(("mode", "fault"), [
    ("replay", "none"),
    ("live", "none"),
    ("live", "wrong-tool"),
    ("live", "only-b-profile"),
])
def test_live_p710_public_audit_roots(tmp_path, node, live_provider, mode, fault):
    if fault == "only-b-profile":
        requests = count(1)

        class OnlyBProfile(Handler):
            def do_POST(self):
                # 4~6단계는 주인 B의 프로필 등록 흐름이다.
                self.server.fault = "none" if 4 <= next(requests) <= 6 else "wrong-tool"
                super().do_POST()

        live_provider.RequestHandlerClass = OnlyBProfile
    else:
        live_provider.fault = fault
    store = RunStore(tmp_path)
    try:
        state = call(store, "run", {"assistant_mode": mode})
        for owner, adapter in OWNERS:
            call(store, "attach", {"owner": owner, "adapter": adapter})
        for _ in range(32):
            if state["done"]:
                break
            pending = next((step for step in state["steps"] if step["status"] == "waiting_confirm"), None)
            if pending:
                response = call(store, "confirm", {"owner": pending["confirm_by"]})
            else:
                response = call(store, "advance", {})
            state = response["state"]

        audit = call(store, "audit")
        raw_roots = store.audit_summary()["nodes"]
    finally:
        store.close()

    assert state["done"] and state["seed"] == 42
    assert audit["summary"]["ok"] is True
    roots = audit["summary"]["nodes"]
    assert set(roots) == NODES
    assert audit["summary"].get("harness_root") == raw_roots.get("harness")
    hidden = {
        "wrong-tool": PRIVATE_NODES,
        "only-b-profile": {"private-A", "private-C"},
    }.get(fault, set())
    for name in PRIVATE_NODES:
        if name in hidden:
            assert raw_roots[name] == "sha256:000000000"
            assert roots[name] == "비공개"
        else:
            assert re.fullmatch(r"sha256:[0-9a-f]{9}", roots[name])
            assert roots[name] != "sha256:000000000"
            assert roots[name] == raw_roots[name]

    payload = json.dumps({"state": state, "audit": audit, "assistantMode": mode}, ensure_ascii=False)
    if any(value in payload for value in (live_provider.key, *PRIVATE_TEXTS.values())):
        pytest.fail("공개 실행 응답에 기밀 값이 포함됐다", pytrace=False)
    runner = """
const harness = require(process.argv[1]);
const model = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
process.stdout.write(harness.renderHarness(model));
"""
    markup = subprocess.run(
        [node, "-e", runner, str(STATIC / "harness.js")],
        input=payload, capture_output=True, text=True, check=True, timeout=10,
    ).stdout
    chips = re.findall(r'<span class="node-name">([^<]+)</span> <code class="hash-chip">([^<]+)</code>', markup)
    assert len(chips) == 5
    assert dict(chips) == {
        name: "기록 없음" if value == "sha256:000000000" else value.removeprefix("sha256:")
        for name, value in roots.items()
    }
    assert (NOTICE in markup) == (mode == "live")
    if any(value in markup for value in (live_provider.key, *PRIVATE_TEXTS.values())):
        pytest.fail("공개 감사 화면에 기밀 값이 포함됐다", pytrace=False)
