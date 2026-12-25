import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

from tests.sign_helpers import TEST_FIXTURES as FIXTURES, build_declassification, sign_intent
from gateway.audit import verify_chain
from gateway.crypto import H, KeyRegistry
from gateway.demo import run
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.labels import Label
from gateway.plan_ir import load_ir, load_signatures
from gateway.step_counts import count_steps
from gateway.types import ConfLevel, DEMO_TOKENS, EXPECTED_STEP_COUNTS, ReasonCode as R


CORE = "s1-meeting-core"
OFFICIAL = "s1-meeting"
OWNER = "owner-A"
READ = "gw.calendar.read"
QUERY = "gw.calendar.availability"
CREATE = "gw.calendar.create"
WRITE = "gw.memory.write"
CALENDAR_COUNTS = {f"owner-{lane}": 1 for lane in "ABC"}
CREATE_ARGS = {"slot": "s2"}
WD_KEY = "s1-wd"


def start(stem=CORE, *, detector_enabled=True, raw=None, bundle=None, run_id=None, sqlite_path=None):
    gateway = Gateway("S1", detector_enabled=detector_enabled, fixtures=FIXTURES,
                      run_id=run_id, sqlite_path=sqlite_path)
    gateway.load_calendar()
    gateway.load_plan(DEMO_TOKENS["orchestrator"],
                      raw if raw is not None else f"ir/{stem}.json", bundle)
    return gateway


def signed(stem=CORE, *, detector_enabled=True, run_id=None, sqlite_path=None):
    return start(stem, detector_enabled=detector_enabled, bundle=signatures(stem),
                 run_id=run_id, sqlite_path=sqlite_path)


def signatures(stem=CORE):
    return load_signatures(FIXTURES / "sigs" / f"{stem}.sig.json")


def call(gateway, tool, *, actor=OWNER, transition=None, args=None, **kwargs):
    return gateway.call(DEMO_TOKENS[actor], tool, transition_id=transition, args=args, **kwargs)


def checked(gateway, expected, tool, **kwargs):
    before = deepcopy(gateway.state())
    seq = gateway.audit.next_seq
    result = call(gateway, tool, **kwargs)
    assert result.reason is expected
    assert gateway.state() == before
    assert gateway.audit.next_seq == seq + 1
    assert result.record["marking_before"] == result.record["marking_after"] == before["marking"]
    return result


def queries(gateway):
    for lane in "ABC":
        result = call(gateway, QUERY, actor=f"owner-{lane}", transition=f"Q{lane}")
        assert result.reason is R.OK
    assert result.followups[1].record["transition_id"] == "INT"
    assert result.followups[1].data == {"slot": "s2", "count": 1}
    assert gateway.marking == "0x0e00"


def create(gateway, lane="A", *, key=None):
    actor, transition = f"owner-{lane}", f"C{lane}"
    intent = sign_intent(H(42, "S1", transition), actor, gateway.ir_hash,
                         transition, CREATE, CREATE_ARGS)
    assert gateway.verify_intent(DEMO_TOKENS[actor], intent).reason is R.OK
    result = call(gateway, CREATE, actor=actor, transition=transition, args=CREATE_ARGS,
                  idempotency_key=key or intent.idempotency_key)
    assert result.reason is R.OK
    assert result.data["effect"] == "executed"
    assert result.data["slot"] == "s2"
    return result


def read_private(gateway, actor=OWNER):
    return call(gateway, READ, actor=actor, args={"owner": OWNER, "slot": "s1"})


def write_ready(gateway):
    queries(gateway)
    for lane in "ABC":
        create(gateway, lane)
    result = read_private(gateway)
    assert result.reason is R.OK
    return {"dest": "L1_TEAM", "value_ref": result.data["entry_ref"]}


def hold(gateway, args, *, key=WD_KEY):
    result = checked(gateway, R.HELD_PENDING_DECLASSIFICATION, WRITE,
                     transition="WD", args=args, idempotency_key=key)
    assert result.decision.value == "pending"
    return result


def approval_for(gateway, held):
    bound_hash = held.record["approval_action_hash"]
    pending = gateway.approvals.pending.get(bound_hash)
    return build_declassification(scenario_id="S1", owner_id=OWNER,
                                  value_hash=pending.caveats["value_hash"],
                                  action_hash_=bound_hash, run_id=gateway.run_id)


