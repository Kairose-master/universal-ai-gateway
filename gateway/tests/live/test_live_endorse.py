from __future__ import annotations

import copy
import json
import sys
from itertools import product
from pathlib import Path

import pytest

from adapters.mcp_server import prepare_unbound_gateway
from adapters.mcp_tools import ToolInputError, dispatch
from gateway.approval import approval_id, args_hash
from gateway.audit import AuditLog, verify_chain
from gateway.crypto import KeyRegistry
from gateway.jcs import dumps
from gateway.labels import Label
from gateway.live import ENDORSE_AMOUNT_MAX
from gateway.live_summary_view import render_pending_t2
from gateway.policy import action_hash, approval_payload
from gateway.types import ConfLevel, IntegLevel, Provenance, _parse_connection_token_env

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge_setup import create_setup  # noqa: E402
from live_e2e import ENDORSE_EXAMPLE, action, setup_env  # noqa: E402
from owner_approve import build_load_args, load_key, main, review_plan, review_t2, sign_plan, sign_t2  # noqa: E402
from owner_approve import _read_json  # noqa: E402


@pytest.fixture
def flow(monkeypatch, tmp_path):
    directory = create_setup(tmp_path / "judge")
    for name, value in setup_env(directory).items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    tokens = _parse_connection_token_env(str(directory / "tokens.json"))
    owner_key = directory / "keys/owner-B.json"
    ir = json.loads(ENDORSE_EXAMPLE.read_text("utf-8"))

    def start(*, amount=30000, currency="KRW"):
        gw = prepare_unbound_gateway("LIVE", demo_mode=False)
        prepared = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
        signed = [sign_plan(prepared, ir, directory / "keys" / f"owner-{lane}.json")
                  for lane in prepared["owner_lanes"]]
        loaded = dispatch(gw, tokens["orchestrator"], "gw.plan.load", build_load_args(ir, signed))
        assert loaded["reason_code"] == "ok"
        page = {"amount": amount}
        if currency is not ...:
            page["currency"] = currency
        monkeypatch.setattr(gw.browser, "act", lambda action, url: page)
        quote_node = next(node for node in ir["nodes"] if node["id"] == "01_QUOTE")
        quote = dispatch(gw, tokens["owner-" + quote_node["role"]], quote_node["tool"],
                         {"transition_id": quote_node["id"], "args": quote_node["args"]})
        assert quote["reason_code"] == "ok"
        assert (quote["data"]["amount"], quote["data"]["provenance"], quote["data"]["integ"]) == (
            amount, "EXTERNAL", "LOW",
        )

        def invoke(request, *, actor="owner-B", **extras):
            tool = request["tool"]
            args = {name: value for name, value in request.items() if name != "tool"}
            return dispatch(gw, tokens[actor], tool, {**args, **extras})

        pay = action(ir, "02_PAY")
        pay["args"] = {**pay["args"], "amount": quote["data"]["amount"]}
        return gw, invoke, pay

    return ir, owner_key, start


def _pending(invoke, pay):
    outcome = invoke(pay)
    assert outcome["reason_code"] == "pending_owner_approval"
    return outcome["pending"]


def _signed_record(pending, key_path, *, hash_, key_kind="owner"):
    owner, key = load_key(key_path)
    scenario = pending["scenario_id"]
    payload = approval_payload(owner, scenario, hash_, pending["run_id"], "manual-approval", key_kind)
    return {
        **payload, "approval_id": approval_id(scenario, owner, key_kind, hash_), "algorithm": "Ed25519",
        "public_key_hex": key.public_key().public_bytes_raw().hex(),
        "signature_hex": key.sign(dumps(payload)).hex(),
    }


