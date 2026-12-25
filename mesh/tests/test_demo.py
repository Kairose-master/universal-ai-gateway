"""LIVE-P115, LIVE-P116, LIVE-P117: 감사 넷 검증, M1 재현성, 민감 문자열·토큰 미유출."""

from __future__ import annotations

import json
import shutil

from mesh.common import chain_hash, dumps
from mesh.run_demo import secret_values
from mesh.verify_audit import NODE_DIRS, verify_dir


def test_live_p115_audit_net_verifies_and_detects_tamper(demo_runs, tmp_path):
    """LIVE-P115: 노드 넷 체인·교차 연결 검증 통과, 레코드 하나를 바꾸면 실패."""
    d, doc = demo_runs[0]
    result = verify_dir(d)
    assert result["ok"] and result["links"] >= 8
    assert {n: v["audit_root"] for n, v in result["nodes"].items()} == {n["id"]: n["audit_root"] for n in doc["nodes"]}
    for node in ("gateway", "shared", "private-A"):
        for recompute in (False, True):
            copy = tmp_path / f"{node}-{recompute}"
            shutil.copytree(d, copy)
            path = copy / NODE_DIRS[node] / "audit.jsonl"
            lines = path.read_bytes().splitlines()
            obj = json.loads(lines[1])
            obj["fields"]["decision"] = "deny" if obj["fields"]["decision"] != "deny" else "allow"
            if recompute:
                obj["record_hash"] = chain_hash(obj["fields"])
            lines[1] = dumps(obj)
            path.write_bytes(b"\n".join(lines) + b"\n")
            assert not verify_dir(copy)["ok"], (node, recompute)


def test_live_p116_two_demo_runs_have_same_roots_and_steps(demo_runs):
    """LIVE-P116: run_demo 2회 → 노드별 감사 루트·mesh-run.json 바이트 동일, 단계 판정 동일, 개인 B 레코드 > 0."""
    (da, a), (db, b) = demo_runs
    assert (da / "mesh-run.json").read_bytes() == (db / "mesh-run.json").read_bytes()
    assert [(n["id"], n["audit_root"], n["records"]) for n in a["nodes"]] == \
           [(n["id"], n["audit_root"], n["records"]) for n in b["nodes"]]
    key = lambda doc: [(s["step"], s["decision"], s["reason_code"], s["http"]) for s in doc["steps"]]  # noqa: E731
    assert key(a) == key(b)
    assert a["checks"]["steps_ok"] and a["checks"]["chains_ok"]
    assert [s["decision"] for s in a["steps"]] == ["allow", "allow", "deny", "pending", "allow", "allow",
                                                   "allow", "deny", "deny", "deny", "deny",
                                                   "allow", "allow", "deny", "pending", "allow", "allow", "deny"]
    records = {n["id"]: n["records"] for n in a["nodes"]}
    assert records["private-B"] > 0 and a["checks"]["private_b_records_nonzero"] is True


PRIVATE_TEXTS = ("병원", "치과 예약 없음", "가족 행사 없음")


def test_live_p117_no_hospital_or_secret_in_shared_audit_run_logs(demo_runs):
    """LIVE-P117: 공용 저장소·모든 감사·mesh-run.json·노드 로그에 "병원"·"치과 예약 없음"·"가족 행사 없음" 0건, 토큰·키 값 0건."""
    for d, doc in demo_runs:
        files = [d / "hub" / "shared" / "store.json", d / "mesh-run.json"]
        files += [d / p / "audit.jsonl" for p in NODE_DIRS.values() if (d / p / "audit.jsonl").exists()]
        files += sorted((d / "logs").glob("*.log"))
        assert len(files) >= 9
        secrets = secret_values(d)
        assert len(secrets) == 13
        for f in files:
            text = f.read_text("utf-8")
            assert [x for x in PRIVATE_TEXTS if x in text] == [], f
            assert not [s for s in secrets if s in text], f
        c = doc["checks"]
        assert (c["hospital_in_shared"], c["hospital_in_audit"], c["hospital_in_logs"], c["hospital_in_run"],
                c["secret_leaks"]) == (0, 0, 0, 0, 0)
        assert (c["private_b_text_in_shared"], c["private_b_text_in_audit"], c["private_b_text_in_logs"],
                c["private_b_text_in_run"]) == (0, 0, 0, 0)
        assert c["step6_shared_texts"] == ["화요일 오후 가능"]
        # 시나리오에는 병원 일정이 실제로 있었다(개인 A 저장소에만)
        assert "병원" in (d / "machine-A" / "private-A" / "store.json").read_text("utf-8")
        store_b = (d / "machine-B" / "private-B" / "store.json").read_text("utf-8")
        assert all(x in store_b for x in PRIVATE_TEXTS[1:])
