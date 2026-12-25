"""오너 쪽 서명 도구(라이브러리 + CLI). 게이트웨이 런타임은 이 모듈을 불러오지 않는다.

오너는 게이트웨이가 돌려준 값을 믿지 않고 IR 바이트에서 다시 계산한 값만 서명한다.
- 계획 적재: `review_plan` → `sign_plan` → (오너들의 결과를 모아) `build_load_args` → gw.plan.load
- T2 승인: gw.* 결과의 "pending" 블록과 오너 비서가 보낸 호출(`call`)로 행동 해시를 다시 계산해
  같을 때만 `sign_t2`가 승인 레코드를 만든다.
- T2 승인 HTML과 CLI는 같은 pending 블록의 금액과 action_hash를 사용하며, CLI는 두 값이 호출 및 IR과 일치할 때 서명한다.

개인키 파일 형식: {"owner_id", "algorithm": "Ed25519", "public_key_hex", "private_key_hex"}, 권한 0600.

CLI:
  owner_approve.py plan --prepare P.json --ir IR.json (--key K.json | --socket PATH) [--ttl 600] [--yes] [--html OUT.html] --out OWNER.json
  owner_approve.py merge --ir IR.json OWNER1.json OWNER2.json ... --out LOAD_ARGS.json
  owner_approve.py t2 --pending PENDING.json --ir IR.json --call CALL.json (--key K.json | --socket PATH) [--yes] --out APPROVAL.json
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import stat
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gateway import policy  # noqa: E402
from gateway.approval import approval_id, args_hash  # noqa: E402
from gateway.enforce import REF_KEYS, REFS_KEYS  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.live import (  # noqa: E402
    ENDORSE_AMOUNT_MAX, ENVELOPE_DOMAIN, ENVELOPE_KEYS, ENVELOPE_MAX_LIFETIME_S,
)
from gateway.live_plan import (  # noqa: E402
    IR_MAX_DEPTH, JSON_SAFE_INTEGER_MAX, _chain, check_json_depth, execution_steps, load_live_ir, validate_live_ir,
)
from gateway.plan_ir import PlanIR  # noqa: E402
from gateway.crypto import hash_json  # noqa: E402
from gateway.plan_summary import EXTERNAL_READ_TOOLS, external_details, summarize, task_line  # noqa: E402
from gateway.types import ReasonCode  # noqa: E402

DEFAULT_TTL = 600
OWNER_PREFIX = "owner-"
PENDING_KEYS = ("action_hash", "tool", "transition_id", "resource_owner", "scenario_id", "run_id", "ir_hash",
                "constants")
# 승인 확인 화면에 따로 보여 주는 상수.
SHOWN_CONSTANTS = ("amount", "currency", "payee", "recipient")


# ---- 키 ----------------------------------------------------------------------------
def load_key(path: str | os.PathLike[str]) -> tuple[str, Ed25519PrivateKey]:
    """개인키 파일을 읽는다. 그룹·기타 사용자가 접근할 수 있는 파일과 공개키가 맞지 않는 파일은 거부한다."""
    path = Path(path)
    mode = path.stat().st_mode
    if stat.S_IMODE(mode) & 0o077:
        raise ValueError(f"key file {path} must not be accessible by group/other (chmod 600)")
    data = _read_json(path)
    if not isinstance(data, Mapping):
        raise ValueError(f"key file {path}: not an object")
    owner_id = data.get("owner_id")
    if not isinstance(owner_id, str) or not owner_id.startswith(OWNER_PREFIX) or owner_id == OWNER_PREFIX:
        raise ValueError(f"key file {path}: owner_id must look like 'owner-X'")
    if data.get("algorithm") != "Ed25519":
        raise ValueError(f"key file {path}: algorithm must be Ed25519")
    try:
        key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["private_key_hex"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"key file {path}: bad private_key_hex") from exc
    if key.public_key().public_bytes_raw().hex() != data.get("public_key_hex"):
        raise ValueError(f"key file {path}: public_key_hex does not match the private key")
    return owner_id, key


def _public_hex(key: Ed25519PrivateKey) -> str:
    return key.public_key().public_bytes_raw().hex()


def _lane_of(owner_id: str) -> str:
    if not owner_id.startswith(OWNER_PREFIX) or owner_id == OWNER_PREFIX:
        raise ValueError(f"owner_id {owner_id!r} must look like 'owner-X'")
    return owner_id[len(OWNER_PREFIX):]


# ---- 계획 적재 ------------------------------------------------------------------------
def _local_plan(ir: Mapping[str, Any]):
    plan = load_live_ir(dict(ir))
    reason = validate_live_ir(plan.raw)
    if reason is not ReasonCode.OK:
        raise ValueError(f"IR fails the LIVE validator locally: {reason.value}")
    return plan


def review_plan(prepare: Mapping[str, Any], ir: Mapping[str, Any]) -> dict[str, Any]:
    """gw.plan.prepare 결과를 IR에서 다시 계산한 값과 대조한다. 하나라도 다르면 ValueError.

    반환값은 로컬에서 계산한 요약이다(오너가 보는 내용).
    """
    if not isinstance(prepare, Mapping):
        raise ValueError("prepare output must be an object")
    if prepare.get("reason_code") != ReasonCode.OK.value:
        raise ValueError(f"prepare reason_code is {prepare.get('reason_code')!r}, not 'ok'")
    plan = _local_plan(ir)
    local_summary = summarize(plan.raw)
    local_summary_hash = hash_json(local_summary)
    if prepare.get("ir_hash") != plan.ir_hash:
        raise ValueError("prepare ir_hash differs from the IR")
    if prepare.get("summary_hash") != local_summary_hash:
        raise ValueError("prepare summary_hash differs from the IR")
    if prepare.get("summary") != local_summary:
        raise ValueError("prepare summary differs from the IR")
    template = prepare.get("envelope_template")
    if not isinstance(template, Mapping) or set(template) != ENVELOPE_KEYS:
        raise ValueError("prepare envelope_template is missing or has the wrong key set")
    if template.get("ir_hash") != plan.ir_hash:
        raise ValueError("envelope_template ir_hash differs from the IR")
    if template.get("summary_hash") != local_summary_hash:
        raise ValueError("envelope_template summary_hash differs from the IR")
    if template.get("domain") != ENVELOPE_DOMAIN:
        raise ValueError("envelope_template domain is not the plan-load domain")
    if any(template.get(k) is not None for k in ("nonce", "not_after", "owner_id", "lane")):
        raise ValueError("envelope_template must leave nonce/not_after/owner_id/lane empty")
    for key in ("scenario_id", "core_commit", "run_id"):
        if not isinstance(template.get(key), str) or not template[key]:
            raise ValueError(f"envelope_template {key} must be a non-empty string")
    if list(prepare.get("owner_lanes") or []) != list(plan.owner_lanes):
        raise ValueError("prepare owner_lanes differ from the IR roles")
    return local_summary


def sign_plan(prepare: Mapping[str, Any], ir: Mapping[str, Any], key_path: str | os.PathLike[str], *,
              nonce: str | None = None, ttl: int = DEFAULT_TTL, now: int | None = None) -> dict[str, Any]:
    """검토를 통과한 계획에 이 오너 레인의 코어 서명과 봉투 서명을 만든다."""
    review_plan(prepare, ir)
    owner_id, key = load_key(key_path)
    lane = _lane_of(owner_id)
    if lane not in prepare["owner_lanes"]:
        raise ValueError(f"lane {lane} is not an owner lane of this plan {prepare['owner_lanes']}")
    if type(ttl) is not int or not 1 <= ttl <= ENVELOPE_MAX_LIFETIME_S:
        raise ValueError(f"ttl must be an integer from 1 to {ENVELOPE_MAX_LIFETIME_S} seconds")
    public = _public_hex(key)
    ir_hash = prepare["ir_hash"]
    envelope = dict(prepare["envelope_template"])
    envelope.update({
        "nonce": nonce if nonce is not None else secrets.token_hex(16),
        "not_after": int(time.time() if now is None else now) + ttl,
        "owner_id": owner_id,
        "lane": lane,
    })
    return {
        "lane": lane,
        "core_signature": {"lane": lane, "owner_id": owner_id, "public_key_hex": public,
                           "signature_hex": key.sign(ir_hash.encode()).hex()},
        "envelope": envelope,
        "envelope_signature": {"owner_id": owner_id, "public_key_hex": public,
                               "signature_hex": key.sign(dumps(envelope)).hex()},
    }


def build_load_args(ir: Mapping[str, Any], outputs: list[Mapping[str, Any]]) -> dict[str, Any]:
    """오너별 sign_plan 결과를 gw.plan.load 인자 하나로 묶는다(레인 순)."""
    ir_hash = load_live_ir(dict(ir)).ir_hash
    by_lane: dict[str, Mapping[str, Any]] = {}
    for out in outputs:
        lane = out.get("lane")
        if not isinstance(lane, str) or lane in by_lane:
            raise ValueError(f"missing or duplicate lane {lane!r}")
        if out["envelope"].get("ir_hash") != ir_hash:
            raise ValueError(f"lane {lane}: envelope ir_hash differs from the IR")
        by_lane[lane] = out
    ordered = [by_lane[lane] for lane in sorted(by_lane)]
    return {
        "ir": dict(ir),
        "signatures": {"algorithm": "Ed25519", "ir_hash": ir_hash,
                       "signatures": [dict(o["core_signature"]) for o in ordered]},
        "envelopes": [{"envelope": dict(o["envelope"]), "envelope_signature": dict(o["envelope_signature"])}
                      for o in ordered],
    }


# ---- T2 승인 -------------------------------------------------------------------------
def _is_var(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {"var"}


def _review_endorsement(plan: PlanIR, node: Mapping[str, Any], constants: Mapping[str, Any],
                        pending: Mapping[str, Any]) -> list[str]:
    bindings = {name: arg["var"] for name, arg in node.get("args", {}).items() if _is_var(arg)}
    sources = {}
    if bindings:
        for node_id in _chain(plan.raw):
            if node_id == node["id"]:
                break
            producer = plan.nodes[node_id]
            if producer.get("tool") in EXTERNAL_READ_TOOLS:
                sources[producer.get("result", {}).get("variable")] = node_id
    expected = []
    lines = []
    endorsements = pending.get("endorse", [])
    if not isinstance(endorsements, list) or len(endorsements) != len(bindings):
        raise ValueError("pending endorsement differs from the IR bindings")
    for (arg, var), shown in zip(sorted(bindings.items()), endorsements, strict=True):
        if var not in sources:
            raise ValueError(f"variable argument {arg} has no earlier external source")
        source = sources[var]
        value = constants[arg]
        if not isinstance(shown, Mapping):
            raise ValueError("pending endorsement must be an object")
        currency = shown.get("source_currency")
        if not isinstance(currency, str) or currency != constants.get("currency"):
            raise ValueError("pending endorsement requires a source currency matching the payment currency")
        expected.append({"arg": arg, "var": var, "value": value, "source_currency": currency,
                         "source": f"{source}:EXTERNAL/LOW"})
        lines.append(f"외부 값 승인: {arg}={value} ({source}에서 읽은 EXTERNAL/LOW 값, 출처 통화 {currency})")
    if dumps(endorsements) != dumps(expected):
        raise ValueError("pending endorsement differs from the IR bindings and resolved constants")
    return lines


def review_t2(pending: Mapping[str, Any], ir: Mapping[str, Any], *, call: Mapping[str, Any]) -> dict[str, Any]:
    """pending 블록의 행동 해시를 IR과 호출에서 다시 계산해 대조한다. 다르면 ValueError.

    IR 상수와 pending의 변수 값을 호출 인자와 대조한 뒤 행동 해시를 계산한다.
    """
    if not isinstance(pending, Mapping) or any(k not in pending for k in PENDING_KEYS):
        raise ValueError(f"pending block must carry {PENDING_KEYS}")
    if not isinstance(call, Mapping):
        raise ValueError("call must be an object")
    plan = load_live_ir(dict(ir))
    if pending["ir_hash"] != plan.ir_hash:
        raise ValueError("pending ir_hash differs from the IR")
    tool, transition_id, idem = call.get("tool"), call.get("transition_id"), call.get("idempotency_key")
    args = call.get("args") or {}
    if not isinstance(tool, str) or not isinstance(transition_id, str):
        raise ValueError("call.tool and call.transition_id must be strings")
    if not isinstance(idem, str):
        raise ValueError("call.idempotency_key must be a string (the gateway derives an unrepeatable key otherwise)")
    if not isinstance(args, Mapping):
        raise ValueError("call.args must be an object")
    if (pending["tool"], pending["transition_id"]) != (tool, transition_id):
        raise ValueError("pending tool/transition differ from the call")
    node = plan.nodes.get(transition_id)
    if node is None or node.get("tool") != tool:
        raise ValueError(f"transition {transition_id} with tool {tool} is not in the IR")
    owner = OWNER_PREFIX + str(node.get("role"))
    if pending["resource_owner"] != owner:
        raise ValueError(f"pending resource_owner {pending['resource_owner']!r} is not the lane owner {owner!r}")
    if any(k in args for k in (*REF_KEYS, *REFS_KEYS, "ids")):
        raise ValueError("call args with memory references cannot be recomputed on the owner side")
    node_args = node.get("args", {})
    if set(args) != set(node_args):
        raise ValueError("call args keys differ from the signed IR node")
    shown = pending["constants"]
    if not isinstance(shown, Mapping):
        raise ValueError("pending constants must be an object")
    constants: dict[str, Any] = {}
    for name, expected in node_args.items():
        if _is_var(expected):
            if name not in shown:
                raise ValueError(f"pending constants lack the value of variable argument {name}")
            constants[name] = shown[name]
            if name == "amount" and (type(constants[name]) is not int or not 1 <= constants[name] <= ENDORSE_AMOUNT_MAX):
                raise ValueError(f"endorsed amount must be an integer between 1 and {ENDORSE_AMOUNT_MAX} KRW")
        else:
            constants[name] = expected
        if dumps(args[name]) != dumps(constants[name]):
            raise ValueError(f"call arg {name} differs from the signed value")
    if dumps(dict(shown)) != dumps(constants):
        raise ValueError("pending constants differ from the signed IR constants")
    lines = _review_endorsement(plan, node, constants, pending)
    integ = pending.get("read_session_integ")
    if integ is not None:
        lines.append(f"읽기 세션 무결성: {integ}")
    nodes = pending.get("read_session_nodes")
    if nodes is not None:
        lines.append("읽기 세션 노드: " + ", ".join(str(item) for item in nodes))
    local = policy.action_hash(tool, transition_id, plan.ir_hash, idem, args_hash(constants), constants,
                               endorsement=pending.get("endorse"))
    if pending["action_hash"] != local:
        raise ValueError("pending action_hash differs from the locally recomputed hash")
    return {"action_hash": local, "tool": tool, "transition_id": transition_id, "resource_owner": owner,
            "scenario_id": pending["scenario_id"], "run_id": pending["run_id"], "ir_hash": plan.ir_hash,
            "constants": constants, "endorsement_lines": lines,
            **({"external_binding": node["external_binding"], "external": external_details(node)}
               if "external_binding" in node else {})}


def sign_t2(pending: Mapping[str, Any], ir: Mapping[str, Any], key_path: str | os.PathLike[str], *,
            call: Mapping[str, Any], nonce: str | None = None) -> dict[str, Any]:
    """검토를 통과한 T2 행동에 오너 승인 레코드를 만든다. 서명자는 pending의 자원 오너여야 한다."""
    review = review_t2(pending, ir, call=call)
    owner_id, key = load_key(key_path)
    if owner_id != review["resource_owner"]:
        raise ValueError(f"{owner_id} is not the resource owner {review['resource_owner']}")
    for key_name in ("scenario_id", "run_id"):
        if not isinstance(review[key_name], str) or not review[key_name]:
            raise ValueError(f"pending {key_name} must be a non-empty string")
    payload = policy.approval_payload(owner_id, review["scenario_id"], review["action_hash"], review["run_id"],
                                      nonce if nonce is not None else secrets.token_hex(16), "owner")
    return {"approval_id": approval_id(review["scenario_id"], owner_id, "owner", review["action_hash"]),
            **payload, "algorithm": "Ed25519", "public_key_hex": _public_hex(key),
            "signature_hex": key.sign(dumps(payload)).hex()}


# ---- CLI ---------------------------------------------------------------------------
def _validate_json_strings(value: Any) -> None:
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError("Unpaired surrogate in JSON string") from exc
        elif isinstance(item, dict):
            pending.extend(item)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)


def _parse_json(data: str) -> Any:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON property")
        return result

    def reject_number(value: str) -> Any:
        raise ValueError(f"Unsupported JSON number: {value}")

    def parse_integer(value: str) -> int:
        number = int(value)
        if abs(number) > JSON_SAFE_INTEGER_MAX:
            raise ValueError(f"JSON integer outside ±{JSON_SAFE_INTEGER_MAX}")
        return number

    try:
        value = json.loads(data, object_pairs_hook=unique_object,
                           parse_int=parse_integer, parse_float=reject_number,
                           parse_constant=reject_number)
    except RecursionError as exc:
        raise ValueError(f"JSON exceeds maximum nesting depth of {IR_MAX_DEPTH}") from exc
    check_json_depth(value)
    _validate_json_strings(value)
    return value


def _read_json(path: str | Path) -> Any:
    return _parse_json(Path(path).read_text("utf-8"))


def _write_json(path: str, value: Any) -> None:
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _terminal_text(value: object) -> str:
    """Make control characters and Unicode formatting codes visible."""
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in str(value))


def _confirm(assume_yes: bool) -> bool:
    if assume_yes:
        return True
    try:
        answer = input("서명할까요? [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


def _cmd_plan(ns: argparse.Namespace) -> int:
    prepare, ir = _read_json(ns.prepare), _read_json(ns.ir)
    summary = review_plan(prepare, ir)
    template = prepare["envelope_template"]
    print(f"계획: {_terminal_text(summary['process'])}  레인: {', '.join(prepare['owner_lanes'])}")
    print(f"run_id: {_terminal_text(template['run_id'])}")
    print(f"ir_hash: {prepare['ir_hash']}")
    print(f"summary_hash: {prepare['summary_hash']}")
    for step in execution_steps(ir, summary):
        print(f"  {_terminal_text(task_line(step))}")
    if ns.html:
        from gateway.live_summary_view import render_plan_summary
        Path(ns.html).write_text(render_plan_summary(ir, run_id=template["run_id"]), encoding="utf-8")
        print(f"요약 화면: {_terminal_text(ns.html)}")
    if not _confirm(ns.yes):
        print("서명하지 않았습니다.")
        return 1
    if ns.socket:
        from scripts.signer_server import request_signature
        out = request_signature(ns.socket, {"op": "plan", "prepare": prepare, "ir": ir, "ttl": ns.ttl})
    else:
        out = sign_plan(prepare, ir, ns.key, ttl=ns.ttl)
    _write_json(ns.out, out)
    print(f"레인 {out['lane']} 서명 저장: {_terminal_text(ns.out)}")
    return 0


def _cmd_merge(ns: argparse.Namespace) -> int:
    args = build_load_args(_read_json(ns.ir), [_read_json(p) for p in ns.owners])
    _write_json(ns.out, args)
    print(f"gw.plan.load 인자 저장: {_terminal_text(ns.out)} (레인 {', '.join(s['lane'] for s in args['signatures']['signatures'])})")
    return 0


def _cmd_t2(ns: argparse.Namespace) -> int:
    pending, ir, call = _read_json(ns.pending), _read_json(ns.ir), _read_json(ns.call)
    review = review_t2(pending, ir, call=call)
    print(f"도구: {review['tool']}  전이: {_terminal_text(review['transition_id'])}  오너: {review['resource_owner']}")
    constants = json.dumps(review["constants"], ensure_ascii=False, sort_keys=True)
    print(f"서명된 상수: {_terminal_text(constants)}")
    for name in SHOWN_CONSTANTS:
        if name in review["constants"]:
            print(f"  {name}: {_terminal_text(review['constants'][name])}")
    if "external" in review:
        print(f"등록 지문 {review['external_binding']}")
        for name, value in review["external"].items():
            display = "없음" if value is None else json.dumps(value, ensure_ascii=True)
            print(f"  {name}={display}")
    for line in review["endorsement_lines"]:
        print(_terminal_text(line))
    print(f"action_hash: {review['action_hash']}")
    if not _confirm(ns.yes):
        print("서명하지 않았습니다.")
        return 1
    if ns.socket:
        from scripts.signer_server import request_signature
        record = request_signature(ns.socket, {"op": "t2", "pending": pending, "ir": ir, "call": call})
    else:
        record = sign_t2(pending, ir, ns.key, call=call)
    _write_json(ns.out, record)
    print(f"승인 레코드 저장: {_terminal_text(ns.out)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="오너 쪽 계획·T2 서명 도구")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="gw.plan.prepare 결과를 검토하고 서명")
    p.add_argument("--prepare", required=True)
    p.add_argument("--ir", required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--key")
    source.add_argument("--socket")
    p.add_argument("--ttl", type=int, default=DEFAULT_TTL)
    p.add_argument("--yes", action="store_true")
    p.add_argument("--html")
    p.add_argument("--out", required=True)
    p.set_defaults(func=_cmd_plan)
    m = sub.add_parser("merge", help="오너 서명들을 gw.plan.load 인자로 묶기")
    m.add_argument("--ir", required=True)
    m.add_argument("owners", nargs="+")
    m.add_argument("--out", required=True)
    m.set_defaults(func=_cmd_merge)
    t = sub.add_parser("t2", help="pending 블록을 검토하고 T2 승인 레코드 서명")
    t.add_argument("--pending", required=True)
    t.add_argument("--ir", required=True)
    t.add_argument("--call", required=True)
    source = t.add_mutually_exclusive_group(required=True)
    source.add_argument("--key")
    source.add_argument("--socket")
    t.add_argument("--yes", action="store_true")
    t.add_argument("--out", required=True)
    t.set_defaults(func=_cmd_t2)
    ns = parser.parse_args(argv)
    try:
        return ns.func(ns)
    except (OSError, ValueError) as exc:
        print(f"거부: {_terminal_text(exc)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
