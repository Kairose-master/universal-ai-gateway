"""공용 메모리 노드: L1_TEAM 청크만 저장. 커밋은 게이트웨이 서명 + 주인 서명을 다시 검증한다."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from gateway.types import ConfLevel

from gateway.types import GENESIS_PREV

from .common import (
    KEY_RE, RULES, Denied, MeshNode, Request, approval_payload, check_proposal, content_hash,
    parse_label, read_json, rule_key, text_hash, verify, write_private_json,
)
from .meetup import (
    MEETUP_TOOL, check_meetup_approvals, check_meetup_intent, meetup_declassify_reason, meetup_hash,
)

# 일반 쓰기로 만들거나 덮을 수 없는 접두사. 읽기 전용 RULES의 key_prefix로 import 때 한 번 만든다.
RESERVED_PREFIXES = tuple(rule["key_prefix"] for rule in RULES.values())
REVOKE_TOOL = "mesh.shared.revoke"

COMMIT_FIELDS = {
    "write": {"commit_id", "kind", "key", "body", "label", "declassified_by", "intent", "intent_sig",
              "args", "gateway_record_hash", "run_id"},
    "declassify": {"commit_id", "kind", "key", "body", "label", "declassified_by", "proposal", "approval",
                   "approval_sig", "gateway_record_hash", "run_id"},
    "revoke": {"commit_id", "kind", "key", "body", "label", "declassified_by", "intent", "intent_sig",
               "args", "gateway_record_hash", "run_id"},
    # 다중 서명 모임 제안. 이 종류에만 meetup·meetup_sig·approvals를 둔다.
    "meetup": {"commit_id", "kind", "key", "body", "label", "declassified_by", "meetup", "meetup_sig",
               "approvals", "gateway_record_hash", "run_id"},
}


class SharedNode(MeshNode):
    node_id = "shared"

    def __init__(self, topo: Mapping[str, Any], data_dir: Path):
        super().__init__(topo, data_dir)
        self.store_path = self.data_dir / "store.json"
        st = read_json(self.store_path) if self.store_path.exists() else {"entries": {}, "commit_ids": []}
        self.entries: dict[str, dict[str, Any]] = st["entries"]
        self.commit_ids = set(st["commit_ids"])
        # 덮어쓰기·철회 이전 항목. 지우지 않는다. 감사 체인과 함께 이전 해시를 다시 계산할 수 있다.
        self.history: list[dict[str, Any]] = list(st.get("history") or [])
        self.routes = {
            ("POST", "/v1/shared/read"): ("shared.read", self.read),
            ("POST", "/v1/shared/commit"): ("shared.commit", self.commit),
            ("GET", "/v1/audit"): ("audit.read", self.audit_read),
        }

    def _save(self) -> None:
        write_private_json(self.store_path, {
            "entries": self.entries, "commit_ids": sorted(self.commit_ids), "history": self.history,
        })

    def _kind(self, actor: str | None) -> str | None:
        info = self.topo["actors"].get(actor or "")
        return info.get("kind") if info else None

    def read(self, req: Request) -> tuple[int, dict[str, Any]]:
        if self._kind(req.actor) not in ("assistant", "viewer"):
            raise Denied(403, "not_reader")
        keys = req.body.get("keys")
        if keys is None:
            keys = sorted(self.entries)
        if not isinstance(keys, list) or not all(isinstance(k, str) and KEY_RE.match(k) for k in keys):
            raise Denied(400, "bad_request")
        items = [dict(self.entries[k], key=k) for k in keys
                 if k in self.entries and self.entries[k].get("kind") != "revoke"]
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok",
                              key=",".join(keys) or None, content_hash=content_hash(items))
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "entries": items}

    def commit(self, req: Request) -> tuple[int, dict[str, Any]]:
        if req.actor != "gateway":
            raise Denied(403, "not_gateway")
        commit, sig = req.body.get("commit"), req.body.get("sig")
        if not isinstance(commit, dict) or commit.get("kind") not in COMMIT_FIELDS \
                or set(commit) != COMMIT_FIELDS[commit["kind"]]:
            raise Denied(400, "bad_request")
        key, body = commit["key"], commit["body"]
        if not isinstance(key, str) or not KEY_RE.match(key) or not isinstance(body, str) \
                or not isinstance(commit["gateway_record_hash"], str):
            raise Denied(400, "bad_request")
        audit = {"key": key, "content_hash": text_hash(body), "peer_record_hash": commit["gateway_record_hash"]}
        if not verify(self.topo["keys"]["gateway"], commit, sig):
            return self.deny(req, 403, "bad_signature", **audit)
        if commit["run_id"] != self.run_id:
            return self.deny(req, 403, "intent_mismatch", **audit)
        try:
            label = parse_label(commit["label"])
        except ValueError:
            return self.deny(req, 403, "not_team_label", **audit)
        if label.conf is not ConfLevel.L1_TEAM:
            return self.deny(req, 403, "not_team_label", label=label, **audit)
        reason = self._check_inner(commit)
        if reason != "ok":
            return self.deny(req, 403, reason, label=label, **audit)
        if commit["commit_id"] in self.commit_ids:
            return self.deny(req, 409, "replay", label=label, **audit)
        status, reason, entry = self._apply(commit, label)
        if entry is None:
            return self.deny(req, status, reason, label=label, **audit)
        self.commit_ids.add(commit["commit_id"])
        self.entries[key] = entry
        self.history.append({"key": key, "entry": entry})
        self._save()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok", label=label, **audit)
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "key": key}

    def _author_for(self, owner: object) -> dict[str, str] | None:
        """토폴로지의 그 주인 비서 하나와 주인을 author로 만든다."""
        if not isinstance(owner, str):
            return None
        matches = [actor for actor, info in self.topo["actors"].items()
                   if info.get("kind") == "assistant" and info.get("owner") == owner]
        if len(matches) != 1:
            return None
        return {"assistant": matches[0], "owner": owner}

    @staticmethod
    def _entry_owner(entry: Mapping[str, Any] | None) -> str | None:
        if not entry:
            return None
        author = entry.get("author")
        if isinstance(author, dict) and isinstance(author.get("owner"), str):
            return author["owner"]
        return None

    @staticmethod
    def _entry_version(entry: Mapping[str, Any] | None) -> int | None:
        if entry is None:
            return 0
        version = entry.get("version")
        if type(version) is not int or version < 1:
            return None
        return version

    def _next_entry(self, current: Mapping[str, Any] | None, *, body: str, label: dict[str, str], kind: str,
                    declassified_by: str | None, author: Mapping[str, str]) -> dict[str, Any]:
        version = 1 if current is None else current["version"] + 1
        prev_hash = GENESIS_PREV if current is None else content_hash(dict(current))
        return {
            "text": body, "label": label, "kind": kind, "declassified_by": declassified_by,
            "content_hash": text_hash(body),
            "author": {"assistant": author["assistant"], "owner": author["owner"]},
            "version": version, "prev_hash": prev_hash,
        }

    def _apply(self, commit: Mapping[str, Any], label: Any) -> tuple[int, str, dict[str, Any] | None]:
        """(status, reason, entry). entry가 None이면 저장하지 않는다. 감사 체인은 호출자가 남긴다."""
        key = commit["key"]
        current = self.entries.get(key)
        kind = commit["kind"]
        label_dict = label.as_dict()
        if kind == "write":
            if key.startswith(RESERVED_PREFIXES):
                return 403, "reserved_key", None
            owner = commit["intent"]["owner_id"]
            if current is not None and self._entry_owner(current) != owner:
                return 403, "other_owner", None
            version = self._entry_version(current)
            expected = commit["args"].get("expected_version", 0)
            if version is None or type(expected) is not int or expected < 0:
                return 400, "bad_request", None
            if expected != version:
                return 409, "version_conflict", None
            author = self._author_for(owner)
            if author is None:
                return 403, "commit_mismatch", None
            return 200, "ok", self._next_entry(
                current, body=commit["body"], label=label_dict, kind="write",
                declassified_by=None, author=author)
        if kind == "declassify":
            owner = commit["declassified_by"]
            if current is not None and self._entry_owner(current) != owner:
                return 403, "other_owner", None
            if self._entry_version(current) is None:
                return 400, "bad_request", None
            author = self._author_for(owner)
            if author is None:
                return 403, "commit_mismatch", None
            return 200, "ok", self._next_entry(
                current, body=commit["body"], label=label_dict, kind="declassify",
                declassified_by=owner, author=author)
        if kind == "meetup":
            if current is not None:
                return 409, "version_conflict", None
            author = self._author_for(commit["meetup"]["proposer"])
            if author is None:
                return 403, "commit_mismatch", None
            entry = self._next_entry(None, body=commit["body"], label=label_dict, kind="meetup",
                                     declassified_by=None, author=author)
            entry["signed_by"] = list(commit["meetup"]["owners"])
            return 200, "ok", entry
        if kind != "revoke":
            return 400, "bad_request", None
        if current is None:
            return 404, "not_found", None
        if current.get("kind") == "revoke":
            return 403, "revoked", None
        owner = commit["intent"]["owner_id"]
        if self._entry_owner(current) != owner:
            return 403, "not_owner", None
        version = self._entry_version(current)
        expected = commit["args"].get("expected_version")
        if version is None or type(expected) is not int:
            return 400, "bad_request", None
        if expected != version:
            return 409, "version_conflict", None
        if commit["body"] != current["text"] or label_dict != current["label"]:
            return 403, "commit_mismatch", None
        author = current.get("author")
        if not isinstance(author, dict) or not isinstance(author.get("assistant"), str):
            return 403, "commit_mismatch", None
        # 본문은 빼되 이전 항목 해시와 declassified_by·author는 체인에 남긴다.
        return 200, "ok", self._next_entry(
            current, body="", label=label_dict, kind="revoke",
            declassified_by=current.get("declassified_by"), author=author)

    def _check_signed_intent(self, commit: Mapping[str, Any], tool: str) -> str:
        keys = self.topo["keys"]
        intent, args = commit["intent"], commit["args"]
        if not isinstance(intent, dict) or not isinstance(args, dict):
            return "commit_mismatch"
        owner = intent.get("owner_id")
        if owner not in keys["intent"] or not verify(keys["intent"][owner], intent, commit["intent_sig"]):
            return "bad_intent_signature"
        if intent.get("tool") != tool or intent.get("run_id") != self.run_id \
                or intent.get("intent_id") != commit["commit_id"]:
            return "commit_mismatch"
        if intent.get("args_hash") != content_hash(args):
            return "args_hash_mismatch"
        if commit["declassified_by"] is not None:
            return "commit_mismatch"
        return "ok"

    def _check_inner(self, commit: Mapping[str, Any]) -> str:
        keys = self.topo["keys"]
        if commit["kind"] in ("write", "revoke"):
            tool = "mesh.shared.write" if commit["kind"] == "write" else REVOKE_TOOL
            reason = self._check_signed_intent(commit, tool)
            if reason != "ok":
                return reason
            args = commit["args"]
            if commit["kind"] == "write":
                if set(args) - {"expected_version"} != {"key", "text"} \
                        or args.get("key") != commit["key"] or args.get("text") != commit["body"]:
                    return "args_hash_mismatch"
                expected = args.get("expected_version", 0)
                if type(expected) is not int or expected < 0:
                    return "commit_mismatch"
                return "ok"
            if set(args) != {"key", "expected_version"} or args.get("key") != commit["key"]:
                return "args_hash_mismatch"
            if type(args.get("expected_version")) is not int or args["expected_version"] < 0:
                return "commit_mismatch"
            return "ok"
        if commit["kind"] == "meetup":
            return self._check_meetup(commit)
        proposal_in = commit.get("proposal")
        blocked = meetup_declassify_reason(
            proposal_in.get("rule_id") if isinstance(proposal_in, Mapping) else None,
            commit.get("key"))
        if blocked:
            return blocked
        try:
            proposal = check_proposal(commit["proposal"])
        except ValueError as exc:
            return str(exc)
        owner = proposal["owner"]
        if owner not in keys["approval"] or commit["approval"] != approval_payload(proposal):
            return "approval_mismatch"
        if not verify(keys["approval"][owner], commit["approval"], commit["approval_sig"]):
            return "bad_approval_signature"
        if commit["declassified_by"] != owner or commit["body"] != proposal["output_text"] \
                or commit["key"] != rule_key(proposal["rule_id"], proposal["slot"]) or commit["commit_id"] != proposal["proposal_hash"]:
            return "commit_mismatch"
        return "ok"

    def _check_meetup(self, commit: Mapping[str, Any]) -> str:
        """게이트웨이가 본 검사를 다시 한다. 관련 주인 전원의 승인 서명이 있어야 한다."""
        keys = self.topo["keys"]
        try:
            intent = check_meetup_intent(commit["meetup"], keys["approval"])
        except ValueError as exc:
            return "commit_mismatch" if str(exc) == "bad_request" else str(exc)
        proposer = intent["proposer"]
        if proposer not in keys["intent"] or not verify(keys["intent"][proposer], intent, commit["meetup_sig"]):
            return "bad_intent_signature"
        if intent["tool"] != MEETUP_TOOL or intent["run_id"] != self.run_id:
            return "commit_mismatch"
        reason = check_meetup_approvals(intent, commit["approvals"], keys["approval"])
        if reason != "ok":
            return reason
        if commit["declassified_by"] is not None or commit["body"] != intent["output_text"] \
                or commit["key"] != rule_key(intent["rule_id"], intent["slot"]) \
                or commit["commit_id"] != meetup_hash(intent):
            return "commit_mismatch"
        return "ok"

    def audit_read(self, req: Request) -> tuple[int, dict[str, Any]]:
        if self._kind(req.actor) not in ("assistant", "viewer"):
            raise Denied(403, "not_reader")
        records = self.audit.records()
        h = self.audit.append(op=req.op, actor=req.actor, decision="allow", reason_code="ok")
        return 200, {"decision": "allow", "reason_code": "ok", "record_hash": h, "node": self.node_id,
                     "records": records}