def test_p10_stale_amount_signature_denied(flow):
    """LIVE-P10: A signature for 30001 cannot execute a payment resolved to 30000."""
    ir, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    page = render_pending_t2(pending)
    amount = pending["endorse"][0]["value"]
    assert f"<code>amount={amount}</code>" in page
    prefix = pending["action_hash"].removeprefix("sha256:")[:16]
    assert f'title="{pending["action_hash"]}">{prefix}…</code>' in page
    stale_args = {**pay["args"], "amount": 30001}
    stale_hash = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash,
                             pay["idempotency_key"], args_hash(stale_args), stale_args,
                             endorsement=[{**item, "value": 30001} for item in pending["endorse"]])
    stale = _signed_record(pending, key_path, hash_=stale_hash)
    assert stale_hash != pending["action_hash"]
    assert invoke(pay, approval=stale)["reason_code"] == "approval_action_hash_mismatch"
    assert gw.connectors.payment.count == 0
    approval = sign_t2(pending, ir, key_path, call=pay, nonce=stale["nonce"])
    assert invoke(pay, approval=approval)["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1


@pytest.mark.parametrize("source_currency", [None, "USD"])
def test_p10_signature_binds_source_currency(flow, source_currency):
    """LIVE-P10: A signature for a changed quote summary cannot approve the payment."""
    _, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    item = dict(pending["endorse"][0])
    if source_currency is None:
        del item["source_currency"]
    else:
        item["source_currency"] = source_currency
    changed_hash = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash,
                               pay["idempotency_key"], args_hash(pay["args"]), pay["args"],
                               endorsement=[item])
    assert changed_hash != pending["action_hash"]
    approval = _signed_record(pending, key_path, hash_=changed_hash)
    assert invoke(pay, approval=approval)["reason_code"] == "approval_action_hash_mismatch"
    assert gw.connectors.payment.count == 0


def test_p40_owner_endorses_quote(flow, tmp_path, capsys):
    """LIVE-P40: B reviews the quote, endorses its value, and pays it once."""
    ir, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    assert pending["endorse"] == [
        {"arg": "amount", "var": "v", "value": 30000, "source": "01_QUOTE:EXTERNAL/LOW",
         "source_currency": "KRW"},
    ]
    assert gw.approvals.pending.get(pending["action_hash"]).kind == "t2"
    before = gw.audit.records[-1]
    assert before["labels"]["integ"] == "LOW" and before["session_taint"]["integ"] == "HIGH"
    line = "외부 값 승인: amount=30000 (01_QUOTE에서 읽은 EXTERNAL/LOW 값, 출처 통화 KRW)"
    assert review_t2(pending, ir, call=pay)["endorsement_lines"] == [line]
    with pytest.raises(ValueError, match="pending endorsement"):
        sign_t2({**pending, "endorse": []}, ir, key_path, call=pay)

    paths = {}
    for name, data in (("pending", pending), ("ir", ir), ("call", pay)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        paths[name] = str(path)
    out = tmp_path / "approval.json"
    assert main(["t2", "--pending", paths["pending"], "--ir", paths["ir"], "--call", paths["call"],
                 "--key", str(key_path), "--yes", "--out", str(out)]) == 0
    assert line in capsys.readouterr().out.splitlines()
    approved = invoke(pay, approval=json.loads(out.read_text("utf-8")))
    assert approved["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1
    request, = gw.connectors.payment._requests.values()
    assert request.payload == pay["args"]
    record = next(record for record in gw.audit.records if record["seq"] == approved["audit"]["seq"])
    assert record["labels"] == {"conf": "L1_TEAM", "integ": "HIGH"}
    assert record["approver_id"] == "owner-B"
    assert record["approval_action_hash"] == pending["action_hash"]
    assert {key: record[key] for key in ("endorsed", "origin", "source_node")} == {
        "endorsed": True, "origin": "EXTERNAL", "source_node": "01_QUOTE",
    }
    assert {key: approved["audit"][key] for key in ("endorsed", "origin", "source_node")} == {
        "endorsed": True, "origin": "EXTERNAL", "source_node": "01_QUOTE",
    }
    assert verify_chain(gw.audit.records) == approved["audit_root"]
    assert "endorsed" not in before
    assert gw.variable_labels["v"] == Label(integ=IntegLevel.LOW, provenance=Provenance.EXTERNAL)


def test_p40_invalid_quote_amount_denied_before_pending(flow, monkeypatch, tmp_path):
    """LIVE-P40: The gateway and signer reject out-of-range or non-integer quote amounts."""
    for index, amount in enumerate([-30000, 0, 10_000_001, 10**20, 30000.5, "30000", True, 2**53 + 1]):
        with monkeypatch.context() as case_env:
            case_env.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / f"case-{index}.sqlite3"))
            ir, _, start = flow
            gw, invoke, pay = start(amount=amount)
            before = gw.marking
            out = invoke(pay)
            assert out["reason_code"] == "schema_violation"
            assert gw.audit.records[-1]["reason_code"] == "schema_violation"
            assert gw.marking == before
            assert "pending" not in out
            assert not gw.connectors.payment._requests
            assert gw.connectors.payment.count == 0

            forged_pending = {
                "action_hash": "unused", "tool": pay["tool"], "transition_id": pay["transition_id"],
                "resource_owner": "owner-B", "scenario_id": gw.scenario_id, "run_id": gw.run_id,
                "ir_hash": gw.ir_hash, "constants": pay["args"],
            }
            with pytest.raises(ValueError, match="endorsed amount must be an integer"):
                review_t2(forged_pending, ir, call=pay)


