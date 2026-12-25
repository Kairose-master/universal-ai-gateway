"""LIVE-P540의 기동 상태 판정과 출력 재현성을 확인한다."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from mesh.launch import main


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if self.path == "/healthz" and "Authorization" not in self.headers else 400
        self.send_response_only(code)
        self.end_headers()


def test_live_p540_launch_status(tmp_path, capsys):
    with HTTPServer(("127.0.0.1", 0), HealthHandler) as first, HTTPServer(
        ("127.0.0.1", 0), HealthHandler
    ) as second:
        ports = {"gateway": first.server_port, "private-A": second.server_port}
        topology = {
            "nodes": {
                name: {"host": "127.0.0.1", "port": port}
                for name, port in reversed(list(ports.items()))
            },
            "actors": {"gateway": {"token": "mock-token"}},
        }
        (tmp_path / "topology.json").write_text(json.dumps(topology), encoding="utf-8")
        args = ["status", "--dir", str(tmp_path)]
        thread = Thread(target=first.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            for expected_exit in (0, 1):
                if expected_exit == 0:
                    with_second = Thread(target=second.serve_forever, kwargs={"poll_interval": 0.01})
                    with_second.start()
                try:
                    assert main(args) == expected_exit
                    table = capsys.readouterr().out
                    expected = [
                        {"node": name, "port": port, "responds": True, "code": 200}
                        for name, port in ports.items()
                    ]
                    if expected_exit == 1:
                        expected[1].update(responds=False, code=None)
                    assert [line.split() for line in table.splitlines()] == [
                        ["노드", "포트", "응답", "코드"],
                        ["gateway", str(ports["gateway"]), "예", "200"],
                        ["private-A", str(ports["private-A"]), "아니오", "-"]
                        if expected_exit else ["private-A", str(ports["private-A"]), "예", "200"],
                    ]
                    assert main([*args, "--json"]) == expected_exit
                    output = capsys.readouterr().out
                    assert json.loads(output) == expected
                    assert main([*args, "--json"]) == expected_exit
                    assert capsys.readouterr().out == output
                finally:
                    if expected_exit == 0:
                        second.shutdown()
                        with_second.join()
                        second.server_close()
        finally:
            first.shutdown()
            thread.join()
