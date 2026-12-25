"""루프백에서 B3 모의 결제 실행 기록을 재생한다."""

import argparse
import base64
import csv
import hashlib
import json
import os
import re
import sys
from html import escape
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from string import Template
from threading import Thread

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "gateway"))
from gateway.host_check import INVALID_HOST_BODY, allowed_hosts, host_allowed

HOSTS_ENV = "X402VIEW_ALLOWED_HOSTS"
ALLOWED_RECORDING_NETWORKS = ("mock:test", "eip155:84532")
# 네트워크별 허용 수취인 형식. mock:test는 기존 수취인만 받는다.
# eip155:84532는 그 수취인과 0x 뒤 40자리 hex를 받는다.
PAYEE_FORMATS = (
    ("mock:test", re.compile(r"^mock-merchant-01$")),
    ("eip155:84532", re.compile(r"^(?:mock-merchant-01|0x[0-9a-fA-F]{40})$")),
)
METADATA_FIELDS = {
    "headers": ("payment-required", "payment-signature", "payment-response"),
    "keys": ("public_key_hex", "private_key_hex"),
}


class UnsupportedRecordingNetwork(ValueError):
    pass


def payee_allowed(network, payee):
    if type(payee) is not str:
        return False
    for name, pattern in PAYEE_FORMATS:
        if name == network:
            return pattern.fullmatch(payee) is not None
    return False


def metadata(group, names):
    entries = []
    for name in names:
        value = group.get(name)
        if isinstance(value, str) and value:
            raw = value.encode("utf-8")
            digest = hashlib.sha256(raw).hexdigest()[:8]
            entries.append(f"{name} · {len(raw)}바이트 · SHA-256 {digest}")
    return " / ".join(entries) or "미기록"


def render_audit_steps(steps):
    omitted = max(0, len(steps) - 7)
    visible = steps[:6] if omitted else steps
    items = [
        f'<li value="{number}"><code>{escape(str(step["step_id"]))}</code></li>'
        for number, step in enumerate(visible, start=1)
    ]
    if omitted:
        last_id = escape(str(steps[-1]["step_id"]))
        items.extend((
            f'<li class="omitted">+{omitted}단계</li>',
            f'<li value="{len(steps)}"><code>{last_id}</code></li>',
        ))
    return "\n".join(items)


TRANSACTION_STAGES = (
    ("request", "요청"),
    ("challenge", "결제 요구(402)"),
    ("proof", "결제 증빙"),
    ("retry", "재요청 성공"),
)


def legacy_transaction(x402, amount):
    return {
        "id": "1",
        "amount": amount,
        "unit": "KRW",
        "stages": {
            "request": {"code": "GET"},
            "challenge": {"code": 402, "amount": amount},
            "proof": {"code": "PAYMENT-SIGNATURE", "amount": amount},
            "retry": {"code": x402["status"], "amount": amount},
        },
    }


def display_amount(amount, unit):
    if type(amount) is not int or amount < 0:
        raise ValueError("거래 금액은 음이 아닌 정수여야 한다.")
    return f"{amount:,} {unit}"


def transaction_result(stages):
    present = {key for key, _ in TRANSACTION_STAGES if stages.get(key) is not None}
    if present == {"request", "challenge"} and stages["challenge"].get("code") == 402:
        return "challenge-only"
    status = (stages.get("retry") or {}).get("code")
    if len(present) == len(TRANSACTION_STAGES) and type(status) is int and 200 <= status < 300:
        return "success"
    return "missing"


def render_transaction(transaction, number):
    transaction_id = escape(str(transaction["id"]))
    unit = escape(transaction["unit"])
    amount = transaction["amount"]
    charge = display_amount(amount, unit)
    stages = transaction["stages"]
    timeline = []
    results = []
    for key, title in TRANSACTION_STAGES:
        stage = stages.get(key)
        outcome = "단계 누락"
        stage_amount = "미기록"
        if stage is not None:
            outcome = escape(str(stage.get("code", "미기록")))
            if "amount" in stage:
                stage_amount = display_amount(stage["amount"], unit)
        timeline.append(
            f'<li data-stage="{key}"><strong>{title}</strong>'
            f'<span>코드 {outcome} · 금액 {stage_amount}</span></li>'
        )
        results.append(f"<dt>{title}</dt><dd>{outcome}</dd>")

    retry = stages.get("retry") or {}
    status = retry.get("code")
    # 성공한 재요청의 거래 금액을 합계에 한 번 반영한다.
    total = amount if type(status) is int and 200 <= status < 300 else 0
    receipt_id = f"receipt-{number}"
    checked = ' checked="checked"' if number == 1 else ""
    return (
        f'<article class="transaction" data-id="{transaction_id}" '
        f'data-amount="{amount}" data-result="{transaction_result(stages)}">'
        f'<input class="transaction-choice" type="radio" name="transaction" '
        f'id="transaction-{number}" aria-controls="{receipt_id}"{checked} />'
        f'<label for="transaction-{number}">거래 {transaction_id} · {charge}</label>'
        '<ol class="transaction-timeline" aria-label="거래 단계">'
        + "".join(timeline)
        + '</ol>'
        f'<section class="receipt" id="{receipt_id}" aria-label="영수증 상세">'
        '<h3>영수증 상세</h3><dl>'
        f'<dt>거래 번호</dt><dd>{transaction_id}</dd>'
        f'<dt>금액</dt><dd>{charge}</dd>'
        + "".join(results)
        + f'<dt>합계</dt><dd>{display_amount(total, unit)}</dd></dl></section></article>'
    )


