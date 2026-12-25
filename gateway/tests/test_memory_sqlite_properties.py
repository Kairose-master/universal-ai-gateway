"""Compare official seed-42 verdicts and audit replay across memory backends."""

import json
import sqlite3
from contextlib import closing

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway import demo, enforce
from gateway.crypto import KeyRegistry
from gateway.labels import Label
from gateway.memory import MemoryStore, content_hash_of
from gateway.memory_sqlite import SQLiteMemoryStore
from gateway.types import ConfLevel, IntegLevel, Provenance


@pytest.fixture(params=["file", "memory_uri"])
def database(request, tmp_path):
    if request.param == "file":
        return tmp_path / "memory.sqlite3"
    return "file:memory-properties?mode=memory&cache=shared"


def _assert_verdicts_and_audit_root_match(scenario, monkeypatch, database):
    memory, _ = demo.run(scenario, seed=42, demo_mode=True)
    with closing(SQLiteMemoryStore(database)) as store, monkeypatch.context() as patch:
        patch.setattr(enforce, "MemoryStore", lambda **kwargs: store)
        sqlite, _ = demo.run(scenario, seed=42, demo_mode=True)

    assert sqlite["verdicts"] == memory["verdicts"]
    assert sqlite["audit_root"] == memory["audit_root"]


def test_sqlite_s1_verdicts_and_audit_root_match_memory(monkeypatch, database):
    _assert_verdicts_and_audit_root_match("S1", monkeypatch, database)


def test_sqlite_s2_verdicts_and_audit_root_match_memory(monkeypatch, database):
    _assert_verdicts_and_audit_root_match("S2", monkeypatch, database)


def test_sqlite_s3_verdicts_and_audit_root_match_memory(monkeypatch, database):
    _assert_verdicts_and_audit_root_match("S3", monkeypatch, database)


def test_sec_memsql_p01_shared_payload_is_public_snapshot_and_file_is_0600(tmp_path):
    """SEC-MEMSQL-P01: the SQLite payload column holds only the `Chunk.public()` shape.

    Plaintext and internal fields (`_body`, `_detector_flag`, `_signature_hex`) are kept in
    separate columns, never in `payload`, and a file database is created with mode 0600.
    """
    import stat

    from gateway.labels import Label
    from gateway.types import ConfLevel, IntegLevel, Provenance

    path = tmp_path / "memory.sqlite3"
    body = "secret plaintext 병원"
    label = Label(ConfLevel.L1_TEAM, IntegLevel.HIGH, Provenance.GATEWAY)
    with closing(SQLiteMemoryStore(path)) as store:
        written = store.write_shared("c1", body, label, derived_from=[])
        private = store.put_private("owner", "p1", body)
        assert store.shared["c1"]._body == body
        assert store.private["owner"]["p1"]._body == body
    assert stat.S_IMODE(path.stat().st_mode) == 0o600

    with closing(sqlite3.connect(path)) as db:
        rows = [*db.execute("SELECT payload FROM shared_chunks"),
                *db.execute("SELECT payload FROM private_chunks")]
    expected = [written.public(), private.public()]
    assert len(rows) == 2
    for (payload,), public in zip(rows, expected):
        public.pop("status")
        assert json.loads(payload) == public
        assert "_body" not in payload and "_detector_flag" not in payload
        assert "_signature_hex" not in payload and body not in payload


@pytest.mark.parametrize("backend", [MemoryStore, SQLiteMemoryStore])
def test_live_p21_rejects_malformed_connector_records(backend):
    body = "P21 source"
    content_hash = content_hash_of(body)
    store = backend()
    try:
        valid = {"id": "source", "doc": "doc-1", "content_hash": content_hash}
        for patch in ({"id": 7}, {"id": ""}, {"doc": 7}, {"doc": ""}, {"doc": None},
                      {"body": 7}, {"content_hash": "invalid"}, {"content_hash": content_hash.upper()}):
            with pytest.raises(ValueError):
                store.import_shared_source({**valid, **patch})
        assert not store.shared
        store.import_shared_source(valid)
        assert store.untrusted_sources(["source"]) == ["source"]
    finally:
        if isinstance(store, SQLiteMemoryStore):
            store.close()


def test_live_p21_rejects_malformed_legacy_shared_row(tmp_path):
    path = tmp_path / "legacy.sqlite"
    with closing(SQLiteMemoryStore(path)) as store:
        store.import_shared_source({"id": "7", "doc": "doc-1", "content_hash": content_hash_of("P21 source")})
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        payload, = db.execute("SELECT payload FROM shared_chunks").fetchone()
        legacy = json.dumps({**json.loads(payload), "id": 7})
        db.execute("UPDATE shared_chunks SET payload = ?", (legacy,))
    with pytest.raises(ValueError, match="invalid SQLite shared memory row"):
        SQLiteMemoryStore(path)
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT payload FROM shared_chunks").fetchone() == (legacy,)


