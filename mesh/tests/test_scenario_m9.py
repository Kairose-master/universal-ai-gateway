"""LIVE-P330~LIVE-P338: M9 광장 최소 시연(주인 3명)과 모임 다중 서명 커밋."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from gateway.jcs import dumps

from mesh.common import L1, KEY_RE, load_bundle, read_json, sign
from mesh.gateway_node import GatewayNode
from mesh.launch import init
from mesh.meetup import MISSING_SIGNATURE, meetup_approval_payload, meetup_hash, meetup_intent
from mesh.run_demo import child_env
from mesh.scenarios import m9_plaza
from mesh.shared_node import COMMIT_FIELDS, SharedNode

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "web" / "mesh" / "fixtures" / "m9-state.json"
M1_PIN = REPO / "mesh" / "fixtures" / "m1-state.sample.json"
M1_ROOTS = {
    "private-A": ("sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", 9),
    "gateway": ("sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", 30),
    "shared": ("sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", 7),
    "private-B": ("sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", 7),
}
S_PINS = {
    "S1": ("sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996", 7, 1),
    "S2": ("sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177", 2, 0),
    "S3": ("sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0", 1, 2),
}
OWNERS = ["owner-A", "owner-B", "owner-C"]


def _roots(doc: dict) -> list[tuple]:
    return [(n["id"], n["audit_root"], n["records"]) for n in doc["nodes"]]


def _public_files(run_dir: Path) -> list[Path]:
    files = [run_dir / "hub" / "shared" / "store.json", run_dir / "mesh-run-m9.json"]
    files += [run_dir / m9_plaza.NODE_DIRS[n] / "audit.jsonl" for n in m9_plaza.NODE_ORDER]
    files += sorted((run_dir / "logs").glob("*.log")) + sorted((run_dir / "work").glob("*"))
    return [p for p in files if p.exists()]


def test_live_p330_p334_m9_same_seed(tmp_path: Path) -> None:
    """LIVE-P330~P334: 같은 시드 두 실행의 감사 루트·결과 바이트가 같고 픽스처와 같다. 판정과 원문 0건."""
    docs, dirs = [], []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        docs.append(m9_plaza.run(run_dir))
        dirs.append(run_dir)
    raw = [(p / "mesh-run-m9.json").read_bytes() for p in dirs]
    # LIVE-P334
    assert _roots(docs[0]) == _roots(docs[1])
    assert raw[0] == raw[1] == FIXTURE.read_bytes()
    doc, run_dir = docs[0], dirs[0]
    assert [n for n, _, _ in _roots(doc)] == ["private-A", "gateway", "shared", "private-B", "private-C"]
    assert all(root.startswith("sha256:") and records > 0 for _, root, records in _roots(doc))
    assert m9_plaza.ok(doc) is True
    checks = doc["checks"]
    assert checks["steps_ok"] is True and checks["chains_ok"] is True and checks["cross_links"] > 0
    assert [(s["step"], s["decision"], s["reason_code"]) for s in doc["steps"]] == [
        (spec[0], spec[7], spec[8]) for spec in m9_plaza.STEPS]
    # LIVE-P330
    store = read_json(run_dir / "hub" / "shared" / "store.json")["entries"]
    for i, m in enumerate(m9_plaza.MACHINES):
        key = m9_plaza.PROFILE_KEYS[i]
        assert KEY_RE.match(key) and key.startswith("plaza-")
        assert store[key]["text"] == m9_plaza.PROFILE_TEXTS[i]
        assert store[key]["declassified_by"] == f"owner-{m}"
        assert store[key]["author"] == {"assistant": f"assistant-{m}", "owner": f"owner-{m}"}
    assert len(set(m9_plaza.PROFILE_KEYS)) == 3
    assert checks["profiles_published"] is True and checks["profiles_seen"] is True
    public = "".join(p.read_text("utf-8") for p in _public_files(run_dir))
    for m, text in m9_plaza.PRIVATE_TEXTS.items():
        assert public.count(text) == 0
        assert text in (run_dir / f"machine-{m}" / f"private-{m}" / "store.json").read_text("utf-8")
    assert (checks["private_in_shared"], checks["private_in_audit"], checks["private_in_logs"],
            checks["private_in_work"], checks["private_in_run"], checks["secret_leaks"]) == (0, 0, 0, 0, 0, 0)
    # LIVE-P331, LIVE-P332
    meetup = store[m9_plaza.rule_key(m9_plaza.MEETUP_RULE_ID, m9_plaza.MEETUP_SLOT)]
    assert (meetup["text"], meetup["kind"], meetup["signed_by"]) == (m9_plaza.MEETUP_TEXT, "meetup", OWNERS)
    assert checks["meeting_confirmed"] is True
    by_step = {s["step"]: s for s in doc["steps"]}
    assert by_step[13]["signed_by"] == OWNERS and by_step[13]["approvals"] == OWNERS
    assert (by_step[15]["reason_code"], by_step[15]["http"], by_step[15]["approvals"]) == (
        MISSING_SIGNATURE, [403], ["owner-A", "owner-B"])
    assert "meetup-sun-1400" not in store and checks["rejected_text_in_shared"] == 0
    assert checks["missing_signature_rejected"] is True
    # LIVE-P333
    assert doc["taint"]["owner-A"]["conf"] == "L3_PRIVATE"
    assert by_step[17]["op"] == "memory.write" and by_step[17]["reason_code"] == "no_write_down"
    assert by_step[18]["op"] == "meetup.propose" and by_step[18]["reason_code"] == "no_write_down"
    assert checks["no_write_down_plaza"] is True and checks["no_write_down_meetup"] is True


def _m9_world(tmp_path: Path) -> dict:
    d = tmp_path / "w"
    topo = init(d, run_id="m9", owner_c=True)
    sec = {b: load_bundle(d / b)[1] for b in ("hub", "machine-A", "machine-B", "machine-C",
                                              "owner-A", "owner-B", "owner-C")}
    return {"d": d, "topo": topo, "sec": sec}


def _approvals(w: dict, intent: dict, owners: list[str]) -> dict[str, str]:
    return {o: sign(w["sec"][o]["owner"]["approval_key"], meetup_approval_payload(intent, o)) for o in owners}


def _post(node, path: str, token: str, body: dict) -> tuple[int, dict]:
    raw = dumps(body)
    return node.dispatch("POST", path, f"Bearer {token}", lambda: raw, len(raw))


def test_live_p335_gateway_and_shared_require_every_owner_signature(tmp_path: Path) -> None:
    """LIVE-P335: 게이트웨이와 공용 노드는 관련 주인 전원의 승인 서명이 있어야 모임 커밋을 받는다."""
    w = _m9_world(tmp_path)
    topo, sec = w["topo"], w["sec"]
    gw = GatewayNode(topo, tmp_path / "gw", sec["hub"])
    intent = meetup_intent(intent_id="t-1", proposer="owner-A", owners=OWNERS, slot="sat-1500", run_id="m9")
    isig = sign(sec["machine-A"]["assistant"]["intent_key"], intent)
    tok_a = sec["machine-A"]["assistant"]["token"]
    status, resp = _post(gw, "/v1/meetup/propose", tok_a,
                         {"intent": intent, "intent_sig": isig, "approvals": _approvals(w, intent, OWNERS[:2])})
    assert (status, resp["reason_code"]) == (403, MISSING_SIGNATURE)
    forged = _approvals(w, intent, OWNERS[:2])
    forged["owner-C"] = sign(sec["owner-B"]["owner"]["approval_key"], meetup_approval_payload(intent, "owner-C"))
    status, resp = _post(gw, "/v1/meetup/propose", tok_a, {"intent": intent, "intent_sig": isig, "approvals": forged})
    assert (status, resp["reason_code"]) == (403, "bad_approval_signature")
    status, resp = _post(gw, "/v1/meetup/propose", sec["machine-B"]["assistant"]["token"],
                         {"intent": intent, "intent_sig": isig, "approvals": _approvals(w, intent, OWNERS)})
    assert (status, resp["reason_code"]) == (403, "actor_mismatch")
    bad_text = dict(intent, output_text="토요일 오후 3시 모임 사양")
    status, resp = _post(gw, "/v1/meetup/propose", tok_a,
                         {"intent": bad_text, "intent_sig": sign(sec["machine-A"]["assistant"]["intent_key"], bad_text),
                          "approvals": _approvals(w, bad_text, OWNERS)})
    assert (status, resp["reason_code"]) == (403, "bad_output")
    assert "t-1" not in gw.used_intents

    shared = SharedNode(topo, tmp_path / "sh")
    gw_tok, gw_key = sec["hub"]["gateway"]["token"], sec["hub"]["gateway"]["sign_key"]

    def commit(approvals: dict, **over) -> tuple[int, dict]:
        c = {"commit_id": meetup_hash(intent), "kind": "meetup", "key": "meetup-sat-1500",
             "body": intent["output_text"], "label": L1.as_dict(), "declassified_by": None,
             "meetup": intent, "meetup_sig": isig, "approvals": approvals,
             "gateway_record_hash": "sha256:" + "0" * 64, "run_id": "m9", **over}
        return _post(shared, "/v1/shared/commit", gw_tok, {"commit": c, "sig": sign(gw_key, c)})

    assert commit(_approvals(w, intent, OWNERS[:2]))[1]["reason_code"] == MISSING_SIGNATURE
    assert commit(_approvals(w, intent, OWNERS), declassified_by="owner-A")[1]["reason_code"] == "commit_mismatch"
    assert commit(_approvals(w, intent, OWNERS), body="토요일 오후 3시 모임 사양")[1]["reason_code"] == "commit_mismatch"
    assert shared.entries == {}
    status, resp = commit(_approvals(w, intent, OWNERS))
    assert (status, resp["reason_code"]) == (200, "ok")
    assert shared.entries["meetup-sat-1500"]["signed_by"] == OWNERS
    assert shared.entries["meetup-sat-1500"]["author"] == {"assistant": "assistant-A", "owner": "owner-A"}


def test_live_p336_existing_commit_field_sets_unchanged() -> None:
    """LIVE-P336: write·declassify·revoke 커밋 필드 집합은 그대로이고 모임 필드는 meetup 종류에만 있다."""
    base = {"commit_id", "kind", "key", "body", "label", "declassified_by", "gateway_record_hash", "run_id"}
    assert COMMIT_FIELDS["write"] == base | {"intent", "intent_sig", "args"}
    assert COMMIT_FIELDS["declassify"] == base | {"proposal", "approval", "approval_sig"}
    assert COMMIT_FIELDS["revoke"] == base | {"intent", "intent_sig", "args"}
    assert COMMIT_FIELDS["meetup"] == base | {"meetup", "meetup_sig", "approvals"}
    assert set(COMMIT_FIELDS) == {"write", "declassify", "revoke", "meetup"}


def test_live_p337_owner_cli_signs_only_listed_owner(tmp_path: Path) -> None:
    """LIVE-P337: 주인 CLI는 관련 주인 집합에 자기가 없는 Intent에 서명하지 않는다. 승인 키는 주인 묶음에만 있다."""
    w = _m9_world(tmp_path)
    d = w["d"]
    intent = meetup_intent(intent_id="t-2", proposer="owner-A", owners=["owner-A", "owner-B"],
                           slot="sun-1400", run_id="m9")
    (tmp_path / "intent.json").write_text(json.dumps({"intent": intent, "intent_sig": ""}), "utf-8")

    def cli(owner: str) -> dict:
        proc = subprocess.run([sys.executable, "-m", "mesh.owner_cli", "sign-meetup", "--bundle", str(d / owner),
                               "--intent", str(tmp_path / "intent.json"), "--out", str(tmp_path / f"{owner}.json")],
                              capture_output=True, text=True, env=child_env(), cwd=str(REPO), timeout=60)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    assert cli("owner-C") == {"ok": False, "reason_code": "not_owner"}
    assert not (tmp_path / "owner-C.json").exists()
    out = cli("owner-B")
    assert out["ok"] is True and "approval_sig" not in out
    for m in ("A", "B", "C"):
        assert "approval_key" not in (d / f"machine-{m}" / "secrets.json").read_text("utf-8")


def test_live_p338_gate_runs_m9_twice() -> None:
    """LIVE-P338: 시나리오 루트 목록에 M9가 있고 ci_gate.sh·final4.sh가 M9를 두 번 돌려 핀과 대조한다."""
    import runpy
    gate = runpy.run_path(str(REPO / "scripts" / "ci_scenario_roots.py"))
    assert gate["MESH_RUNS"]["M9"] == "m9_plaza"
    pins = json.loads((REPO / "scripts" / "scenario_roots.json").read_text("utf-8"))
    fixture = json.loads(FIXTURE.read_text("utf-8"))
    assert pins["M9"] == {n["id"]: n["audit_root"] for n in fixture["nodes"]}
    for script in ("scripts/ci_gate.sh", "scripts/final4.sh"):
        assert re.search(r"ci_scenario_roots\.py\"? M9", (REPO / script).read_text("utf-8")), script


def test_live_p339_m1_and_s_pins_unchanged() -> None:
    """LIVE-P339: M1 18단계 감사 루트 핀과 S1~S3 핀이 작업 전 값과 같다."""
    pin = json.loads(M1_PIN.read_text("utf-8"))
    assert {n["id"]: (n["audit_root"], n["records"]) for n in pin["nodes"]} == M1_ROOTS
    assert len(pin["steps"]) == 18
    roots = __import__("runpy").run_path(str(REPO / "scripts" / "ci_audit_roots.py"))
    assert roots["EXPECTED"] == S_PINS