def transaction_list(x402, amount):
    transactions = x402.get("transactions")
    if transactions is None:
        transactions = [legacy_transaction(x402, amount)]
    if not isinstance(transactions, list):
        raise ValueError("거래 목록이 필요하다.")
    return transactions


def render_transaction_summary(transactions):
    totals = {}
    for transaction in transactions:
        unit = transaction["unit"]
        totals[unit] = totals.get(unit, 0) + transaction["amount"]
    amounts = "".join(
        f'<span class="transaction-total">{display_amount(total, escape(unit))}</span>'
        for unit, total in sorted(totals.items())
    )
    return f'<span id="transaction-count">전체 {len(transactions)}건</span>{amounts}'


def render_transactions(transactions):
    if not transactions:
        return '<p class="note">거래가 없다.</p>'
    return "\n".join(
        render_transaction(transaction, number)
        for number, transaction in enumerate(transactions, start=1)
    )


def render_csv(transactions):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("transaction_id", "stage_count", "amount", "unit", "result"))
    # 브라우저 문자열 비교와 같은 UTF-16 코드 단위 순서를 사용한다.
    for transaction in sorted(
        transactions, key=lambda item: str(item["id"]).encode("utf-16-be", "surrogatepass")
    ):
        stages = transaction["stages"]
        writer.writerow((
            str(transaction["id"]),
            sum(stages.get(key) is not None for key, _ in TRANSACTION_STAGES),
            transaction["amount"],
            transaction["unit"],
            transaction_result(stages),
        ))
    return output.getvalue().encode("utf-8")


def render(result_file):
    return render_page(json.loads(result_file.read_text(encoding="utf-8")))


def theme_asset():
    data = (ROOT / "static" / "theme.js").read_bytes()
    digest = base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")
    return data, digest


