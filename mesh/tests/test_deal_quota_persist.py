"""LIVE-P290, LIVE-P291, LIVE-P292: deal-offer 판정 횟수의 재시작 유지."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from conftest import Net

from mesh.common import read_json, text_hash, write_private_json
from mesh.private_node import DEAL_QUOTA_NAME
from mesh.rules.deal_offer import PHRASES, RULE_ID
from mesh.scenarios import b2_deal
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
_FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m6-state.json"
_BROKEN = (
    b"{",
    b"",
    b"\xff",
    b"[]",
    b"null",
    b"{}",
    b'{"seen": []}',
    b'{"seen": {"offer-60": 1}}',
    b'{"seen": {"offer-60": true, "offer-60": false}}',
    b'{"seen": {"nope": true}}',
    b'{"seen": {"offer-60": true}, "extra": 1}',
    b'{"seen": {"offer-50": true, "offer-55": true, "offer-60": true}}',
)


def _quota_path(net: Net, node: str) -> Path:
    return net.dir / NODE_DIRS[node] / DEAL_QUOTA_NAME


def _plant(net: Net, node: str, payload: bytes) -> Path:
    directory = net.dir / NODE_DIRS[node]
    directory.mkdir(parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
    path = directory / DEAL_QUOTA_NAME
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(payload)
    os.chmod(path, 0o600)
    return path


def _set_text(net: Net, node: str, key: str, text: str) -> None:
    path = net.dir / NODE_DIRS[node] / "store.json"
    store = read_json(path)
    store["entries"][key]["text"] = text
    write_private_json(path, store)


def _write_bound(net: Net, node: str, actor: str, key: str, text: str) -> None:
    status, resp = net.req(node, "/v1/private/write", {"key": key, "body": {"text": text}}, actor)
    assert (status, resp.get("reason_code")) == (200, "ok")


def _ask(net: Net, node: str, actor: str, slot: str) -> str:
    status, resp = net.req(
        node, "/v1/private/declassify/request", {"rule_id": RULE_ID, "slot": slot}, actor)
    assert status == 202, resp
    assert (resp.get("decision"), resp.get("reason_code")) == ("pending", "pending_owner_approval")
    proposal = resp.get("proposal")
    assert isinstance(proposal, dict)
    text = proposal.get("output_text")
    assert isinstance(text, str)
    return text


def _reject(slot: str) -> str:
    won = int(slot.removeprefix("offer-")) * 10_000
    phrase = f"제시안 {won}원 거부"
    assert PHRASES[slot][1] == phrase
    return phrase


def _accept(slot: str) -> str:
    return PHRASES[slot][0]


def _deal_records(net: Net, node: str) -> list[dict]:
    return [rec for rec in net.audit(node) if rec["op"] == "declassify.request"]


def _assert_audited(records: list[dict], actor: str, slot: str, phrase: str, count: int) -> None:
    matched = [
        rec for rec in records
        if rec["key"] == f"deal-{slot}" and rec["content_hash"] == text_hash(phrase)
    ]
    assert len(matched) == count
    assert all(
        rec["actor"] == actor and rec["decision"] == "pending"
        and rec["reason_code"] == "pending_owner_approval"
        for rec in matched
    )


def test_live_p290_restart_keeps_first_judgment_and_remaining_slots(tmp_path: Path) -> None:
    """LIVE-P290: 재시작 뒤 첫 판정이 유지되고 새 슬롯 횟수가 이어지며, 막힌 슬롯도 감사에 남는다."""
    net = Net(tmp_path / "net")
    try:
        net.start("private-A", "private-B")
        _write_bound(net, "private-B", "assistant-B", "floor", "10000")
        assert _ask(net, "private-B", "assistant-B", "offer-60") == _accept("offer-60")
        assert _ask(net, "private-B", "assistant-B", "offer-60") == _accept("offer-60")
        assert _ask(net, "private-B", "assistant-B", "offer-55") == _accept("offer-55")
        assert _ask(net, "private-B", "assistant-B", "offer-50") == _reject("offer-50")
        quota_b = _quota_path(net, "private-B")
        assert stat.S_IMODE(quota_b.stat().st_mode) == 0o600
        assert read_json(quota_b) == {"seen": {"offer-55": True, "offer-60": True}}
        _assert_audited(_deal_records(net, "private-B"), "assistant-B", "offer-60", _accept("offer-60"), 2)
        _assert_audited(_deal_records(net, "private-B"), "assistant-B", "offer-55", _accept("offer-55"), 1)
        _assert_audited(_deal_records(net, "private-B"), "assistant-B", "offer-50", _reject("offer-50"), 1)

        net.stop("private-B")
        _set_text(net, "private-B", "floor", "100000000")
        net.start("private-B")
        assert _ask(net, "private-B", "assistant-B", "offer-60") == _accept("offer-60")
        assert _ask(net, "private-B", "assistant-B", "offer-55") == _accept("offer-55")
        assert _ask(net, "private-B", "assistant-B", "offer-50") == _reject("offer-50")
        assert _ask(net, "private-B", "assistant-B", "offer-45") == _reject("offer-45")
        assert read_json(quota_b) == {"seen": {"offer-55": True, "offer-60": True}}
        assert stat.S_IMODE(quota_b.stat().st_mode) == 0o600
        records_b = _deal_records(net, "private-B")
        _assert_audited(records_b, "assistant-B", "offer-60", _accept("offer-60"), 3)
        _assert_audited(records_b, "assistant-B", "offer-55", _accept("offer-55"), 2)
        _assert_audited(records_b, "assistant-B", "offer-50", _reject("offer-50"), 2)
        _assert_audited(records_b, "assistant-B", "offer-45", _reject("offer-45"), 1)

        _write_bound(net, "private-A", "assistant-A", "ceiling", "100000000")
        assert _ask(net, "private-A", "assistant-A", "offer-80") == _accept("offer-80")
        quota_a = _quota_path(net, "private-A")
        assert read_json(quota_a) == {"seen": {"offer-80": True}}
        net.stop("private-A")
        _set_text(net, "private-A", "ceiling", "10000")
        net.start("private-A")
        assert _ask(net, "private-A", "assistant-A", "offer-80") == _accept("offer-80")
        assert _ask(net, "private-A", "assistant-A", "offer-75") == _reject("offer-75")
        assert _ask(net, "private-A", "assistant-A", "offer-70") == _reject("offer-70")
        assert read_json(quota_a) == {"seen": {"offer-75": False, "offer-80": True}}
        net.stop("private-A")
        net.start("private-A")
        assert _ask(net, "private-A", "assistant-A", "offer-80") == _accept("offer-80")
        assert _ask(net, "private-A", "assistant-A", "offer-75") == _reject("offer-75")
        assert _ask(net, "private-A", "assistant-A", "offer-70") == _reject("offer-70")
        assert read_json(quota_a) == {"seen": {"offer-75": False, "offer-80": True}}
        assert stat.S_IMODE(quota_a.stat().st_mode) == 0o600
        records_a = _deal_records(net, "private-A")
        _assert_audited(records_a, "assistant-A", "offer-80", _accept("offer-80"), 3)
        _assert_audited(records_a, "assistant-A", "offer-75", _reject("offer-75"), 2)
        _assert_audited(records_a, "assistant-A", "offer-70", _reject("offer-70"), 2)
    finally:
        net.close()


def test_live_p291_corrupt_quota_rejects_new_slots(tmp_path: Path) -> None:
    """LIVE-P291: 깨진 판정 파일이면 새 슬롯은 거부 문구이고 파일은 그대로다."""
    net = Net(tmp_path / "net")
    try:
        for payload in _BROKEN:
            if "private-B" in net.procs:
                net.stop("private-B")
            path = _plant(net, "private-B", payload)
            net.start("private-B")
            _write_bound(net, "private-B", "assistant-B", "floor", "10000")
            for slot in ("offer-60", "offer-55", "offer-50"):
                assert _ask(net, "private-B", "assistant-B", slot) == _reject(slot)
                assert _ask(net, "private-B", "assistant-B", slot) == _reject(slot)
            assert path.read_bytes() == payload
        records = _deal_records(net, "private-B")
        for slot in ("offer-60", "offer-55", "offer-50"):
            matched = [
                rec for rec in records
                if rec["key"] == f"deal-{slot}" and rec["content_hash"] == text_hash(_reject(slot))
            ]
            assert len(matched) == len(_BROKEN) * 2
            assert all(rec["decision"] == "pending" and rec["reason_code"] == "pending_owner_approval"
                       for rec in matched)
        net.stop("private-B")
        net.start("private-B")
        assert _ask(net, "private-B", "assistant-B", "offer-40") == _reject("offer-40")
        assert path.read_bytes() == _BROKEN[-1]
    finally:
        net.close()


def test_live_p292_m6_same_seed_matches_fixture(tmp_path: Path) -> None:
    """LIVE-P292: seed 42, run_id m6 두 실행의 감사 루트와 mesh-run 바이트가 픽스처와 같다."""
    runs: list[bytes] = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        b2_deal.run(run_dir)
        runs.append((run_dir / "mesh-run-m6.json").read_bytes())
    assert runs[0] == runs[1]
    assert runs[0] == _FIXTURE.read_bytes()
