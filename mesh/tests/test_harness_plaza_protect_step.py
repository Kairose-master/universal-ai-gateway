"""LIVE-P639: 19단계 공용 항목 철회 거부와 감사 바이트를 확인한다."""

import json
from pathlib import Path

from mesh.harness_audit import rows
from mesh.harness_plaza import HarnessPlazaRun
from mesh.scenarios import m9_plaza as m9


def _audit_bytes(directory: Path) -> bytes:
    chunks = []
    for path in sorted(directory.rglob("audit.jsonl")):
        chunks.append(path.relative_to(directory).as_posix().encode())
        chunks.append(b"\0")
        chunks.append(path.read_bytes())
    return b"".join(chunks)


def _run(directory: Path) -> bytes:
    run = HarnessPlazaRun(directory, seed=42)
    try:
        owners = run.state()["owners"]
        for owner, adapter in zip(owners, ("openai", "anthropic", "mcp"), strict=True):
            run.attach(owner, adapter)
        state = run.state()
        seen = False
        while not state["done"]:
            current = next(step for step in state["steps"] if step["n"] == state["next"])
            if current["n"] == 19 and current["confirm_by"] is None:
                store_path = directory / m9.NODE_DIRS["shared"] / "store.json"
                before = store_path.read_bytes()
                update = run.advance()
                step = update["steps"][-1]
                after = store_path.read_bytes()
                entry = json.loads(after)["entries"][m9.PROFILE_KEYS[0]]
                assert step["n"] == 19
                assert (step["decision"], step["reason_code"], step["http"]) == ("deny", "not_owner", [403])
                assert step["shared_unchanged"] is True
                assert after == before
                assert entry["text"] == m9.PROFILE_TEXTS[0]
                assert entry["version"] == 1
                assert entry["kind"] == "declassify"
                assert entry["author"] == {"assistant": "assistant-A", "owner": "owner-A"}
                seen = True
                state = update["state"]
                continue
            owner = current["confirm_by"]
            update = run.confirm(owner) if owner else run.advance()
            state = update["state"]
        assert seen and state["done"]
        matched = [
            row for row in rows(directory)
            if (row["decision"], row["reason"], row["node"], row["op"])
            == ("deny", "not_owner", "shared", "shared.commit")
        ]
        assert len(matched) == 1
        return _audit_bytes(directory)
    finally:
        run.close()


def test_live_p639_non_owner_revoke_denied(tmp_path):
    """LIVE-P639: 19단계 거부와 같은 시드 두 실행의 감사 바이트를 확인한다."""
    assert _run(tmp_path / "first") == _run(tmp_path / "second")
