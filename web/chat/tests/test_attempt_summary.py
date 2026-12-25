"""LIVE-P699 같은 제안 단계의 전송 시도와 공개 오류 표시를 확인한다."""

import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


from test_harness_stream import DOM, STATIC
from test_live_assistant import env, new_conversation, post  # noqa: F401


def test_live_p699_chat_attempts(env):
    requests = []

    class Provider(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            requests.append(self.rfile.read(int(self.headers["Content-Length"])))
            if len(requests) == 2:
                self.send_response(503)
                payload = b"private-provider-response"
            else:
                self.send_response(200)
                payload = b'{"choices":[{"message":{"content":"ok"}}]}'
            self.end_headers()
            self.wfile.write(payload)

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        env(base_url=f"http://127.0.0.1:{provider.server_port}/v1")
        thread = Thread(target=provider.serve_forever)
        thread.start()
        try:
            conversation = new_conversation()
            first = post(conversation)
            second = post(conversation)
        finally:
            provider.shutdown()
            thread.join()

    assert first["live"] and second["live"]
    assert len(requests) == 3 and requests[1] == requests[2]
    one = first["assistant"]["live_ai_attempts"]
    two = second["assistant"]["live_ai_attempts"]
    assert one == {"count": 1, "errors": []}
    assert two == {"count": 2, "errors": ["http_503"]}
    assert "private-provider-response" not in json.dumps(second)
    long = {"count": 4, "errors": ["timeout", "private-provider-response", "http_503"]}
    single_error = {"count": 1, "errors": ["bad_response"]}
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    renderer = app[app.index("const ATTEMPT_ERROR_TEXT"):app.index("function renderMessage(")]
    script = "\n".join([
        DOM, renderer, f"const inputs = {json.dumps([one, two, long, single_error])};",
        "console.log(JSON.stringify(inputs.map((input) => renderAttemptSummary(input).html)));",
    ])
    result = subprocess.run(["node"], input=script, text=True, capture_output=True, check=True, timeout=10)
    normal, retried, collapsed, failed = json.loads(result.stdout)
    assert '<details class="attempt-summary" open="">' in normal
    assert "<summary>시도 1회 · 오류 0건</summary><ul><li>오류 없음</li></ul>" in normal
    assert '<details class="attempt-summary" open="">' in retried
    assert "<summary>시도 2회 · 오류 1건</summary>" in retried
    assert "<li><code>http_503</code> AI 서비스를 일시적으로 사용할 수 없다.</li>" in retried
    assert '<details class="attempt-summary"><summary>시도 4회 · 오류 3건</summary>' in collapsed
    assert collapsed.index("<code>timeout</code>") < collapsed.index("<code>unknown</code>") < collapsed.index("<code>http_503</code>")
    assert "private-provider-response" not in collapsed
    assert "<summary>시도 1회 · 오류 1건</summary>" in failed
    assert "<code>bad_response</code>" in failed
    assert "renderAttemptSummary(message.live_ai_attempts)" in app
