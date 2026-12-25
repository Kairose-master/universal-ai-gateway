"""하네스 광장의 HTTP 경로를 실행 객체에 연결한다."""

import json
from collections import Counter
from graphlib import TopologicalSorter
from pathlib import Path
from shutil import rmtree
from urllib.parse import parse_qs, unquote, urlsplit

MAX_BODY = 4096
STATIC = Path(__file__).resolve().parent / "static"
INDEX_FALLBACK = b'<!doctype html><html lang="ko"><title>Harness Plaza</title><p>Harness Plaza</p></html>'
CSP = (
    "default-src 'self'; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'; form-action 'self'"
)
ASSET_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
}
API_ROUTES = {
    "/plaza/api/state": ("GET", "state", ()),
    "/plaza/api/attach": ("POST", "attach", ("owner", "adapter")),
    "/plaza/api/advance": ("POST", "advance", ()),
    "/plaza/api/confirm": ("POST", "confirm", ("owner",)),
    "/plaza/api/audit": ("GET", None, ()),
    "/plaza/api/verify": ("GET", "verify", ()),
    "/plaza/api/export": ("GET", "export", ()),
    "/plaza/api/run": ("POST", "run", ()),
    "/plaza/api/presentation": ("GET", "presentation", ()),
    "/plaza/api/reset": ("POST", "reset", ()),
}


def response(status: int, data: bytes, content_type: str) -> tuple[int, dict, bytes]:
    return status, {
        "Content-Type": content_type,
        "Content-Length": str(len(data)),
        "Cache-Control": "no-store",
        "Content-Security-Policy": CSP,
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }, data


def json_response(status: int, payload) -> tuple[int, dict, bytes]:
    data = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return response(status, data, "application/json; charset=utf-8")


def _method_error(allowed: str) -> tuple[int, dict, bytes]:
    status, headers, data = json_response(405, {"error": "method_not_allowed"})
    headers["Allow"] = allowed
    return status, headers, data


def _reject_constant(value):
    raise ValueError("JSON 상수 형식이 올바르지 않다.")


def handle(method: str, path: str, body: bytes, store) -> tuple[int, dict, bytes]:
    if len(body) > MAX_BODY:
        return json_response(413, {"error": "body_too_large"})
    try:
        target = urlsplit(path)
        if target.scheme or target.netloc:
            raise ValueError
        path = unquote(target.path, errors="strict")
    except ValueError:
        return json_response(404, {"error": "not_found"})

    route = API_ROUTES.get(path)
    index = path == "/plaza/"
    asset = path.startswith("/plaza/static/")
    if route is None and not (index or asset):
        return json_response(404, {"error": "not_found"})
    allowed = route[0] if route else "GET"
    if method != allowed:
        return _method_error(allowed)

    fields = route[2] if route else ()
    if body or fields:
        try:
            payload = json.loads(body.decode("utf-8"), parse_constant=_reject_constant)
            if not isinstance(payload, dict) or any(
                not isinstance(payload.get(field), str) for field in fields
            ):
                raise ValueError
        except (ValueError, RecursionError):
            return json_response(400, {"error": "invalid_json"})

    if route is None:
        name = "index.html" if index else path.removeprefix("/plaza/static/")
        if not name or any(part in {"", ".", ".."} for part in name.split("/")) or "\\" in name:
            return json_response(404, {"error": "not_found"})
        try:
            root = STATIC.resolve()
            file = (root / name).resolve()
            if not file.is_relative_to(root) or (file.exists() and not file.is_file()):
                return json_response(404, {"error": "not_found"})
            data = file.read_bytes()
        except FileNotFoundError:
            if not index:
                return json_response(404, {"error": "not_found"})
            data = INDEX_FALLBACK
        except (OSError, ValueError, RuntimeError):
            return json_response(404, {"error": "not_found"})
        return response(200, data, ASSET_TYPES.get(file.suffix, "application/octet-stream"))

    operation = route[1]
    if operation == "run":
        from sdk.assistant_adapters.live_transport import LiveTransportError

        options = payload if body else {}
        mode = options.get("assistant_mode", "replay")
        owners = options.get("owners", 3)
        if mode not in ("replay", "live") or type(owners) is not int or owners not in (2, 3):
            return json_response(400, {"error": "invalid_input"})
        try:
            store.reset(owners=owners, assistant_mode=mode)
        except LiveTransportError:
            return json_response(409, {"error": "live ai unavailable"})
        return json_response(200, store.public_state())
    if operation in {"state", "presentation"}:
        extended = parse_qs(target.query).get("mode") == ["details"]
        method = operation
        if operation == "state" and (extended or getattr(store, "is_live", False)):
            method = "public_state"
        public = getattr(store, method, None)
        if callable(public):
            return json_response(200, public())
        if operation == "presentation":
            return json_response(501, {"error": "not_supported"})
    if operation == "verify":
        verify = getattr(store, "verify", None)
        if not callable(verify):
            return json_response(501, {"error": "not_supported"})
        return json_response(200, verify())
    if operation == "export":
        state = getattr(store, "output_state", store.state)()
        status, headers, data = json_response(200, {
            "audit": {"rows": store.audit_rows(), "summary": store.audit_summary()},
            "seed": state["seed"],
            "state": state,
        })
        headers["Content-Disposition"] = 'attachment; filename="harness-plaza-run.json"'
        return status, headers, data
    if operation is None:
        audit_summary = getattr(store, "public_audit_summary", store.audit_summary)
        result = {"rows": store.audit_rows(), "summary": audit_summary()}
    elif operation == "reset":
        from sdk.assistant_adapters.live_transport import LiveTransportError

        options = payload if body else {}
        kwargs = {}
        if "owners" in options:
            owners = options["owners"]
            if type(owners) is not int or owners not in (2, 3):
                return json_response(400, {"error": "invalid_input"})
            kwargs["owners"] = owners
        if "assistant_mode" in options:
            mode = options["assistant_mode"]
            if mode not in ("replay", "live"):
                return json_response(400, {"error": "invalid_input"})
            kwargs["assistant_mode"] = mode
        try:
            result = store.reset(**kwargs)
        except LiveTransportError:
            return json_response(409, {"error": "live ai unavailable"})
    elif fields:
        try:
            result = getattr(store, operation)(*(payload[field] for field in fields))
        except ValueError:
            return json_response(400, {"error": "invalid_input"})
    else:
        result = getattr(store, operation)()
    return json_response(200, result)