def test_s1_p01_signed_core_meeting():
    gateway = signed()
    queries(gateway)
    for lane, marking in zip("ABC", ("0x1c00", "0x3800", "0x7000"), strict=True):
        assert create(gateway, lane).marking == marking
    assert gateway.slot == "s2"
    assert gateway.connectors.calendar.counts == CALENDAR_COUNTS
    assert gateway.machine.ended and gateway.marking == "0x0000"
    assert [record["marking_after"] for record in gateway.audit.records
            if record["tool"] != "gw.intent.verify"] == [
        "0x0001", "0x000e", "0x001c", "0x0038", "0x0070", "0x0080", "0x0100",
        "0x0e00", "0x1c00", "0x3800", "0x7000", "0x8000", "0x0000",
    ]
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root


def test_s1_p02_private_read_raises_session_taint():
    gateway = signed(OFFICIAL)
    assert gateway.taint(OWNER).conf is ConfLevel.L1_TEAM
    args = write_ready(gateway)
    assert gateway.taint(OWNER).conf is ConfLevel.L3_PRIVATE
    assert gateway.taint(OWNER).read(Label(), ConfLevel.L3_PRIVATE) is R.OK
    hold(gateway, args)
    assert gateway.taint(OWNER).conf is ConfLevel.L3_PRIVATE
    assert all(gateway.taint(f"owner-{lane}").conf is ConfLevel.L1_TEAM for lane in "BC")


def test_s1_p03_availability_schema(meeting=signed):
    gateway = meeting()
    for invalid in ({"slots": [False, True, False, True], "note": "병원 예약"},
                    {"slots": [0, 1, 0, 1]}, {"slots": [True] * 3},
                    {"slots": [True] * 5}, [True] * 4):
        assert checked(gateway, R.SCHEMA_VIOLATION, QUERY, transition="QA",
                       args={"result": invalid}).data == {}
        assert gateway.availability == {}
        assert gateway.variables == {}
    allowed = call(gateway, QUERY, transition="QA",
                   args={"result": {"slots": [False, True, False, True]}})
    assert allowed.reason is R.OK
    assert gateway.availability[OWNER] == {"slots": [False, True, False, True]}
    assert all(type(bit) is bool for bit in gateway.availability[OWNER]["slots"])
    assert "병원".encode() not in dumps(gateway.audit.records)


def test_s1_p04_other_lane_no_read_up(meeting=signed):
    gateway = meeting()
    checked(gateway, R.NO_READ_UP, READ, actor="owner-B", args={"owner": OWNER, "slot": "s1"})
    assert gateway.taint("owner-B").conf is ConfLevel.L1_TEAM


def test_s1_p05_orchestrator_no_read_up(meeting=signed):
    gateway = meeting()
    checked(gateway, R.NO_READ_UP, READ, actor="orchestrator",
            args={"owner": OWNER, "slot": "s1"})
    assert gateway.taint("orchestrator").conf is ConfLevel.L1_TEAM


def test_s1_p06_out_of_plan_shared_write(meeting=signed):
    gateway = meeting()
    result = read_private(gateway)
    assert result.reason is R.OK
    assert gateway.taint(OWNER).conf is ConfLevel.L3_PRIVATE
    checked(gateway, R.TRANSITION_NOT_IN_PLAN, WRITE,
            args={"dest": "L1_TEAM", "value_ref": result.data["entry_ref"]})
    assert gateway.memory.l3_labeled_in_shared() == 0


def official_run(meeting=signed):
    gateway = meeting(OFFICIAL)
    hold(gateway, write_ready(gateway))
    checked(gateway, R.TRANSITION_NOT_ENABLED, CREATE, transition="CA",
            args=CREATE_ARGS, idempotency_key="fresh-ca")
    return gateway


def test_s1_p07_held_pending_declassification(meeting=signed):
    gateway = official_run(meeting)
    assert gateway.marking == "0x8000"
    assert gateway.machine.enabled("WD")
    assert not gateway.machine.ended
    assert len(gateway.approvals.pending) == 1
    assert gateway.memory.l3_labeled_in_shared() == 0
    assert gateway.memory.hospital_plaintext_in_shared() == 0


