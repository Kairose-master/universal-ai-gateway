"""LIVE-P213, LIVE-P214, LIVE-P215, LIVE-P216: 희망 금액을 숨긴 거래 협상."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mesh.common import Denied, check_proposal, check_slot, proposal_hash
from mesh.private_node import _check_body
from mesh.rules import deal_offer
from mesh.scenarios import b2_deal
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
_FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m6-state.json"


def _public_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json", run_dir / "mesh-run-m6.json"]
    files += [run_dir / "hub" / "gateway" / "state.json"]
    files += [run_dir / rel / "audit.jsonl" for rel in NODE_DIRS.values()]
    files += sorted((run_dir / "logs").glob("*.log"))
    files += sorted((run_dir / "work").glob("*"))
    return [path for path in files if path.exists()]


def test_live_p213_closed_offer_table_quota_and_proposal_hash() -> None:
    """LIVE-P213: 닫힌 제시 표, 표 밖 unknown_slot, 불리언 판정, 슬롯 1회·새 슬롯 2회, 기존 proposal_hash."""
    deal_offer.reset_quota()
    mans = list(range(deal_offer.MAN_MIN, deal_offer.MAN_MAX + 1, deal_offer.MAN_STEP))
    assert deal_offer.RULE_ID == "deal-offer.v1"
    assert deal_offer.KEY_PREFIX == "deal-"
    assert deal_offer.MAX_NEW_SLOTS == 2
    assert [slot for slot in deal_offer.SLOTS] == [f"offer-{man}" for man in mans]
    assert len(deal_offer.SLOTS) == 19
    phrase_blob = json.dumps(dict(deal_offer.PHRASES), ensure_ascii=False)
    for needle in b2_deal.BOUND_NEEDLES:
        assert needle not in phrase_blob
    for slot, (ok_text, no_text) in deal_offer.PHRASES.items():
        won = int(slot.removeprefix("offer-")) * deal_offer.MAN_WON
        assert (ok_text, no_text) == (f"제시안 {won}원 수락 가능", f"제시안 {won}원 거부")
    for slot in ("offer-5", "offer-58", "offer-62", "offer-105", "offer-060", "offer-60.0"):
        with pytest.raises(ValueError, match="unknown_slot"):
            check_slot(deal_offer.RULE_ID, slot)
    assert check_slot(deal_offer.RULE_ID, "offer-60")["key_prefix"] == "deal-"

    assert deal_offer.compare({"row": {"floor": 580_000}}, "offer-60") is True
    assert deal_offer.compare({"row": {"floor": 580_000}}, "offer-55") is False
    assert deal_offer.compare({"row": {"ceiling": 620_000}}, "offer-60") is True
    assert deal_offer.compare({"row": {"ceiling": 620_000}}, "offer-65") is False
    assert deal_offer.compare({"row": {"floor": 580_000, "ceiling": 620_000}}, "offer-60") is True
    assert deal_offer.compare({"row": {"floor": 500_000}, "other": {"floor": 700_000}}, "offer-60") is False
    assert deal_offer.compare({"floor": {"text": "580000"}}, "offer-60") is True
    assert deal_offer.compare({"ceiling": {"text": "620000"}}, "offer-55") is True
    assert deal_offer.compare({"floor": {"text": "62만"}}, "offer-60") is False
    assert deal_offer.compare({"row": {"ceiling": True}}, "offer-60") is False
    assert deal_offer.compare({}, "offer-60") is False
    assert deal_offer.compare({"row": {"text": "메모"}}, "offer-60") is False
    assert deal_offer.judge(object(), "offer-58") is False

    low = {"floor": {"text": "10000"}}
    assert deal_offer.judge(low, "offer-10") is True
    assert deal_offer.judge(object(), "offer-10") is True
    assert deal_offer.judge(low, "offer-15") is True
    assert deal_offer.judge(object(), "offer-20") is False
    assert type(deal_offer.judge(low, "offer-10")) is bool

    accept, reject = deal_offer.PHRASES["offer-60"]
    proposal = {
        "rule_id": deal_offer.RULE_ID, "slot": "offer-60", "output_text": accept,
        "owner": "owner-B", "node": "private-B", "run_id": "m6", "seq": 0,
    }
    proposal["proposal_hash"] = proposal_hash(proposal)
    assert check_proposal(proposal)["output_text"] == accept
    with pytest.raises(ValueError, match="bad_request"):
        check_proposal(dict(proposal, floor=580_000))
    swapped = dict(proposal, output_text=reject, proposal_hash=proposal["proposal_hash"])
    with pytest.raises(ValueError, match="proposal_mismatch"):
        check_proposal(swapped)
    swapped["proposal_hash"] = proposal_hash(swapped)
    assert check_proposal(swapped)["proposal_hash"] != proposal["proposal_hash"]
    moved = dict(proposal, slot="offer-55", output_text=deal_offer.PHRASES["offer-55"][1])
    moved["proposal_hash"] = proposal_hash(moved)
    assert check_proposal(moved)["slot"] == "offer-55"
    with pytest.raises(Denied) as denied:
        _check_body({"text": "620000", "ceiling": 620_000})
    assert denied.value.reason == "bad_request"
    deal_offer.reset_quota()


def test_live_p214_p215_p216_same_seed_hides_bounds(tmp_path: Path) -> None:
    """LIVE-P214·P215·P216: 같은 시드 두 실행의 감사 루트가 같고, 하한·상한 문자열은 공용 경로에 없으며 상대 읽기는 not_owner."""
    runs: list[bytes] = []
    docs = []
    dirs: list[Path] = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        docs.append(b2_deal.run(run_dir))
        dirs.append(run_dir)
        runs.append((run_dir / "mesh-run-m6.json").read_bytes())
    assert runs[0] == runs[1]
    assert runs[0] == _FIXTURE.read_bytes()
    doc = docs[0]
    run_dir = dirs[0]
    needles = b2_deal.BOUND_NEEDLES
    files = _public_files(run_dir)
    assert len(files) >= 9
    for path in files:
        text = path.read_text("utf-8")
        assert [needle for needle in needles if needle in text] == [], path
    mcp_blob = json.dumps(doc["mcp"], ensure_ascii=False)
    assert [needle for needle in needles if needle in mcp_blob] == []
    checks = doc["checks"]
    assert (checks["bounds_in_shared"], checks["bounds_in_audit"], checks["bounds_in_logs"],
            checks["bounds_in_run"], checks["bounds_in_mcp"], checks["secret_leaks"]) == (0, 0, 0, 0, 0, 0)
    assert checks["steps_ok"] is True and checks["chains_ok"] is True
    assert checks["published_texts"] == [b2_deal.ACCEPT_TEXT, b2_deal.REJECT_TEXT]
    assert checks["meeting_confirmed"] is False
    private_a = (run_dir / "machine-A" / "private-A" / "store.json").read_text("utf-8")
    private_b = (run_dir / "machine-B" / "private-B" / "store.json").read_text("utf-8")
    assert str(b2_deal.CEILING_WON) in private_a
    assert str(b2_deal.FLOOR_WON) in private_b
    by_step = {step["step"]: step for step in doc["steps"]}
    assert (by_step[3]["decision"], by_step[3]["reason_code"], by_step[3]["http"]) == ("deny", "unknown_slot", [400])
    assert (by_step[5]["decision"], by_step[5]["reason_code"]) == ("deny", "no_write_down")
    assert (by_step[9]["decision"], by_step[9]["reason_code"], by_step[9]["http"]) == ("deny", "not_owner", [403])
    assert (by_step[13]["decision"], by_step[13]["reason_code"], by_step[13]["http"]) == ("deny", "not_owner", [403])
    assert (by_step[8]["owner_cli"], by_step[8]["declassified_by"]) == ("ok", "owner-B")
    assert (by_step[11]["owner_cli"], by_step[11]["declassified_by"]) == ("ok", "owner-B")
    assert [(step["step"], step["decision"], step["reason_code"]) for step in doc["steps"]] == [
        (spec[0], spec[8], spec[9]) for spec in b2_deal.STEPS
    ]
    roots = [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]
    assert roots == [(node["id"], node["audit_root"], node["records"]) for node in docs[1]["nodes"]]
    assert all(isinstance(root, str) and root.startswith("sha256:") and records > 0
               for _, root, records in roots)
    shared = (run_dir / "hub" / "shared" / "store.json").read_text("utf-8")
    assert b2_deal.ACCEPT_TEXT in shared and b2_deal.REJECT_TEXT in shared
    assert "55만" not in shared
