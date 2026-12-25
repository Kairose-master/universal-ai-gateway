"""비서 CLI. python -m mesh.assistant --bundle DIR/machine-A <동작> ...

동작: private-write, private-read, shared-read, shared-write, declass-request, declass-commit,
meetup-intent, meetup-propose, message-send, message-inbox, message-ack, message-outbox, raw.
결과는 JSON 한 줄(stdout). 토큰·키·서명값은 출력하지 않는다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .certissue import bundle_cafile
from .common import call, content_hash, load_bundle, read_json, sign, verify, write_private_json
from .meetup import meetup_hash, meetup_intent

SHOW = ("decision", "reason_code", "record_hash", "key", "label", "taint", "declassified_by", "text", "signed_by")


def _summary(status: int, resp: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"http": status}
    out.update({k: resp[k] for k in SHOW if k in resp})
    return out


def _request(topo: dict, node: str, method: str, path: str, body: Any, token: str | None,
             raw: bytes | None = None, cafile: str | None = None) -> tuple[int, dict[str, Any]]:
    try:
        return call(topo, node, method, path, body, token, raw=raw, cafile=cafile)
    except OSError:
        return 0, {"decision": "deny", "reason_code": "unreachable"}


def shared_write_request(me: dict, run_id: str, intent_id: str, args: dict) -> dict:
    intent = {"intent_id": intent_id, "owner_id": me["owner"], "tool": "mesh.shared.write",
              "args_hash": content_hash(args), "run_id": run_id}
    return {"intent": intent, "intent_sig": sign(me["intent_key"], intent), "args": args}


def intent_request(me: dict, run_id: str, intent_id: str, tool: str, args: dict) -> dict:
    """주인 Intent 키로 서명한 {intent, intent_sig, args} 본문."""
    intent = {"intent_id": intent_id, "owner_id": me["owner"], "tool": tool,
              "args_hash": content_hash(args), "run_id": run_id}
    return {"intent": intent, "intent_sig": sign(me["intent_key"], intent), "args": args}


def message_send_request(me: dict, run_id: str, intent_id: str, to: str, thread: str, text: str) -> dict:
    return intent_request(me, run_id, intent_id, "mesh.message.send", {"to": to, "text": text, "thread": thread})


def message_ack_request(me: dict, run_id: str, intent_id: str, msg_id: str) -> dict:
    return intent_request(me, run_id, intent_id, "mesh.message.ack", {"msg_id": msg_id})


INBOX_FIELDS = ("msg_id", "seq", "from", "thread", "text", "label", "acked")
OUTBOX_FIELDS = ("msg_id", "seq", "to", "thread", "acked", "ack_record_hash", "send_record_hash")


def message_sig_ok(topo: dict, item: Any) -> bool:
    """받은 메시지의 Intent 서명을 보낸 비서 주인의 공개키로 확인하고, args_hash를 args로 다시 계산한다."""
    if not isinstance(item, dict):
        return False
    intent, args = item.get("intent"), item.get("args")
    if not isinstance(intent, dict) or not isinstance(args, dict):
        return False
    sender = topo.get("actors", {}).get(item.get("from"))
    owner = sender.get("owner") if isinstance(sender, dict) else None
    if owner is None or intent.get("owner_id") != owner or intent.get("tool") != "mesh.message.send":
        return False
    pub = topo.get("keys", {}).get("intent", {}).get(owner)
    return bool(verify(pub, intent, item.get("intent_sig")) and intent.get("args_hash") == content_hash(args)
                and intent.get("intent_id") == item.get("msg_id") and args.get("text") == item.get("text")
                and args.get("thread") == item.get("thread"))


def inbox_summary(topo: dict, messages: Any) -> list[dict[str, Any]]:
    """받은편지함 항목 요약. intent_sig 값은 빼고 sig_ok만 싣는다."""
    if not isinstance(messages, list):
        return []
    out = []
    for item in messages:
        if not isinstance(item, dict):
            continue
        row = {k: item[k] for k in INBOX_FIELDS if k in item}
        row["sig_ok"] = message_sig_ok(topo, item)
        out.append(row)
    return out


def outbox_summary(messages: Any) -> list[dict[str, Any]]:
    if not isinstance(messages, list):
        return []
    return [{k: item[k] for k in OUTBOX_FIELDS if k in item} for item in messages if isinstance(item, dict)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.assistant")
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--tls-ca")
    sub = ap.add_subparsers(dest="action", required=True)
    p = sub.add_parser("private-write")
    p.add_argument("--key")
    p.add_argument("--body-json")
    p.add_argument("--items-file", help="[{key, body}, ...] JSON 파일")
    p = sub.add_parser("private-read")
    p.add_argument("--keys", nargs="*")
    p.add_argument("--node", help="기본: 자기 개인 노드")
    p = sub.add_parser("shared-read")
    p.add_argument("--keys", nargs="*")
    p = sub.add_parser("shared-write")
    p.add_argument("--key", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--text-file")
    p.add_argument("--intent-id", required=True)
    p.add_argument("--expected-version", type=int, default=None,
                   help="이미 있는 항목을 덮어쓸 때 현재 version. 없으면 0(새 키).")
    p.add_argument("--save-request", help="서명된 요청을 0600 파일로 남긴다(재전송 시험용)")
    p = sub.add_parser("declass-request")
    p.add_argument("--slot", required=True, help="규칙의 슬롯(slot-availability.v1: tue-pm 등, meeting-reply.v1: tue-1500)")
    p.add_argument("--rule", default="slot-availability.v1", help="slot-availability.v1(기본) 또는 meeting-reply.v1")
    p.add_argument("--out", help="제안 JSON 파일")
    p = sub.add_parser("declass-commit")
    p.add_argument("--approval", required=True, help="owner_cli sign-declass 결과 파일")
    p = sub.add_parser("meetup-intent", help="모임 제안 Intent를 만들고 주인 Intent 키로 서명한다")
    p.add_argument("--slot", required=True, help="meetup-propose.v1 슬롯(sat-1500, sun-1400)")
    p.add_argument("--owners", nargs="+", required=True, help="관련 주인 집합(자기 주인 포함)")
    p.add_argument("--intent-id", required=True)
    p.add_argument("--out", required=True, help="서명된 Intent 파일(0600)")
    p = sub.add_parser("meetup-propose", help="주인 승인 파일을 모아 게이트웨이에 모임 제안을 보낸다")
    p.add_argument("--intent", required=True, help="meetup-intent 결과 파일")
    p.add_argument("--approvals", nargs="*", default=[], help="owner_cli sign-meetup 결과 파일들")
    p = sub.add_parser("message-send", help="다른 비서에게 서명된 메시지를 보낸다")
    p.add_argument("--to", required=True, help="받는 비서 행위자(assistant-B 등)")
    p.add_argument("--thread", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--text-file")
    p.add_argument("--intent-id", required=True)
    p.add_argument("--save-request", help="서명된 요청을 0600 파일로 남긴다(재전송 시험용)")
    p = sub.add_parser("message-inbox", help="받은 메시지를 읽는다. 읽으면 주인 taint에 메시지 라벨이 더해진다")
    p.add_argument("--after-seq", type=int, default=None)
    p = sub.add_parser("message-ack", help="받은 메시지의 수신을 확인한다")
    p.add_argument("--msg-id", required=True)
    p.add_argument("--intent-id", required=True)
    sub.add_parser("message-outbox", help="보낸 메시지와 수신 확인 여부를 본다")
    p = sub.add_parser("raw", help="임의 요청(거부 경로 시험용)")
    p.add_argument("--node", required=True)
    p.add_argument("--method", default="POST")
    p.add_argument("--path", required=True)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--body-json")
    g.add_argument("--body-file")
    p.add_argument("--no-token", action="store_true")
    args = ap.parse_args(argv)

    topo, secrets = load_bundle(Path(args.bundle))
    me = secrets["assistant"]
    token, actor, owner = me["token"], me["actor"], me["owner"]
    own_node = next(n for n, i in topo["nodes"].items() if i["kind"] == "private" and i.get("owner") == owner)
    ca = args.tls_ca or bundle_cafile(Path(args.bundle), topo)
    result: dict[str, Any] = {"action": args.action, "actor": actor}

    if args.action == "private-write":
        items = read_json(Path(args.items_file)) if args.items_file else [
            {"key": args.key, "body": json.loads(args.body_json)}]
        result["node"] = own_node
        result["results"] = []
        for item in items:
            status, resp = _request(topo, own_node, "POST", "/v1/private/write", item, token, cafile=ca)
            result["results"].append(_summary(status, resp))
        decisions = {r.get("decision") for r in result["results"]}
        result["decision"] = "allow" if decisions == {"allow"} else "deny"
        result["reason_code"] = "ok" if decisions == {"allow"} else next(
            r.get("reason_code") for r in result["results"] if r.get("decision") != "allow")
        result["http"] = [r["http"] for r in result["results"]]
        result["record_hash"] = result["results"][-1].get("record_hash")
    elif args.action == "private-read":
        node = args.node or own_node
        body = {"keys": args.keys} if args.keys is not None else {}
        status, resp = _request(topo, node, "POST", "/v1/private/read", body, token, cafile=ca)
        result.update(node=node, **_summary(status, resp))
        if status == 200:
            result["entries"] = resp.get("entries", [])
    elif args.action == "shared-read":
        body = {"keys": args.keys} if args.keys is not None else {}
        status, resp = _request(topo, "shared", "POST", "/v1/shared/read", body, token, cafile=ca)
        result.update(node="shared", **_summary(status, resp))
        if status == 200:
            result["entries"] = [{k: e.get(k) for k in ("key", "text", "label", "declassified_by", "content_hash")}
                                 for e in resp.get("entries", [])]
    elif args.action == "shared-write":
        text = Path(args.text_file).read_text("utf-8") if args.text_file else args.text
        call_args = {"key": args.key, "text": text}
        if args.expected_version is not None:
            if args.expected_version < 0:
                result.update(decision="deny", reason_code="bad_request", http=0)
                sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
                return 0
            call_args["expected_version"] = args.expected_version
        req = shared_write_request(me, topo["run_id"], args.intent_id, call_args)
        if args.save_request:
            write_private_json(Path(args.save_request), req)
        status, resp = _request(topo, "gateway", "POST", "/v1/memory/write", req, token, cafile=ca)
        result.update(node="gateway", intent_id=args.intent_id, **_summary(status, resp))
    elif args.action == "declass-request":
        body = {"rule_id": args.rule, "slot": args.slot}
        status, resp = _request(topo, own_node, "POST", "/v1/private/declassify/request", body, token, cafile=ca)
        result.update(node=own_node, **_summary(status, resp))
        if isinstance(resp.get("proposal"), dict):
            result["proposal"] = resp["proposal"]
            if args.out:
                write_private_json(Path(args.out), {"proposal": resp["proposal"]})
    elif args.action == "declass-commit":
        doc = read_json(Path(args.approval))
        body = {k: doc.get(k) for k in ("proposal_hash", "approval", "approval_sig")}
        status, resp = _request(topo, own_node, "POST", "/v1/private/declassify/commit", body, token, cafile=ca)
        result.update(node=own_node, **_summary(status, resp))
    elif args.action == "meetup-intent":
        try:
            intent = meetup_intent(intent_id=args.intent_id, proposer=owner, owners=args.owners,
                                   slot=args.slot, run_id=topo["run_id"])
        except ValueError as exc:
            result.update(decision="deny", reason_code=str(exc), http=0)
        else:
            write_private_json(Path(args.out), {"intent": intent, "intent_sig": sign(me["intent_key"], intent)})
            result.update(decision="pending", reason_code="pending_owner_signatures", http=0,
                          intent_hash=meetup_hash(intent), owners=intent["owners"], slot=intent["slot"],
                          text=intent["output_text"])
    elif args.action == "meetup-propose":
        doc = read_json(Path(args.intent))
        approvals: dict[str, Any] = {}
        for path in args.approvals:
            signed = read_json(Path(path))
            if signed.get("intent_hash") == meetup_hash(doc["intent"]):
                approvals[signed["owner"]] = signed["approval_sig"]
        body = {"intent": doc["intent"], "intent_sig": doc["intent_sig"], "approvals": approvals}
        status, resp = _request(topo, "gateway", "POST", "/v1/meetup/propose", body, token, cafile=ca)
        result.update(node="gateway", intent_id=doc["intent"]["intent_id"], approvals=sorted(approvals),
                      **_summary(status, resp))
    elif args.action == "message-send":
        text = Path(args.text_file).read_text("utf-8") if args.text_file else args.text
        req = message_send_request(me, topo["run_id"], args.intent_id, args.to, args.thread, text)
        if args.save_request:
            write_private_json(Path(args.save_request), req)
        status, resp = _request(topo, "gateway", "POST", "/v1/message/send", req, token, cafile=ca)
        result.update(node="gateway", intent_id=args.intent_id, to=args.to, **_summary(status, resp))
        result.update({k: resp[k] for k in ("msg_id", "seq") if k in resp})
    elif args.action == "message-inbox":
        body = {} if args.after_seq is None else {"after_seq": args.after_seq}
        status, resp = _request(topo, "gateway", "POST", "/v1/message/inbox", body, token, cafile=ca)
        result.update(node="gateway", **_summary(status, resp))
        if status == 200:
            result["messages"] = inbox_summary(topo, resp.get("messages"))
    elif args.action == "message-ack":
        req = message_ack_request(me, topo["run_id"], args.intent_id, args.msg_id)
        status, resp = _request(topo, "gateway", "POST", "/v1/message/ack", req, token, cafile=ca)
        result.update(node="gateway", intent_id=args.intent_id, **_summary(status, resp))
        result.update({k: resp[k] for k in ("msg_id", "acked", "ack_record_hash") if k in resp})
    elif args.action == "message-outbox":
        status, resp = _request(topo, "gateway", "POST", "/v1/message/outbox", {}, token, cafile=ca)
        result.update(node="gateway", **_summary(status, resp))
        if status == 200:
            result["messages"] = outbox_summary(resp.get("messages"))
    elif args.action == "raw":
        raw = None
        if args.body_file:
            raw = Path(args.body_file).read_bytes()
        elif args.body_json is not None:
            raw = args.body_json.encode("utf-8")
        status, resp = _request(topo, args.node, args.method, args.path, None,
                                None if args.no_token else token, raw=raw, cafile=ca)
        result.update(node=args.node, path=args.path, with_token=not args.no_token, **_summary(status, resp))
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
