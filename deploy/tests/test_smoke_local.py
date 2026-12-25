import pytest

from deploy import endpoint_check, smoke_local


@pytest.mark.parametrize("endpoint_ok", [False, True], ids=["fail", "pass"])
def test_live_p472_smoke_uses_demo_endpoint_result(monkeypatch, endpoint_ok):
    check_endpoints = endpoint_check.check_endpoints
    calls = []

    def check_with_injected_result(client, surface):
        calls.append((client.base_url.host, surface))
        results = check_endpoints(client, surface)
        assert all(result["ok"] for result in results), results
        if not endpoint_ok:
            results[0]["ok"] = False
        return results

    monkeypatch.setattr(endpoint_check, "check_endpoints", check_with_injected_result)

    if endpoint_ok:
        smoke_local.main()
    else:
        with pytest.raises(RuntimeError, match="demo endpoint_check GET /healthz"):
            smoke_local.main()

    assert calls == [("127.0.0.1", "demo")]
