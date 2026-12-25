"""루프백에서 하네스 광장 API를 제공한다."""

import argparse
import hashlib
import json
import os
import sys
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock, Thread

from .api import MAX_BODY, RunStore, handle, json_response, response

_GATEWAY = str(Path(__file__).resolve().parents[2] / "gateway")
if _GATEWAY not in sys.path:
    sys.path.insert(0, _GATEWAY)
from gateway.host_check import INVALID_HOST_BODY, allowed_hosts, host_allowed

HOST = "127.0.0.1"
HOSTS_ENV = "HARNESS_ALLOWED_HOSTS"
STATE_PATH = "/plaza/api/state"


class MockStore:
    """계약 확인용 상태를 제공한다."""

    def __init__(self):
        self.reset()

    def state(self):
        return {
            "run_id": "mock-42", "seed": 42, "owners": 3,
            "attached": self._attached.copy(), "steps": [], "next": None, "done": False,
        }

    def attach(self, owner, adapter):
        record = {"owner": owner, "adapter": adapter, "adapter_class": "MockAdapter"}
        data = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
        record["attach_hash"] = hashlib.sha256(data).hexdigest()
        self._attached[owner] = record
        return record

    def advance(self):
        return {"steps": [], "status": "blocked"}

    def confirm(self, owner):
        return {"ok": False, "reason": "not_your_confirmation"}

    def audit_rows(self):
        return []

    def audit_summary(self):
        return {"ok": False, "nodes": {}, "links": 0, "rows": 0}

    def reset(self):
        self._attached = {}
        return self.state()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def parse_request(self):
        if not super().parse_request():
            return False
        if not host_allowed(self.headers.get_all("Host") or [], self.server.allowed_hosts):
            self.close_connection = True
            self.respond(*response(400, INVALID_HOST_BODY, "application/json; charset=utf-8"))
            return False
        return True

    def respond(self, status, headers, data):
        self.send_response_only(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_error(self, code, message=None, explain=None):
        if code == 501:
            self.dispatch()
            return
        self.respond(*json_response(code, {"error": "invalid_request"}))

    def log_message(self, format, *args):
        pass

    def dispatch(self):
        self.close_connection = True
        lengths = self.headers.get_all("Content-Length") or ["0"]
        length = lengths[0]
        if (
            self.headers.get_all("Transfer-Encoding")
            or len(lengths) != 1
            or not length.isascii()
            or not length.isdecimal()
        ):
            self.respond(*json_response(400, {"error": "invalid_body_length"}))
            return
        length = length.lstrip("0") or "0"
        if len(length) > len(str(MAX_BODY)) or int(length) > MAX_BODY:
            self.respond(*json_response(413, {"error": "body_too_large"}))
            return
        size = int(length)
        body = self.rfile.read(size)
        if len(body) != size:
            self.respond(*json_response(400, {"error": "invalid_body_length"}))
            return
        with self.server.store_lock:
            result = handle(self.command, self.path, body, self.server.store)
        self.respond(*result)

    do_GET = do_POST = dispatch


class Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        print("하네스 HTTP 요청 처리 오류", file=sys.stderr)

    def __init__(self, port, store):
        self.allowed_hosts = allowed_hosts(os.environ.get(HOSTS_ENV), HOSTS_ENV)
        self.store = store
        self.store_lock = Lock()
        super().__init__((HOST, port), Handler)


def check(server):
    worker = Thread(target=server.serve_forever)
    worker.start()
    try:
        connection = HTTPConnection(HOST, server.server_port, timeout=5)
        try:
            connection.request("GET", STATE_PATH)
            reply = connection.getresponse()
            status, size = reply.status, len(reply.read())
        except (OSError, HTTPException):
            status, size = 0, 0
        finally:
            connection.close()
        print(f"GET {STATE_PATH} {status:03d} {size}")
        return 0 if status == 200 else 1
    finally:
        server.shutdown()
        worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--mock", action="store_true", help="모의 저장소로 기동한다.")
    parser.add_argument("--check", action="store_true", help="루프백 HTTP 응답을 점검하고 종료한다.")
    args = parser.parse_args()

    with TemporaryDirectory(prefix="harness-plaza-") as directory:
        try:
            store = MockStore() if args.mock else RunStore(Path(directory))
            server = Server(0 if args.check else args.port, store)
        except ModuleNotFoundError as exc:
            if exc.name not in {"mesh.harness_plaza", "mesh.harness_audit"}:
                raise
            parser.exit(1, "하네스 실행 및 감사 모듈 설치를 확인한다. 모의 실행에는 --mock을 사용한다.\n")
        except (OSError, OverflowError):
            parser.exit(1, "루프백 바인딩과 작업 디렉터리를 확인한다.\n")
        with server:
            if args.check:
                return check(server)
            print(f"http://{HOST}:{server.server_port}/plaza/", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
