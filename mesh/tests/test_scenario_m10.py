"""LIVE-P755: M10 비서 간 메시지 런의 재현성과 단계 판정."""

from __future__ import annotations

from pathlib import Path

from mesh.scenarios import m10_message

EXPECTED = [
    (1, "message.send", "allow", "ok", [200]),
    (2, "message.send", "allow", "duplicate", [200]),
    (3, "message.send", "deny", "args_hash_mismatch", [403]),
    (4, "message.inbox", "allow", "ok", [200]),
    (5, "message.ack", "deny", "unknown_message", [404]),
    (6, "message.ack", "allow", "ok", [200]),
    (7, "message.outbox", "allow", "ok", [200]),
    (8, "message.send", "deny", "no_write_down", [403]),
]


def _roots(doc: dict) -> list[tuple]:
    return [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]


def test_live_p755_m10_same_seed_same_roots_and_steps(tmp_path: Path) -> None:
    """LIVE-P755: 시드 42로 두 번 돌리면 노드별 감사 루트가 같고 단계 판정이 표와 같다."""
    first = m10_message.run(tmp_path / "one", seed=42, run_id="m10")
    second = m10_message.run(tmp_path / "two", seed=42, run_id="m10")

    assert _roots(first) == _roots(second)
    assert all(root for _, root, _ in _roots(first))
    for doc in (first, second):
        got = [(s["step"], s["op"], s["decision"], s["reason_code"], s["http"]) for s in doc["steps"]]
        assert got == EXPECTED
        assert m10_message.ok(doc), doc["checks"]
        assert doc["checks"]["inbox_count"] == 1
        assert doc["checks"]["inbox_sig_ok"] is True
        assert doc["checks"]["outbox_acked"] is True
        assert doc["checks"]["ack_links_send"] is True
    assert first["steps"] == second["steps"]
    assert (tmp_path / "one" / "mesh-run-m10.json").read_bytes() == (tmp_path / "two" / "mesh-run-m10.json").read_bytes()