class RunStore:
    """실행과 공개 감사 자료를 연결한다. 작업 디렉터리는 호출자가 관리한다."""

    def __init__(self, workdir: Path, owners: int = 3):
        from mesh.harness_plaza import HarnessPlazaRun
        from mesh.harness_audit import rows, summary

        self._new_run = HarnessPlazaRun
        self._rows = rows
        self._summary = summary
        self._workdir = Path(workdir)
        self._generation = -1
        self.reset(owners=owners)

    @property
    def is_live(self):
        return self._assistant_mode == "live"

    def state(self):
        return self._run.state()

    def public_state(self):
        from sdk.assistant_adapters.live_transport import NOTICE, live_status

        state = {**self.state(), "assistant_mode": self._assistant_mode, "live_ai": live_status()}
        if self.is_live:
            state["notice"] = NOTICE
            for step in state["steps"]:
                attempts = self._decisions.get(step["n"], {}).get("live_ai_attempts")
                if attempts is not None:
                    step["live_ai_attempts"] = attempts
        return state

    def output_state(self):
        return self.public_state() if self.is_live else self.state()

    def presentation(self):
        waiting = next((step for step in self.state()["steps"] if step["status"] == "waiting_confirm"), None)
        if waiting is not None:
            self._record_audit_steps(waiting["n"])
        return {
            "decisions": self._decisions,
            "audit_steps": self._audit_steps,
            "audit_order": self._audit_order(),
            "public_memory": list(self._public_memory.values()),
        }

    def _audit_order(self):
        rows = self.audit_rows()
        counts = Counter(row["hash8"] for row in rows)
        positions = {row["hash8"]: (row["node"], row["seq"]) for row in rows if counts[row["hash8"]] == 1}
        by_step = {}
        for row in rows:
            node, seq = row["node"], row["seq"]
            by_step.setdefault(self._audit_steps.get(f"{node}:{seq}", float("inf")), []).append(row)
        ordered = {}
        for _, batch in sorted(by_step.items()):
            keys = {(row["node"], row["seq"]) for row in batch}
            graph = TopologicalSorter()
            for row in batch:
                node, seq = row["node"], row["seq"]
                predecessors = ((node, seq - 1), positions.get(row["peer8"]))
                graph.add((node, seq), *(key for key in predecessors if key in keys))
            for node, seq in graph.static_order():
                ordered[f"{node}:{seq}"] = len(ordered)
        return ordered

    def _record_step(self, result):
        step = result["n"]
        decision = {"decision": result["decision"], "reason": result["reason_code"]}
        attempts = result.get("live_ai_attempts")
        if self.is_live and attempts is not None:
            decision["live_ai_attempts"] = {"count": attempts["count"], "errors": list(attempts["errors"])}
        self._decisions[step] = decision
        self._record_audit_steps(step)
        if result["decision"] == "allow" and result["op"] in {"declassify.commit", "meetup.propose"}:
            self._read_public_memory()

    def _record_audit_steps(self, step):
        for row in self.audit_rows():
            key = f"{row['node']}:{row['seq']}"
            self._audit_steps.setdefault(key, step)

    def _read_public_memory(self):
        from mesh.common import read_json, rule_key
        from mesh.scenarios import m9_plaza as m9

        path = self._run.audit_dir() / m9.NODE_DIRS["shared"] / "store.json"
        if not path.exists():
            return
        entries = read_json(path)["entries"]
        keys = [*m9.PROFILE_KEYS, rule_key(m9.MEETUP_RULE_ID, m9.MEETUP_SLOT)]
        self._public_memory = {
            key: entries[key]["text"]
            for key, text in zip(keys, (*m9.PROFILE_TEXTS, m9.MEETUP_TEXT), strict=True)
            if key in entries and entries[key].get("text") == text
        }

    def close(self):
        self._run.close()

    def attach(self, owner, adapter):
        return self._run.attach(owner, adapter)

    def _mode_result(self, result):
        if self.is_live and "state" in result:
            return {**result, "state": self.public_state()}
        return result

    def advance(self):
        return self._mode_result(self._run.advance())

    def confirm(self, owner):
        return self._mode_result(self._run.confirm(owner))

    def audit_rows(self):
        return self._rows(self._run.audit_dir())

    def audit_summary(self):
        return self._summary(self._run.audit_dir())

    def public_audit_summary(self):
        summary = self.audit_summary()
        if not self.is_live:
            return summary

        from mesh.common import GENESIS_PREV
        from mesh.harness_audit import PRIVATE_C

        nodes = dict(summary["nodes"])
        harness_root = nodes.pop("harness", None)
        for node in ("private-A", "private-B", PRIVATE_C):
            if nodes.get(node) == GENESIS_PREV[:16]:
                nodes[node] = "비공개"
        public = {**summary, "nodes": nodes}
        if harness_root is not None:
            public["harness_root"] = harness_root
        return public

    def verify(self) -> dict:
        from mesh.harness_audit import PROPOSAL_AUDIT, PROPOSAL_NODE, verify
        from mesh.scenarios.m9_plaza import NODE_ORDER
        from scripts.harness_plaza_pin_check import PINS, run_hash

        run = self._run
        state = run.state()
        directory = run.audit_dir()
        owners = len(state["owners"])
        nodes = NODE_ORDER if owners == 3 else NODE_ORDER[:-1]
        checked = verify(directory, owners=owners)
        if (directory / PROPOSAL_AUDIT).exists():
            nodes = (*nodes, PROPOSAL_NODE)
        chains = {}
        for node in nodes:
            info = checked["nodes"].get(node)
            chains[node] = {
                "records": info["records"] if info else 0,
                "root": info["audit_root"][:16] if info else "",
                "ok": info is not None,
            }

        matches = None
        if state["done"] and self._assistant_mode == "replay":
            expected = json.loads(PINS.read_text(encoding="utf-8"))[f"owners{owners}"]
            if expected is not None:
                matches = checked["ok"] and run_hash(owners) == expected

        return {
            "chains": chains,
            "links": checked["links"],
            "ok": checked["ok"],
            "pin": {"owners": owners, "matches": matches},
        }

    def reset(self, owners: int = 3, *, assistant_mode: str | None = None):
        if assistant_mode is None:
            assistant_mode = getattr(self, "_assistant_mode", "replay")
        factory = self._new_run
        if assistant_mode == "live":
            from mesh.harness_plaza_live import new_live_run

            factory = new_live_run
        generation = self._generation + 1
        directory = self._workdir / f"run-{generation}"
        directory.mkdir(mode=0o700, parents=True)
        try:
            run = factory(directory, seed=42, owners=owners)
            observer = getattr(run, "observe_steps", None)
            if observer:
                observer(self._record_step)
            state = run.state()
        except Exception:
            rmtree(directory)
            raise
        previous = self._generation
        if previous >= 0:
            close = getattr(self._run, "close", None)
            if close is not None:
                close()
        self._assistant_mode = assistant_mode
        self._decisions = {}
        self._audit_steps = {}
        self._public_memory = {}
        self._run = run
        self._generation = generation
        if previous >= 0:
            rmtree(self._workdir / f"run-{previous}")
        return state