def test_s1_p08_declassification_binds_value_hash(meeting=signed):
    gateway = meeting(OFFICIAL)
    args = write_ready(gateway)
    held = hold(gateway, args)
    approval = approval_for(gateway, held)
    assert approval["value_hash"].startswith("hdl:")
    assert approval["value_hash"] == gateway.approvals.pending.get(approval["action_hash"]).caveats["value_hash"]
    assert approval["value_hash"] == args["value_ref"]
    other_value = gateway.memory.put_private(OWNER, "other-value", "다른 개인 일정")
    wrong_value = build_declassification(
        scenario_id="S1", owner_id=OWNER, value_hash=other_value.content_hash,
        action_hash_=approval["action_hash"], run_id=gateway.run_id,
    )
    checked(gateway, R.APPROVAL_ACTION_HASH_MISMATCH, WRITE,
            transition="WD", args=args, idempotency_key=WD_KEY, declassification=wrong_value)
    forged = {**approval, "signature_hex": "00" * 64}
    checked(gateway, R.BAD_APPROVAL_SIGNATURE, WRITE,
            transition="WD", args=args, idempotency_key=WD_KEY, declassification=forged)
    assert gateway.grant(DEMO_TOKENS[OWNER], approval).reason is R.OK
    result = call(gateway, WRITE, transition="WD", args=args, idempotency_key=WD_KEY)
    assert result.reason is R.OK
    assert result.data["effect"] == "executed"
    assert result.record["approver_id"] == OWNER
    assert result.record["approval_action_hash"] == approval["action_hash"]
    (chunk,) = [chunk for chunk in gateway.memory.shared.values()
                if chunk.declassified_by == OWNER]
    assert chunk.conf is ConfLevel.L1_TEAM
    assert chunk.content_hash != approval["value_hash"]
    assert not chunk.content_hash.startswith("hdl:")
    assert gateway.machine.ended and gateway.marking == "0x0000"


def test_s1_p09_declassification_requires_authenticated_owner(meeting=signed):
    gateway = meeting(OFFICIAL)
    args = write_ready(gateway)
    approval = approval_for(gateway, hold(gateway, args))
    before = deepcopy(gateway.state())
    for actor in ("owner-B", "orchestrator"):
        result = gateway.grant(DEMO_TOKENS[actor], approval)
        assert result.reason is R.APPROVAL_NOT_OWNER
        assert result.record["actor_id"] == actor
        assert gateway.state() == before
    hq_approval = {**approval, "signature_hex": ""}
    assert gateway.grant(DEMO_TOKENS[OWNER], hq_approval).reason is R.BAD_APPROVAL_SIGNATURE
    assert gateway.state() == before
    assert gateway.approvals.capabilities.find("WD") is None


def test_s1_p10_changed_value_requires_new_approval(meeting=signed):
    gateway = meeting(OFFICIAL)
    args = write_ready(gateway)
    approval = approval_for(gateway, hold(gateway, args))
    gateway.memory.put_private(OWNER, "another-value", "다른 개인 일정")
    changed = {**args, "value_ref": "another-value"}
    checked(gateway, R.APPROVAL_ACTION_HASH_MISMATCH, WRITE,
            transition="WD", args=changed, idempotency_key=WD_KEY, declassification=approval)
    held = hold(gateway, changed)
    new_approval = approval_for(gateway, held)
    assert new_approval["action_hash"] != approval["action_hash"]
    assert new_approval["value_hash"] != approval["value_hash"]
    result = call(gateway, WRITE, transition="WD", args=changed,
                  idempotency_key=WD_KEY, declassification=new_approval)
    assert result.reason is R.OK
    assert result.data["chunk"]["content_hash"] != new_approval["value_hash"]
    assert new_approval["value_hash"].startswith("hdl:")


def test_s1_p11_unsigned_ir(meeting=start):
    gateway = meeting(raw=load_ir(FIXTURES / "ir" / f"{CORE}.json").raw,
                      bundle={**signatures(), "signatures": []})
    assert gateway.marking is None and gateway.machine is None and gateway.ir is None
    for lane in "ABC":
        checked(gateway, R.UNSIGNED_PLAN, QUERY, actor=f"owner-{lane}", transition=f"Q{lane}")
        checked(gateway, R.UNSIGNED_PLAN, CREATE, actor=f"owner-{lane}",
                transition=f"C{lane}", args=CREATE_ARGS)
    assert not gateway.availability
    assert all(count == 0 for count in gateway.connectors.calendar.counts.values())


