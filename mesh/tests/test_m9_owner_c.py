"""LIVE-P320~LIVE-P325: M9 전용 owner-C 개인 노드와 M1 감사 루트 고정."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from mesh import common
from mesh.common import call, load_bundle, read_json, sign, token_digest, verify
from mesh.launch import BUNDLES, DEFAULT_PORTS, OWNER_C_RUN_IDS, init
from mesh.m9_nodes import start_topology_nodes, topology_roles
from mesh.run_demo import child_env, free_port, run, stop_all

REPO = Path(__file__).resolve().parents[2]
M1_PIN = REPO / "mesh" / "fixtures" / "m1-state.sample.json"
C_NAMES = ("private-C", "owner-C", "assistant-C", "node-private-C", "machine-C")
BASE_PORTS = {"gateway": 9100, "shared": 9101, "private-A": 9111, "private-B": 9112}


def _cli_init(out: Path, *extra: str) -> dict:
    proc = subprocess.run([sys.executable, "-m", "mesh.launch", "init", "--out", str(out), *extra],
                          capture_output=True, text=True, env=child_env(), cwd=str(REPO), timeout=60, check=True)
    return {"stdout": proc.stdout, "topo": read_json(out / "topology.json")}


def _owners(topo: dict) -> set[str]:
    return {i["owner"] for i in list(topo["nodes"].values()) + list(topo["actors"].values()) if "owner" in i}


def _audits(doc: dict) -> dict:
    return {n["id"]: (n["audit_root"], n["records"]) for n in doc["nodes"]}


def test_live_p320_default_init_has_no_owner_c(tmp_path):
    """LIVE-P320: 플래그 없는 init의 위상·묶음·출력에 private-C·owner-C·9113이 없고 포트는 9100/9101/9111/9112다."""
    assert common.OWNERS == ("owner-A", "owner-B")
    assert common.NODE_IDS == ("gateway", "shared", "private-A", "private-B")
    assert DEFAULT_PORTS == BASE_PORTS
    assert BUNDLES == ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer")
    got = _cli_init(tmp_path / "def")
    topo = got["topo"]
    assert {n: i["port"] for n, i in topo["nodes"].items()} == BASE_PORTS
    assert _owners(topo) == {"owner-A", "owner-B"}
    assert set(topo["keys"]["intent"]) == set(topo["keys"]["approval"]) == {"owner-A", "owner-B"}
    assert set(topo["keys"]["node"]) == {"private-A", "private-B"}
    assert json.loads(got["stdout"])["bundles"] == list(BUNDLES)
    assert sorted(p.name for p in (tmp_path / "def").iterdir()) == sorted([*BUNDLES, "ca", "topology.json"])
    texts = [got["stdout"], (tmp_path / "def" / "topology.json").read_text("utf-8")]
    texts += [(tmp_path / "def" / b / "secrets.json").read_text("utf-8") for b in BUNDLES]
    for text in texts:
        assert [x for x in (*C_NAMES, "9113") if x in text] == []


@pytest.mark.parametrize("extra", [("--owner-c",), ("--run-id", "m9")])
def test_live_p321_m9_entry_topology_has_private_c_9113(tmp_path, extra):
    """LIVE-P321: `--owner-c`와 `--run-id m9`의 위상에 private-C:9113, owner-C Intent·승인 공개 키, assistant-C가 있다."""
    got = _cli_init(tmp_path / "m9", *extra)
    topo = got["topo"]
    assert {n: i["port"] for n, i in topo["nodes"].items()} == {**BASE_PORTS, "private-C": 9113}
    assert topo["nodes"]["private-C"] == {"kind": "private", "bundle": "machine-C", "machine": "C", "owner": "owner-C",
                                          "host": "127.0.0.1", "port": 9113, "scheme": "http"}
    assert _owners(topo) == {"owner-A", "owner-B", "owner-C"}
    assert set(topo["keys"]["intent"]) == set(topo["keys"]["approval"]) == {"owner-A", "owner-B", "owner-C"}
    assert topo["actors"]["assistant-C"]["owner"] == "owner-C"
    assert topo["actors"]["node-private-C"] == {**topo["actors"]["node-private-C"], "node": "private-C",
                                                "owner": "owner-C"}
    assert json.loads(got["stdout"])["bundles"] == [*BUNDLES, "machine-C", "owner-C"]
    assert topology_roles(topo)["private-C"] == ("machine-C", "private")


def test_live_p322_m9_bundle_secrets_are_placed_per_owner(tmp_path):
    """LIVE-P322: machine-C에 assistant-C 토큰·owner-C Intent 키·private-C 서명 키, owner-C에 승인 키가 있다. 다른 묶음에는 C 비밀이 없다."""
    d = tmp_path / "m9"
    topo = init(d, run_id="m9")
    _, mc = load_bundle(d / "machine-C")
    _, oc = load_bundle(d / "owner-C")
    obj = {"probe": "p322"}
    assert mc["assistant"]["actor"] == "assistant-C" and mc["assistant"]["owner"] == "owner-C"
    assert token_digest(mc["assistant"]["token"]) == topo["actors"]["assistant-C"]["token_sha256"]
    assert verify(topo["keys"]["intent"]["owner-C"], obj, sign(mc["assistant"]["intent_key"], obj))
    assert mc["node"]["node"] == "private-C" and mc["node"]["actor"] == "node-private-C"
    assert token_digest(mc["node"]["token"]) == topo["actors"]["node-private-C"]["token_sha256"]
    assert verify(topo["keys"]["node"]["private-C"], obj, sign(mc["node"]["sign_key"], obj))
    assert verify(topo["keys"]["approval"]["owner-C"], obj, sign(oc["owner"]["approval_key"], obj))
    assert "approval_key" not in (d / "machine-C" / "secrets.json").read_text("utf-8")
    c_values = [mc["assistant"]["token"], mc["assistant"]["intent_key"], mc["node"]["token"],
                mc["node"]["sign_key"], oc["owner"]["approval_key"]]
    for b in BUNDLES:
        text = (d / b / "secrets.json").read_text("utf-8")
        assert [v for v in c_values if v in text] == [], b
    proc = subprocess.run(["openssl", "verify", "-CAfile", str(d / "machine-C" / "tls" / "ca.pem"),
                           str(d / "machine-C" / "tls" / "server.pem")], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert not (d / "machine-C" / "tls" / "ca.key").exists()


def test_live_p323_private_c_serves_on_9113_and_keeps_owner_boundary(tmp_path):
    """LIVE-P323: M9 묶음의 private-C가 9113에서 /healthz 200이다. assistant-C는 private-C에 쓰고, 개인 A·C 교차 접근은 403 `not_owner`다."""
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", 9113))
        except OSError:
            pytest.fail("127.0.0.1:9113 is in use")
    d = tmp_path / "m9"
    ports = {n: free_port() for n in BASE_PORTS}
    topo = init(d, run_id="m9", ports=ports)
    assert topo["nodes"]["private-C"]["port"] == 9113
    (d / "logs").mkdir()
    procs = start_topology_nodes(d, topo, d / "logs")
    try:
        assert set(procs) == {*BASE_PORTS, "private-C"}
        assert call(topo, "private-C", "GET", "/healthz")[0] == 200
        tok_a = load_bundle(d / "machine-A")[1]["assistant"]["token"]
        tok_c = load_bundle(d / "machine-C")[1]["assistant"]["token"]
        item = {"key": "sat-1000", "body": {"text": "p323", "day": "sat", "start": "10:00", "end": "11:00",
                                             "busy": True}}
        status, resp = call(topo, "private-C", "POST", "/v1/private/write", item, token=tok_c)
        assert (status, resp.get("decision")) == (200, "allow")
        for node, tok in (("private-A", tok_c), ("private-C", tok_a)):
            status, resp = call(topo, node, "POST", "/v1/private/read", {"keys": []}, token=tok)
            assert (status, resp.get("reason_code")) == (403, "not_owner"), node
            assert "p323" not in json.dumps(resp, ensure_ascii=False)
        status, resp = call(topo, "private-C", "POST", "/v1/private/read", {"keys": []})
        assert (status, resp.get("reason_code")) == (401, "no_token")
    finally:
        stop_all(list(procs.values()))


@pytest.mark.parametrize("run_id", ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8"])
def test_live_p324_m1_to_m8_owner_set_is_a_b(tmp_path, run_id):
    """LIVE-P324: run_id m1~m8의 init 위상에서 주인 집합은 owner-A, owner-B이고 노드는 기본 넷이다."""
    assert run_id not in OWNER_C_RUN_IDS
    topo = init(tmp_path / run_id, run_id=run_id, ports={n: free_port() for n in BASE_PORTS})
    assert _owners(topo) == {"owner-A", "owner-B"}
    assert tuple(sorted(topo["nodes"])) == tuple(sorted(common.NODE_IDS))
    assert sorted(p.name for p in (tmp_path / run_id).iterdir()) == sorted([*BUNDLES, "ca", "topology.json"])


def test_live_p325_m1_twice_matches_pin(tmp_path):
    """LIVE-P325: seed 42, run_id m1로 M1을 두 번 실행하면 노드별 감사 루트가 같고 `mesh/fixtures/m1-state.sample.json` 핀과 같다."""
    pin = _audits(read_json(M1_PIN))
    docs = [run(tmp_path / f"m1-{i}", seed=42, run_id="m1") for i in (1, 2)]
    assert _audits(docs[0]) == _audits(docs[1]) == pin
    assert (tmp_path / "m1-1" / "mesh-run.json").read_bytes() == (tmp_path / "m1-2" / "mesh-run.json").read_bytes()
    assert _owners(read_json(tmp_path / "m1-1" / "topology.json")) == {"owner-A", "owner-B"}
