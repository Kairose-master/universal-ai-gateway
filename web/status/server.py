"""녹화 상황판을 루프백에서 제공한다."""

import argparse
import base64
import hashlib
import json
import re
import sys
from contextlib import closing
from html import escape
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
HOST = "127.0.0.1"
THEME_JS = (ROOT / "static" / "theme.js").read_bytes()
THEME_HASH = base64.b64encode(hashlib.sha256(THEME_JS).digest()).decode("ascii")

sys.path.insert(0, str(ROOT.parents[1] / "gateway"))
from gateway.host_check import INVALID_HOST_BODY, allowed_hosts, host_allowed

ALLOWED_HOSTS = allowed_hosts(None)
JSON = "application/json"
LABELS = {
    "mesh": "메시 노드",
    "x402": "x402 거래",
    "chat": "채팅 단계",
}


def nonnegative_int(value):
    if type(value) is not int or value < 0:
        raise ValueError
    return value


def token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError
    return value


def array(value):
    if not isinstance(value, list):
        raise ValueError
    return value


def mesh_summary(state):
    nodes = [token(node["id"]) for node in array(state["nodes"])]
    if len(set(nodes)) != len(nodes):
        raise ValueError
    stale = {token(row["node"]) for row in array(state.get("stale_nodes", []))}
    return {"responding": len(set(nodes) - stale), "total": len(nodes)}


def x402_summary(state):
    x402 = state["x402"]
    if x402.get("network", "mock:test") not in ("mock:test", "eip155:84532"):
        raise ValueError
    transactions = x402.get("transactions")
    if transactions is None:
        status = x402["status"]
        if type(status) is not int or not 100 <= status <= 599:
            raise ValueError
        transactions = [{
            "id": "1",
            "amount": state["payment_amount"],
            "unit": "KRW",
            "stages": {"retry": {"code": status}},
        }]
    totals = {}
    completed = 0
    for transaction in array(transactions):
        if type(transaction["id"]) not in (str, int):
            raise ValueError
        amount = nonnegative_int(transaction["amount"])
        unit = token(transaction["unit"])
        stages = transaction["stages"]
        if not isinstance(stages, dict):
            raise ValueError
        for stage in ("request", "challenge", "proof", "retry"):
            if stage in stages:
                details = stages[stage]
                if not isinstance(details, dict):
                    raise ValueError
                if "code" in details and type(details["code"]) not in (str, int):
                    raise ValueError
                if "amount" in details:
                    nonnegative_int(details["amount"])
        status = stages.get("retry", {}).get("code")
        totals.setdefault(unit, 0)
        if type(status) is int and 200 <= status < 300:
            completed += 1
            totals[unit] += amount
    # 합계가 정수의 문자열 변환 한도를 넘으면 이 칸의 형식 오류로 처리한다.
    for total in totals.values():
        str(total)
    return {"transactions": len(transactions), "completed": completed, "totals": totals}


def chat_summary(state):
    run = state["run"]
    return {
        "scenario": token(state["scenario"]),
        "automatic": nonnegative_int(run["steps_auto"]),
        "held": nonnegative_int(run["steps_held"]),
    }


def reject_constant(value):
    raise ValueError(value)


def read_card(path, label, summarize):
    try:
        source = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {
            "ok": False,
            "reason": f"{label} 상태 파일이 없다.",
            "action": f"{label} 상태를 지정한 경로에 저장한다.",
        }
    except UnicodeError:
        pass
    except OSError:
        return {
            "ok": False,
            "reason": f"{label} 상태 파일을 읽을 수 없다.",
            "action": f"{label} 상태 파일의 경로와 읽기 권한을 확인한다.",
        }
    else:
        try:
            state = json.loads(source, parse_constant=reject_constant)
            return {"ok": True, **summarize(state)}
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
            pass

    return {
        "ok": False,
        "reason": f"{label} 상태 파일의 형식이 올바르지 않다.",
        "action": f"{label} 상태를 지정한 형식의 JSON으로 다시 저장한다.",
    }


def read_board(paths):
    return {
        key: read_card(paths[key], LABELS[key], summarize)
        for key, summarize in (
            ("mesh", mesh_summary), ("x402", x402_summary), ("chat", chat_summary)
        )
    }