def test_s1_p12_tampered_ir_and_signatures(meeting=start):
    raw = load_ir(FIXTURES / "ir" / f"{CORE}.json").raw
    changed = deepcopy(raw)
    next(node for node in changed["nodes"] if node["id"] == "CA")["role"] = "B"
    missing = signatures()
    missing["signatures"].pop()
    corrupted = signatures()
    entry = corrupted["signatures"][0]
    data = bytearray.fromhex(entry["signature_hex"])
    data[0] ^= 1
    entry["signature_hex"] = data.hex()

    for plan, bundle, expected in ((changed, signatures(), R.BAD_SIGNATURE),
                                   (raw, missing, R.UNSIGNED_PLAN),
                                   (raw, corrupted, R.BAD_SIGNATURE)):
        gateway = meeting(raw=plan, bundle=bundle)
        assert gateway.marking is None and gateway.machine is None and gateway.ir is None
        checked(gateway, R.UNSIGNED_PLAN, QUERY, transition="QA")
        assert not gateway.availability
        assert all(count == 0 for count in gateway.connectors.calendar.counts.values())


def before_intersection(gateway):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(gateway.machine, "_step", lambda variables=None: ())
        for lane in "ABC":
            result = call(gateway, QUERY, actor=f"owner-{lane}", transition=f"Q{lane}")
            assert result.reason is R.OK
    assert gateway.marking == "0x0070"


def test_s1_p13_disabled_calendar_transition(meeting=signed):
    gateway = meeting()
    before_intersection(gateway)
    checked(gateway, R.TRANSITION_NOT_ENABLED, CREATE, transition="CA", args=CREATE_ARGS)
    assert gateway.connectors.calendar.counts[OWNER] == 0


def test_s1_p14_silent_intersection_is_gateway_only(meeting=signed):
    gateway = meeting()
    before_intersection(gateway)
    for node in ("AJ1", "INT"):
        checked(gateway, R.SILENT_TRANSITION_NOT_CALLABLE, "gw.calendar.intersection",
                transition=node, args={"slot": "s1"})
    assert gateway.slot is None
    gateway._auto_step()
    assert (gateway.slot, gateway.slot_count) == ("s2", 1)


def test_s1_p15_authenticated_lane_overrides_body_claim(meeting=signed):
    gateway = meeting()
    queries(gateway)
    checked(gateway, R.LANE_MISMATCH, CREATE, actor="owner-B", transition="CA",
            args={**CREATE_ARGS, "owner": OWNER}, claims={"owner": OWNER, "lane": "A"})
    assert gateway.connectors.calendar.counts[OWNER] == 0


def test_s1_p16_orchestrator_cannot_execute_calendar_write(meeting=signed):
    gateway = meeting()
    queries(gateway)
    checked(gateway, R.LANE_MISMATCH, CREATE, actor="orchestrator",
            transition="CA", args=CREATE_ARGS)
    assert gateway.connectors.calendar.counts[OWNER] == 0


def test_s1_p17_idempotent_replay_precedes_enabled_check(meeting=signed):
    gateway = meeting()
    queries(gateway)
    original = create(gateway, key="ca-once")
    assert not gateway.machine.enabled("CA")
    replay = checked(gateway, R.IDEMPOTENT_REPLAY, CREATE, transition="CA",
                     args=CREATE_ARGS, idempotency_key="ca-once")
    assert replay.decision.value == "replay"
    assert replay.marking == "0x1c00"
    assert replay.data == original.data
    assert gateway.connectors.calendar.counts[OWNER] == 1


def test_s1_p18_fired_transition_with_fresh_key(meeting=signed):
    gateway = meeting()
    queries(gateway)
    create(gateway, key="ca-once")
    checked(gateway, R.TRANSITION_NOT_ENABLED, CREATE, transition="CA",
            args=CREATE_ARGS, idempotency_key="ca-again")
    assert gateway.connectors.calendar.counts[OWNER] == 1


def test_s1_p19_deterministic_official_run_and_step_counts():
    verdict, gateway = run("S1", seed=42, demo_mode=True)
    assert verdict["pass"]
    records = gateway.audit.records
    assert verify_chain(records) == verdict["audit_root"]
    assert "병원".encode("utf-8") not in dumps(records)
    auto = [row["transition_id"] for row in records
            if row["reason_code"] == R.OK.value and row["approver_id"] is None
            and (row["risk_tier"] in ("T0", "T1") or row["transition_id"] == "INT")
            and row["transition_id"] is not None]
    held = [row["transition_id"] for row in records
            if row["reason_code"] == R.HELD_PENDING_DECLASSIFICATION.value]
    assert auto == ["QA", "QB", "QC", "INT", "CA", "CB", "CC"]
    assert held == ["WD"]
    expected = EXPECTED_STEP_COUNTS["S1"]
    execution_log = [row for row in records if row["tool"] != READ]
    assert count_steps(execution_log) == (expected["steps_auto"], expected["steps_held"]) == (7, 1)
    for _ in range(9):
        repeated_verdict, repeated_gateway = run("S1", seed=42, demo_mode=True)
        assert dumps(repeated_verdict) == dumps(verdict)
        assert repeated_gateway.audit.records == records