def render_page(result, *, recording=False):
    x402 = result["x402"]
    # 기존 모의 실행 기록은 네트워크 필드를 생략한다.
    network_name = x402.get("network", "mock:test")
    if network_name not in ALLOWED_RECORDING_NETWORKS:
        raise UnsupportedRecordingNetwork
    plan = result["plan"]
    amount = result["payment_amount"]
    if (
        result["scenario"] != "B3"
        or result["pass"] is not True
        or plan["currency"] != "KRW"
        or not payee_allowed(network_name, plan["payee"])
        or type(amount) is not int
        or amount < 0
        or plan["total"] != amount
        or x402["payment_required"] != 1
        or x402["headers_built"] != 1
        or x402["status"] != 200
        or x402["payment_response"] is not True
    ):
        raise ValueError("완료된 B3 x402 실행 기록이 필요하다.")
    audit_steps = result["steps"]
    steps = {step["step_id"]: step for step in audit_steps}
    signed = all(
        steps.get(f"b3.confirm_{lane}", {}).get("decision") == "allow"
        for lane in ("A", "B", "C")
    )
    step_numbers = {
        step["step_id"]: number for number, step in enumerate(audit_steps, start=1)
    }
    signing_step = max(
        (step_numbers.get(f"b3.confirm_{lane}", 0) for lane in ("A", "B", "C"))
    ) if signed else 0
    template = Template((ROOT / "index.html").read_text(encoding="utf-8"))
    audit_list = (
        '<ol class="audit" aria-label="감사 단계">'
        + render_audit_steps(audit_steps) + '</ol>'
    ) if recording else ""
    details = {field: metadata(x402.get(field, {}), names)
               for field, names in METADATA_FIELDS.items()}
    if recording:
        footer = (
            '<table aria-label="헤더와 키 요약"><tbody>'
            f'<tr><th scope="row">헤더</th><td>{details["headers"]}</td></tr>'
            f'<tr><th scope="row">키</th><td>{details["keys"]}</td></tr>'
            '</tbody></table>'
        )
    else:
        footer = f'<p>헤더 · {details["headers"]}</p>\n    <p>키 · {details["keys"]}</p>'
    transactions = transaction_list(x402, amount)
    # 표준 B3 CLI는 모의 견적에 1 KRW당 USDC 원자 단위 1000을 적용한다.
    _theme_js, theme_integrity = theme_asset()
    return template.substitute(
        layout=' class="rec"' if recording else "",
        audit_list=audit_list,
        footer=footer,
        transactions=render_transactions(transactions),
        transaction_summary=render_transaction_summary(transactions),
        amount=f"{amount:,}",
        atomic=f"{amount * 1000:,}",
        network=escape(x402.get("network", "mock:test")),
        recorded_network=escape(x402.get("network", "미기록")),
        challenge_status=402 if x402["payment_required"] else "미기록",
        response_status=x402["status"],
        signing_step=signing_step or "미기록",
        payment_step=step_numbers.get("b3.payment", "미기록"),
        signed="완료" if signed else "미확인",
        verified="성공" if x402["verify"] == 1 else "미확인",
        settled="성공" if x402["settle"] == 1 else "미확인",
        theme_integrity=theme_integrity,
    ).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request():
            return False
        if not host_allowed(self.headers.get_all("Host") or [], self.server.accepted_hosts):
            self.close_connection = True
            self.respond(400, INVALID_HOST_BODY, "application/json")
            return False
        return True

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.respond(200, self.server.page, "text/html")
        elif self.path in ("/?layout=rec", "/index.html?layout=rec"):
            self.respond(200, self.server.recording_page, "text/html")
        elif self.path == "/theme.js":
            self.respond(200, self.server.theme_js, "text/javascript")
        elif self.path == "/export.csv":
            if self.command == "GET":
                self.respond(200, self.server.csv, "text/csv")
            else:
                self.send_error(501)
        else:
            self.send_error(404)

    do_HEAD = do_GET

    def send_error(self, code, message=None, explain=None):
        self.respond(code, b"Request rejected", "text/plain")

    def log_message(self, format, *args):
        pass

    def respond(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if mime == "text/csv":
            self.send_header("Content-Disposition", 'attachment; filename="export.csv"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        policy = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
        if mime == "text/html":
            policy += (
                f"; script-src 'sha256-{self.server.script_hash}' "
                f"'sha256-{self.server.theme_hash}'"
            )
        self.send_header("Content-Security-Policy", policy)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)


class Server(ThreadingHTTPServer):
    def __init__(self, port, result_file):
        self.accepted_hosts = allowed_hosts(os.environ.get(HOSTS_ENV), HOSTS_ENV)
        result = json.loads(result_file.read_text(encoding="utf-8"))
        self.page = render_page(result)
        self.recording_page = render_page(result, recording=True)
        self.csv = render_csv(transaction_list(result["x402"], result["payment_amount"]))
        template = (ROOT / "index.html").read_text(encoding="utf-8")
        script = template.split("<script>", 1)[1].split("</script>", 1)[0]
        self.script_hash = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.theme_js, self.theme_hash = theme_asset()
        super().__init__(("127.0.0.1", port), Handler)


def check(server):
    worker = Thread(target=server.serve_forever)
    worker.start()
    try:
        try:
            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as connection:
                connection.request("GET", "/")
                response = connection.getresponse()
                status, size = response.status, len(response.read())
        except (OSError, HTTPException):
            status, size = 0, 0
        print(f"GET / {status:03d} {size}")
        return 0 if status == 200 else 1
    finally:
        server.shutdown()
        worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="루프백 HTTP 응답을 점검하고 종료한다.")
    args = parser.parse_args()
    try:
        server = Server(0 if args.check else args.port, args.result)
    except UnsupportedRecordingNetwork:
        if args.check:
            parser.exit(1, "실행 기록의 네트워크를 확인한다.\n")
        parser.exit(2, "실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.\n")
    except (AttributeError, KeyError, OSError, OverflowError, TypeError, ValueError):
        if args.check:
            parser.exit(1, "실행 기록 또는 루프백 바인딩을 확인한다.\n")
        parser.error("실행 기록, 포트 또는 루프백 바인딩을 확인한다.")
    with server:
        if args.check:
            return check(server)
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
