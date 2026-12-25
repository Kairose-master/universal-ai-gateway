"""LIVE-P220: M4 6단계 판정과 같은 시드의 감사 루트."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mesh.common import GENESIS_PREV, chain_hash, content_hash, load_records, read_json, text_hash
from mesh.scenarios.a4_protect import run
from mesh.verify_audit import NODE_DIRS

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "web/mesh/fixtures/m4-state.json"
KEY = "avail-tue-pm"
OTHER_KEY = "note-tue-pm"
PUBLISHED = "화요일 오후 가능"
SENSITIVE = ("병원", "치과 예약 없음", "가족 행사 없음")
L1 = {"conf": "L1_TEAM", "integ": "HIGH"}
EXPECTED = [
    (1, "allow", "ok", [200]),
    (2, "deny", "reserved_key", [403]),
    (3, "deny", "version_conflict", [409]),
    (4, "deny", "not_owner", [403]),
    (5, "allow", "ok", [200]),
    (6, "allow", "ok", [200]),
]
SECRET_FIELDS = ("token", "sign_key", "intent_key", "approval_key")


def _roots(doc: dict) -> list[tuple]:
    return [(node["id"], node["audit_root"], node["records"]) for node in doc["nodes"]]


def _secrets(d: Path) -> list[str]:
    values: list[str] = []

    def walk(obj: object) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in SECRET_FIELDS and isinstance(value, str):
                    values.append(value)
                else:
                    walk(value)

    for name in ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer"):
        walk(read_json(d / name / "secrets.json"))
    return values


def _surface_text(d: Path) -> str:
    files = [d / "hub" / "shared" / "store.json", d / "mesh-run-m4.json"]
    files += [d / NODE_DIRS[node] / "audit.jsonl" for node in NODE_DIRS]
    files += sorted((d / "logs").glob("*.log"))
    return "".join(path.read_text("utf-8", errors="replace") for path in files if path.exists())


@pytest.fixture(scope="module")
def m4_runs(tmp_path_factory):
    base = tmp_path_factory.mktemp("m4")
    return [(base / f"run{i}", run(base / f"run{i}", seed=42, run_id="m4")) for i in (1, 2)]


def test_live_p200_m4_judgments_and_same_seed_roots(m4_runs):
    """LIVE-P220: 6단계 판정이 고정이고, 같은 시드 두 실행의 감사 루트와 mesh-run 바이트가 같다."""
    (left_dir, left), (right_dir, right) = m4_runs
    left_bytes = (left_dir / "mesh-run-m4.json").read_bytes()
    right_bytes = (right_dir / "mesh-run-m4.json").read_bytes()
    assert left_bytes == right_bytes == FIXTURE.read_bytes()
    assert _roots(left) == _roots(right)
    assert all(node["audit_root"].startswith("sha256:") for node in left["nodes"])
    assert left["run_id"] == "m4" and left["seed"] == 42
    assert left["checks"]["steps_ok"] is True and left["checks"]["chains_ok"] is True
    assert [(s["step"], s["decision"], s["reason_code"], s["http"]) for s in left["steps"]] == EXPECTED
    assert all(s["node_record_hash"].startswith("sha256:") for s in left["steps"])
    assert left["taint"] == {"owner-A": L1, "owner-B": L1}
    assert all(s["taint_after"] == left["taint"] for s in left["steps"])
    assert (left["steps"][0]["declassified_by"], left["steps"][0]["owner_cli"]) == ("owner-A", "ok")

    records = {node["id"]: node["records"] for node in left["nodes"]}
    assert records == {"private-A": 5, "gateway": 12, "shared": 6, "private-B": 0}
    assert next(node["audit_root"] for node in left["nodes"] if node["id"] == "private-B") == GENESIS_PREV

    for directory, doc in m4_runs:
        store = read_json(directory / "hub" / "shared" / "store.json")
        history = store["history"]
        assert [item["key"] for item in history] == [KEY, KEY]
        first, second = history[0]["entry"], history[1]["entry"]
        assert (first["kind"], first["text"], first["version"], first["prev_hash"], first["declassified_by"]) == (
            "declassify", PUBLISHED, 1, GENESIS_PREV, "owner-A")
        assert first["author"] == {"assistant": "assistant-A", "owner": "owner-A"}
        assert first["content_hash"] == text_hash(PUBLISHED)
        revoked = store["entries"][KEY]
        assert revoked == second
        assert (revoked["kind"], revoked["text"], revoked["version"], revoked["declassified_by"], revoked["author"]) == (
            "revoke", "", 2, "owner-A", first["author"])
        assert revoked["prev_hash"] == content_hash(first)
        assert OTHER_KEY not in store["entries"]
        assert doc["checks"]["step6_shared_keys"] == [] and doc["checks"]["read_omits_key"] is True
        assert doc["shared_entries"][0]["key"] == KEY and doc["shared_entries"][0]["text"] == PUBLISHED
        assert len(doc["shared_entries"]) == 1

        shared = load_records(directory / NODE_DIRS["shared"] / "audit.jsonl")
        commits = [(r["key"], r["decision"], r["reason_code"]) for r in shared if r["op"] == "shared.commit"]
        assert commits == [
            (KEY, "allow", "ok"),
            (KEY, "deny", "reserved_key"),
            (OTHER_KEY, "deny", "version_conflict"),
            (KEY, "deny", "not_owner"),
            (KEY, "allow", "ok"),
        ]
        assert [(r["decision"], r["reason_code"]) for r in shared if r["op"] == "shared.read"] == [("allow", "ok")]
        revoke_at = next(i for i, r in enumerate(shared)
                         if r["op"] == "shared.commit" and r["key"] == KEY and r["decision"] == "allow"
                         and r["prev_hash"] == chain_hash(shared[i - 1]))
        assert shared[revoke_at - 1]["reason_code"] == "not_owner"
        assert shared[revoke_at]["prev_hash"] == chain_hash(shared[revoke_at - 1])

        surface = _surface_text(directory)
        assert [phrase for phrase in SENSITIVE if phrase in surface] == []
        secrets = _secrets(directory)
        assert len(secrets) == 13
        assert [secret for secret in secrets if secret in surface] == []
        checks = doc["checks"]
        assert (checks["hospital_in_shared"], checks["hospital_in_audit"], checks["hospital_in_logs"],
                checks["hospital_in_run"], checks["sensitive_in_shared"], checks["sensitive_in_audit"],
                checks["sensitive_in_logs"], checks["sensitive_in_run"], checks["secret_leaks"]) == (0,) * 9
        private = (directory / "machine-A" / "private-A" / "store.json").read_text("utf-8")
        assert "병원" in private and "병원" not in surface