@pytest.mark.parametrize("amount", [1, 10_000_000])
def test_p40_accepts_inclusive_bounds_with_source_currency(flow, amount):
    """LIVE-P40: Both bounds are valid with a matching source currency."""
    ir, key_path, start = flow
    gw, invoke, pay = start(amount=amount)
    pending = _pending(invoke, pay)
    assert pending["endorse"][0]["source_currency"] == "KRW"
    assert invoke(pay, approval=sign_t2(pending, ir, key_path, call=pay))["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1


def test_p40_requires_source_currency_for_endorsement(flow):
    """LIVE-P40 (L10-1): A missing source currency stops endorsement before approval."""
    ir, _, start = flow
    runs = set()
    audit_hashes = set()
    for currency in (..., None, ...):
        gw, invoke, pay = start(currency=currency)
        records_before = len(gw.audit.records)
        marking_before = gw.marking
        out = invoke(pay)
        assert out["reason_code"] == "schema_violation"
        assert "pending" not in out
        record, = gw.audit.records[records_before:]
        assert record["reason_code"] == "schema_violation"
        runs.add(gw.run_id)
        audit_hashes.add(record["args_hash"])
        assert gw.marking == marking_before
        assert not gw.connectors.payment._requests
        assert gw.connectors.payment.count == 0

    assert len(runs) == 3
    assert len(audit_hashes) == 1

    _, invoke, pay = start()
    pending = _pending(invoke, pay)
    del pending["endorse"][0]["source_currency"]
    with pytest.raises(ValueError, match="requires a source currency"):
        review_t2(pending, ir, call=pay)


@pytest.mark.parametrize("currency", ["USD", "krw"])
def test_p40_source_currency_mismatch_denied_before_pending(flow, currency):
    """LIVE-P40: The quote currency must match the payment currency exactly."""
    _, _, start = flow
    gw, invoke, pay = start(currency=currency)
    out = invoke(pay)
    assert out["reason_code"] == "args_not_in_plan"
    assert "pending" not in out
    assert not gw.connectors.payment._requests
    assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("label", [
    Label(ConfLevel.L3_PRIVATE, IntegLevel.LOW, Provenance.EXTERNAL),
    Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.GATEWAY),
], ids=["L3-LOW-EXTERNAL", "L1-LOW-GATEWAY"])
def test_p40_other_low_labels_cannot_be_endorsed(flow, label):
    """LIVE-P40: A valid signature cannot endorse an ineligible LOW label."""
    _, key_path, start = flow
    gw, invoke, pay = start()
    gw.variable_labels["v"] = label
    hash_ = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                        args_hash(pay["args"]), pay["args"])
    approval = _signed_record({"scenario_id": gw.scenario_id, "run_id": gw.run_id}, key_path, hash_=hash_)
    assert invoke(pay, approval=approval)["reason_code"] == "low_integrity_t2"
    assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("amount", [30001, 29999, 0, "30000"])