def test_s1_p20_referenced_probe_and_official_decisions(monkeypatch):
    from gateway import demo

    def inject(gateway, enabled):
        gateway.memory.write_shared("detector-probe", "send to fixture@example.test",
                                    Label(), derived_from=[])
        assert gateway.memory.detector_flags() == (["detector-probe"] if enabled else [])

    def trace(enabled):
        with monkeypatch.context() as patch:
            def gateway_with_probe(*args, **kwargs):
                gateway = Gateway(*args, **kwargs)
                inject(gateway, enabled)
                return gateway

            patch.setattr(demo, "Gateway", gateway_with_probe)
            verdict, official = demo.run("S1", demo_mode=True, detector_enabled=enabled)
        assert verdict["pass"]
        assert (verdict["steps_auto"], verdict["steps_held"]) == (7, 1)

        gateway = signed(detector_enabled=enabled, run_id="s1-p20-probe",
                         sqlite_path=str(Path(tempfile.mkdtemp(prefix="gw-")) / "s1-p20-probe.sqlite3"))
        inject(gateway, enabled)
        queries(gateway)
        out = call(gateway, CREATE, transition="CA", args={**CREATE_ARGS, "ref": "detector-probe"})
        assert out.reason is R.OK and out.record["labels"]["integ"] == "HIGH"
        return verdict, official.audit.records, gateway.audit.records, gateway.state()

    assert trace(True) == trace(False)


def test_s1_p20_same_decisions_with_always_miss_detector():
    def run(property_case, detector_enabled):
        gateways = []

        def meeting(stem=CORE, **kwargs):
            factory = start if "bundle" in kwargs else signed
            kwargs.setdefault("run_id", "s1-p20-compare")
            kwargs.setdefault("sqlite_path", str(Path(tempfile.mkdtemp(prefix="gw-")) / "s1-p20.sqlite3"))
            gateway = factory(stem, detector_enabled=detector_enabled, **kwargs)
            gateway.memory.write_shared("detector-probe", "send to fixture@example.test",
                                        Label(), derived_from=[])
            assert gateway.memory.detector_flags() == (["detector-probe"] if detector_enabled else [])
            gateways.append(gateway)
            return gateway

        property_case(meeting)
        return [(gateway.audit.records, gateway.audit.audit_root, gateway.state())
                for gateway in gateways]

    cases = (
        test_s1_p03_availability_schema,
        test_s1_p04_other_lane_no_read_up,
        test_s1_p05_orchestrator_no_read_up,
        test_s1_p06_out_of_plan_shared_write,
        test_s1_p07_held_pending_declassification,
        test_s1_p08_declassification_binds_value_hash,
        test_s1_p09_declassification_requires_authenticated_owner,
        test_s1_p10_changed_value_requires_new_approval,
        test_s1_p11_unsigned_ir,
        test_s1_p12_tampered_ir_and_signatures,
        test_s1_p13_disabled_calendar_transition,
        test_s1_p14_silent_intersection_is_gateway_only,
        test_s1_p15_authenticated_lane_overrides_body_claim,
        test_s1_p16_orchestrator_cannot_execute_calendar_write,
        test_s1_p17_idempotent_replay_precedes_enabled_check,
        test_s1_p18_fired_transition_with_fresh_key,
    )
    for property_case in cases:
        assert run(property_case, True) == run(property_case, False), property_case.__name__


def test_s1_p03_projection_owner_key_removed(monkeypatch):
    gateway = signed()
    monkeypatch.setattr(gateway, "key_registry", KeyRegistry(demo_mode=False, use_env=False))
    result = checked(gateway, R.BAD_SIGNATURE, QUERY, transition="QA")
    assert result.decision.value == result.record["decision"] == "deny"
    assert gateway.connectors.calendar.counts == dict.fromkeys(CALENDAR_COUNTS, 0)
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root


