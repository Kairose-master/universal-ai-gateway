"""LIVE-P310, LIVE-P311, LIVE-P312, LIVE-P313, LIVE-P314: 광장 프로필과 모임 제안."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROLES
from helpers import intent_request, write_commit

from mesh.common import (
    KEY_RE, RULES, call, check_proposal, check_slot, load_bundle, proposal_hash, read_json, rule_key,
)
from mesh.meetup import MEETUP_DECLASSIFY_REASON
from mesh.launch import init
from mesh.run_demo import child_env, free_port, start_node, stop_all, wait_healthy
from mesh.shared_node import RESERVED_PREFIXES
from mesh.verify_audit import NODE_DIRS, verify_dir

_CHAR = re.compile(r"^[a-z0-9-]+$")
_PLAZA = "plaza-profile.v1"
_MEET = "meetup-propose.v1"
_INTEREST = "비밀원문7f3a"
_EXTRA = "부가필드9c2b"
_CALENDAR = "비밀일정7f3a"
_PUBLIC = (_INTEREST, _EXTRA, _CALENDAR)


def test_live_p310_plaza_rules_join_the_frozen_table() -> None:
    """LIVE-P310: 두 규칙이 표에 있고 접두사·슬롯·완성 키가 닫힌 문자 규칙을 따른다."""
    plaza = RULES[_PLAZA]
    meetup = RULES[_MEET]
    assert plaza["key_prefix"] == "plaza-"
    assert meetup["key_prefix"] == "meetup-"
    assert dict(plaza["slots"]) == {
        "board-game": ("interest", "보드게임", "00:00", "24:00"),
        "hiking": ("interest", "산책", "00:00", "24:00"),
        "coffee": ("interest", "커피", "00:00", "24:00"),
    }
    assert dict(plaza["phrases"]) == {
        "board-game": ("보드게임 관심 있음", "보드게임 관심 없음"),
        "hiking": ("산책 관심 있음", "산책 관심 없음"),
        "coffee": ("커피 관심 있음", "커피 관심 없음"),
    }
    assert dict(meetup["slots"]) == {
        "sat-1500": ("sat", "토요일 오후 3시", "15:00", "16:00"),
        "sun-1400": ("sun", "일요일 오후 2시", "14:00", "15:00"),
    }
    assert dict(meetup["phrases"]) == {
        "sat-1500": ("토요일 오후 3시 모임 제안", "토요일 오후 3시 모임 사양"),
        "sun-1400": ("일요일 오후 2시 모임 제안", "일요일 오후 2시 모임 사양"),
    }
    seen: list[str] = []
    for rule in RULES.values():
        assert set(rule["phrases"]) == set(rule["slots"])
        for ok_text, no_text in rule["phrases"].values():
            seen.extend((ok_text, no_text))
    assert len(seen) == len(set(seen))
    assert isinstance(RESERVED_PREFIXES, tuple)
    assert RESERVED_PREFIXES == tuple(rule["key_prefix"] for rule in RULES.values())
    assert {"avail-", "reply-", "deal-", "plaza-", "meetup-"} <= set(RESERVED_PREFIXES)
    for index, left in enumerate(RESERVED_PREFIXES):
        assert _CHAR.fullmatch(left)
        for right in RESERVED_PREFIXES[index + 1:]:
            assert left != right
            assert not left.startswith(right)
            assert not right.startswith(left)
    for rule_id in (_PLAZA, _MEET):
        rule = RULES[rule_id]
        assert _CHAR.fullmatch(rule["key_prefix"])
        for slot in rule["slots"]:
            assert _CHAR.fullmatch(slot)
            key = rule_key(rule_id, slot)
            assert key == rule["key_prefix"] + slot
            assert KEY_RE.match(key)
    with pytest.raises(TypeError):
        plaza["phrases"]["coffee"] = ("다른 관심 있음", "다른 관심 없음")


def test_live_p311_prefix_write_is_reserved(net) -> None:
    """LIVE-P311: plaza-와 meetup-로 시작하는 키의 일반 쓰기는 403 reserved_key다."""
    reserved = (
        "plaza-board-game", "plaza-hiking", "plaza-coffee", "plaza-extra",
        "meetup-sat-1500", "meetup-sun-1400", "meetup-x",
    )
    for key in reserved:
        direct = write_commit(net, f"p311-{key}", key, "일반 쓰기")
        status, resp = net.req("shared", "/v1/shared/commit", direct, "gateway")
        assert (status, resp["reason_code"]) == (403, "reserved_key")
        assert key not in net.shared_store().get("entries", {})
    for key, intent_id in (("plaza-board-game", "p311-gw-plaza"), ("meetup-sat-1500", "p311-gw-meetup")):
        status, resp = net.req(
            "gateway", "/v1/memory/write",
            intent_request(net, "A", intent_id, key, "일반 쓰기"), "assistant-A")
        assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "reserved_key")
        assert key not in net.shared_store().get("entries", {})
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "A", "p311-open", "note-p311", "열린 키"), "assistant-A")
    assert (status, resp["decision"]) == (200, "allow")
    assert net.shared_store()["entries"]["note-p311"]["text"] == "열린 키"
    status, resp = net.req(
        "gateway", "/v1/memory/write",
        intent_request(net, "A", "p311-plain", "plaza", "접두사 본문"), "assistant-A")
    assert (status, resp["decision"]) == (200, "allow")
    assert "plaza" in net.shared_store()["entries"]


def test_live_p312_unknown_slot() -> None:
    """LIVE-P312: 표 밖 슬롯은 unknown_slot이다."""
    outside = (
        (_PLAZA, "tue-pm"), (_PLAZA, "boardgame"), (_PLAZA, "Board-game"),
        (_PLAZA, "sat-1500"), (_MEET, "tue-1500"), (_MEET, "sat-1400"),
        (_MEET, "sun-1500"), (_MEET, "board-game"), (_MEET, ""),
    )
    for rule_id, slot in outside:
        with pytest.raises(ValueError, match="^unknown_slot$") as caught:
            check_slot(rule_id, slot)
        assert str(caught.value) == "unknown_slot"
    assert check_slot(_PLAZA, "hiking")["key_prefix"] == "plaza-"
    assert check_slot(_MEET, "sun-1400")["key_prefix"] == "meetup-"


def test_live_p313_judge_returns_a_boolean_without_entry_fields() -> None:
    """LIVE-P313: 관심 판정은 슬롯 키만 보고, 모임 판정은 겹치는 busy 일정이 없으면 True다."""
    plaza = RULES[_PLAZA]
    meetup = RULES[_MEET]
    body = {
        "text": _INTEREST, "note": _EXTRA, "day": "sat",
        "start": "15:00", "end": "16:00", "busy": True,
    }
    selected = plaza["judge"]({"board-game": body}, "board-game")
    assert selected is True and type(selected) is bool
    assert plaza["judge"]({"board-game": {"text": "다른 원문"}}, "board-game") is True
    assert plaza["judge"]({"cal-sat": body}, "board-game") is False
    assert plaza["judge"]({}, "hiking") is False
    assert plaza["judge"]({"hiking": {"text": _INTEREST}}, "coffee") is False
    assert plaza["judge"]({"coffee": {"text": _EXTRA, "selected": False}}, "coffee") is True
    assert plaza["judge"](object(), "board-game") is False
    rendered = json.dumps({"selected": selected}, ensure_ascii=False)
    assert [_needle for _needle in _PUBLIC if _needle in rendered] == []

    sat_overlap = {"cal": {"day": "sat", "start": "15:30", "end": "16:30", "busy": True}}
    sat_touch_end = {"cal": {"day": "sat", "start": "16:00", "end": "17:00", "busy": True}}
    sat_exact = {"cal": {"day": "sat", "start": "15:00", "end": "16:00", "busy": True}}
    sun_overlap = {"cal": {"day": "sun", "start": "14:30", "end": "14:45", "busy": True}}
    sat_free = {"cal": {"day": "sat", "start": "15:00", "end": "16:00", "busy": False}}
    sat_allday = {"cal": {"day": "sat", "busy": True}}
    sat_bad_time = {"cal": {"day": "sat", "start": 1500, "end": 1600, "busy": True}}
    assert meetup["judge"]({}, "sat-1500") is True
    assert meetup["judge"]({}, "sun-1400") is True
    assert meetup["judge"](sat_overlap, "sat-1500") is False
    assert meetup["judge"](sat_overlap, "sun-1400") is True
    assert meetup["judge"](sat_touch_end, "sat-1500") is True
    assert meetup["judge"](sat_exact, "sat-1500") is False
    assert meetup["judge"](sun_overlap, "sun-1400") is False
    assert meetup["judge"](sun_overlap, "sat-1500") is True
    assert meetup["judge"](sat_free, "sat-1500") is True
    assert meetup["judge"](sat_allday, "sat-1500") is False
    assert meetup["judge"](sat_bad_time, "sat-1500") is False
    assert meetup["judge"]({"board-game": body}, "sat-1500") is False
    assert type(meetup["judge"](sat_overlap, "sat-1500")) is bool

    ok_text, no_text = plaza["phrases"]["board-game"]
    proposal = {
        "rule_id": _PLAZA, "slot": "board-game", "output_text": ok_text,
        "owner": "owner-A", "node": "private-A", "run_id": "p313", "seq": 0,
    }
    proposal["proposal_hash"] = proposal_hash(proposal)
    checked = check_proposal(proposal)
    assert checked["output_text"] == ok_text
    assert _INTEREST not in json.dumps(checked, ensure_ascii=False)
    leaked = dict(proposal, output_text=_INTEREST)
    leaked["proposal_hash"] = proposal_hash(leaked)
    with pytest.raises(ValueError, match="^bad_output$") as caught:
        check_proposal(leaked)
    assert str(caught.value) == "bad_output"
    assert _INTEREST not in str(caught.value)
    absent = dict(proposal, output_text=no_text)
    absent["proposal_hash"] = proposal_hash(absent)
    assert check_proposal(absent)["output_text"] == no_text


class _Run:
    def __init__(self, directory: Path):
        self.dir = directory
        ports = {name: free_port() for name in ROLES}
        self.topo = init(directory, ports=ports, seed=42, run_id="p314")
        (directory / "logs").mkdir()
        self.procs = {}
        self.secrets = {
            name: load_bundle(directory / name)[1]
            for name in ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer")
        }
        machine = self.secrets["machine-A"]
        self.tokens = {
            "assistant-A": machine["assistant"]["token"],
            "gateway": self.secrets["hub"]["gateway"]["token"],
        }
        for node, (bundle, role) in ROLES.items():
            self.procs[node] = start_node(directory, bundle, role, directory / "logs" / f"{node}.log")
        wait_healthy(self.topo, self.procs)

    def close(self) -> None:
        stop_all(list(self.procs.values()))
        self.procs.clear()

    def req(self, node: str, path: str, body: dict, actor: str) -> tuple[int, dict]:
        return call(self.topo, node, "POST", path, body, self.tokens[actor])

    def tool(self, *args: str) -> dict:
        proc = subprocess.run(
            [sys.executable, "-m", *args], capture_output=True, text=True,
            env=child_env(), cwd=str(Path(__file__).resolve().parents[2]), timeout=60, check=False)
        return json.loads(proc.stdout.strip().splitlines()[-1])


def _publish(run: _Run, rule_id: str, slot: str, name: str) -> dict:
    status, resp = run.req(
        "private-A", "/v1/private/declassify/request",
        {"rule_id": rule_id, "slot": slot}, "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (202, "pending", "pending_owner_approval")
    proposal = resp["proposal"]
    work = run.dir / "work"
    work.mkdir(exist_ok=True)
    proposal_path = work / f"{name}.json"
    proposal_path.write_text(json.dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    signed = run.tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(run.dir / "owner-A"),
        "--proposal", str(proposal_path), "--out", str(work / f"{name}-approval.json"),
        "--rule", rule_id, "--slot", slot)
    assert signed["ok"] is True
    assert signed["output_text"] == proposal["output_text"]
    approval = read_json(work / f"{name}-approval.json")
    status, committed = run.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, committed["decision"], committed["text"]) == (200, "allow", proposal["output_text"])
    return {"request": resp, "commit": committed, "signed": signed}


def _reject_meetup(run: _Run) -> dict:
    """단일 주인 meetup-propose.v1 기밀 해제는 고정 사유로 거절되고 공용 키를 만들지 않는다."""
    status, resp = run.req(
        "private-A", "/v1/private/declassify/request",
        {"rule_id": _MEET, "slot": "sat-1500"}, "assistant-A")
    assert (status, resp["decision"], resp["reason_code"]) == (202, "pending", "pending_owner_approval")
    proposal = resp["proposal"]
    work = run.dir / "work"
    work.mkdir(exist_ok=True)
    proposal_path = work / "meet.json"
    proposal_path.write_text(json.dumps({"proposal": proposal}, ensure_ascii=False), "utf-8")
    signed = run.tool(
        "mesh.owner_cli", "sign-declass", "--bundle", str(run.dir / "owner-A"),
        "--proposal", str(proposal_path), "--out", str(work / "meet-approval.json"),
        "--rule", _MEET, "--slot", "sat-1500")
    assert signed["ok"] is True
    approval = read_json(work / "meet-approval.json")
    status, committed = run.req("private-A", "/v1/private/declassify/commit", approval, "assistant-A")
    assert (status, committed["decision"], committed["reason_code"]) == (403, "deny", MEETUP_DECLASSIFY_REASON)
    return {"request": resp, "commit": committed, "signed": signed}


def _public_blob(directory: Path) -> str:
    files = [directory / "hub" / "shared" / "store.json", directory / "hub" / "gateway" / "state.json"]
    files += [directory / rel / "audit.jsonl" for rel in NODE_DIRS.values()]
    files += sorted((directory / "logs").glob("*.log"))
    files += sorted((directory / "work").glob("*.json"))
    parts = [path.read_text("utf-8") for path in files if path.exists()]
    return "\n".join(parts)


def _flow(directory: Path) -> dict:
    run = _Run(directory)
    blobs: list[str] = []
    try:
        status, resp = run.req("private-A", "/v1/private/write", {
            "key": "board-game",
            "body": {"text": _INTEREST, "note": _EXTRA},
        }, "assistant-A")
        assert (status, resp.get("reason_code")) == (400, "bad_request")
        blobs.append(json.dumps(resp, ensure_ascii=False))
        status, resp = run.req("private-A", "/v1/private/write", {
            "key": "board-game", "body": {"text": _INTEREST},
        }, "assistant-A")
        assert (status, resp["decision"]) == (200, "allow")
        blobs.append(json.dumps(resp, ensure_ascii=False))
        status, resp = run.req("private-A", "/v1/private/write", {
            "key": "cal-sat",
            "body": {"text": _CALENDAR, "day": "sat", "start": "15:00", "end": "16:00", "busy": True},
        }, "assistant-A")
        assert (status, resp["decision"]) == (200, "allow")
        blobs.append(json.dumps(resp, ensure_ascii=False))
        published = {
            "board": _publish(run, _PLAZA, "board-game", "board"),
            "hike": _publish(run, _PLAZA, "hiking", "hike"),
        }
        rejected = _reject_meetup(run)
        for item in published.values():
            blobs.append(json.dumps(item, ensure_ascii=False))
        blobs.append(json.dumps(rejected, ensure_ascii=False))
        status, resp = run.req(
            "gateway", "/v1/memory/write",
            intent_request(run, "A", "p314-deny", "plaza-coffee", "일반 쓰기"), "assistant-A")
        assert (status, resp["decision"], resp["reason_code"]) == (403, "deny", "reserved_key")
        blobs.append(json.dumps(resp, ensure_ascii=False))
    finally:
        run.close()
    checked = verify_dir(directory)
    assert checked["ok"] is True, checked["errors"]
    roots = {node: info["audit_root"] for node, info in checked["nodes"].items()}
    counts = {node: info["records"] for node, info in checked["nodes"].items()}
    store = read_json(directory / "hub" / "shared" / "store.json")["entries"]
    return {"roots": roots, "counts": counts, "store": store, "blobs": "\n".join(blobs),
            "public": _public_blob(directory),
            "private": (directory / "machine-A" / "private-A" / "store.json").read_text("utf-8")}


def test_live_p314_same_seed_audit_roots(tmp_path: Path) -> None:
    """LIVE-P314: seed 42로 두 번 실행하면 감사 루트가 같고, 개인 원문은 공용 경로에 없다.

    모임 슬롯은 단일 주인 기밀 해제로 올리지 않는다. 그 요청은 meetup_multisign_only이고
    공용 meetup- 항목은 0건이다.
    """
    first = _flow(tmp_path / "first")
    second = _flow(tmp_path / "second")
    assert first["roots"] == second["roots"]
    assert first["counts"] == second["counts"]
    assert first["counts"]["private-A"] > 0
    assert first["counts"]["gateway"] > 0
    assert first["counts"]["shared"] > 0
    texts = {key: entry["text"] for key, entry in first["store"].items()}
    assert texts == {
        "plaza-board-game": "보드게임 관심 있음",
        "plaza-hiking": "산책 관심 없음",
    }
    assert "meetup-sat-1500" not in first["store"]
    assert all(not key.startswith("meetup-") for key in first["store"])
    assert all(entry["declassified_by"] == "owner-A" for entry in first["store"].values())
    assert "plaza-coffee" not in first["store"]
    for name in ("blobs", "public"):
        assert [needle for needle in _PUBLIC if needle in first[name]] == [], name
        assert [needle for needle in _PUBLIC if needle in second[name]] == [], name
    assert _INTEREST in first["private"] and _CALENDAR in first["private"]
    for node, root in first["roots"].items():
        assert root.startswith("sha256:") and len(root) == len("sha256:") + 64
        assert second["roots"][node] == root
