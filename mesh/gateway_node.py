"""게이트웨이 노드: 공용 메모리 쓰기의 단일 출입구, 주인별 런 taint 표."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from gateway.labels import Label, join_labels, write_reason
from gateway.types import ConfLevel, ReasonCode

from .common import (
    L1, Denied, MeshNode, Request, approval_payload, call, check_proposal, content_hash,
    parse_label, read_json, require_key, require_str, rule_key, sign, text_hash, verify, write_private_json,
)
from .meetup import (
    MEETUP_RULE_ID, MEETUP_TOOL, check_meetup_approvals, check_meetup_intent, meetup_declassify_reason,
    meetup_hash,
)
from .messaging import (
    INBOX_FIELDS, INTENT_FIELDS, MESSAGE_ACK_TOOL, MESSAGE_SEND_TOOL, OUTBOX_FIELDS,
    new_message, valid_ack_args, valid_inbox_body, valid_message_intent, valid_send_args,
)

SHARED_WRITE_TOOL = "mesh.shared.write"


def topology_owners(topo: Mapping[str, Any]) -> tuple[str, ...]:
    """위상 노드와 행위자에 적힌 주인. 정렬한 튜플이다."""
    found: set[str] = set()
    for group in (topo.get("nodes"), topo.get("actors")):
        if not isinstance(group, Mapping):
            continue
        for info in group.values():
            if not isinstance(info, Mapping):
                continue
            owner = info.get("owner")
            if isinstance(owner, str) and owner:
                found.add(owner)
    return tuple(sorted(found))


class GatewayNode(MeshNode):
    node_id = "gateway"

    def __init__(self, topo: Mapping[str, Any], data_dir: Path, secrets: Mapping[str, Any]):
        super().__init__(topo, data_dir)
        gw = secrets["gateway"]
        self._token, self._sign_key = gw["token"], gw["sign_key"]
        self.state_path = self.data_dir / "state.json"
        if self.state_path.exists():
            st = read_json(self.state_path)
        else:
            # 새 상태의 taint 표는 위상 주인마다 L1이다. 저장분이 있으면 그 표를 읽는다.
            st = {"taint": {o: L1.as_dict() for o in topology_owners(topo)},
                  "used_intents": [], "used_proposals": []}
        self.taint = {o: parse_label(v) for o, v in st["taint"].items()}
        self.used_intents = set(st["used_intents"])
        self.used_proposals = set(st["used_proposals"])
        self.messages = {message["msg_id"]: message for message in st.get("messages", [])}
        self.used_acks = st.get("used_acks", {})
        self.routes = {
            ("POST", "/v1/memory/write"): ("memory.write", self.memory_write),
            ("POST", "/v1/taint"): ("taint.report", self.taint_report),
            ("POST", "/v1/declassify"): ("declassify", self.declassify),
            ("POST", "/v1/meetup/propose"): ("meetup.propose", self.meetup_propose),
            ("POST", "/v1/message/send"): ("message.send", self.message_send),
            ("POST", "/v1/message/inbox"): ("message.inbox", self.message_inbox),
            ("POST", "/v1/message/ack"): ("message.ack", self.message_ack),
            ("POST", "/v1/message/outbox"): ("message.outbox", self.message_outbox),
            ("GET", "/v1/state"): ("state.read", self.state),
            ("GET", "/v1/audit"): ("audit.read", self.audit_read),
        }

    def _save(self) -> None:
        write_private_json(self.state_path, {
            "taint": {o: t.as_dict() for o, t in sorted(self.taint.items())},
            "used_intents": sorted(self.used_intents), "used_proposals": sorted(self.used_proposals),
            "messages": list(self.messages.values()), "used_acks": self.used_acks,
        })

    def _kind(self, actor: str | None) -> str | None:
        info = self.topo["actors"].get(actor or "")
        return info.get("kind") if info else None

    def taint_dict(self) -> dict[str, dict[str, str]]:
        return {o: t.as_dict() for o, t in sorted(self.taint.items())}

    # ---- 공용 커밋 ----
    def _commit(self, req: Request, commit: dict[str, Any], record_hash: str) -> tuple[int, str | None, str]:
        """공용 노드에 서명 커밋을 보내고 (status, shared_record_hash, reason)."""
        commit = dict(commit, gateway_record_hash=record_hash, run_id=self.run_id)
        envelope = {"commit": commit, "sig": sign(self._sign_key, commit)}
        try:
            status, resp = call(self.topo, "shared", "POST", "/v1/shared/commit", envelope,
                                self._token, cafile=self.cafile)
        except OSError:
            return 502, None, "shared_unreachable"
        peer = resp.get("record_hash") if isinstance(resp.get("record_hash"), str) else None
        if status == 200 and resp.get("decision") == "allow":
            return 200, peer, "ok"
        # 공용 노드의 권한·버전 거부는 502로 바꾸지 않는다. 기대 version 불일치는 409다.
        if status in (400, 403, 404, 409):
            reason = resp.get("reason_code")
            if isinstance(reason, str) and reason:
                return status, peer, reason
        reason = resp.get("reason_code") if isinstance(resp.get("reason_code"), str) else "commit_failed"
        return 502, peer, f"commit_{reason}"[:64]

    # ---- POST /v1/memory/write ----
    def memory_write(self, req: Request) -> tuple[int, dict[str, Any]]:
        if self._kind(req.actor) != "assistant":
            raise Denied(403, "not_assistant")
        body = req.body
        intent, sig, args = body.get("intent"), body.get("intent_sig"), body.get("args")
        if not isinstance(intent, dict) or set(intent) != INTENT_FIELDS or not isinstance(args, dict):
            raise Denied(400, "bad_request")
        if set(args) - {"expected_version"} != {"key", "text"}:
            raise Denied(400, "bad_request")
        if "expected_version" in args and (type(args["expected_version"]) is not int or args["expected_version"] < 0):
            raise Denied(400, "bad_request")
        key, text = require_key(args), require_str(args, "text")
        owner = self.owner_of(req.actor)
        audit = {"key": key, "content_hash": text_hash(text)}
        if intent["owner_id"] != owner:
            return self.deny(req, 403, "actor_mismatch", **audit)
        if not verify(self.topo["keys"]["intent"][owner], intent, sig):
            return self.deny(req, 403, "bad_signature", **audit)
        if intent["tool"] != SHARED_WRITE_TOOL or intent["run_id"] != self.run_id:
            return self.deny(req, 403, "intent_mismatch", **audit)
        if intent["args_hash"] != content_hash(args):
            return self.deny(req, 403, "args_hash_mismatch", **audit)
        if intent["intent_id"] in self.used_intents:
            return self.deny(req, 409, "replay", **audit)
        self.used_intents.add(intent["intent_id"])
        self._save()
        taint = self.taint[owner]
        reason = write_reason(taint, Label(ConfLevel.L1_TEAM))
        if reason is not ReasonCode.OK:
            return self.deny(req, 403, reason.value, label=taint, **audit)
        label = join_labels((taint, L1))
        h1 = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                               label=label, **audit)
        commit = {"commit_id": intent["intent_id"], "kind": "write", "key": key, "body": text,
                  "label": label.as_dict(), "declassified_by": None,
                  "intent": intent, "intent_sig": sig, "args": args}
        status, peer, reason_s = self._commit(req, commit, h1)
        h2 = self.audit.append(op="shared.commit", actor="gateway",
                               decision="allow" if status == 200 else "deny", reason_code=reason_s,
                               key=key, label=label, content_hash=audit["content_hash"], peer_record_hash=peer)
        decision = "allow" if status == 200 else "deny"
        return status, {"decision": decision, "reason_code": reason_s, "record_hash": h2,
                        "key": key, "label": label.as_dict()}

    # ---- POST /v1/taint ----
    def _node_actor(self, req: Request) -> tuple[str, str]:
        info = self.topo["actors"].get(req.actor or "")
        if not info or info.get("kind") != "node":
            raise Denied(403, "not_node")
        return info["node"], info["owner"]

    def taint_report(self, req: Request) -> tuple[int, dict[str, Any]]:
        node, owner = self._node_actor(req)
        report, sig = req.body.get("report"), req.body.get("sig")
        if not isinstance(report, dict) or set(report) != {"kind", "node", "owner", "label", "node_record_hash", "run_id"}:
            raise Denied(400, "bad_request")
        if report["node"] != node or report["owner"] != owner or report["kind"] != "taint":
            return self.deny(req, 403, "actor_mismatch")
        if not verify(self.topo["keys"]["node"][node], report, sig):
            return self.deny(req, 403, "bad_signature")
        if report["run_id"] != self.run_id or not isinstance(report["node_record_hash"], str):
            return self.deny(req, 403, "intent_mismatch")
        try:
            label = parse_label(report["label"])
        except ValueError:
            raise Denied(400, "bad_request") from None
        self.taint[owner] = join_labels((self.taint[owner], label))
        self._save()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                              key=owner, label=self.taint[owner], peer_record_hash=report["node_record_hash"])
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h,
                     "taint": {owner: self.taint[owner].as_dict()}}

    # ---- POST /v1/declassify ----
    def declassify(self, req: Request) -> tuple[int, dict[str, Any]]:
        node, owner = self._node_actor(req)
        request, sig = req.body.get("request"), req.body.get("sig")
        names = {"kind", "node", "owner", "proposal", "approval", "approval_sig", "node_record_hash", "run_id"}
        if not isinstance(request, dict) or set(request) != names:
            raise Denied(400, "bad_request")
        if request["node"] != node or request["owner"] != owner or request["kind"] != "declassify":
            return self.deny(req, 403, "actor_mismatch")
        if not verify(self.topo["keys"]["node"][node], request, sig):
            return self.deny(req, 403, "bad_signature")
        if request["run_id"] != self.run_id or not isinstance(request["node_record_hash"], str):
            return self.deny(req, 403, "intent_mismatch")
        proposal_in = request.get("proposal")
        blocked = meetup_declassify_reason(
            proposal_in.get("rule_id") if isinstance(proposal_in, Mapping) else None)
        if blocked:
            audit_key: dict[str, Any] = {}
            slot = proposal_in.get("slot") if isinstance(proposal_in, Mapping) else None
            if isinstance(slot, str):
                try:
                    audit_key["key"] = rule_key(MEETUP_RULE_ID, slot)
                except ValueError:
                    audit_key = {}
            return self.deny(req, 403, blocked, **audit_key)
        try:
            proposal = check_proposal(request["proposal"])
        except ValueError as exc:
            return self.deny(req, 403, str(exc))
        if proposal["owner"] != owner or proposal["node"] != node or proposal["run_id"] != self.run_id:
            return self.deny(req, 403, "proposal_mismatch")
        audit = {"key": rule_key(proposal["rule_id"], proposal["slot"]), "content_hash": text_hash(proposal["output_text"]),
                 "peer_record_hash": request["node_record_hash"]}
        if request["approval"] != approval_payload(proposal):
            return self.deny(req, 403, "approval_mismatch", **audit)
        if not verify(self.topo["keys"]["approval"][owner], request["approval"], request["approval_sig"]):
            return self.deny(req, 403, "bad_approval_signature", **audit)
        if proposal["proposal_hash"] in self.used_proposals:
            return self.deny(req, 409, "replay", **audit)
        self.used_proposals.add(proposal["proposal_hash"])
        self._save()
        h1 = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                               label=L1, **audit)
        commit = {"commit_id": proposal["proposal_hash"], "kind": "declassify", "key": audit["key"],
                  "body": proposal["output_text"], "label": L1.as_dict(), "declassified_by": owner,
                  "proposal": proposal, "approval": request["approval"], "approval_sig": request["approval_sig"]}
        status, peer, reason = self._commit(req, commit, h1)
        h2 = self.audit.append(op="shared.commit", actor="gateway",
                               decision="allow" if status == 200 else "deny", reason_code=reason,
                               key=audit["key"], label=L1, content_hash=audit["content_hash"],
                               peer_record_hash=peer)
        return status, {"decision": "allow" if status == 200 else "deny", "reason_code": reason,
                        "record_hash": h2, "key": audit["key"], "declassified_by": owner,
                        "label": L1.as_dict()}

    # ---- POST /v1/meetup/propose ----
    def meetup_propose(self, req: Request) -> tuple[int, dict[str, Any]]:
        """관련 주인 전원이 서명한 모임 제안만 공용에 올린다. 제안 비서 주인의 taint에 No Write Down을 건다."""
        if self._kind(req.actor) != "assistant":
            raise Denied(403, "not_assistant")
        body = req.body
        if set(body) != {"intent", "intent_sig", "approvals"}:
            raise Denied(400, "bad_request")
        keys = self.topo["keys"]
        try:
            intent = check_meetup_intent(body["intent"], keys["approval"])
        except ValueError as exc:
            if str(exc) == "bad_request":
                raise Denied(400, "bad_request") from None
            return self.deny(req, 403, str(exc))
        key = rule_key(intent["rule_id"], intent["slot"])
        audit = {"key": key, "content_hash": text_hash(intent["output_text"])}
        owner = self.owner_of(req.actor)
        if intent["proposer"] != owner:
            return self.deny(req, 403, "actor_mismatch", **audit)
        if owner not in keys["intent"] or not verify(keys["intent"][owner], intent, body["intent_sig"]):
            return self.deny(req, 403, "bad_signature", **audit)
        if intent["tool"] != MEETUP_TOOL or intent["run_id"] != self.run_id:
            return self.deny(req, 403, "intent_mismatch", **audit)
        reason = check_meetup_approvals(intent, body["approvals"], keys["approval"])
        if reason != "ok":
            return self.deny(req, 400 if reason == "bad_request" else 403, reason, **audit)
        if intent["intent_id"] in self.used_intents:
            return self.deny(req, 409, "replay", **audit)
        self.used_intents.add(intent["intent_id"])
        self._save()
        taint = self.taint.get(owner)
        if taint is None:
            return self.deny(req, 403, "unknown_owner", **audit)
        reason_w = write_reason(taint, Label(ConfLevel.L1_TEAM))
        if reason_w is not ReasonCode.OK:
            return self.deny(req, 403, reason_w.value, label=taint, **audit)
        h1 = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                               label=L1, **audit)
        commit = {"commit_id": meetup_hash(intent), "kind": "meetup", "key": key,
                  "body": intent["output_text"], "label": L1.as_dict(), "declassified_by": None,
                  "meetup": intent, "meetup_sig": body["intent_sig"], "approvals": dict(body["approvals"])}
        status, peer, reason_s = self._commit(req, commit, h1)
        h2 = self.audit.append(op="shared.commit", actor="gateway",
                               decision="allow" if status == 200 else "deny", reason_code=reason_s,
                               key=key, label=L1, content_hash=audit["content_hash"], peer_record_hash=peer)
        return status, {"decision": "allow" if status == 200 else "deny", "reason_code": reason_s,
                        "record_hash": h2, "key": key, "signed_by": intent["owners"], "label": L1.as_dict()}

    def _message_actor(self, req: Request) -> None:
        if self._kind(req.actor) != "assistant":
            raise Denied(403, "not_assistant")

    def _message_intent_reason(self, req: Request, tool: str) -> str:
        intent, args = req.body["intent"], req.body["args"]
        owner = self.owner_of(req.actor)
        if intent["owner_id"] != owner:
            return "actor_mismatch"
        if not verify(self.topo["keys"]["intent"].get(owner), intent, req.body["intent_sig"]):
            return "bad_signature"
        if intent["tool"] != tool or intent["run_id"] != self.run_id:
            return "intent_mismatch"
        if intent["args_hash"] != content_hash(args):
            return "args_hash_mismatch"
        return "ok"

    def message_send(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._message_actor(req)
        if not valid_message_intent(req.body) or not valid_send_args(req.body["args"]):
            raise Denied(400, "bad_request")
        intent, args = req.body["intent"], req.body["args"]
        audit = {"key": args["thread"], "content_hash": text_hash(args["text"])}
        reason = self._message_intent_reason(req, MESSAGE_SEND_TOOL)
        if reason != "ok":
            return self.deny(req, 403, reason, **audit)
        if self._kind(args["to"]) != "assistant" or args["to"] == req.actor:
            return self.deny(req, 403, "bad_recipient", **audit)

        msg_id = intent["intent_id"]
        message = self.messages.get(msg_id)
        if message and message["from"] == req.actor and message["intent"]["args_hash"] == intent["args_hash"]:
            reason = "duplicate"
            seq, label = message["seq"], parse_label(message["label"])
        else:
            if msg_id in self.used_intents:
                return self.deny(req, 409, "replay", **audit)
            taint = self.taint[self.owner_of(req.actor)]
            blocked = write_reason(taint, L1)
            if blocked is not ReasonCode.OK:
                return self.deny(req, 403, blocked.value, label=taint, **audit)
            seq, label = len(self.messages), join_labels((taint, L1))

        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code=reason,
                              label=label, **audit)
        if reason == "ok":
            self.messages[msg_id] = new_message(req.body, req.actor, seq, label.as_dict(), h)
            self.used_intents.add(msg_id)
            try:
                self._save()
            except OSError:
                del self.messages[msg_id]
                self.used_intents.remove(msg_id)
                raise
        return 200, {"decision": "allow", "reason_code": reason, "record_hash": h,
                     "msg_id": msg_id, "seq": seq, "label": label.as_dict()}

    def message_inbox(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._message_actor(req)
        if not valid_inbox_body(req.body):
            raise Denied(400, "bad_request")
        after_seq = req.body.get("after_seq", -1)
        messages = [{field: message[field] for field in INBOX_FIELDS}
                    for message in self.messages.values()
                    if message["to"] == req.actor and message["seq"] > after_seq]
        owner = self.owner_of(req.actor)
        label = None
        if messages:
            label = join_labels(parse_label(message["label"]) for message in messages)
            previous = self.taint[owner]
            self.taint[owner] = join_labels((previous, label))
            try:
                self._save()
            except OSError:
                self.taint[owner] = previous
                raise
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok", label=label,
                              content_hash=content_hash([message["msg_id"] for message in messages]))
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h,
                     "messages": messages, "taint": self.taint[owner].as_dict()}

    def message_ack(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._message_actor(req)
        if not valid_message_intent(req.body) or not valid_ack_args(req.body["args"]):
            raise Denied(400, "bad_request")
        reason = self._message_intent_reason(req, MESSAGE_ACK_TOOL)
        if reason != "ok":
            return self.deny(req, 403, reason)
        msg_id = req.body["args"]["msg_id"]
        message = self.messages.get(msg_id)
        if message is None or message["to"] != req.actor:
            return self.deny(req, 404, "unknown_message")

        intent_id = req.body["intent"]["intent_id"]
        audit = {"key": message["thread"], "content_hash": text_hash(message["text"]),
                 "peer_record_hash": message["send_record_hash"]}
        if self.used_acks.get(intent_id) == msg_id:
            reason = "duplicate"
        elif intent_id in self.used_intents:
            return self.deny(req, 409, "replay", **audit)
        elif message["acked"]:
            reason = "already_acked"
        else:
            taint = self.taint[self.owner_of(req.actor)]
            blocked = write_reason(taint, L1)
            if blocked is not ReasonCode.OK:
                return self.deny(req, 403, blocked.value, label=taint, **audit)

        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code=reason, **audit)
        if reason == "ok":
            self.messages[msg_id] = dict(message, acked=True, ack_record_hash=h)
            self.used_acks[intent_id] = msg_id
            self.used_intents.add(intent_id)
            try:
                self._save()
            except OSError:
                self.messages[msg_id] = message
                del self.used_acks[intent_id]
                self.used_intents.remove(intent_id)
                raise
        return 200, {"decision": "allow", "reason_code": reason, "record_hash": h, "msg_id": msg_id,
                     "acked": True, "ack_record_hash": self.messages[msg_id]["ack_record_hash"]}

    def message_outbox(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._message_actor(req)
        if req.body:
            raise Denied(400, "bad_request")
        messages = [{field: message[field] for field in OUTBOX_FIELDS}
                    for message in self.messages.values() if message["from"] == req.actor]
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                              content_hash=content_hash([message["msg_id"] for message in messages]))
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "messages": messages}

    # ---- GET ----
    def _viewer(self, req: Request) -> None:
        if req.actor != "viewer":
            raise Denied(403, "not_viewer")

    def state(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._viewer(req)
        root, n = self.audit.root, len(self.audit.records())
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok")
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "run_id": self.run_id,
                     "taint": self.taint_dict(), "audit_root_before": root, "records_before": n}

    def audit_read(self, req: Request) -> tuple[int, dict[str, Any]]:
        self._viewer(req)
        records = self.audit.records()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok")
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "node": self.node_id,
                     "records": records}