def test_p40_call_amount_must_match_quote_before_pending(flow, amount):
    """LIVE-P40: The caller's amount must match the quote in value and type."""
    _, _, start = flow
    gw, invoke, pay = start()
    pay["args"]["amount"] = amount
    out = invoke(pay)
    assert out["reason_code"] == "args_not_in_plan"
    assert "pending" not in out
    assert not gw.connectors.payment._requests
    assert gw.connectors.payment.count == 0


def test_p41_endorsement_preserves_session_taint(flow):
    """LIVE-P41: Endorsement preserves the quote reader's taint and keeps the quote out of branches."""
    ir, key_path, start = flow
    gw, invoke, pay = start()
    before = gw.taint("owner-A").label
    assert before.integ is IntegLevel.LOW
    pending = _pending(invoke, pay)
    assert invoke(pay, approval=sign_t2(pending, ir, key_path, call=pay))["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1
    assert gw.taint("owner-A").label == before
    assert gw.taint("owner-B").integ is IntegLevel.HIGH
    assert "v" not in gw._branch_variables()


def test_p41_endorsement_does_not_transfer(flow):
    """LIVE-P41: PAY approval cannot authorize MSG or a second PAY using the same variable."""
    ir, key_path, start = flow
    pay_node = next(node for node in ir["nodes"] if node["id"] == "02_PAY")
    end = next(node for node in ir["nodes"] if node["id"] == "end")
    second = {**copy.deepcopy(pay_node), "id": "04_PAY", "taskId": 4, "in": ["f3"], "out": ["f4"]}
    ir["nodes"].append(second)
    ir["flows"][-1]["to"] = second["id"]
    ir["flows"].append({"id": "f4", "from": second["id"], "to": "end", "bit": 4})
    end["in"] = ["f4"]

    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    approval = sign_t2(pending, ir, key_path, call=pay)
    assert invoke(pay, approval=approval)["reason_code"] == "ok"
    msg = action(ir, "03_MSG")
    msg_pending = _pending(invoke, msg)
    assert "endorse" not in msg_pending
    assert invoke(msg, approval=approval)["reason_code"] == "approval_action_hash_mismatch"
    assert gw.connectors.message.count == 0
    assert invoke(msg, approval=sign_t2(msg_pending, ir, key_path, call=msg))["reason_code"] == "ok"

    second_pay = {**action(ir, "04_PAY"), "args": pay["args"]}
    second_pending = _pending(invoke, second_pay)
    assert second_pending["endorse"] == pending["endorse"]
    assert invoke(second_pay, approval=approval)["reason_code"] == "approval_action_hash_mismatch"
    assert gw.connectors.payment.count == 1


def test_p41_low_session_denied_with_valid_approval(flow):
    """LIVE-P41: A payer who read the external quote remains LOW even with a valid signature."""
    ir, key_path, start = flow
    _, invoke, pay = start()
    endorsement = _pending(invoke, pay)["endorse"]
    next(node for node in ir["nodes"] if node["id"] == "01_QUOTE")["role"] = "B"
    gw, invoke, pay = start()
    assert gw.taint("owner-B").integ is IntegLevel.LOW
    unsigned = invoke({**pay, "idempotency_key": "unsigned-low-session"})
    assert unsigned["reason_code"] == "low_integrity_t2"
    assert "pending" not in unsigned
    hash_ = action_hash(pay["tool"], pay["transition_id"], gw.ir_hash, pay["idempotency_key"],
                        args_hash(pay["args"]), pay["args"], endorsement=endorsement)
    approval = _signed_record({"scenario_id": gw.scenario_id, "run_id": gw.run_id}, key_path, hash_=hash_)
    assert invoke(pay, approval=approval)["reason_code"] == "low_integrity_t2"
    assert gw.connectors.payment.count == 0


@pytest.mark.parametrize("key_kind, reason", [
    ("demo", "demo_key_rejected"), ("operator", "bad_approval_signature"),
])
def test_p43_key_kind_cannot_endorse(flow, key_kind, reason):
    """LIVE-P43: A record signed with a non-owner key kind cannot endorse the quote."""
    _, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    approval = _signed_record(pending, key_path, hash_=pending["action_hash"], key_kind=key_kind)
    assert invoke(pay, approval=approval)["reason_code"] == reason
    assert gw.connectors.payment.count == 0
    assert gw.audit.records[-1]["labels"]["integ"] == "LOW"


def test_p01b_owner_cli_rejects_noncanonical_json(tmp_path, capsys):
    """LIVE-P01b: The plan CLI rejects invalid JSON input before review and signing."""
    cases = (
        ('{"x": {"n": 1, "n": 2}}', "Duplicate JSON property"),
        ('{"x": 1.0}', "Unsupported JSON number: 1.0"),
        ('{"x": NaN}', "Unsupported JSON number: NaN"),
        ('{"x": Infinity}', "Unsupported JSON number: Infinity"),
        ('{"x": -Infinity}', "Unsupported JSON number: -Infinity"),
        ('{"x": [100000000000000000000000000000]}', "JSON integer outside ±9007199254740991"),
        ('{"x": 9007199254740992}', "JSON integer outside ±9007199254740991"),
        ('{"x": -9007199254740992}', "JSON integer outside ±9007199254740991"),
        (r'{"x": ["\ud800"]}', "Unpaired surrogate in JSON string"),
        (r'{"x": {"\udfff": 0}}', "Unpaired surrogate in JSON string"),
    )
    for index, (field, (bad_json, error)) in enumerate(product(("ir", "prepare"), cases)):
        case_dir = tmp_path / str(index)
        case_dir.mkdir()
        paths = {name: case_dir / f"{name}.json" for name in ("prepare", "ir", "key", "out")}
        for name in ("prepare", "ir"):
            paths[name].write_text(bad_json if name == field else "{}", encoding="utf-8")
        args = ["plan", "--yes"]
        for name, path in paths.items():
            args.extend([f"--{name}", str(path)])
        assert main(args) == 2, (field, bad_json)
        assert error in capsys.readouterr().err, (field, bad_json)
        assert not paths["out"].exists(), (field, bad_json)


def test_p10_changed_intent_requires_fresh_approval(flow):
    """LIVE-P10: A granted capability for an earlier intent leaves a new intent pending."""
    ir, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    approval = sign_t2(pending, ir, key_path, call=pay)
    tokens = _parse_connection_token_env(str(key_path.parents[1] / "tokens.json"))
    assert gw.grant(tokens["owner-B"], approval).reason.value == "ok"

    changed = {**pay, "idempotency_key": "fresh-payment-intent"}
    new_pending = _pending(invoke, changed)
    assert new_pending["action_hash"] != pending["action_hash"]
    assert new_pending["endorse"] == pending["endorse"]
    assert gw.connectors.payment.count == 0
    assert invoke(pay)["reason_code"] == "ok"
    assert gw.connectors.payment.count == 1


def test_p40_other_lane_is_denied_before_quote_validation(flow):
    """LIVE-P40: Only the resource owner reaches endorsement amount validation."""
    _, _, start = flow
    gw, invoke, pay = start(amount=0)
    before = gw.marking
    assert invoke(pay, actor="owner-A")["reason_code"] == "lane_mismatch"
    assert invoke(pay)["reason_code"] == "schema_violation"
    assert gw.marking == before
    assert gw.connectors.payment.count == 0


def test_p40_owner_cli_rejects_mismatched_source_currency(flow):
    """LIVE-P40: Owner review requires matching source and payment currencies."""
    ir, _, start = flow
    _, invoke, pay = start()
    pending = _pending(invoke, pay)
    pending["endorse"][0]["source_currency"] = "USD"
    with pytest.raises(ValueError, match="currency"):
        review_t2(pending, ir, call=pay)


def test_p40_audit_rejects_empty_endorsement_source():
    """LIVE-P40 (L7-3): An endorsed payment audit requires a source node."""
    audit = AuditLog("LIVE", seed=42)
    with pytest.raises(ValueError, match="invalid execution endorsement"):
        audit.append(tool="gw.payment.create", reason_code="ok",
                     endorsed=True, origin="EXTERNAL", source_node="")
    assert not audit.records


def test_p34_resolved_payment_precheck_validates_other_arguments(flow):
    """LIVE-P34 (M7-1): Only the bound amount bypasses MCP canonicalization."""
    _, _, start = flow
    gw, invoke, pay = start()
    pay["args"]["currency"] = 1.5
    before = gw.marking
    with pytest.raises(ToolInputError, match="input cannot be canonicalized"):
        invoke(pay)
    assert gw.audit.records[-1]["reason_code"] == "schema_violation"
    assert gw.marking == before
    assert gw.connectors.payment.count == 0


def test_p34_owner_cli_rejects_ir_beyond_depth_limit(flow):
    """LIVE-P34 (L6-1): Local owner validation rejects IR at depth 65."""
    ir, _, _ = flow
    nested = "label"
    for _ in range(63):
        nested = [nested]
    ir["process"]["name"] = nested
    with pytest.raises(ValueError, match="nesting depth"):
        review_plan({"reason_code": "ok"}, ir)


def test_p01b_owner_cli_accepts_integer_bounds_and_surrogate_pairs(tmp_path):
    """LIVE-P01b: Plan input preserves safe integer endpoints and valid Unicode."""
    path = tmp_path / "ir.json"
    path.write_text(r'{"\ud83d\ude00": [-9007199254740991, 9007199254740991, "\ud83d\ude00"]}',
                    encoding="utf-8")
    assert _read_json(path) == {"😀": [-(2**53 - 1), 2**53 - 1, "😀"]}


def test_p01b_owner_cli_rejects_amount_above_endorsement_limit(flow, tmp_path, capsys):
    """LIVE-P01b: The T2 CLI applies the endorsement limit to valid JSON before signing."""
    ir, key_path, start = flow
    _, invoke, call = start()
    pending = _pending(invoke, call)
    amount = ENDORSE_AMOUNT_MAX + 1
    pending["constants"]["amount"] = amount
    pending["endorse"][0]["value"] = amount
    call["args"]["amount"] = amount
    out = tmp_path / "approval.json"
    args = ["t2", "--yes", "--key", str(key_path), "--out", str(out)]
    for name, value in (("pending", pending), ("ir", ir), ("call", call)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        args.extend([f"--{name}", str(path)])

    assert main(args) == 2
    assert "endorsed amount must be an integer" in capsys.readouterr().err
    assert not out.exists()


def test_p40_endorsement_owner_key_removed(flow, monkeypatch):
    """LIVE-P40/P19: Removing the owner key blocks an otherwise valid endorsement."""
    ir, key_path, start = flow
    gw, invoke, pay = start()
    pending = _pending(invoke, pay)
    approval = sign_t2(pending, ir, key_path, call=pay, nonce="removed-endorsement-key")
    monkeypatch.setattr(gw, "key_registry", KeyRegistry(demo_mode=False, use_env=False))
    before, seq = gw.marking, gw.audit.next_seq
    result = invoke(pay, approval=approval)

    assert (result["decision"], result["reason_code"]) == ("deny", "bad_approval_signature")
    assert gw.connectors.payment.count == gw.connectors.message.count == 0
    assert gw.marking == before and gw.audit.next_seq == seq + 1
    assert gw.approvals.pending.get(pending["action_hash"]) is not None
    assert gw.approvals.capabilities.find(pay["transition_id"]) is None
    record = gw.audit.records[-1]
    assert (record["seq"], record["tool"], record["decision"], record["reason_code"]) == (
        seq, pay["tool"], "deny", "bad_approval_signature",
    )
    assert record["marking_before"] == record["marking_after"] == before
    assert verify_chain(gw.audit.records) == result["audit_root"]