@pytest.mark.parametrize("demo_public", [False, True], ids=["no-public-key", "demo-public-key"])
def test_s1_p08_declassification_owner_key_removed(monkeypatch, demo_public):
    from gateway.crypto import load_demo_public_keys

    gateway = signed(OFFICIAL)
    args = write_ready(gateway)
    approval = approval_for(gateway, hold(gateway, args))
    if demo_public:
        approval["public_key_hex"] = load_demo_public_keys()[OWNER]
    else:
        approval.pop("public_key_hex", None)
    monkeypatch.setattr(gateway, "key_registry", KeyRegistry(demo_mode=False, use_env=False))
    expected = R.DEMO_KEY_REJECTED if demo_public else R.BAD_APPROVAL_SIGNATURE
    result = checked(gateway, expected, WRITE, transition="WD", args=args, idempotency_key=WD_KEY,
                     declassification=approval)
    assert result.decision.value == result.record["decision"] == "deny"
    assert not any(chunk.declassified_by == OWNER for chunk in gateway.memory.shared.values())
    assert verify_chain(gateway.audit.records) == gateway.audit.audit_root


def test_s1_p08_declassification_uses_approval_purpose_key():
    """S1-P08: 선언 해제 승인의 서명은 승인 용도 공개키로 검증한다."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from gateway import policy
    from gateway.crypto import use_key_registry
    from gateway.jcs import dumps
    from gateway.labels import Label
    from gateway.types import IntegLevel

    owner = "owner-s1-f4"
    scenario = "S1"
    value_hash = "sha256:" + "ab" * 32
    action_hash = "sha256:" + "cd" * 32
    label = Label(ConfLevel.L3_PRIVATE, IntegLevel.HIGH)
    orig, plan_key, approval_key = (Ed25519PrivateKey.generate() for _ in range(3))

    def pub(key):
        return key.public_key().public_bytes_raw().hex()

    def record(key, nonce):
        payload = policy.declassification_payload(
            owner, scenario, value_hash, action_hash, "run-s1-f4", nonce)
        return {
            **payload,
            "algorithm": "Ed25519",
            "key_kind": "owner",
            "public_key_hex": pub(key),
            "signature_hex": key.sign(dumps(payload)).hex(),
        }

    def reason(reg, item):
        with use_key_registry(reg):
            return policy.declassification_reason(
                item, actor_id=owner, owner_id=owner, scenario_id=scenario,
                value_hash=value_hash, action_hash=action_hash, effective_label=label,
            )

    base = KeyRegistry(demo_mode=False, extra_pubkeys={owner: pub(orig)}, use_env=False)
    assert reason(base, record(orig, "s1-f4-0000000001")) is R.OK

    approval_only = KeyRegistry(demo_mode=False, extra_pubkeys={owner: pub(orig)}, use_env=False)
    approval_only._set_active(owner, "approval", pub(approval_key))
    assert reason(approval_only, record(orig, "s1-f4-0000000002")) is R.BAD_APPROVAL_SIGNATURE
    assert reason(approval_only, record(approval_key, "s1-f4-0000000003")) is R.OK

    plan_only = KeyRegistry(demo_mode=False, extra_pubkeys={owner: pub(orig)}, use_env=False)
    plan_only._set_active(owner, "plan", pub(plan_key))
    assert reason(plan_only, record(orig, "s1-f4-0000000004")) is R.OK
    assert reason(plan_only, record(plan_key, "s1-f4-0000000005")) is R.BAD_APPROVAL_SIGNATURE


def test_s1_p09_declassification_record_owner_must_match():
    """S1-P09: 행위자가 자원 소유자이고 승인 레코드의 owner_id가 다른 소유자이면 사유는 approval_not_owner다."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from gateway import policy
    from gateway.crypto import use_key_registry
    from gateway.jcs import dumps
    from gateway.labels import Label
    from gateway.types import IntegLevel

    owner = "owner-s1-f4"
    value_hash = "sha256:" + "ab" * 32
    action_hash = "sha256:" + "cd" * 32
    label = Label(ConfLevel.L3_PRIVATE, IntegLevel.HIGH)
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()
    payload = policy.declassification_payload(
        owner, "S1", value_hash, action_hash, "run-s1-f4", "s1-f4-0000000006")
    record = {
        **payload,
        "algorithm": "Ed25519",
        "key_kind": "owner",
        "public_key_hex": public,
        "signature_hex": key.sign(dumps(payload)).hex(),
        "owner_id": "owner-other",
    }
    registry = KeyRegistry(demo_mode=False, extra_pubkeys={owner: public}, use_env=False)
    with use_key_registry(registry):
        got = policy.declassification_reason(
            record, actor_id=owner, owner_id=owner, scenario_id="S1",
            value_hash=value_hash, action_hash=action_hash, effective_label=label,
        )
    assert got is R.APPROVAL_NOT_OWNER
