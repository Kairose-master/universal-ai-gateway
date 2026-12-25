"""LIVE-P648 광장 단계의 실제 HTTP 전송과 실패 기록을 검사한다."""

import json
import secrets
import traceback
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread

import pytest

@pytest.fixture(autouse=True)
def repo_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))


@dataclass
class Provider:
    statuses: list
    models: list
    marker: str = field(repr=False)
    response_text: str = field(repr=False)

    def check_public(self, output):
        if self.marker in output or self.response_text in output:
            pytest.fail("공개 자료에 전송 정보가 포함됐다.", pytrace=False)


@pytest.fixture
def provider(monkeypatch):
    from sdk.assistant_adapters import live_transport

    statuses = []
    models = []
    marker = secrets.token_urlsafe()
    response_text = "provider diagnostic " + marker
    release_timeout = Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            models.append(body["model"])
            status = statuses.pop(0) if statuses else 200
            if status == "disconnect":
                return
            if status == "timeout":
                release_timeout.wait(3)
                return
            if isinstance(status, int) and status != 200:
                self.send_response(status, response_text)
                self.send_header("Retry-After", "9" if status == 429 else response_text)
                self.end_headers()
                self.wfile.write(response_text.encode())
                return
            function = body["tools"][0]["function"]
            args = {field: rule["enum"][0] for field, rule in function["parameters"]["properties"].items()}
            name = function["name"]
            if status == "wrong_tool":
                name = "other_tool"
            if status == "wrong_args":
                args["extra"] = response_text
            reply = {"choices": [{"message": {"content": response_text, "tool_calls": [{
                "type": "function", "function": {"name": name, "arguments": json.dumps(args)},
            }]}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        monkeypatch.setenv(live_transport.KEY_ENV, marker)
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("GATEWAY_LLM_MODEL", "primary")
        monkeypatch.delenv("GATEWAY_LLM_MODELS", raising=False)
        monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0.01")
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield Provider(statuses, models, marker, response_text)
        finally:
            release_timeout.set()
            server.shutdown()
            thread.join()


@pytest.mark.parametrize(
    "statuses,fallbacks,models,delays,errors,reason",
    [
        ([503, 503], "", ["primary"] * 3, [0.01, 0.02], ["http_503"] * 2, "ok"),
        ([503] * 3, "", ["primary"] * 3, [0.01, 0.02], ["http_503"] * 3, "live_ai_unavailable"),
        (["disconnect"], "", ["primary"] * 2, [0.01], ["connection"], "ok"),
        (["timeout"], "", ["primary"] * 2, [0.01], ["timeout"], "ok"),
        ([429], "", ["primary"] * 2, [0.05], ["http_429"], "ok"),
        ([401], "backup", ["primary"], [], ["http_401"], "live_ai_unavailable"),
        ([500], "backup", ["primary"], [], ["http_500"], "live_ai_unavailable"),
        ([502, 503, 504, 503], "primary, one, , one, two",
         ["primary"] * 3 + ["one", "two"], [0.01, 0.02],
         ["http_502", "http_503", "http_504", "http_503"], "ok"),
        (["wrong_tool"], "backup", ["primary"], [], ["invalid_ai_proposal"], "invalid_ai_proposal"),
        (["wrong_args"], "backup", ["primary"], [], ["invalid_ai_proposal"], "invalid_ai_proposal"),
    ],
)
def test_live_p648_step(tmp_path, monkeypatch, provider, capfd, statuses, fallbacks, models, delays, errors, reason):
    from sdk.assistant_adapters import live_transport
    from web.harness.api import RunStore, handle

    provider.statuses.extend(statuses)
    if "timeout" in statuses:
        monkeypatch.setattr(live_transport, "DEFAULT_TIMEOUT", 1)
    monkeypatch.setenv("GATEWAY_LLM_MODELS", fallbacks)
    observed_delays = []
    monkeypatch.setattr(live_transport, "sleep", observed_delays.append)

    store = RunStore(tmp_path)
    try:
        status, _, data = handle("POST", "/plaza/api/run", b'{"assistant_mode":"live"}', store)
        assert status == 200
        assert json.loads(data)["assistant_mode"] == "live"
        for owner in ("owner-A", "owner-B", "owner-C"):
            store.attach(owner, "openai")
        status, _, data = handle("POST", "/plaza/api/advance", b"{}", store)
        assert status == 200
        provider.check_public(data.decode())
        result = json.loads(data)
        first = result["steps"][0]
        assert first["n"] == 1
        if reason == "ok":
            assert first["decision"] == "allow"
        else:
            assert first["decision"] == "deny"
            assert first["reason_code"] == reason
        assert first["live_ai_attempts"] == {"count": len(models), "errors": errors}
        assert provider.models[:len(models) + 1] == [*models, "primary"]
        assert observed_delays == pytest.approx(delays)
        for output in capfd.readouterr():
            provider.check_public(output)
    finally:
        store._run.close()


def test_live_p648_exception(provider):
    from sdk.assistant_adapters import live_transport

    provider.statuses.append(403)
    endpoint = live_transport.LiveTransport(
        live_transport.live_configuration()[0], "primary", live_transport.KEY_ENV,
    )
    with pytest.raises(live_transport.LiveTransportError, match="^live ai unavailable$") as failure:
        endpoint.exchange({"messages": []})
    assert failure.value.__context__ is None
    rendered = "".join(traceback.format_exception(failure.value)) + repr(vars(failure.value))
    provider.check_public(rendered)