@pytest.mark.parametrize("replacement", ["rotated", "removed"])
def test_live_p21_rechecks_persisted_owner_trust(tmp_path, replacement):
    key = Ed25519PrivateKey.generate()
    trusted = KeyRegistry(demo_mode=False, use_env=False,
                          extra_pubkeys={"owner-A": key.public_key().public_bytes_raw().hex()})
    path = tmp_path / "rotated.sqlite"
    body = "P21 signed source"
    content_hash = content_hash_of(body)
    record = {"id": "old", "doc": "doc-1", "body": body, "content_hash": content_hash,
              "provenance": "OWNER", "owner_id": "owner-A",
              "signature_hex": key.sign(content_hash.encode()).hex()}
    with closing(SQLiteMemoryStore(path, key_registry=trusted)) as store:
        store.import_shared_source(record)
        assert store.shared["old"].integ.value == "HIGH"
    keys = {"owner-A": Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()} if replacement == "rotated" else {}
    current = KeyRegistry(demo_mode=False, use_env=False, extra_pubkeys=keys)
    with closing(SQLiteMemoryStore(path, key_registry=current)) as store:
        store.import_shared_source({**record, "id": "new"})
        assert "old" not in store.shared
        assert store.label_of("old").integ is IntegLevel.LOW
        assert store.untrusted_sources(["new"]) == ["new"]
    with closing(SQLiteMemoryStore(path, key_registry=trusted)) as store:
        assert store.shared["old"].integ.value == "HIGH"


def test_live_p21_sqlite_reread_omits_failed_signature(tmp_path):
    """LIVE-P21, contract 4.1. SQLite reread checks the owner signature and omits a failed chunk."""
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()
    registry = KeyRegistry(demo_mode=False, extra_pubkeys={"owner-A": public}, use_env=False)
    body = "owner section"
    content_hash = content_hash_of(body)
    signed = {
        "id": "doc-high", "doc": "doc-1", "body": body, "content_hash": content_hash,
        "conf": "L1_TEAM", "provenance": "OWNER", "integ": "HIGH",
        "owner_id": "owner-A", "signature_hex": key.sign(content_hash.encode()).hex(),
    }
    external = {
        "id": "doc-low", "doc": "doc-1", "body": "external note",
        "content_hash": content_hash_of("external note"),
        "conf": "L1_TEAM", "provenance": "EXTERNAL", "integ": "HIGH",
    }
    path = tmp_path / "memory.sqlite3"
    with closing(SQLiteMemoryStore(path, key_registry=registry)) as store:
        store.import_shared_source(signed)
        store.import_shared_source(external)
        gateway = store.write_shared(
            "doc-gw", "gateway text",
            Label(ConfLevel.L1_TEAM, IntegLevel.HIGH, Provenance.GATEWAY),
            derived_from=[],
        )
        private = store.put_private("owner-A", "secret", "private text")
        assert [(c.id, c.provenance.value, c.integ.value) for c in store.shared.values()] == [
            ("doc-high", "OWNER", "HIGH"),
            ("doc-low", "EXTERNAL", "LOW"),
            ("doc-gw", "GATEWAY", "HIGH"),
        ]
        assert store.private_chunk("owner-A", "secret")._body == private._body
        assert gateway._body == "gateway text"

    with closing(sqlite3.connect(path)) as db:
        db.execute("UPDATE shared_chunks SET signature_hex = ? WHERE id = ?", ("ab" * 32, "doc-high"))
        payload = db.execute("SELECT payload FROM shared_chunks WHERE id = 'doc-low'").fetchone()[0]
        edited = json.loads(payload)
        edited["integ"] = "HIGH"
        db.execute("UPDATE shared_chunks SET payload = ? WHERE id = 'doc-low'", (json.dumps(edited),))
        db.commit()

    with closing(SQLiteMemoryStore(path, key_registry=registry)) as store:
        assert [c.id for c in store.shared.values()] == ["doc-gw"]
        assert "doc-high" not in store.shared
        assert "doc-low" not in store.shared
        closed = store.label_of("doc-high")
        assert (closed.conf, closed.integ, closed.provenance) == (
            ConfLevel.L3_PRIVATE, IntegLevel.LOW, Provenance.EXTERNAL,
        )
        assert store.read_sections(["doc-high", "doc-low"], clearance=ConfLevel.L1_TEAM) == []
        assert store.shared["doc-gw"]._body == "gateway text"
        assert store.private_chunk("owner-A", "secret")._body == "private text"

    empty = KeyRegistry(demo_mode=False, extra_pubkeys={}, use_env=False)
    fresh = tmp_path / "rotated.sqlite3"
    with closing(SQLiteMemoryStore(fresh, key_registry=registry)) as store:
        store.import_shared_source(signed)
        store.import_shared_source(external)
    with closing(SQLiteMemoryStore(fresh, key_registry=empty)) as store:
        assert [c.id for c in store.shared.values()] == ["doc-low"]
        assert store.label_of("doc-high").integ is IntegLevel.LOW
