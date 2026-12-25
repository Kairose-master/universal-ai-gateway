"""개인 메모리 노드: 주인 하나의 L3_PRIVATE 저장소. 그 주인 비서 토큰으로만 읽고 쓴다."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

from .common import (
    KEY_RE, L1, L3, RULE_ID, Denied, MeshNode, Request, approval_payload, call, check_slot,
    content_hash, proposal_hash, read_json, require_key, rule_key, sign, text_hash, verify,
    write_private_json,
)
from .rules.deal_offer import RULE_ID as DEAL_RULE_ID, load_quota, save_quota

TIME_RE = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEAL_QUOTA_NAME = "deal-quota.json"


def _check_body(body: object) -> dict[str, Any]:
    if not isinstance(body, dict) or not set(body) <= {"text", "day", "start", "end", "busy"}:
        raise Denied(400, "bad_request")
    text = body.get("text")
    if not isinstance(text, str) or not text or len(text) > 500:
        raise Denied(400, "bad_request")
    if "day" in body and body["day"] not in DAYS:
        raise Denied(400, "bad_request")
    for name in ("start", "end"):
        if name in body and not (isinstance(body[name], str) and TIME_RE.match(body[name])):
            raise Denied(400, "bad_request")
    if "busy" in body and not isinstance(body["busy"], bool):
        raise Denied(400, "bad_request")
    return dict(body)


def slot_available(entries: Mapping[str, Mapping[str, Any]], slot: str, rule_id: str = RULE_ID) -> bool:
    """등록된 규칙의 judge로 개인 항목의 가능·불가를 고른다."""
    rule = check_slot(rule_id, slot)
    return bool(rule["judge"](entries, slot))


class PrivateNode(MeshNode):
    def __init__(self, topo: Mapping[str, Any], data_dir: Path, secrets: Mapping[str, Any]):
        node = secrets["node"]
        self.node_id = node["node"]
        super().__init__(topo, data_dir)
        self.owner = node["owner"]
        self.node_actor = node["actor"]
        self.owner_assistant = next(a for a, i in topo["actors"].items()
                                    if i.get("kind") == "assistant" and i.get("owner") == self.owner)
        self._token, self._sign_key = node["token"], node["sign_key"]
        self.store_path = self.data_dir / "store.json"
        st = read_json(self.store_path) if self.store_path.exists() else {
            "entries": {}, "proposals": {}, "consumed": [], "next_seq": 0}
        self.entries: dict[str, dict[str, Any]] = st["entries"]
        self.proposals: dict[str, dict[str, Any]] = st["proposals"]
        self.consumed = set(st["consumed"])
        self.next_seq = st["next_seq"]
        self.quota_path = self.data_dir / DEAL_QUOTA_NAME
        load_quota(self.quota_path)
        self.routes = {
            ("POST", "/v1/private/write"): ("private.write", self.write),
            ("POST", "/v1/private/read"): ("private.read", self.read),
            ("POST", "/v1/private/declassify/request"): ("declassify.request", self.declass_request),
            ("POST", "/v1/private/declassify/commit"): ("declassify.commit", self.declass_commit),
            ("GET", "/v1/audit"): ("audit.read", self.audit_read),
        }

    def _save(self) -> None:
        write_private_json(self.store_path, {"entries": self.entries, "proposals": self.proposals,
                                             "consumed": sorted(self.consumed), "next_seq": self.next_seq})

    def authorize(self, req: Request) -> None:
        """토큰 없음 401, 모르는 토큰 401, 주인 비서가 아니면 403. 거부 응답엔 사유와 레코드 해시만."""
        if req.actor is None:
            raise Denied(401, req.auth_reason)
        if req.actor != self.owner_assistant:
            raise Denied(403, "not_owner")

    def write(self, req: Request) -> tuple[int, dict[str, Any]]:
        key = require_key(req.body)
        if set(req.body) != {"key", "body"}:
            raise Denied(400, "bad_request")
        body = _check_body(req.body.get("body"))
        self.entries[key] = body
        self._save()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                              key=key, label=L3, content_hash=content_hash(body))
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "key": key,
                     "label": L3.as_dict()}

    def _peer(self, path: str, envelope: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        try:
            return call(self.topo, "gateway", "POST", path, envelope, self._token, cafile=self.cafile, timeout=5.0)
        except OSError:
            return 0, {}

    def read(self, req: Request) -> tuple[int, dict[str, Any]]:
        keys = req.body.get("keys")
        if keys is None:
            keys = sorted(self.entries)
        if not isinstance(keys, list) or not all(isinstance(k, str) and KEY_RE.match(k) for k in keys):
            raise Denied(400, "bad_request")
        joined = ",".join(keys) or None
        h1 = self.audit.append(op=req.op, actor=req.actor, decision="pending", reason_code="taint_report",
                               key=joined, label=L3)
        report = {"kind": "taint", "node": self.node_id, "owner": self.owner, "label": L3.as_dict(),
                  "node_record_hash": h1, "run_id": self.run_id}
        status, resp = self._peer("/v1/taint", {"report": report, "sig": sign(self._sign_key, report)})
        peer = resp.get("record_hash") if isinstance(resp.get("record_hash"), str) else None
        if status != 200 or resp.get("decision") != "allow":
            return self.deny(req, 503, "taint_report_failed", key=joined, label=L3, peer_record_hash=peer)
        items = [{"key": k, "body": self.entries[k]} for k in keys if k in self.entries]
        h2 = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok", key=joined,
                               label=L3, content_hash=content_hash(items), peer_record_hash=peer)
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h2, "entries": items,
                     "label": L3.as_dict(), "taint": resp.get("taint")}

    def declass_request(self, req: Request) -> tuple[int, dict[str, Any]]:
        if set(req.body) != {"rule_id", "slot"}:
            raise Denied(400, "bad_request")
        rule_id, slot = req.body["rule_id"], req.body["slot"]
        try:
            rule = check_slot(rule_id, slot)
        except ValueError as exc:
            raise Denied(400, str(exc)) from None
        ok_text, no_text = rule["phrases"][slot]
        available = slot_available(self.entries, slot, rule_id)
        if rule_id == DEAL_RULE_ID:
            save_quota(self.quota_path)
        output = ok_text if available else no_text
        proposal = {"rule_id": rule_id, "slot": slot, "output_text": output, "owner": self.owner,
                    "node": self.node_id, "run_id": self.run_id, "seq": self.next_seq}
        proposal["proposal_hash"] = proposal_hash(proposal)
        self.next_seq += 1
        self.proposals[proposal["proposal_hash"]] = proposal
        self._save()
        h = self.audit.append(op=req.op, actor=req.actor, decision="pending",
                              reason_code="pending_owner_approval", key=rule_key(rule_id, slot), label=L1,
                              content_hash=text_hash(output))
        return 202, {"decision": "pending", "reason_code": "pending_owner_approval", "record_hash": h,
                     "proposal": proposal}

    def declass_commit(self, req: Request) -> tuple[int, dict[str, Any]]:
        if set(req.body) != {"proposal_hash", "approval", "approval_sig"}:
            raise Denied(400, "bad_request")
        ph, approval, approval_sig = req.body["proposal_hash"], req.body["approval"], req.body["approval_sig"]
        if not isinstance(ph, str):
            raise Denied(400, "bad_request")
        if ph in self.consumed:
            raise Denied(409, "replay")
        proposal = self.proposals.get(ph)
        if proposal is None:
            raise Denied(404, "unknown_proposal")
        audit = {"key": rule_key(proposal["rule_id"], proposal["slot"]), "label": L1, "content_hash": text_hash(proposal["output_text"])}
        if approval != approval_payload(proposal):
            return self.deny(req, 403, "approval_mismatch", **audit)
        if not verify(self.topo["keys"]["approval"][self.owner], approval, approval_sig):
            return self.deny(req, 403, "bad_approval_signature", **audit)
        h1 = self.audit.append(op=req.op, actor=req.actor, decision="pending", reason_code="forward_gateway", **audit)
        request = {"kind": "declassify", "node": self.node_id, "owner": self.owner, "proposal": proposal,
                   "approval": approval, "approval_sig": approval_sig, "node_record_hash": h1,
                   "run_id": self.run_id}
        status, resp = self._peer("/v1/declassify", {"request": request, "sig": sign(self._sign_key, request)})
        peer = resp.get("record_hash") if isinstance(resp.get("record_hash"), str) else None
        if status != 200 or resp.get("decision") != "allow":
            reason = resp.get("reason_code") if status else "gateway_unreachable"
            reason = reason if isinstance(reason, str) else "gateway_denied"
            return self.deny(req, 502 if status in (0, 200) else status, reason, peer_record_hash=peer, **audit)
        self.consumed.add(ph)
        self.proposals.pop(ph, None)
        self._save()
        h2 = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                               peer_record_hash=peer, **audit)
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h2, "key": audit["key"],
                     "text": proposal["output_text"], "declassified_by": self.owner, "label": L1.as_dict()}

    def audit_read(self, req: Request) -> tuple[int, dict[str, Any]]:
        records = self.audit.records()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok")
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "node": self.node_id,
                     "records": records}
