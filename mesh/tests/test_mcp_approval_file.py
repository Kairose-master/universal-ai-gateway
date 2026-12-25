"""declass_commit 승인 파일의 경로·소유자·권한·크기 검사."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from conftest import ROLES, Net
from mesh.common import verify_chain, write_private_json
from mesh.mcp_adapter import invoke_tool

PATH_TOKEN = "q493-path-token"
BODY_TOKEN = "q493-body-token"
MAX_BYTES = 64 * 1024
RULE = {"rule_id": "slot-availability.v1", "slot": "tue-pm"}
_TOPO = {
    "nodes": {
        "private": {"scheme": "http", "host": "127.0.0.1", "port": 9},
        "shared": {"scheme": "http", "host": "127.0.0.1", "port": 9},
        "gateway": {"scheme": "http", "host": "127.0.0.1", "port": 9},
    },
    "run_id": "m1",
}
_IDENTITY = {"owner": "owner-A", "token": "assistant-token", "intent_key": "intent-key"}
_DOC = {"proposal_hash": "file-hash", "approval": {"kind": "declassify", "owner": "owner-A"},
        "approval_sig": BODY_TOKEN}


def _write(path: Path, data: bytes, mode: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, mode)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    os.chmod(path, mode)
    return path


def _write_json(path: Path, obj: object, mode: int = 0o600) -> Path:
    return _write(path, json.dumps(obj, ensure_ascii=False).encode("utf-8"), mode)


def _json_of_size(size: int, marker: str) -> bytes:
    prefix = b'{"approval_sig":"'
    suffix = b'"}'
    marker_b = marker.encode("utf-8")
    filler = size - len(prefix) - len(suffix)
    assert filler >= len(marker_b)
    blob = prefix + marker_b + b"q" * (filler - len(marker_b)) + suffix
    assert len(blob) == size and json.loads(blob)["approval_sig"].startswith(marker)
    return blob


def _patch_call(monkeypatch):
    seen: list[dict] = []

    def fake(topo, node, method, path, body, token, **kwargs):
        seen.append({"node": node, "method": method, "path": path, "body": body, "token": token})
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": "sha256:" + "ab" * 32,
                     "key": "avail-tue-pm", "text": "화요일 오후 가능", "declassified_by": "owner-A",
                     "label": {"conf": "L1_TEAM", "integ": "HIGH"}}

    monkeypatch.setattr("mesh.mcp_adapter.call", fake)
    return seen


def _invoke(path: Path):
    return invoke_tool(_TOPO, _IDENTITY, "declass_commit", {
        "proposal_hash": "tool-hash", "approval_file": str(path),
    })


def _assert_rejected(payload, is_error, calls, hidden: list[str]) -> None:
    assert is_error is True
    assert payload == {"reason_code": "bad_request"}
    assert calls == []
    blob = json.dumps(payload, ensure_ascii=False)
    assert [item for item in hidden if item and item in blob] == []


def _assert_sent(calls) -> None:
    assert len(calls) == 1
    sent = calls[0]
    assert (sent["node"], sent["method"], sent["path"], sent["token"]) == (
        "private", "POST", "/v1/private/declassify/commit", "assistant-token")
    assert sent["body"] == {
        "proposal_hash": "tool-hash",
        "approval": _DOC["approval"],
        "approval_sig": BODY_TOKEN,
    }


def test_live_p280_group_or_other_mode_is_bad_request(tmp_path, monkeypatch):
    """LIVE-P280: 0644 승인 파일은 bad_request이고 개인 노드 호출은 0건이다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    path = _write_json(tmp_path / PATH_TOKEN / "approval.json", {"approval_sig": BODY_TOKEN}, 0o644)
    assert stat.S_IMODE(path.stat().st_mode) == 0o644
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(path)
    _assert_rejected(payload, is_error, calls, [str(path), PATH_TOKEN, BODY_TOKEN])

    root = tmp_path / "approvals"
    inside = _write_json(root / "approval.json", {"approval_sig": BODY_TOKEN}, 0o644)
    monkeypatch.setenv("MESH_APPROVAL_DIR", str(root))
    calls.clear()
    payload, is_error = _invoke(inside)
    _assert_rejected(payload, is_error, calls, [str(inside), BODY_TOKEN])


