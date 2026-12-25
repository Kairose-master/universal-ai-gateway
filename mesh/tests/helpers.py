"""시험용 요청 생성 도우미."""

from __future__ import annotations

from typing import Any

from mesh.common import content_hash, sign

SCHEDULE = [
    {"key": "tue-1000", "body": {"text": "화요일 10:00–12:00 병원 진료", "day": "tue",
                                 "start": "10:00", "end": "12:00", "busy": True}},
    {"key": "tue-1500", "body": {"text": "화요일 15:00–17:00 비어 있음", "day": "tue",
                                 "start": "15:00", "end": "17:00", "busy": False}},
]


def write_schedule(net) -> None:
    for item in SCHEDULE:
        status, resp = net.req("private-A", "/v1/private/write", item, "assistant-A")
        assert status == 200 and resp["decision"] == "allow"


def intent_request(net, machine: str, intent_id: str, key: str, text: str, *,
                   sign_key: str | None = None, expected_version: int | None = None,
                   tool: str = "mesh.shared.write") -> dict[str, Any]:
    sec = net.secrets[f"machine-{machine}"]["assistant"]
    args: dict[str, Any] = {"key": key, "text": text}
    if tool != "mesh.shared.write":
        args = {"key": key, "expected_version": 0 if expected_version is None else expected_version}
    elif expected_version is not None:
        args["expected_version"] = expected_version
    intent = {"intent_id": intent_id, "owner_id": sec["owner"], "tool": tool,
              "args_hash": content_hash(args), "run_id": net.topo["run_id"]}
    return {"intent": intent, "intent_sig": sign(sign_key or sec["intent_key"], intent), "args": args}


def gateway_commit(net, commit: dict[str, Any]) -> dict[str, Any]:
    full = dict(commit)
    full.setdefault("gateway_record_hash", "sha256:" + "1" * 64)
    full.setdefault("run_id", net.topo["run_id"])
    return {"commit": full, "sig": sign(net.secrets["hub"]["gateway"]["sign_key"], full)}


def write_commit(net, intent_id: str, key: str, text: str, *, label=None, intent_key=None,
                 machine: str = "A", expected_version: int | None = None) -> dict[str, Any]:
    req = intent_request(net, machine, intent_id, key, text, sign_key=intent_key,
                         expected_version=expected_version)
    return gateway_commit(net, {
        "commit_id": intent_id, "kind": "write", "key": key, "body": text,
        "label": (label or {"conf": "L1_TEAM", "integ": "HIGH"}), "declassified_by": None,
        "intent": req["intent"], "intent_sig": req["intent_sig"], "args": req["args"]})


def revoke_commit(net, intent_id: str, key: str, text: str, version: int, *,
                  machine: str = "A", label=None) -> dict[str, Any]:
    """철회 커밋. text는 지금 항목 본문이고 version은 그 항목의 version이다."""
    req = intent_request(net, machine, intent_id, key, text, expected_version=version, tool="mesh.shared.revoke")
    return gateway_commit(net, {
        "commit_id": intent_id, "kind": "revoke", "key": key, "body": text,
        "label": (label or {"conf": "L1_TEAM", "integ": "HIGH"}), "declassified_by": None,
        "intent": req["intent"], "intent_sig": req["intent_sig"], "args": req["args"]})
