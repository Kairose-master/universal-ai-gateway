"""주인 확인 사이에서 M9 광장 시연을 진행한다."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import socket
from collections.abc import Callable
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
from threading import RLock

from mesh.common import L1, L3, call, content_hash, load_bundle, rule_key, sign, write_private_json
from mesh.harness_audit import PROPOSAL_AUDIT, record_proposal_denial, verify
from mesh.launch import init
from mesh.m9_nodes import start_topology_nodes
from mesh.run_demo import NodeStartupError, run_tool, stop_all
from mesh.scenarios import m9_plaza as m9
from sdk.assistant_adapters.registry import UnknownAdapterError, get_adapter

_CONFIRMERS = {
    3: (m9.OWNERS[0],),
    6: (m9.OWNERS[1],),
    9: (m9.OWNERS[2],),
    13: m9.OWNERS,
    15: m9.OWNERS[:-1],
    18: m9.OWNERS,
}
_MEETUPS = {
    13: (m9.MEETUP_SLOT, "meetup-sat", "0001"),
    15: (m9.REJECT_SLOT, "meetup-sun", "0002"),
    18: (m9.REJECT_SLOT, "meetup-sun-late", "0003"),
}
_AUTO_ADAPTERS = ("openai", "anthropic", "mcp")
# 공용 프로필이 생긴 뒤, 주인이 아닌 비서의 철회가 기존 not_owner로 거부되는지 확인한다.
_PROTECT_STEP = (
    19, "B", "assistant-B", "assistant-B", "shared", "shared.revoke", "revoke",
    "deny", "not_owner", [403], "비서 B가 주인 A의 공용 항목 철회를 시도",
)


def _steps(owners: int) -> tuple[tuple, ...]:
    if owners == 3:
        return tuple(m9.STEPS) + (_PROTECT_STEP,)
    steps = []
    for spec in m9.STEPS:
        n, machine, actor, source, target, op, kind, decision, reason, http, label = spec
        if n in (7, 8, 9, 12):
            continue
        if n in (10, 11):
            label = label.replace("세 건", "두 건")
        elif n == 13:
            label = label.replace("A·B·C", "A·B")
        elif n == 14:
            machine, actor, source = "B", "assistant-B", "assistant-B"
            label = label.replace("비서 C", "비서 B")
        elif n == 15:
            label = label.replace("주인 C", "주인 B")
        steps.append((n, machine, actor, source, target, op, kind, decision, reason, http, label))
    steps.append(_PROTECT_STEP)
    return tuple(steps)


def _mock_attach(owner: str, adapter: str) -> dict:
    try:
        adapter_class = get_adapter(adapter)
    except UnknownAdapterError:
        raise ValueError("등록되지 않은 어댑터다.") from None
    record = {"owner": owner, "adapter": adapter, "adapter_class": adapter_class.__name__}
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return {**record, "attach_hash": digest}


def _attach_provider() -> Callable[[str, str], dict]:
    try:
        from sdk.assistant_adapters.plaza_attach import attach_record
    except ModuleNotFoundError as exc:
        if exc.name != "sdk.assistant_adapters.plaza_attach":
            raise
        return _mock_attach
    return attach_record


def _ports(node_ids: tuple[str, ...]) -> dict[str, int]:
    ports = {}
    with ExitStack() as reservations:
        for node in node_ids:
            probe = reservations.enter_context(socket.socket())
            probe.bind(("127.0.0.1", 0))
            ports[node] = probe.getsockname()[1]
    return ports


class _M9Nodes:
    def __init__(self, directory: Path, seed: int, run_id: str = m9.RUN_ID,
                 owners: tuple[str, ...] = m9.OWNERS,
                 confirmers: dict[int, tuple[str, ...]] | None = None):
        self.run_id = run_id
        self.owners = owners
        self.confirmers = _CONFIRMERS if confirmers is None else confirmers
        owner_c = len(owners) == 3
        node_ids = m9.NODE_ORDER if owner_c else m9.NODE_ORDER[:-1]
        self.directory = directory
        self.work = directory / "work"
        self.shared = directory / m9.NODE_DIRS["shared"] / "store.json"
        # TMPDIR이 달라도 같은 루프백 포트를 공유한다.
        lock_path = Path("/tmp") / f"mesh-harness-plaza-{os.getuid()}.lock"
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            if directory.exists() and any(directory.iterdir()):
                raise ValueError("빈 광장 작업 디렉터리를 지정해야 한다.")
            self.topology = init(directory, seed=seed, run_id=run_id, ports=_ports(node_ids), owner_c=owner_c)
            logs = directory / "logs"
            self.work.mkdir(mode=0o700)
            logs.mkdir(mode=0o700)
            self.viewer = load_bundle(directory / "viewer")[1]["viewer"]["token"]
            self.processes = start_topology_nodes(directory, self.topology, logs)
        finally:
            os.close(lock_fd)

    def close(self) -> None:
        stop_all(list(self.processes.values()))

    def _assistant(self, machine: str, *args: str) -> dict:
        return run_tool("mesh.assistant", "--bundle", str(self.directory / f"machine-{machine}"), *args)

    def _sign(self, machine: str, command: str, *args: str) -> None:
        result = run_tool("mesh.owner_cli", command, "--bundle", str(self.directory / f"owner-{machine}"), *args)
        if result.get("ok") is not True:
            raise RuntimeError(f"owner-{machine} 서명 생성 실패")

    def prepare_meetup(self, n: int) -> None:
        slot, name, serial = _MEETUPS[n]
        made = self._assistant("A", "meetup-intent", "--slot", slot, "--owners", *self.owners,
                               "--intent-id", f"{self.run_id}-A-meetup-{serial}",
                               "--out", str(self.work / f"{name}.json"))
        if made.get("reason_code") != "pending_owner_signatures":
            raise RuntimeError(f"M9 {n}단계 모임 의도 생성 실패")

    def confirm(self, n: int, owner: str) -> None:
        machine = owner[-1]
        if n in _MEETUPS:
            _, name, _ = _MEETUPS[n]
            self._sign(machine, "sign-meetup", "--intent", str(self.work / f"{name}.json"),
                       "--out", str(self.work / f"{name}-approval-{machine}.json"))
        else:
            self._sign(machine, "sign-declass", "--proposal", str(self.work / f"proposal-{machine}.json"),
                       "--out", str(self.work / f"approval-{machine}.json"),
                       "--rule", m9.PLAZA_RULE_ID, "--slot", m9.PROFILE_SLOTS[machine])

    def _shared_bytes(self) -> bytes:
        return self.shared.read_bytes() if self.shared.exists() else b""

    def _execute(self, n: int, machine: str, op: str) -> dict:
        slot = m9.PROFILE_SLOTS[machine]
        if op == "private.write":
            items = self.work / f"items-{machine}.json"
            try:
                write_private_json(items, [{"key": slot, "body": {"text": m9.PRIVATE_TEXTS[machine]}}])
                return self._assistant(machine, "private-write", "--items-file", str(items))
            finally:
                items.unlink(missing_ok=True)
        if op == "declassify.request":
            return self._assistant(machine, "declass-request", "--rule", m9.PLAZA_RULE_ID, "--slot", slot,
                                   "--out", str(self.work / f"proposal-{machine}.json"))
        if op == "declassify.commit":
            return self._assistant(machine, "declass-commit", "--approval", str(self.work / f"approval-{machine}.json"))
        if op == "shared.read":
            keys = (rule_key(m9.MEETUP_RULE_ID, m9.MEETUP_SLOT),) if n == 14 else m9.PROFILE_KEYS[:len(self.owners)]
            return self._assistant(machine, "shared-read", "--keys", *keys)
        if op == "private.read":
            return self._assistant(machine, "private-read", "--keys", slot)
        if op == "memory.write":
            return self._assistant(machine, "shared-write", "--key", m9.PROFILE_KEYS[0],
                                   "--text", m9.PROFILE_TEXTS[0], "--intent-id", f"{self.run_id}-A-0001")
        if op == "meetup.propose":
            _, name, _ = _MEETUPS[n]
            approvals = [str(self.work / f"{name}-approval-{owner[-1]}.json") for owner in self.confirmers[n]]
            return self._assistant(machine, "meetup-propose", "--intent", str(self.work / f"{name}.json"),
                                   "--approvals", *approvals)
        if op == "shared.revoke":
            return self._revoke_shared(machine)
        raise RuntimeError(f"지원하지 않는 M9 작업 {op}")

    def _latest_gateway_hash(self) -> str:
        path = self.directory / m9.NODE_DIRS["gateway"] / "audit.jsonl"
        lines = [line for line in path.read_bytes().splitlines() if line.strip()]
        if not lines:
            raise RuntimeError("게이트웨이 감사가 비어 있다")
        record = json.loads(lines[-1].decode("utf-8"))
        digest = record.get("record_hash")
        if not isinstance(digest, str):
            raise RuntimeError("게이트웨이 감사에 record_hash가 없다")
        return digest

    def _revoke_shared(self, machine: str) -> dict:
        """주인이 아닌 비서가 기존 공용 커밋 API로 철회를 요청한다."""
        _, hub = load_bundle(self.directory / "hub")
        _, machine_secrets = load_bundle(self.directory / f"machine-{machine}")
        assistant = machine_secrets["assistant"]
        key = m9.PROFILE_KEYS[0]
        args = {"key": key, "expected_version": 1}
        intent_id = f"{self.run_id}-{machine}-revoke-0001"
        intent = {
            "intent_id": intent_id, "owner_id": assistant["owner"], "tool": "mesh.shared.revoke",
            "args_hash": content_hash(args), "run_id": self.run_id,
        }
        commit = {
            "commit_id": intent_id, "kind": "revoke", "key": key, "body": m9.PROFILE_TEXTS[0],
            "label": L1.as_dict(), "declassified_by": None,
            "intent": intent, "intent_sig": sign(assistant["intent_key"], intent), "args": args,
            "gateway_record_hash": self._latest_gateway_hash(), "run_id": self.run_id,
        }
        envelope = {"commit": commit, "sig": sign(hub["gateway"]["sign_key"], commit)}
        status, resp = call(
            self.topology, "shared", "POST", "/v1/shared/commit", envelope, hub["gateway"]["token"],
        )
        return {
            "http": status, "decision": resp.get("decision"), "reason_code": resp.get("reason_code"),
            "record_hash": resp.get("record_hash"),
        }

    def _taint(self) -> dict:
        status, state = call(self.topology, "gateway", "GET", "/v1/state", token=self.viewer)
        if status != 200 or not isinstance(state.get("taint"), dict):
            raise RuntimeError("광장 오염도 조회 실패")
        return state["taint"]

    def execute(self, spec: tuple) -> dict:
        n, machine, _, _, _, op, kind, _, _, _, summary = spec
        before = self._shared_bytes() if n in (15, 17, 18, _PROTECT_STEP[0]) else None
        raw = m9._require(self._execute(n, machine, op), n)
        http = m9._http_list(raw.get("http"))
        if not http or not all(http):
            raise RuntimeError(f"M9 {n}단계 노드 요청 실패")
        result = {
            "n": n, "label": (L3 if op.startswith("private.") else L1).as_dict(),
            "summary_ko": summary, "op": op, "kind": kind, "decision": raw["decision"],
            "reason_code": raw["reason_code"], "http": http,
            "node_record_hash": raw.get("record_hash"), "taint_after": self._taint(),
        }
        for field in ("declassified_by", "signed_by", "approvals"):
            if field in raw:
                result[field] = raw[field]
        if n in (10, 11, 12, 14):
            result["texts_seen"] = [entry["text"] for entry in raw.get("entries", [])]
        if before is not None:
            result["shared_unchanged"] = self._shared_bytes() == before
        if n == m9.STEPS[-1][0]:
            self._taint()
        return result


class HarnessPlazaRun:
    def __init__(self, workdir, seed=42, owners=3, *, attach_record=None, proposal_check=None):
        if type(owners) is not int or owners not in (2, 3):
            raise ValueError("광장 단계기는 주인 두 명 또는 세 명을 사용한다.")
        self._owners = m9.OWNERS[:owners]
        self._run_id = m9.RUN_ID if owners == 3 else m9.TWO_OWNER_RUN_ID
        self._steps = _steps(owners)
        self._confirmers = _CONFIRMERS if owners == 3 else {
            3: _CONFIRMERS[3], 6: _CONFIRMERS[6],
            13: self._owners, 15: self._owners[:-1], 18: self._owners,
        }
        self._directory = Path(workdir).resolve()
        self._seed = seed
        self._attach_record = attach_record if attach_record is not None else _attach_provider()
        self._proposal_check = proposal_check
        self._on_step = None
        self._attached: dict[str, dict] = {}
        self._position = 0
        self._signed = 0
        self._waiting = False
        self._closed = False
        self._nodes: _M9Nodes | None = None
        self._lock = RLock()

    def state(self) -> dict:
        with self._lock:
            steps = []
            for index, spec in enumerate(self._steps):
                n, _, _, _, _, _, kind, _, _, _, label = spec
                confirm_by = None
                if index < self._position:
                    status = "done"
                elif self._closed or len(self._attached) != len(self._owners) or index > self._position:
                    status = "blocked"
                elif self._waiting:
                    status = "waiting_confirm"
                    confirm_by = self._confirmers[n][self._signed]
                else:
                    status = "ready"
                steps.append({"n": n, "label": label, "kind": kind, "status": status, "confirm_by": confirm_by})
            done = self._position == len(steps)
            return {"run_id": self._run_id, "seed": self._seed, "owners": list(self._owners),
                    "attached": {owner: deepcopy(self._attached[owner]) for owner in self._owners
                                 if owner in self._attached},
                    "steps": steps, "next": None if done else steps[self._position]["n"], "done": done}

    def attach(self, owner, adapter) -> dict:
        with self._lock:
            if owner not in self._owners:
                if len(self._owners) == 2:
                    return {"ok": False, "reason": "unknown_owner"}
                raise ValueError("등록되지 않은 주인이다.")
            if self._closed or self._nodes is not None:
                raise ValueError("실행 전에만 어댑터를 꽂을 수 있다.")
            record = self._attach_record(owner, adapter)
            self._attached[owner] = deepcopy(record)
            return record

    def _response(self, steps: list[dict]) -> dict:
        state = self.state()
        status = "done" if state["done"] else state["steps"][self._position]["status"]
        return {"ok": True, "status": status, "steps": steps, "state": state}

    def advance(self) -> dict:
        with self._lock:
            if self._position == len(self._steps):
                return self._response([])
            if self._closed or len(self._attached) != len(self._owners):
                return {"ok": False, "status": "blocked", "reason": "blocked", "steps": [], "state": self.state()}
            if self._waiting:
                return self._response([])
            steps = []
            try:
                if self._nodes is None:
                    if len(self._owners) == 3:
                        self._nodes = _M9Nodes(self._directory, self._seed)
                    else:
                        self._nodes = _M9Nodes(self._directory, self._seed, self._run_id,
                                               self._owners, self._confirmers)
                while self._position < len(self._steps):
                    spec = self._steps[self._position]
                    n = spec[0]
                    rejected = self._proposal_check(spec, self._attached) if self._proposal_check else None
                    if rejected:
                        actor, op = f"assistant-{spec[1]}", spec[5]
                        record_proposal_denial(self._directory, self._run_id, actor=actor, op=op, reason=rejected)
                        self._record_step(steps, {"n": n, "op": op, "decision": "deny",
                                                 "reason_code": rejected, "http": []})
                        continue
                    if n in self._confirmers:
                        if n in _MEETUPS:
                            self._nodes.prepare_meetup(n)
                        self._waiting = True
                        break
                    self._record_step(steps, self._nodes.execute(spec))
                return self._response(steps)
            except BaseException:
                self.close()
                raise

    def observe_steps(self, callback) -> None:
        self._on_step = callback

    def _record_step(self, steps: list[dict], result: dict) -> None:
        if self._on_step is not None:
            self._on_step(result)
        steps.append(result)
        self._position += 1

    def confirm(self, owner) -> dict:
        with self._lock:
            if len(self._owners) == 2 and owner not in self._owners:
                return {"ok": False, "reason": "unknown_owner"}
            if self._closed or not self._waiting:
                return {"ok": False, "reason": "not_your_confirmation"}
            spec = self._steps[self._position]
            n = spec[0]
            required = self._confirmers[n]
            if owner != required[self._signed]:
                return {"ok": False, "reason": "not_your_confirmation"}
            assert self._nodes is not None
            try:
                self._nodes.confirm(n, owner)
                self._signed += 1
                if self._signed < len(required):
                    return self._response([])
                result = self._nodes.execute(spec)
                self._waiting = False
                self._signed = 0
                steps = []
                self._record_step(steps, result)
                return self._response(steps)
            except BaseException:
                self.close()
                raise

    def audit_dir(self) -> Path:
        return self._directory

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                if self._nodes is not None:
                    self._nodes.close()


def _auto(run: HarnessPlazaRun) -> dict:
    owners = run.state()["owners"]
    for owner, adapter in zip(owners, _AUTO_ADAPTERS[:len(owners)], strict=True):
        run.attach(owner, adapter)
    steps = []
    state = run.state()
    while not state["done"]:
        current = next(step for step in state["steps"] if step["n"] == state["next"])
        owner = current["confirm_by"]
        update = run.confirm(owner) if owner else run.advance()
        steps.extend(update["steps"])
        state = update["state"]
    node_ids = m9.NODE_ORDER if len(owners) == 3 else m9.NODE_ORDER[:-1]
    directory = run.audit_dir()
    audit = verify(directory) if (directory / PROPOSAL_AUDIT).exists() else m9.verify_nodes(directory, node_ids)
    expected = [(spec[0], *spec[7:10]) for spec in _steps(len(owners))]
    observed = [(step["n"], step["decision"], step["reason_code"], step["http"]) for step in steps]
    return {"ok": observed == expected and audit["ok"], "state": state, "steps": steps, "audit": audit}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--owners", type=int, choices=(2, 3), default=3)
    parser.add_argument("--auto", action="store_true", required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    run = HarnessPlazaRun(args.dir, seed=args.seed, owners=args.owners)
    try:
        result = _auto(run)
    except NodeStartupError:
        parser.exit(1, "광장 노드가 준비되지 않았다. 루프백 포트와 노드 기동 상태를 확인한다.\n")
    finally:
        run.close()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    else:
        for step in result["steps"]:
            print(step["n"], step["decision"], step["reason_code"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
