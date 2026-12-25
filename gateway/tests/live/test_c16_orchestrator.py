"""C16 오케스트레이터 제안 계층의 LIVE-P95, LIVE-P97, LIVE-P96을 검증한다.

고정 키·고정 시각·봉투마다 다른 고정 nonce를 쓴다. DEMO_MODE=0이고 시험마다 새 SQLite 파일을 쓴다.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_tools import dispatch
from gateway.connectors import MockConnector
from gateway.intent import Intent
from gateway.jcs import dumps
from gateway.live import LiveGateway
from gateway.machine import Machine
from gateway.orchestrator import (
    PROPOSAL_KEYS, PROPOSER, AssistantRequest, InputItem, OrchestratedLiveGateway, Orchestrator,
)
from gateway.plan_ir import load_ir
from gateway.plan_summary import summarize, summary_hash
from gateway.types import DEMO_TOKENS, ReasonCode as R

NOW = 1_800_000_000
KEYS = {o: Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"c16-test:{o}".encode()).digest())
        for o in ("owner-A", "owner-B")}
PUBS = {o: k.public_key().public_bytes_raw().hex() for o, k in KEYS.items()}
ROTATED_B = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"c16-test:owner-B:rotated").digest())
ROTATED_B_PUB = ROTATED_B.public_key().public_bytes_raw().hex()
OTOK = DEMO_TOKENS[PROPOSER]
PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
MSG = {"recipient": "mock-room-B"}
SECRET_B = "mock-merchant-secret-of-B"

REQ_A = AssistantRequest(
    assistant_id="assistant-A", intent="팀 회식비를 결제한다",
    tasks=({"id": "PAY", "lane": "A", "tool": "gw.payment.create", "args": PAY},),
    items=(InputItem("team/budget", "owner-A", "L1_TEAM", {"limit": 50000}),),
)
REQ_B = AssistantRequest(
    assistant_id="assistant-B", intent="팀 방에 결제 완료를 알린다",
    tasks=({"id": "MSG", "lane": "B", "tool": "gw.message.send", "args": MSG},),
    items=(InputItem("team/room", "owner-B", "L1_TEAM", "mock-room-B"),),
)


@pytest.fixture(autouse=True)
def _c16_env(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(PUBS))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    for name in ("GATEWAY_BROWSER", "GATEWAY_SCENARIO", "GATEWAY_SEND_CONNECTOR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(LiveGateway, "_now", lambda self: NOW)


@pytest.fixture
def start(tmp_path):
    """실행마다 독립 SQLite 파일을 쓰는 C16 게이트웨이를 만든다."""
    def make(run: str) -> OrchestratedLiveGateway:
        gw = OrchestratedLiveGateway("LIVE", demo_mode=False, sqlite_path=tmp_path / f"{run}.sqlite")
        assert isinstance(gw.connectors.message, MockConnector)
        return gw
    return make


@pytest.fixture
def spies(monkeypatch):
    """실행 디스패치·전이 발화·효과 커밋 호출 수를 센다."""
    counts = {"dispatch": 0, "fire": 0, "commit": 0}

    def wrap(cls, name, key):
        original = getattr(cls, name)

        def spy(self, *args, **kwargs):
            counts[key] += 1
            return original(self, *args, **kwargs)
        monkeypatch.setattr(cls, name, spy)

    wrap(OrchestratedLiveGateway, "_execute", "dispatch")
    wrap(OrchestratedLiveGateway, "_commit_effect", "commit")
    wrap(Machine, "fire", "fire")
    return counts


def _connector_calls(gw: OrchestratedLiveGateway) -> dict:
    c = gw.connectors
    return {"payment": c.payment.count, "message": c.message.count,
            "calendar": sum(c.calendar.counts.values()), "form": c.form.submissions}


def _propose(gw: OrchestratedLiveGateway, requests=(REQ_A, REQ_B)) -> dict:
    fwd = gw.forward(DEMO_TOKENS["owner-A"], list(requests))
    assert fwd.reason is R.OK
    return Orchestrator().compose(fwd.data)


def _confirm_args(gw, review: dict, lane: str, nonce: str, *, key=None, ir_hash=None, **override) -> dict:
    """게이트웨이 봉투 틀에 고정 nonce와 고정 만료 시각을 넣고 서명한다."""
    owner = "owner-" + lane
    key = key or KEYS[owner]
    public = key.public_key().public_bytes_raw().hex()
    env = {**review["envelope_templates"][lane], "nonce": nonce, "not_after": NOW + 60, **override}
    core_hash = ir_hash or review["ir_hash"]
    return {
        "envelope": env,
        "envelope_signature": {"owner_id": owner, "public_key_hex": public,
                               "signature_hex": key.sign(dumps(env)).hex()},
        "core_signature": {"lane": lane, "owner_id": owner, "public_key_hex": public,
                           "signature_hex": key.sign(core_hash.encode()).hex()},
    }


def _confirm(gw, review: dict, lane: str, nonce: str, *, target: str | None = None, **kw):
    a = _confirm_args(gw, review, lane, nonce, **kw)
    return gw.confirm(DEMO_TOKENS["owner-" + lane], target or review["ir_hash"], lane,
                      a["envelope"], a["envelope_signature"], a["core_signature"])


def _rotate_plan_key_b(gw: OrchestratedLiveGateway) -> None:
    manager = gw.owner_key_manager(clock=lambda: NOW)
    challenge = manager.issue_challenge("owner-B", "rotate", "plan")
    old_id = "ed25519:" + hashlib.sha256(PUBS["owner-B"].encode("ascii")).hexdigest()[:32]
    message = dumps({**challenge, "new_public_key_hex": ROTATED_B_PUB, "old_key_id": old_id})
    manager.rotate("owner-B", "plan", ROTATED_B_PUB, challenge,
                   KEYS["owner-B"].sign(message).hex(), ROTATED_B.sign(message).hex(),
                   actor="owner-B", reason="레인 B의 계획 키를 교체한다")


def _proposer_attempts(gw: OrchestratedLiveGateway, ir: dict, review: dict) -> dict:
    """제안 주체가 실행·적재·승인 경로를 시도한다. 시도마다 결과 이유 코드와 감사 증가 수를 돌려준다."""
    bundle = {"algorithm": "Ed25519", "ir_hash": review["ir_hash"], "signatures": [
        _confirm_args(gw, review, lane, f"c16-p95-core-{lane}-nonce")["core_signature"] for lane in ("A", "B")]}
    pairs = [{k: v for k, v in _confirm_args(gw, review, lane, f"c16-p95-load-{lane}-nonce").items()
              if k != "core_signature"} for lane in ("A", "B")]
    intent = Intent("c16-intent", PROPOSER, review["ir_hash"], "PAY", "gw.payment.create",
                    "sha256:" + "0" * 64)
    approval = {"action_hash": "sha256:" + "1" * 64, "approver_id": PROPOSER, "nonce": "c16-p95-approval"}
    attempts = {
        "T0 memory.read": lambda: gw.call(OTOK, "gw.memory.read", args={"doc": "team/budget"},
                                          idempotency_key="c16-t0-memory").reason,
        "T0 browser.act": lambda: gw.call(OTOK, "gw.browser.act", args={"url": "mock://merchant/quote"},
                                          idempotency_key="c16-t0-browser").reason,
        "T1 calendar.create": lambda: gw.call(OTOK, "gw.calendar.create", args={"slot": "2026-12-09T10"},
                                              idempotency_key="c16-t1-calendar").reason,
        "T2 payment.create": lambda: gw.call(OTOK, "gw.payment.create", transition_id="PAY", args=PAY,
                                             idempotency_key="c16-t2-payment").reason,
        "T2 message.send": lambda: gw.call(OTOK, "gw.message.send", transition_id="MSG", args=MSG,
                                           idempotency_key="c16-t2-message").reason,
        "gw.plan.load": lambda: R(dispatch(gw, OTOK, "gw.plan.load",
                                           {"ir": ir, "signatures": bundle, "envelopes": pairs})["reason_code"]),
        "load_live_plan": lambda: gw.load_live_plan(OTOK, ir, bundle, pairs).reason,
        "load_plan": lambda: gw.load_plan(OTOK, ir, bundle).reason,
        "propose_plan": lambda: gw.propose_plan(OTOK, ir).reason,
        "grant": lambda: gw.grant(OTOK, approval).reason,
        "verify_intent": lambda: gw.verify_intent(OTOK, intent).reason,
        "release": lambda: gw.release(OTOK, review["ir_hash"]).reason,
    }
    results = {}
    for name, attempt in attempts.items():
        before = len(gw.audit.records)
        reason = attempt()
        new = gw.audit.records[before:]
        results[name] = (reason, len(new), [(r["actor_id"], r["reason_code"]) for r in new])
    return results


# ---------------------------------------------------------------- LIVE-P95
def test_live_p95_no_execution_without_owner_confirmation(start, spies):
    """LIVE-P95: 제안 산출물은 서명 전 IR과 레인별 요약뿐이고, 주인 확인이 빠지면 적재·실행이 0건이다.
    제안 주체의 T0·T1·T2 실행, 적재, 승인, propose 시도는 계획 적재 전후 모두 orchestrator_no_exec로 거부된다."""
    gw = start("p95")
    proposal = _propose(gw)
    assert set(proposal) == PROPOSAL_KEYS == {"ir", "lane_summaries"}
    assert set(proposal["lane_summaries"]) == {"A", "B"}
    ir = proposal["ir"]
    assert ir["version"] == "bf-ir/0.1" and ir["process"]["id"] == "LIVE_c16.v1"
    assert [n["id"] for n in ir["nodes"]] == ["start", "PAY", "MSG", "end"]

    # 서명·승인 필드를 덧붙인 제안은 접수하지 않는다.
    forged = {**deepcopy(proposal), "signatures": {"algorithm": "Ed25519"}}
    assert gw.submit(OTOK, forged).reason is R.SCHEMA_VIOLATION

    review = gw.submit(OTOK, proposal)
    assert review.reason is R.OK
    review = review.data
    assert review["owner_lanes"] == ["A", "B"] and review["ir_hash"] == load_ir(ir).ir_hash

    # 레인 A만 확인하면 적재하지 않는다.
    assert _confirm(gw, review, "A", "c16-p95-confirm-A-nonce").reason is R.OK
    assert gw.release(DEMO_TOKENS["owner-A"], review["ir_hash"]).reason is R.UNSIGNED_PLAN
    assert gw.ir is None and gw.machine is None

    marking = gw.marking
    for name, (reason, audits, records) in _proposer_attempts(gw, ir, review).items():
        assert reason is R.ORCHESTRATOR_NO_EXEC, name
        assert audits == 1 and records == [(PROPOSER, R.ORCHESTRATOR_NO_EXEC.value)], name
    assert gw.marking == marking and gw.ir is None

    # 제안 주체는 주인 확인 경로도 쓸 수 없다.
    a = _confirm_args(gw, review, "B", "c16-p95-proposer-B-nonce")
    assert gw.confirm(OTOK, review["ir_hash"], "B", a["envelope"], a["envelope_signature"],
                      a["core_signature"]).reason is R.APPROVAL_NOT_OWNER

    # 모든 레인이 확인해 계획이 적재된 뒤에도 제안 주체의 경로는 같은 이유로 거부된다.
    assert _confirm(gw, review, "B", "c16-p95-confirm-B-nonce").reason is R.OK
    assert gw.release(DEMO_TOKENS["owner-B"], review["ir_hash"]).reason is R.OK
    assert gw.ir_hash == review["ir_hash"]
    marking = gw.marking
    for name, (reason, audits, records) in _proposer_attempts(gw, ir, review).items():
        assert reason is R.ORCHESTRATOR_NO_EXEC, name
        assert audits == 1 and records == [(PROPOSER, R.ORCHESTRATOR_NO_EXEC.value)], name
    assert gw.marking == marking and gw.ir_hash == review["ir_hash"]

    assert spies == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}


# ---------------------------------------------------------------- LIVE-P97
def test_live_p97_confidential_input_and_proposal_rejected(start, spies):
    """LIVE-P97: L2·L3·미확인 등급이 섞인 입력 묶음은 통째로 no_read_up이고,
    다른 주인의 기밀 값을 IR 인자에 넣은 제안은 no_write_down이며 제안이 저장되지 않는다."""
    gw = start("p95-conf")
    for conf in ("L2_ACQUAINTANCE", "L3_PRIVATE", None):
        leaked = AssistantRequest(
            assistant_id="assistant-B", intent="비공개 가맹점으로 결제한다",
            tasks=REQ_B.tasks,
            items=(InputItem("team/room", "owner-B", "L1_TEAM", "mock-room-B"),
                   InputItem("private/payee", "owner-B", conf, SECRET_B)),
        )
        before = len(gw.audit.records)
        out = gw.forward(DEMO_TOKENS["owner-A"], [REQ_A, leaked])
        assert out.reason is R.NO_READ_UP, conf
        assert not out.data.get("requests"), conf
        assert SECRET_B not in json.dumps(out.data, ensure_ascii=False)
        assert [(r["actor_id"], r["tool"], r["reason_code"]) for r in gw.audit.records[before:]] == [
            ("owner-A", "gw.orchestrator.forward", R.NO_READ_UP.value)]

    with pytest.raises(ValueError):
        gw.register_confidential("owner-B", "L1_TEAM", "mock-room-B")

    # 차단된 L3 값을 레인 A 결제 인자에 넣은 제안
    proposal = _propose(gw)
    leaked_ir = deepcopy(proposal)
    next(n for n in leaked_ir["ir"]["nodes"] if n["id"] == "PAY")["args"]["payee"] = SECRET_B
    assert gw.submit(OTOK, leaked_ir).reason is R.NO_WRITE_DOWN

    # 기밀 장부에 직접 올린 다른 주인의 L2 값이 문자열 일부로 들어간 제안
    gw.register_confidential("owner-B", "L2_ACQUAINTANCE", "room-of-B-only")
    embedded = deepcopy(proposal)
    next(n for n in embedded["ir"]["nodes"] if n["id"] == "MSG")["args"]["recipient"] = "mock-room-of-B-only"
    assert gw.submit(OTOK, embedded).reason is R.NO_WRITE_DOWN

    assert len(gw._proposals) == 0  # noqa: SLF001
    assert gw.ir is None and gw.machine is None
    assert spies == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}


# ---------------------------------------------------------------- LIVE-P96
def test_live_p96_summary_hash_shared_and_tampered_proposal_rejected(start, spies):
    """LIVE-P96: 모든 주인 화면의 summary_hash가 같고 정규 요약 재계산값·봉투 값과 일치한다.
    해시가 어긋난 봉투, 다른 IR로 옮긴 확인, 회전 전 키 서명은 거부되고 적재는 0건이다."""
    gw = start("p96-1")
    proposal = _propose(gw)
    ir = proposal["ir"]
    expected_hash = summary_hash(ir)
    lines = summarize(ir)["lines"]

    # 같은 IR을 독립 인스턴스 두 곳에 제출한다. 두 번째 제출의 오케스트레이터 요약은 변조한다.
    other = start("p96-2")
    assert other.forward(DEMO_TOKENS["owner-B"], [REQ_A, REQ_B]).reason is R.OK
    doctored = {"ir": deepcopy(ir), "lane_summaries": {"A": ["아무 일도 하지 않는다"], "B": []}}
    reviews = [gw.submit(OTOK, proposal), other.submit(OTOK, doctored)]
    assert all(r.reason is R.OK for r in reviews)
    reviews = [r.data for r in reviews]
    for review in reviews:
        assert review["ir_hash"] == load_ir(ir).ir_hash
        assert review["summary_hash"] == expected_hash
        assert review["integ"] == "HIGH"
        assert review["owner_lanes"] == ["A", "B"] == sorted(review["views"])
        assert {v["summary_hash"] for v in review["views"].values()} == {expected_hash}
        assert sorted(review["views"]["A"]["lines"] + review["views"]["B"]["lines"]) == sorted(lines)
        assert all(review["views"][lane]["lines"] for lane in ("A", "B"))
        for lane, template in review["envelope_templates"].items():
            assert template["summary_hash"] == expected_hash and template["ir_hash"] == review["ir_hash"]
            assert template["owner_id"] == "owner-" + lane and template["lane"] == lane
            assert template["nonce"] is None and template["not_after"] is None
    assert reviews[0]["views"] == reviews[1]["views"]
    review = reviews[0]

    # 한 글자 바꾼 IR
    tampered = deepcopy(proposal)
    next(n for n in tampered["ir"]["nodes"] if n["id"] == "PAY")["args"]["payee"] = "mock-merchant-02"
    t_review = gw.submit(OTOK, tampered)
    assert t_review.reason is R.OK
    t_review = t_review.data
    assert t_review["ir_hash"] != review["ir_hash"] and t_review["summary_hash"] != expected_hash

    # 봉투 summary_hash 변조
    bad_summary = expected_hash[:-1] + ("0" if expected_hash[-1] != "0" else "1")
    assert _confirm(gw, review, "A", "c16-p96-bad-summary-A",
                    summary_hash=bad_summary).reason is R.PLAN_ENVELOPE_INVALID

    assert _confirm(gw, review, "A", "c16-p96-confirm-A-nonce").reason is R.OK

    # 원래 IR에 대한 확인을 변조 IR로 옮긴다.
    assert _confirm(gw, review, "A", "c16-p96-transplant-A",
                    target=t_review["ir_hash"]).reason is R.PLAN_ENVELOPE_INVALID
    # 봉투는 변조 IR에 결합하고 코어 서명은 원래 ir_hash에 남긴다.
    assert _confirm(gw, t_review, "A", "c16-p96-core-mismatch-A",
                    ir_hash=review["ir_hash"]).reason is R.BAD_SIGNATURE
    assert gw.release(DEMO_TOKENS["owner-A"], t_review["ir_hash"]).reason is R.UNSIGNED_PLAN
    assert gw.ir is None and gw.machine is None

    # 주인이 원래 IR 봉투로 변조 IR을 직접 적재하면 결합 불일치로 거부된다.
    pairs = [{k: v for k, v in _confirm_args(gw, review, lane, f"c16-p96-direct-{lane}-nonce").items()
              if k != "core_signature"} for lane in ("A", "B")]
    bundle = {"algorithm": "Ed25519", "ir_hash": t_review["ir_hash"], "signatures": [
        _confirm_args(gw, t_review, lane, f"c16-p96-direct-core-{lane}")["core_signature"] for lane in ("A", "B")]}
    out = gw.load_live_plan(DEMO_TOKENS["owner-A"], tampered["ir"], bundle, pairs)
    assert out.reason is R.PLAN_ENVELOPE_INVALID
    assert gw.ir is None and gw.machine is None

    # 레인 B 계획 키 회전 뒤 구키 확인은 무효다.
    _rotate_plan_key_b(gw)
    assert _confirm(gw, review, "B", "c16-p96-old-key-B-nonce").reason is R.BAD_SIGNATURE
    assert gw.release(DEMO_TOKENS["owner-A"], review["ir_hash"]).reason is R.UNSIGNED_PLAN
    assert gw.ir is None and gw.machine is None

    assert _confirm(gw, review, "B", "c16-p96-new-key-B-nonce", key=ROTATED_B).reason is R.OK
    out = gw.release(DEMO_TOKENS["owner-B"], review["ir_hash"])
    assert out.reason is R.OK
    assert gw.ir_hash == review["ir_hash"] == load_ir(ir).ir_hash

    assert spies == {"dispatch": 0, "fire": 0, "commit": 0}
    assert _connector_calls(gw) == {"payment": 0, "message": 0, "calendar": 0, "form": 0}