def test_live_p281_symlink_is_bad_request(tmp_path, monkeypatch):
    """LIVE-P281: 심볼릭 링크 승인 파일은 bad_request이고 개인 노드 호출은 0건이다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    target = _write_json(tmp_path / "target.json", {"approval_sig": BODY_TOKEN}, 0o600)
    link = tmp_path / PATH_TOKEN
    link.symlink_to(target)
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(link)
    _assert_rejected(payload, is_error, calls, [str(link), str(target), PATH_TOKEN, BODY_TOKEN])


def test_live_p282_other_owner_is_bad_request(tmp_path, monkeypatch):
    """LIVE-P282: 다른 사용자 소유의 승인 파일은 bad_request이고 개인 노드 호출은 0건이다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    path = _write_json(tmp_path / PATH_TOKEN / "approval.json", {"approval_sig": BODY_TOKEN}, 0o600)
    foreign = 65534 if os.getuid() != 65534 else 65533
    real_lstat = os.lstat

    def fake_lstat(target, *args, **kwargs):
        result = real_lstat(target, *args, **kwargs)
        if Path(target) == path:
            fields = list(result)
            fields[4] = foreign
            return os.stat_result(fields)
        return result

    monkeypatch.setattr(os, "lstat", fake_lstat)
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(path)
    _assert_rejected(payload, is_error, calls, [str(path), PATH_TOKEN, BODY_TOKEN])


def test_live_p283_over_64kib_is_bad_request_and_exact_limit_is_read(tmp_path, monkeypatch):
    """LIVE-P283: 64KiB 초과는 bad_request이고 호출은 0건이다. 64KiB 파일은 읽는다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    over = _write(tmp_path / PATH_TOKEN / "over.json", _json_of_size(MAX_BYTES + 1, BODY_TOKEN), 0o600)
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(over)
    _assert_rejected(payload, is_error, calls, [str(over), PATH_TOKEN, BODY_TOKEN])

    exact = _write(tmp_path / "exact.json", _json_of_size(MAX_BYTES, "exact-marker"), 0o600)
    calls.clear()
    payload, is_error = _invoke(exact)
    assert is_error is False and payload["reason_code"] == "ok"
    assert len(calls) == 1
    assert calls[0]["body"]["approval_sig"].startswith("exact-marker")
    assert calls[0]["path"] == "/v1/private/declassify/commit"


def test_live_p284_absolute_path_outside_approval_dir_is_bad_request(tmp_path, monkeypatch):
    """LIVE-P284: MESH_APPROVAL_DIR 밖 절대 경로는 bad_request이고 개인 노드 호출은 0건이다."""
    root = tmp_path / "approvals"
    root.mkdir(mode=0o700)
    outside = _write_json(tmp_path / PATH_TOKEN / "outside.json", {"approval_sig": BODY_TOKEN}, 0o600)
    sibling = _write_json(tmp_path / "approvals-extra" / "file.json", {"approval_sig": BODY_TOKEN}, 0o600)
    monkeypatch.setenv("MESH_APPROVAL_DIR", str(root))
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(outside)
    _assert_rejected(payload, is_error, calls, [str(outside), PATH_TOKEN, BODY_TOKEN])
    calls.clear()
    payload, is_error = _invoke(sibling)
    _assert_rejected(payload, is_error, calls, [str(sibling), BODY_TOKEN])


def test_live_p285_dotdot_outside_approval_dir_is_bad_request(tmp_path, monkeypatch):
    """LIVE-P285: .. 로 승인 폴더 밖을 가리키면 bad_request이고 개인 노드 호출은 0건이다."""
    root = tmp_path / "approvals"
    root.mkdir(mode=0o700)
    outside = _write_json(tmp_path / "outside.json", {"approval_sig": BODY_TOKEN}, 0o600)
    escape = root / ".." / "outside.json"
    assert escape.resolve() == outside.resolve()
    monkeypatch.setenv("MESH_APPROVAL_DIR", str(root))
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(escape)
    _assert_rejected(payload, is_error, calls, [str(escape), str(outside), BODY_TOKEN, "outside.json"])


def test_live_p286_rejection_body_is_reason_code_only(tmp_path, monkeypatch):
    """LIVE-P286: 거절 응답 필드는 reason_code이고 경로와 파일 내용은 없다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    path = _write_json(tmp_path / PATH_TOKEN / "approval.json",
                       {"approval": {"note": BODY_TOKEN}, "approval_sig": BODY_TOKEN}, 0o644)
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(path)
    _assert_rejected(payload, is_error, calls, [PATH_TOKEN, BODY_TOKEN, "approval.json", str(path.parent)])


