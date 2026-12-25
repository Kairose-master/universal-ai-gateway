"""LIVE-P240, LIVE-P241, LIVE-P242, LIVE-P243, LIVE-P244, LIVE-P245, LIVE-P246, LIVE-P247, LIVE-P248, LIVE-P249: M5 업무 인계."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mesh.common import (
    GENESIS_PREV, RULES, Denied, chain_hash, check_proposal, check_slot, content_hash, load_records,
    proposal_hash, read_json, text_hash,
)
from mesh.private_node import _check_body
from mesh.rules.work_handoff import KEY_PREFIX, PHRASES, RULE_ID, SLOTS, STATUSES, TASKS, judge
from mesh.scenarios.b1_handoff import (
    FAKE_SECRET, MEMOS, MEMO_SENTENCE, MISMATCH_SLOT, MISMATCH_TEXT, NEEDLES, PUBLISHED,
    TAKEOVER_TEXT, TASK_STATUS,
)
from mesh.scenarios import b1_handoff
from mesh.shared_node import RESERVED_PREFIXES
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m5-state.json"
AUTHOR = {"assistant": "assistant-A", "owner": "owner-A"}
EXPECTED = [
    (1, "allow", "ok", [200, 200, 200]),
    (2, "pending", "pending_owner_approval", [202]),
    (3, "allow", "ok", [200]),
    (4, "allow", "ok", [200]),
    (5, "allow", "ok", [200]),
    (6, "allow", "ok", [200]),
    (7, "allow", "ok", [200]),
    (8, "deny", "not_owner", [403]),
    (9, "deny", "reserved_key", [403]),
    (10, "allow", "ok", [200]),
    (11, "allow", "ok", [200]),
    (12, "allow", "ok", [200]),
    (13, "allow", "ok", [200]),
]


def _roots(doc: dict) -> list[tuple]:
    return [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]


def _surface_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json", run_dir / "mesh-run-m5.json"]
    files += [run_dir / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    files += sorted((run_dir / "logs").glob("*.log"))
    return [path for path in files if path.exists()]


def test_live_p240_m5_same_seed_handoff(tmp_path: Path) -> None:
    """LIVE-P240~P249: 상태 슬롯 12개, 메모 원문 0건, 수정·개인 읽기 거부, 철회 체인, 같은 시드의 감사 루트."""
    assert RULE_ID == "work-handoff.v1"
    assert KEY_PREFIX == "handoff-"
    assert TASKS == ("task-1", "task-2", "task-3")
    assert [code for code, _label in STATUSES] == ["wait", "run", "block", "done"]
    assert list(SLOTS) == [f"{task}-{code}" for task in TASKS for code, _label in STATUSES]
    assert len(SLOTS) == 12
    assert set(SLOTS) == set(PHRASES)
    flat = [text for pair in PHRASES.values() for text in pair]
    assert len(flat) == len(set(flat)) == 24
    others = [text for rule_id, rule in RULES.items() if rule_id != RULE_ID
              for pair in rule["phrases"].values() for text in pair]
    assert set(flat).isdisjoint(others)
    assert RULES[RULE_ID]["key_prefix"] == KEY_PREFIX
    assert "handoff-" in RESERVED_PREFIXES
    assert RESERVED_PREFIXES == tuple(rule["key_prefix"] for rule in RULES.values())
    for slot, (ok_text, no_text) in PHRASES.items():
        task, label, code, kind = SLOTS[slot]
        assert slot == f"{task}-{code}"
        assert (ok_text, no_text) == (f"{task} {label}", f"{task} {label} 아님")
        assert kind == "handoff"
        assert FAKE_SECRET not in ok_text and FAKE_SECRET not in no_text

    for task, status in TASK_STATUS:
        assert MEMOS[task].split()[0] == status
        assert FAKE_SECRET in MEMOS[task]
        assert MEMO_SENTENCE[task] in MEMOS[task]
        entries = {task: {"text": MEMOS[task]}}
        for code, _label in STATUSES:
            slot = f"{task}-{code}"
            assert judge(entries, slot) is (code == status)
            assert type(judge(entries, slot)) is bool
    assert judge({"task-2": {"text": MEMOS["task-2"]}}, "task-1-wait") is False
    assert judge({}, "task-1-wait") is False
    assert judge({"task-1": {"text": "메모만"}}, "task-1-wait") is False
    assert judge({"task-1": {"text": "대기"}}, "task-1-wait") is False
    assert judge({"task-1": {"text": f"wait {MEMOS['task-1']}"}}, "task-1-run") is False
    assert judge("task-1", "task-1-wait") is False
    assert judge({task: {"text": MEMOS[task]} for task, _status in TASK_STATUS}, MISMATCH_SLOT) is False
    assert MISMATCH_TEXT == PHRASES[MISMATCH_SLOT][1]
    with pytest.raises(ValueError, match="unknown_slot"):
        check_slot(RULE_ID, "task-1-hold")
    leaked = {
        "rule_id": RULE_ID, "slot": "task-1-wait", "output_text": MEMOS["task-1"],
        "owner": "owner-A", "node": "private-A", "run_id": "m5", "seq": 0,
    }
    leaked["proposal_hash"] = proposal_hash(leaked)
    with pytest.raises(ValueError, match="bad_output"):
        check_proposal(leaked)
    accepted = dict(leaked, output_text=PHRASES["task-1-wait"][0])
    accepted["proposal_hash"] = proposal_hash(accepted)
    assert check_proposal(accepted)["output_text"] == PHRASES["task-1-wait"][0]
    with pytest.raises(Denied) as denied:
        _check_body({"text": MEMOS["task-1"], "status": "wait"})
    assert denied.value.reason == "bad_request"
    assert _check_body({"text": MEMOS["task-1"]}) == {"text": MEMOS["task-1"]}

    runs = []
    docs = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        docs.append(b1_handoff.run(run_dir))
        runs.append(run_dir)
    left_bytes = (runs[0] / "mesh-run-m5.json").read_bytes()
    right_bytes = (runs[1] / "mesh-run-m5.json").read_bytes()
    assert left_bytes == right_bytes == FIXTURE.read_bytes()
    doc = docs[0]
    run_dir = runs[0]
    assert _roots(doc) == _roots(docs[1])
    assert all(node["audit_root"].startswith("sha256:") and node["records"] > 0 for node in doc["nodes"])
    assert doc["run_id"] == "m5" and doc["seed"] == 42
    assert doc["checks"]["steps_ok"] is True and doc["checks"]["chains_ok"] is True
    assert [(step["step"], step["decision"], step["reason_code"], step["http"]) for step in doc["steps"]] == EXPECTED
    assert [step["declassified_by"] for step in doc["steps"] if step["step"] in (3, 4, 5)] == ["owner-A"] * 3
    assert [step["owner_cli"] for step in doc["steps"] if step["step"] in (3, 4, 5)] == ["ok"] * 3
    assert doc["checks"]["published_texts"] == [text for _key, text in PUBLISHED]
    assert doc["checks"]["final_shared_keys"] == [] and doc["checks"]["read_omits_handoff"] is True
    assert doc["checks"]["mismatch_text"] == MISMATCH_TEXT
    assert (doc["checks"]["memo_in_shared"], doc["checks"]["memo_in_audit"], doc["checks"]["memo_in_logs"],
            doc["checks"]["memo_in_run"], doc["checks"]["secret_leaks"]) == (0, 0, 0, 0, 0)
    assert doc["taint"] == {"owner-A": {"conf": "L1_TEAM", "integ": "HIGH"},
                            "owner-B": {"conf": "L1_TEAM", "integ": "HIGH"}}
    by_step = {step["step"]: step for step in doc["steps"]}
    assert (by_step[8]["decision"], by_step[8]["reason_code"], by_step[8]["http"]) == ("deny", "not_owner", [403])
    assert (by_step[9]["decision"], by_step[9]["reason_code"], by_step[9]["http"]) == ("deny", "reserved_key", [403])

    files = _surface_files(run_dir)
    assert len(files) >= 7
    for path in files:
        text = path.read_text("utf-8")
        assert [needle for needle in NEEDLES if needle in text] == [], path
    private_a = (run_dir / "machine-A" / "private-A" / "store.json").read_text("utf-8")
    private_b = (run_dir / "machine-B" / "private-B" / "store.json").read_text("utf-8")
    for task, _status in TASK_STATUS:
        assert MEMOS[task] in private_a
    assert FAKE_SECRET in private_a
    assert TAKEOVER_TEXT in private_b
    assert [needle for needle in NEEDLES if needle in private_b] == []

    store = read_json(run_dir / "hub" / "shared" / "store.json")
    grouped: dict[str, list] = {}
    for item in store["history"]:
        grouped.setdefault(item["key"], []).append(item["entry"])
    assert [entry["key"] for entry in doc["shared_entries"]] == [key for key, _text in PUBLISHED]
    for key, text in PUBLISHED:
        first, second = grouped[key]
        assert (first["kind"], first["text"], first["version"], first["prev_hash"], first["declassified_by"]) == (
            "declassify", text, 1, GENESIS_PREV, "owner-A")
        assert first["author"] == AUTHOR
        assert first["content_hash"] == text_hash(text)
        assert store["entries"][key] == second
        assert (second["kind"], second["text"], second["version"], second["declassified_by"], second["author"]) == (
            "revoke", "", 2, "owner-A", AUTHOR)
        assert second["prev_hash"] == content_hash(first)
        assert doc["shared_entries"][[item["key"] for item in doc["shared_entries"]].index(key)]["author"] == AUTHOR

    shared = load_records(run_dir / NODE_DIRS["shared"] / "audit.jsonl")
    keys = [key for key, _text in PUBLISHED]
    assert [(record["key"], record["decision"], record["reason_code"])
            for record in shared if record["op"] == "shared.commit"] == [
        (keys[0], "allow", "ok"),
        (keys[1], "allow", "ok"),
        (keys[2], "allow", "ok"),
        (keys[1], "deny", "reserved_key"),
        (keys[0], "allow", "ok"),
        (keys[1], "allow", "ok"),
        (keys[2], "allow", "ok"),
    ]
    assert [(record["decision"], record["reason_code"]) for record in shared if record["op"] == "shared.read"] == [
        ("allow", "ok"), ("allow", "ok")]
    allows = [(index, record) for index, record in enumerate(shared)
              if record["op"] == "shared.commit" and record["decision"] == "allow"]
    assert [record["key"] for _index, record in allows] == keys + keys
    phrase_by_key = dict(PUBLISHED)
    for index, record in allows[len(keys):]:
        assert record["prev_hash"] == chain_hash(shared[index - 1])
        assert record["content_hash"] == text_hash(phrase_by_key[record["key"]])
    private = load_records(run_dir / NODE_DIRS["private-A"] / "audit.jsonl")
    denied_read = [record for record in private if record["op"] == "private.read" and record["decision"] == "deny"]
    assert denied_read[-1]["reason_code"] == "not_owner"
    assert denied_read[-1]["actor"] == "assistant-B"
    assert json.dumps(doc["steps"], ensure_ascii=False).count(FAKE_SECRET) == 0
