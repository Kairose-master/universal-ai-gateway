import json

import pytest


@pytest.fixture(autouse=True)
def _live_env(request):
    owner_pubkeys = getattr(request.module, "LIVE_OWNER_PUBKEYS", None)
    if owner_pubkeys is None:
        return

    monkeypatch = request.getfixturevalue("monkeypatch")
    tmp_path = request.getfixturevalue("tmp_path")
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(owner_pubkeys))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    if getattr(request.module, "LIVE_CLEAR_SCENARIO", False):
        monkeypatch.delenv("GATEWAY_SCENARIO", raising=False)