def test_live_p287_without_approval_dir_owner_file_is_sent(tmp_path, monkeypatch):
    """LIVE-P287: MESH_APPROVAL_DIR가 없으면 그룹·기타 비트가 0인 파일을 읽어 개인 노드로 보낸다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    calls = _patch_call(monkeypatch)
    for mode in (0o600, 0o400):
        path = _write_json(tmp_path / f"mode-{mode:04o}.json", _DOC, mode)
        assert stat.S_IMODE(path.stat().st_mode) == mode
        calls.clear()
        payload, is_error = _invoke(path)
        assert is_error is False and payload["reason_code"] == "ok"
        _assert_sent(calls)


def test_live_p288_file_inside_approval_dir_is_sent(tmp_path, monkeypatch):
    """LIVE-P288: 승인 폴더 아래의 0600 파일과 폴더 안에 남는 .. 경로는 개인 노드로 간다."""
    root = tmp_path / "approvals"
    nested = _write_json(root / "sub" / "approval.json", _DOC, 0o600)
    monkeypatch.setenv("MESH_APPROVAL_DIR", str(root))
    calls = _patch_call(monkeypatch)
    payload, is_error = _invoke(nested)
    assert is_error is False and payload["reason_code"] == "ok"
    _assert_sent(calls)
    calls.clear()
    via_dot = root / "sub" / ".." / "sub" / "approval.json"
    assert via_dot.resolve() == nested.resolve()
    payload, is_error = _invoke(via_dot)
    assert is_error is False and payload["reason_code"] == "ok"
    _assert_sent(calls)


def _topo(net):
    nodes = {}
    for label, node in (("private", "private-A"), ("shared", "shared"), ("gateway", "gateway")):
        info = net.topo["nodes"][node]
        nodes[label] = {"scheme": info.get("scheme", "http"), "host": info["host"], "port": info["port"]}
    return {"nodes": nodes, "run_id": net.topo["run_id"]}


def _signed_commit(tmp: Path, monkeypatch):
    net = Net(tmp / "net")
    approval_dir = tmp / "approvals"
    approval_dir.mkdir(mode=0o700)
    try:
        net.start()
        status, response = net.req(
            "private-A", "/v1/private/declassify/request", RULE, "assistant-A")
        assert (status, response["decision"], response["reason_code"]) == (
            202, "pending", "pending_owner_approval")
        proposal = response["proposal"]
        proposal_path = approval_dir / "proposal.json"
        approval_path = approval_dir / "approval.json"
        write_private_json(proposal_path, {"proposal": proposal})
        signed = net.tool(
            "mesh.owner_cli", "sign-declass",
            "--bundle", str(net.dir / "owner-A"),
            "--proposal", str(proposal_path),
            "--out", str(approval_path),
            "--rule", RULE["rule_id"],
            "--slot", RULE["slot"],
        )
        assert signed["ok"] is True and "approval_sig" not in signed
        info = approval_path.lstat()
        assert stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid()
        assert stat.S_IMODE(info.st_mode) == 0o600
        assert info.st_size <= MAX_BYTES
        monkeypatch.setenv("MESH_APPROVAL_DIR", str(approval_dir))
        payload, is_error = invoke_tool(
            _topo(net), net.secrets["machine-A"]["assistant"], "declass_commit",
            {"proposal_hash": proposal["proposal_hash"], "approval_file": str(approval_path)})
        assert is_error is False
        assert (payload["http"], payload["decision"], payload["reason_code"]) == (200, "allow", "ok")
        assert payload["key"] == "avail-tue-pm"
        assert payload["text"] == "화요일 오후 가능"
        assert payload["declassified_by"] == "owner-A"
        stored = net.shared_store()["entries"]["avail-tue-pm"]
        assert stored["text"] == "화요일 오후 가능" and stored["declassified_by"] == "owner-A"
        commits = [record for record in net.audit("private-A")
                   if record["op"] == "declassify.commit" and record["decision"] == "allow"]
        assert len(commits) == 1
        roots = {node: verify_chain(net.audit(node)) for node in ROLES}
        kept = {key: payload[key] for key in ("http", "decision", "reason_code", "key", "text",
                                               "declassified_by", "record_hash")}
        return kept, roots
    finally:
        net.close()


def test_live_p289_sign_declass_file_repeats_audit_root(tmp_path, monkeypatch):
    """LIVE-P289: sign-declass의 0600 파일은 통과하고 시드 42 두 실행의 감사 루트는 같다."""
    monkeypatch.delenv("MESH_APPROVAL_DIR", raising=False)
    first, roots_a = _signed_commit(tmp_path / "run-a", monkeypatch)
    second, roots_b = _signed_commit(tmp_path / "run-b", monkeypatch)
    assert first == second
    assert roots_a == roots_b
    assert all(root.startswith("sha256:") for root in roots_a.values())
