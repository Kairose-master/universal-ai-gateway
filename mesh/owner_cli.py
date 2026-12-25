"""주인 CLI에서 제안에 서명하고 개인 노드의 감사 기록을 조회한다.

python -m mesh.owner_cli sign-declass --bundle DIR/owner-A --proposal FILE [--out FILE] [--rule R] [--slot S]
python -m mesh.owner_cli sign-meetup --bundle DIR/owner-A --intent FILE --out FILE
python -m mesh.owner_cli history --bundle DIR/owner-A [--limit N] [--kind KIND] [--json]
--rule·--slot을 주면 제안의 규칙·슬롯이 그 값과 같을 때만 서명한다(기본: 검사 안 함).
sign-meetup은 관련 주인 집합에 자기가 있는 모임 제안 Intent에만 서명한다.
승인 키는 owner-<X> 묶음에만 있다. 서명은 --out 파일(0600)에 쓰고 stdout에는 싣지 않는다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .common import (
    approval_payload, check_proposal, load_bundle, load_records, read_json, sign, write_private_json,
)
from .meetup import check_meetup_intent, meetup_approval_payload, meetup_hash


_HISTORY_KINDS = ("audit.read", "declassify.commit", "declassify.request", "private.read", "private.write", "unknown")
_HISTORY_DECISIONS = {"allow": "허용", "deny": "거부", "pending": "처리 중"}
_HISTORY_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                                r"(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})?")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.owner_cli", exit_on_error=False)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("sign-declass")
    p.add_argument("--bundle", required=True)
    p.add_argument("--proposal", required=True, help="declass-request 결과 JSON(proposal 필드 포함)")
    p.add_argument("--out", help="승인 파일 경로(기본: 제안 파일 옆 approval.json)")
    p.add_argument("--rule", help="서명할 규칙 id(예: meeting-reply.v1). 다르면 서명하지 않는다")
    p.add_argument("--slot", help="서명할 슬롯(예: tue-1500). 다르면 서명하지 않는다")
    m = sub.add_parser("sign-meetup")
    m.add_argument("--bundle", required=True)
    m.add_argument("--intent", required=True, help="assistant meetup-intent 결과 파일")
    m.add_argument("--out", required=True)
    history = sub.add_parser("history", help="개인 노드의 최근 감사 기록을 조회한다")
    history.add_argument("--bundle", required=True, help="주인 묶음 디렉터리")
    history.add_argument("--limit", default="20", help="최근 기록 수 (기본 20, 0은 전체)")
    history.add_argument("--kind", help="조회할 기록 종류")
    history.add_argument("--json", action="store_true", help="JSON 배열로 출력한다")
    try:
        args = ap.parse_args(argv)
    except argparse.ArgumentError as exc:
        if exc.argument_name == "cmd":
            print("알 수 없는 하위 명령이다. sign-declass 또는 sign-meetup을 지정한다.", file=sys.stderr)
            return 2
        ap.error(str(exc))
    if args.cmd is None:
        print("하위 명령이 빠졌다. sign-declass 또는 sign-meetup을 지정한다.", file=sys.stderr)
        return 2
    bundle = Path(args.bundle)
    if not bundle.is_dir():
        print("주인 묶음 디렉터리를 찾을 수 없다. --bundle에 생성된 owner-A 같은 주인 묶음 디렉터리를 지정한다.",
              file=sys.stderr)
        return 1
    topo, secrets = load_bundle(bundle)
    owner_sec = secrets.get("owner")
    if not owner_sec:
        error = {"ok": False, "reason_code": "no_approval_key"}
        if not (bundle / "secrets.json").exists():
            error["message"] = ("주인 묶음에 토큰 표 secrets.json이 없다. "
                                "묶음을 다시 생성하고 --bundle에 완성된 주인 묶음을 지정한다.")
        print(json.dumps(error, ensure_ascii=False))
        return 2
    if args.cmd == "history":
        return _history(args, bundle, topo, owner_sec["owner"])
    if args.cmd == "sign-meetup":
        return _sign_meetup(args, topo, owner_sec)
    doc = read_json(Path(args.proposal))
    proposal = doc.get("proposal", doc) if isinstance(doc, dict) else None
    try:
        proposal = check_proposal(proposal)
    except ValueError as exc:
        print(json.dumps({"ok": False, "reason_code": str(exc)}))
        return 2
    if proposal["owner"] != owner_sec["owner"]:
        print(json.dumps({"ok": False, "reason_code": "not_owner"}))
        return 2
    if (args.rule is not None and proposal["rule_id"] != args.rule) or \
            (args.slot is not None and proposal["slot"] != args.slot):
        print(json.dumps({"ok": False, "reason_code": "proposal_mismatch"}))
        return 2
    payload = approval_payload(proposal)
    out = Path(args.out) if args.out else Path(args.proposal).with_name("approval.json")
    write_private_json(out, {"proposal_hash": proposal["proposal_hash"], "approval": payload,
                             "approval_sig": sign(owner_sec["approval_key"], payload)})
    print(json.dumps({"ok": True, "owner": proposal["owner"], "proposal_hash": proposal["proposal_hash"],
                      "rule_id": proposal["rule_id"], "slot": proposal["slot"], "output_text": proposal["output_text"],
                      "out": str(out)}, ensure_ascii=False))
    return 0


def _history(args: argparse.Namespace, bundle: Path, topo: dict, owner: str) -> int:
    if args.kind is not None and args.kind not in _HISTORY_KINDS:
        kinds = ", ".join(_HISTORY_KINDS)
        print(f"알 수 없는 기록 종류다. 알려진 종류 중 하나를 지정한다 ({kinds}).", file=sys.stderr)
        return 2
    try:
        limit = int(args.limit)
        if limit < 0:
            raise ValueError
    except ValueError:
        print("기록 한도가 올바르지 않다. --limit에 0 이상의 정수를 지정한다.", file=sys.stderr)
        return 2

    try:
        (node_id, machine), = (
            (name, info["bundle"]) for name, info in topo["nodes"].items()
            if info["kind"] == "private" and info["owner"] == owner
        )
        records = load_records(bundle.parent / machine / node_id / "audit.jsonl")
        for seq, record in enumerate(records):
            if (type(record["seq"]) is not int or record["seq"] != seq or
                    record["node"] != node_id or record["run_id"] != topo["run_id"]):
                raise ValueError
            if record["op"] not in _HISTORY_KINDS or record["decision"] not in _HISTORY_DECISIONS:
                raise ValueError
    except FileNotFoundError:
        print("개인 노드의 감사 기록 파일이 없다. 노드가 활동을 기록한 뒤 다시 조회한다.", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        print("개인 노드의 감사 기록을 읽을 수 없다. 노드 묶음과 감사 기록 파일을 확인한다.", file=sys.stderr)
        return 1
    if not records:
        print("개인 노드의 감사 기록이 비어 있다. 노드에 활동이 기록된 뒤 다시 조회한다.", file=sys.stderr)
        return 1

    selected = [record for record in records if args.kind is None or record["op"] == args.kind]
    rows = []
    for record in selected[-limit:] if limit else selected:
        summary = _HISTORY_DECISIONS[record["decision"]]
        timestamp = record.get("timestamp")
        if isinstance(timestamp, str) and _HISTORY_TIMESTAMP.fullmatch(timestamp):
            summary = f"{timestamp} {summary}"
        rows.append({"seq": record["seq"], "kind": record["op"], "summary": summary})
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print("번호\t종류\t요약")
        for row in rows:
            print(f"{row['seq']}\t{row['kind']}\t{row['summary']}")
    return 0


def _sign_meetup(args: argparse.Namespace, topo: dict, owner_sec: dict) -> int:
    doc = read_json(Path(args.intent))
    try:
        intent = check_meetup_intent(doc.get("intent") if isinstance(doc, dict) else None, topo["keys"]["approval"])
    except ValueError as exc:
        print(json.dumps({"ok": False, "reason_code": str(exc)}))
        return 2
    me = owner_sec["owner"]
    if me not in intent["owners"]:
        print(json.dumps({"ok": False, "reason_code": "not_owner"}))
        return 2
    payload = meetup_approval_payload(intent, me)
    write_private_json(Path(args.out), {"owner": me, "intent_hash": meetup_hash(intent), "approval": payload,
                                        "approval_sig": sign(owner_sec["approval_key"], payload)})
    print(json.dumps({"ok": True, "owner": me, "intent_hash": meetup_hash(intent), "slot": intent["slot"],
                      "output_text": intent["output_text"], "out": str(args.out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
