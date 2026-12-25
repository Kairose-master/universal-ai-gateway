"""LIVE-P200, LIVE-P201, LIVE-P202, LIVE-P203: 기밀 해제 규칙 등록과 표 동결."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from mesh.common import RULES

REPO = Path(__file__).resolve().parents[2]
_OK = "토요일 오전 메모 가능"
_NO = "토요일 오전 메모 불가"
_CORE = {"slot-availability.v1", "meeting-reply.v1"}


def _module_rule_ids() -> set[str]:
    """mesh/rules/*.py의 RULE_ID. 규칙 파일을 더하면 이 집합이 따라 커진다."""
    found: set[str] = set()
    for path in sorted((REPO / "mesh" / "rules").glob("*.py")):
        if path.name == "__init__.py":
            continue
        match = re.search(r'^RULE_ID\s*=\s*"([^"]+)"', path.read_text("utf-8"), re.M)
        assert match, path.name
        found.add(match[1])
    return found


_BUILTINS = _module_rule_ids()
assert _CORE <= _BUILTINS


def _tree(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        REPO / "mesh", root / "mesh",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"),
    )
    return root


def _source(rule_id: str, prefix: str, phrases: tuple[str, str] | None) -> str:
    if phrases is None:
        slots, body = "{}", "{}"
    else:
        ok, no = phrases
        slots = '{"sat-am": ("sat", "토요일 오전", "09:00", "12:00")}'
        body = '{"sat-am": (%r, %r)}' % (ok, no)
    return (
        f"RULE_ID = {rule_id!r}\n"
        f"KEY_PREFIX = {prefix!r}\n"
        f"SLOTS = {slots}\n"
        f"PHRASES = {body}\n\n"
        "def judge(entries, slot):\n"
        "    return True\n"
    )


def _run(root: Path, code: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(REPO / "gateway"), str(REPO), prev) if p)
    return subprocess.run(
        [sys.executable, "-c", code], cwd=str(root), env=env,
        capture_output=True, text=True, timeout=60, check=False,
    )


def test_live_p200_added_rule_module_is_in_the_table(tmp_path: Path) -> None:
    """LIVE-P200: 규칙 모듈을 추가해 import하면 표에 들어가고 check_proposal이 통과한다."""
    root = _tree(tmp_path / "tree")
    (root / "mesh" / "rules" / "zz_added.py").write_text(
        _source("weekend-note.v1", "note-", (_OK, _NO)), encoding="utf-8")
    code = """
import json
from mesh.common import RULES, check_proposal, proposal_hash
rule = RULES["weekend-note.v1"]
assert rule["key_prefix"] == "note-"
assert rule["phrases"]["sat-am"] == ("토요일 오전 메모 가능", "토요일 오전 메모 불가")
assert {"slot-availability.v1", "meeting-reply.v1"} <= set(RULES)
proposal = {
    "rule_id": "weekend-note.v1", "slot": "sat-am",
    "output_text": "토요일 오전 메모 가능", "owner": "owner-A",
    "node": "private-A", "run_id": "m1", "seq": 0,
}
proposal["proposal_hash"] = proposal_hash(proposal)
got = check_proposal(proposal)
assert got["proposal_hash"] == proposal["proposal_hash"]
assert got["output_text"] == proposal["output_text"]
print(json.dumps({"ok": True, "n": len(RULES)}))
"""
    proc = _run(root, code)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"ok": True, "n": len(_BUILTINS) + 1}
    assert set(RULES) == _BUILTINS


def test_live_p201_registry_rejects_conflicting_modules_on_import(tmp_path: Path) -> None:
    """LIVE-P201: rule_id 중복, key_prefix 중복·접두 포함, 빈 문구표, 중복 문구는 import 예외다."""
    cases = (
        ("duplicate_rule_id", "slot-availability.v1", "note-", (_OK, _NO)),
        ("duplicate_key_prefix", "weekend-note.v1", "avail-", (_OK, _NO)),
        ("key_prefix_overlap", "weekend-note.v1", "reply-x-", (_OK, _NO)),
        ("empty_phrases", "weekend-note.v1", "note-", None),
        ("duplicate_phrase", "weekend-note.v1", "note-", ("화요일 오후 가능", _NO)),
        ("duplicate_phrase", "weekend-note.v1", "note-", ("같은 문구", "같은 문구")),
    )
    for index, (reason, rule_id, prefix, phrases) in enumerate(cases):
        root = _tree(tmp_path / f"{index}-{reason}")
        (root / "mesh" / "rules" / "zz_added.py").write_text(
            _source(rule_id, prefix, phrases), encoding="utf-8")
        proc = _run(root, "import mesh.common")
        assert proc.returncode != 0, reason
        assert reason in proc.stderr, (reason, proc.stderr)


def test_live_p202_rules_table_rejects_runtime_writes() -> None:
    """LIVE-P202: 실행 중 RULES와 규칙 항목·문구표·슬롯표의 수정은 예외다."""
    assert set(RULES) == _BUILTINS
    rule = RULES["slot-availability.v1"]
    reply = RULES["meeting-reply.v1"]
    assert rule["key_prefix"] == "avail-"
    assert rule["phrases"]["tue-pm"] == ("화요일 오후 가능", "화요일 오후 불가")
    assert reply["key_prefix"] == "reply-"
    assert reply["phrases"]["tue-1500"] == ("화요일 오후 3시 수락", "화요일 오후 3시 거절")
    busy = {"a": {"day": "tue", "start": "13:00", "end": "14:00", "busy": True}}
    touching = {"a": {"day": "tue", "start": "10:00", "end": "12:00", "busy": True}}
    reply_busy = {"a": {"day": "tue", "start": "15:30", "end": "16:30", "busy": True}}
    allday = {"a": {"day": "tue", "busy": True}}
    assert rule["judge"]({}, "tue-pm") is True
    assert rule["judge"](busy, "tue-pm") is False
    assert rule["judge"](touching, "tue-pm") is True
    assert rule["judge"](allday, "tue-pm") is False
    assert reply["judge"](busy, "tue-1500") is True
    assert reply["judge"](reply_busy, "tue-1500") is False
    assert reply["judge"](allday, "tue-1500") is False
    with pytest.raises(TypeError):
        RULES["slot-availability.v1"] = {}
    with pytest.raises(TypeError):
        RULES["weekend-note.v1"] = {}
    with pytest.raises(TypeError):
        rule["key_prefix"] = "other-"
    with pytest.raises(TypeError):
        rule["phrases"]["tue-pm"] = ("다른 가능", "다른 불가")
    with pytest.raises(TypeError):
        rule["slots"]["tue-pm"] = ("tue", "다른 이름", "12:00", "18:00")
    with pytest.raises(TypeError):
        reply["phrases"]["tue-1500"] = ("다른 수락", "다른 거절")


def test_live_p203_added_rule_prefix_rejects_general_write(tmp_path: Path) -> None:
    """LIVE-P203: 추가한 규칙의 key_prefix로 시작하는 키의 일반 쓰기는 403 reserved_key다."""
    from mesh.shared_node import RESERVED_PREFIXES

    root = _tree(tmp_path / "tree")
    (root / "mesh" / "rules" / "zz_added.py").write_text(
        _source("weekend-note.v1", "note-", (_OK, _NO)), encoding="utf-8")
    code = """
import json
import threading
import time
from pathlib import Path

from mesh.common import RULES, call, content_hash, load_bundle, read_json, sign
from mesh.launch import init
from mesh.node import build
from mesh.run_demo import free_port
from mesh.shared_node import RESERVED_PREFIXES

prefix = RULES["weekend-note.v1"]["key_prefix"]
assert isinstance(RESERVED_PREFIXES, tuple)
assert RESERVED_PREFIXES == tuple(rule["key_prefix"] for rule in RULES.values())
assert prefix in RESERVED_PREFIXES
try:
    RESERVED_PREFIXES[0] = "zz-"
except TypeError:
    pass
else:
    raise SystemExit("reserved prefixes are mutable")

out = Path("net").resolve()
ports = {name: free_port() for name in ("gateway", "shared", "private-A", "private-B")}
topo = init(out, ports=ports, run_id="p203", seed=42)
node = build(out / "hub", "shared")
info = topo["nodes"]["shared"]
server = node.make_server(info["host"], int(info["port"]))
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    healthy = False
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            status, _ = call(topo, "shared", "GET", "/healthz", timeout=1.0)
        except OSError:
            time.sleep(0.05)
            continue
        if status == 200:
            healthy = True
            break
    assert healthy
    _, hub = load_bundle(out / "hub")
    _, machine = load_bundle(out / "machine-A")
    key = prefix + "sat-am"
    assert key.startswith(prefix) and not key.startswith(("avail-", "reply-"))
    text = "토요일 오전 메모"
    args = {"key": key, "text": text}
    intent = {
        "intent_id": "p203-write",
        "owner_id": machine["assistant"]["owner"],
        "tool": "mesh.shared.write",
        "args_hash": content_hash(args),
        "run_id": topo["run_id"],
    }
    commit = {
        "commit_id": "p203-write", "kind": "write", "key": key, "body": text,
        "label": {"conf": "L1_TEAM", "integ": "HIGH"}, "declassified_by": None,
        "intent": intent, "intent_sig": sign(machine["assistant"]["intent_key"], intent),
        "args": args, "gateway_record_hash": "sha256:" + "1" * 64, "run_id": topo["run_id"],
    }
    body = {"commit": commit, "sig": sign(hub["gateway"]["sign_key"], commit)}
    status, resp = call(topo, "shared", "POST", "/v1/shared/commit", body, hub["gateway"]["token"])
    store_path = out / "hub" / "shared" / "store.json"
    entries = read_json(store_path).get("entries", {}) if store_path.exists() else {}
    print(json.dumps({
        "status": status,
        "decision": resp.get("decision"),
        "reason_code": resp.get("reason_code"),
        "present": key in entries,
        "prefixes": list(RESERVED_PREFIXES),
    }, ensure_ascii=False))
finally:
    server.shutdown()
    server.server_close()
"""
    proc = _run(root, code)
    assert proc.returncode == 0, proc.stderr
    seen = json.loads(proc.stdout)
    prefixes = seen.pop("prefixes")
    assert seen == {
        "status": 403,
        "decision": "deny",
        "reason_code": "reserved_key",
        "present": False,
    }
    from mesh.common import RULES

    table = {rule["key_prefix"] for rule in RULES.values()}
    assert {"reply-", "avail-"} <= table
    assert set(RESERVED_PREFIXES) == table
    assert set(prefixes) == table | {"note-"}
    assert set(RULES) == _BUILTINS
