#!/usr/bin/env python3
"""빌더 데모 표면에서 하네스 광장 시연을 리허설한다."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

ROOT = Path(__file__).resolve().parents[1]
OWNERS = ("owner-A", "owner-B", "owner-C")
ADAPTERS = ("openai", "anthropic", "mcp")
API = "/plaza/api/"


class RehearsalError(Exception):
    """리허설 중 확인한 실패의 고정 사유 코드를 담는다."""


def require(condition, reason):
    if not condition:
        raise RehearsalError(reason)


@contextmanager
def builder():
    from deploy.local_support import write_token_table

    with TemporaryDirectory(prefix="plaza-rehearsal-") as temporary:
        directory = Path(temporary)
        token_table = directory / "tokens.json"
        write_token_table(token_table)
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
            "GATEWAY_CONNECTION_TOKEN": str(token_table),
            "GATEWAY_SQLITE_PATH": str(directory / "demo.sqlite3"),
            "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
            "BUILDER_PORT": str(port),
            "BUILDER_SURFACE": "demo",
            "DEMO_MODE": "1",
            "GATEWAY_SCENARIO": "S1",
        }
        log = directory / "builder.log"
        with log.open("wb") as output, subprocess.Popen(
            [sys.executable, "-B", "-m", "deploy.builder_app"], cwd=ROOT, env=env,
            stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
        ) as process:
            try:
                deadline = monotonic() + 60
                ready = f"builder-ready mode=demo port={port} ".encode()
                while monotonic() < deadline and process.poll() is None:
                    if any(line.startswith(ready) for line in log.read_bytes().splitlines()):
                        break
                    sleep(0.05)
                else:
                    raise RehearsalError("builder_start_failed")
                yield f"http://127.0.0.1:{port}"
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=35)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


def row(index, status, state, ok, reason, *, node_http=()):
    return {
        "step": f"H-{index}", "http": list(dict.fromkeys(status)),
        "node_http": list(node_http), "status": state,
        "verdict": "통과" if ok else "실패", "reason": reason,
    }


class Rehearsal:
    def __init__(self, client):
        self.client = client
        self.responses = []
        self.steps = {}
        self.state = {}
        self.links = None
        client.event_hooks["response"].append(self.record)

    def record(self, response):
        self.responses.append((response.status_code, response.read()))

    def request(self, operation, *, method="GET", **kwargs):
        response = self.client.request(method, API + operation, **kwargs)
        require(response.status_code == 200, "unexpected_http_status")
        return response.json()

    def update(self, operation, **kwargs):
        result = self.request(operation, method="POST", **kwargs)
        require(result["ok"] is True, "step_update_failed")
        for step in result["steps"]:
            require(step["n"] not in self.steps, "duplicate_step")
            self.steps[step["n"]] = step
        self.state = result["state"]

    def current(self):
        return next(step for step in self.state["steps"] if step["n"] == self.state["next"])

    def confirm(self, n, owners):
        for owner in owners:
            step = self.current()
            require((step["n"], step["status"], step["confirm_by"]) ==
                    (n, "waiting_confirm", owner), "wrong_confirmation_order")
            self.update("confirm", json={"owner": owner})

    def endpoint_check(self):
        from deploy.endpoint_check import check_endpoints

        self.state = self.request("reset", method="POST")
        checks = check_endpoints(self.client, "demo", extra=True, plaza=True)
        require(all(check["ok"] for check in checks), "endpoint_check_failed")
        initial = self.request("state")
        require(initial == self.state and initial["done"] is False and initial["seed"] == 42
                and initial["owners"] == list(OWNERS) and len(initial["steps"]) == 19
                and not initial["attached"], "initial_state_mismatch")
        return "blocked", "ok", ()

    def attach(self):
        for index, (owner, adapter) in enumerate(zip(OWNERS, ADAPTERS, strict=True)):
            blocked = self.request("advance", method="POST")
            require(blocked["ok"] is False and blocked["status"] == "blocked"
                    and blocked["reason"] == "blocked" and not blocked["steps"], "advance_not_blocked")
            record = self.request("attach", method="POST", json={"owner": owner, "adapter": adapter})
            state = self.request("state")
            require(record["owner"] == owner and record["adapter"] == adapter
                    and re.fullmatch(r"[0-9a-f]{64}", record["attach_hash"])
                    and state["attached"][owner] == record
                    and set(state["attached"]) == set(OWNERS[:index + 1]), "attach_mismatch")
            self.state = state
        require(self.current()["status"] == "ready", "advance_not_ready")
        return "ready", "ok", ()

    def wait_for_owner(self):
        self.update("advance")
        step = self.current()
        require((step["n"], step["confirm_by"], step["status"]) == (3, OWNERS[0], "waiting_confirm")
                and [s["status"] for s in self.state["steps"][:2]] == ["done", "done"],
                "first_confirmation_missing")
        audit = self.request("audit")
        require(not any(entry["node"] == "shared" for entry in audit["rows"]), "early_shared_record")
        return step["status"], self.steps[2]["reason_code"], self.steps[2]["http"]

    def confirm_profiles(self):
        before = self.request("audit")
        refused = self.request("confirm", method="POST", json={"owner": OWNERS[1]})
        require(refused == {"ok": False, "reason": "not_your_confirmation"}, "wrong_owner_accepted")
        require(self.request("state") == self.state and self.request("audit") == before,
                "wrong_owner_changed_state")
        for n, owner in zip((3, 6, 9), OWNERS, strict=True):
            if n != 3:
                self.update("advance")
            self.confirm(n, (owner,))
            require(self.state["steps"][n - 1]["status"] == "done"
                    and self.steps[n]["declassified_by"] == owner, "profile_confirmation_failed")
        return "done", refused["reason"], self.steps[9]["http"]

    def meetup(self):
        from mesh.scenarios.m9_plaza import MEETUP_TEXT

        self.update("advance")
        self.confirm(13, OWNERS)
        self.update("advance")
        step = self.steps[13]
        require(step["signed_by"] == list(OWNERS) and self.steps[14]["texts_seen"] == [MEETUP_TEXT],
                "meetup_mismatch")
        return "done", step["reason_code"], step["http"]

    def missing_signature(self):
        self.confirm(15, OWNERS[:-1])
        step = self.steps[15]
        require(step["shared_unchanged"] is True, "denial_changed_shared")
        return "done", step["reason_code"], step["http"]

    def no_write_down(self):
        from mesh.common import L3

        self.update("advance")
        self.confirm(18, OWNERS)
        self.update("advance")
        require(self.state["done"] is True and self.steps[16]["taint_after"][OWNERS[0]] == L3.as_dict()
                and all(self.steps[n]["shared_unchanged"] is True for n in (17, 18, 19)),
                "no_write_down_mismatch")
        return "done", self.steps[17]["reason_code"], self.steps[17]["http"] + self.steps[18]["http"]

    def audit(self):
        from mesh.scenarios.m9_plaza import NODE_ORDER, PRIVATE_TEXTS

        result = self.request("audit")
        summary, entries = result["summary"], result["rows"]
        require(summary["ok"] is True and type(summary["links"]) is int and summary["links"] > 0
                and set(summary["nodes"]) == {entry["node"] for entry in entries} == set(NODE_ORDER)
                and summary["rows"] == len(entries), "audit_verification_failed")
        require(set(result) == {"rows", "summary"} and set(summary) == {"ok", "links", "nodes", "rows"}
                and all(re.fullmatch(r"sha256:[a-f0-9]{9}", value) for value in summary["nodes"].values()),
                "audit_schema_mismatch")
        for entry in entries:
            require(set(entry) == {"n", "node", "seq", "actor", "op", "decision", "reason", "hash8", "peer8"}
                    and all(type(entry[key]) is int for key in ("n", "seq"))
                    and all(re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", entry[key])
                            for key in ("actor", "op", "decision", "reason"))
                    and re.fullmatch(r"[a-f0-9]{8}", entry["hash8"])
                    and (entry["peer8"] is None or re.fullmatch(r"[a-f0-9]{8}", entry["peer8"])),
                    "audit_schema_mismatch")
        self.links = summary["links"]
        self.private_texts = tuple(text.encode() for text in PRIVATE_TEXTS.values())
        return "done", "ok", ()

    def run(self):
        import httpx
        from mesh.harness_plaza import _steps

        results = []
        trace = []
        actions = (
            (self.endpoint_check, ()), (self.attach, ()), (self.wait_for_owner, (1, 2)),
            (self.confirm_profiles, tuple(range(3, 10))), (self.meetup, tuple(range(10, 15))),
            (self.missing_signature, (15,)), (self.no_write_down, (16, 17, 18, 19)), (self.audit, ()),
        )
        expected = {spec[0]: spec[7:10] for spec in _steps(3)}
        try:
            for index, (action, numbers) in enumerate(actions):
                self.responses.clear()
                node_http = ()
                if results and results[-1]["verdict"] == "실패":
                    state, ok, reason = "blocked", False, "prior_step_failed"
                else:
                    try:
                        state, reason, observed_http = action()
                        for n in numbers:
                            step = self.steps[n]
                            require((step["decision"], step["reason_code"], step["http"]) == expected[n],
                                    "node_verdict_mismatch")
                        if index == 7:
                            require(not any(text in body for group in (*trace, self.responses)
                                            for _, body in group for text in self.private_texts),
                                    "private_text_in_response")
                        node_http = observed_http
                        ok = True
                    except RehearsalError as exc:
                        state, ok, reason = "failed", False, str(exc)
                    except (httpx.HTTPError, ValueError, KeyError, TypeError, StopIteration, IndexError):
                        state, ok, reason = "failed", False, "response_unavailable"
                results.append(row(index, [status for status, _ in self.responses], state, ok, reason,
                                   node_http=node_http))
                if index == 7 and ok:
                    results[-1]["links"] = self.links
                trace.append(tuple(self.responses))
        finally:
            self.client.event_hooks["response"].remove(self.record)
        return results, trace


def rehearse(count):
    import httpx

    with builder() as url, httpx.Client(base_url=url, timeout=35, trust_env=False) as client:
        try:
            return [Rehearsal(client).run() for _ in range(count)]
        finally:
            response = client.post(API + "reset")
            require(response.status_code == 200, "builder_reset_failed")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "사용 오류. --help를 확인한다.\n")


def main():
    parser = Parser(prog="harness_plaza_rehearsal.py", usage="%(prog)s [--runs N] [--json]",
                    description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", metavar="N", type=int, choices=range(1, 6), default=1,
                        help="실행 횟수 1~5. 1회 지정 시 재현 확인용 실행을 더한다.")
    parser.add_argument("--json", action="store_true", help="표와 재현 결과를 JSON 한 줄로 출력한다.")
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT))
    import httpx

    count = max(2, args.runs)
    try:
        runs = rehearse(count)
    except (RehearsalError, OSError, httpx.HTTPError) as exc:
        reason = str(exc) if isinstance(exc, RehearsalError) else "builder_unavailable"
        stages = [row(0, (), "failed", False, reason)]
        stages.extend(row(i, (), "blocked", False, "prior_step_failed") for i in range(1, 8))
        runs = [(stages, [()] * 8) for _ in range(count)]

    first = runs[0][1]
    changed = [f"H-{i}" for i in range(8) if any(trace[i] != first[i] for _, trace in runs[1:])]
    completed = all(stages[-1]["verdict"] == "통과" for stages, _ in runs)
    reproduction = "재현: 불일치" if changed else "재현: 일치" if completed else "재현: 미검증"
    compare = row(8, (), "done" if completed else "blocked", completed and not changed,
                  "response_mismatch" if changed else "ok" if completed else "incomplete_run")
    tables = [stages + [compare] for stages, _ in runs[:args.runs]]
    ok = all(stage["verdict"] == "통과" for table in tables for stage in table)
    last_line = " ".join([reproduction, *changed])
    if args.json:
        print(json.dumps({"ok": ok, "runs": tables, "changed_steps": changed, "reproduction": last_line},
                         ensure_ascii=False, sort_keys=True))
    else:
        for number, table in enumerate(tables, 1):
            print(f"실행 {number}/{args.runs}")
            print("| 단계 | HTTP | 노드 HTTP | 단계 상태 | 판정 | 사유 코드 | 교차 연결 |")
            print("| --- | --- | --- | --- | --- | --- | --- |")
            for stage in table:
                http = ",".join(map(str, stage["http"])) or "-"
                node_http = ",".join(map(str, stage["node_http"])) or "-"
                print(f"| {stage['step']} | {http} | {node_http} | {stage['status']} | "
                      f"{stage['verdict']} | {stage['reason']} | {stage.get('links', '-')} |")
        print(last_line)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