def card_rows(key, card):
    if key == "mesh":
        return [("응답 중 노드", f'{card["responding"]:,} / {card["total"]:,}개')]
    if key == "x402":
        totals = [f"{amount:,} {unit}" for unit, amount in sorted(card["totals"].items())]
        return [
            ("전체 거래", f'{card["transactions"]:,}건'),
            ("재요청 성공", f'{card["completed"]:,}건'),
            ("결제 합계", " · ".join(totals) or "거래 없음"),
        ]
    return [
        ("시나리오", card["scenario"]),
        ("자동 단계", f'{card["automatic"]:,}개'),
        ("보류 단계", f'{card["held"]:,}개'),
    ]


def render_card(key, card):
    if card["ok"]:
        status = "정상"
        rows = "".join(
            f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>"
            for label, value in card_rows(key, card)
        )
        content = f"<dl>{rows}</dl>"
    else:
        status = "확인 필요"
        content = f'<p>{escape(card["reason"])}</p><p>{escape(card["action"])}</p>'
    kind = "ready" if card["ok"] else "issue"
    return (
        f'<section class="{kind}" aria-labelledby="{key}">'
        f'<h2 id="{key}">{LABELS[key]}</h2>'
        f'<p class="status">{status}</p>{content}</section>'
    )


class Handler(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request():
            return False
        if not host_allowed(self.headers.get_all("Host") or [], ALLOWED_HOSTS):
            self.respond(400, INVALID_HOST_BODY, JSON)
            return False
        return True

    def do_GET(self):
        if self.path == "/api/board":
            board = read_board(self.server.paths)
            body = json.dumps(board, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            self.respond(200, body.encode("utf-8"), JSON)
        elif self.path == "/theme.js":
            self.respond(200, THEME_JS, "text/javascript")
        elif self.path == "/":
            try:
                template = INDEX.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                self.respond(500, "화면 파일을 읽을 수 없다.".encode(), "text/plain")
                return
            cards = "".join(render_card(key, card) for key, card in read_board(self.server.paths).items())
            page = template.replace("<!-- board -->", cards).replace("__THEME_HASH__", THEME_HASH)
            self.respond(200, page.encode(), "text/html")
        else:
            self.send_error(404)

    def send_error(self, code, message=None, explain=None):
        self.respond(code, b"Request rejected", "text/plain")

    def log_message(self, format, *args):
        pass

    def respond(self, status, body, mime):
        self.close_connection = True
        self.send_response_only(status)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        policy = (
            "default-src 'none'; style-src 'unsafe-inline'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
        )
        if mime == "text/html":
            policy += f"; script-src 'sha256-{THEME_HASH}'"
        self.send_header("Content-Security-Policy", policy)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class Server(ThreadingHTTPServer):
    def __init__(self, port, paths):
        self.paths = paths
        super().__init__((HOST, port), Handler)


def check(server):
    worker = Thread(target=server.serve_forever)
    worker.start()
    failed = False
    try:
        for path in ("/", "/api/board"):
            try:
                with closing(HTTPConnection(HOST, server.server_port, timeout=5)) as connection:
                    connection.request("GET", path)
                    response = connection.getresponse()
                    status, size = response.status, len(response.read())
            except (OSError, HTTPException):
                status, size = 0, 0
            print(f"GET {path} {status:03d} {size}")
            failed |= status != 200
    finally:
        server.shutdown()
        worker.join()
    return int(failed)


def port_number(value):
    port = int(value)
    if not 0 <= port <= 65535:
        raise argparse.ArgumentTypeError("포트는 0에서 65535 사이의 정수여야 한다.")
    return port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=port_number, default=8769, metavar="PORT")
    parser.add_argument("--check", action="store_true", help="빈 루프백 포트에서 HTTP 응답을 점검한다.")
    for key in LABELS:
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    paths = {key: getattr(args, key) for key in LABELS}
    try:
        server = Server(0 if args.check else args.port, paths)
    except OSError:
        parser.exit(1, "루프백 바인딩과 포트를 확인한다.\n")
    with server:
        if args.check:
            return check(server)
        print(f"http://{HOST}:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    sys.exit(main())
