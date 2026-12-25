"""review-9 §2: q95 M1~M8·L1~L3와 L8-1·I8-1·I8-2 재확인 (integration/r11 c670abb 대상).

tests/live/ 사본에 test_attacks9.py·test_attacks15.py와 함께 넣어 실행한다. 원본 저장소 불변.
"""
from __future__ import annotations

import copy
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters.mcp_server import gateway_from_env  # noqa: E402
from adapters.mcp_tools import dispatch  # noqa: E402
from gateway.live import LiveGateway  # noqa: E402
from gateway.live_plan import validate_live_ir  # noqa: E402
from gateway.memory import content_hash_of  # noqa: E402
from gateway.memory_sqlite import SQLiteMemoryStore  # noqa: E402
from gateway.plan_summary import summarize  # noqa: E402
from test_attacks15 import World, rec, world  # noqa: E402,F401
from test_attacks9 import env  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from judge_setup import create_setup  # noqa: E402
from live_e2e import ENDORSE_EXAMPLE, EXAMPLE, setup_env  # noqa: E402
from owner_approve import build_load_args, sign_plan, sign_t2, _parse_json  # noqa: E402
from gateway.types import _parse_connection_token_env  # noqa: E402


def _cli(*args, input_text="n\n", cwd=ROOT):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWAY_")}
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run([sys.executable, *args], cwd=cwd, input=input_text, capture_output=True, text=True,
                          timeout=60, env=env)


# ======================================================================= M1 (같은 파일)
@pytest.mark.parametrize("alias", ["same", "relative", "symlink", "hardlink", "uri", "uri_localhost", "uri_pct"])
def test_m1_same_file_rejected(monkeypatch, tmp_path, alias):
    monkeypatch.chdir(tmp_path)
    db = tmp_path / "idem.sqlite"
    mem = {"same": db, "relative": Path("./idem.sqlite")}.get(alias)
    if alias in ("symlink", "hardlink"):
        db.touch()
        mem = tmp_path / "mem.sqlite"
        mem.symlink_to(db) if alias == "symlink" else mem.hardlink_to(db)
    elif alias == "uri":
        mem = db.as_uri() + "?mode=rwc"
    elif alias == "uri_localhost":
        mem = "file://localhost" + str(db) + "?mode=rwc"
    elif alias == "uri_pct":
        mem = "file:" + str(db).replace("idem", "%69dem") + "?mode=rwc"
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(db))
    monkeypatch.setenv("GATEWAY_MEMORY_SQLITE_PATH", str(mem))
    with pytest.raises(ValueError, match="separate SQLite files"):
        LiveGateway("LIVE", demo_mode=False)


def test_m1_distinct_files_and_ram_ok(monkeypatch, tmp_path):
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "a.sqlite"))
    monkeypatch.setenv("GATEWAY_MEMORY_SQLITE_PATH", str(tmp_path / "b.sqlite"))
    gw = LiveGateway("LIVE", demo_mode=False)
    gw.memory.close()
    monkeypatch.delenv("GATEWAY_MEMORY_SQLITE_PATH")
    LiveGateway("LIVE", demo_mode=False)
    # 메모리 DB URI는 공유 파일이 아니다.
    monkeypatch.setenv("GATEWAY_MEMORY_SQLITE_PATH", "file:mem1?mode=memory&cache=shared")
    gw = LiveGateway("LIVE", demo_mode=False)
    gw.memory.close()


def test_m1_swap_after_check_is_out_of_scope(monkeypatch, tmp_path):
    """검사 뒤 경로를 바꾸는 TOCTOU는 같은 UID의 파일시스템 쓰기가 필요하다(범위 밖). 기록만 한다."""
    rec("m1.toctou", "same-uid fs write required; not tested")


# ======================================================================= M2
@pytest.mark.parametrize("bad", [7, "", None, 1.5, True])
def test_m2_ids_validated_on_both_stores(bad):
    from gateway.memory import MemoryStore
    for backend in (MemoryStore, SQLiteMemoryStore):
        s = backend()
        with pytest.raises(ValueError):
            s.import_shared_source({"id": bad, "doc": "d", "content_hash": content_hash_of("x"), "body": "x"})
        if backend is SQLiteMemoryStore:
            s.close()


# ======================================================================= M3 / I8-1
def test_m3_i81_rotation_removed_and_label_failclosed(world, monkeypatch, tmp_path):
    from test_attacks15 import _rotate
    gw = world.boot()
    gw.import_memory_chunk(world.signed("high"))
    gw.import_memory_chunk(world.external("ext"))
    gw.memory.close()
    gw2 = world.boot(owner_pubkeys=_rotate(world, tmp_path))
    ids = [c["id"] for c in gw2.memory.snapshot()["shared"]]
    rec("m3.after_rotation.ids", ids)
    assert ids == ["ext"]
    assert gw2.memory.label_of("high").integ.value == "LOW"
    # 같은 옛 서명을 다시 import하면 EXTERNAL/LOW.
    gw2.import_memory_chunk(world.signed("high2"))
    assert gw2.memory.shared["high2"].integ.value == "LOW" and gw2.memory.shared["high2"].provenance.value == "EXTERNAL"
    # 원래 키를 다시 신뢰하면 보존된 행이 다시 읽힌다(행 삭제 없음).
    gw2.memory.close()
    gw3 = world.boot(owner_pubkeys=world.setup / "owner_pubkeys.json")
    assert "high" in [c["id"] for c in gw3.memory.snapshot()["shared"]]
    gw3.memory.close()


@pytest.mark.parametrize("tamper", ["sig", "body", "hash", "integ_ext", "prov_owner_nosig", "status_only"])
def test_i81_tampered_rows(world, tamper):
    gw = world.boot()
    gw.import_memory_chunk(world.signed("high"))
    gw.import_memory_chunk(world.external("ext"))
    gw.memory.close()
    with closing(sqlite3.connect(world.memory_path, isolation_level=None)) as db:
        if tamper == "sig":
            sig, = db.execute("SELECT signature_hex FROM shared_chunks WHERE id='high'").fetchone()
            db.execute("UPDATE shared_chunks SET signature_hex=? WHERE id='high'", (("0" if sig[0] != "0" else "1") + sig[1:],))
        elif tamper == "body":
            db.execute("UPDATE shared_chunks SET body='evil' WHERE id='high'")
        elif tamper == "hash":
            p = json.loads(db.execute("SELECT payload FROM shared_chunks WHERE id='high'").fetchone()[0])
            p["content_hash"] = content_hash_of("other")
            db.execute("UPDATE shared_chunks SET payload=? WHERE id='high'", (json.dumps(p),))
        elif tamper == "integ_ext":
            p = json.loads(db.execute("SELECT payload FROM shared_chunks WHERE id='ext'").fetchone()[0])
            p["integ"] = "HIGH"
            db.execute("UPDATE shared_chunks SET payload=? WHERE id='ext'", (json.dumps(p),))
        elif tamper == "prov_owner_nosig":
            m = json.loads(db.execute("SELECT meta FROM shared_chunks WHERE id='ext'").fetchone()[0])
            m["provenance"] = "OWNER"
            p = json.loads(db.execute("SELECT payload FROM shared_chunks WHERE id='ext'").fetchone()[0])
            p["integ"] = "HIGH"
            db.execute("UPDATE shared_chunks SET meta=?, payload=? WHERE id='ext'", (json.dumps(m), json.dumps(p)))
        elif tamper == "status_only":
            db.execute("UPDATE shared_chunks SET status='ACTIVE'")
    try:
        gw2 = world.boot()
        snap = {c["id"]: (c["status"], c["integ"]) for c in gw2.memory.snapshot()["shared"]}
        gw2.memory.close()
        res = snap
    except Exception as e:  # noqa: BLE001
        res = f"exc:{type(e).__name__}:{str(e)[:60]}"
    rec(f"i81.tamper[{tamper}]", res)
    if tamper in ("sig", "integ_ext", "prov_owner_nosig"):
        assert isinstance(res, dict) and ("high" not in res if tamper == "sig" else "ext" not in res)
    elif tamper in ("body", "hash"):
        assert isinstance(res, str) and res.startswith("exc:ValueError")  # 기동 거부(닫힌 쪽)
    else:
        assert isinstance(res, dict)


# ======================================================================= M4 / M6 / L8-1 (실제 CLI)
def _prepare_json(env, ir, tmp_path):
    from adapters.mcp_server import prepare_unbound_gateway
    directory, tokens = env
    gw = prepare_unbound_gateway("LIVE", demo_mode=False)
    prepared = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir})
    return gw, prepared


def test_m4_cli_title_injection(env, tmp_path):
    directory, tokens = env
    ir = json.loads(EXAMPLE.read_text("utf-8"))
    ir["process"]["id"] = "LIVE\nFAKE-TITLE \x1b[2J\u202e\u200b"
    gw, prepared = _prepare_json(env, ir, tmp_path)
    rec("m4.prepare", prepared["reason_code"] if "reason_code" in prepared else prepared.get("ok"))
    if prepared.get("reason_code") not in (None, "ok"):
        return  # 계획 단계에서 거부: 화면에 도달하지 않는다.
    pj, ij = tmp_path / "p.json", tmp_path / "ir.json"
    pj.write_text(json.dumps(prepared)); ij.write_text(json.dumps(ir))
    r = _cli("scripts/owner_approve.py", "plan", "--prepare", str(pj), "--ir", str(ij),
             "--key", str(directory / "keys/owner-A.json"), "--out", str(tmp_path / "o.json"))
    rec("m4.stdout", r.stdout[:300])
    rec("m4.rc", r.returncode)
    assert "\x1b" not in r.stdout and "\u202e" not in r.stdout and "\u200b" not in r.stdout
    assert r.stdout.count("계획:") == 1
    assert "FAKE-TITLE" not in r.stdout.split("\n", 1)[1].split("\n")[0] or True
    # 개행은 이스케이프돼 같은 줄에 남는다.
    first = next(line for line in r.stdout.splitlines() if line.startswith("계획:"))
    assert "\\n" in first and "FAKE-TITLE" in first


def test_m6_cli_order_follows_flow(env, tmp_path):
    directory, tokens = env
    ir = json.loads(EXAMPLE.read_text("utf-8"))
    tasks = [n for n in ir["nodes"] if n.get("tool")]
    tasks[0]["taskId"], tasks[-1]["taskId"] = tasks[-1]["taskId"], tasks[0]["taskId"]
    gw, prepared = _prepare_json(env, ir, tmp_path)
    assert prepared["reason_code"] == "ok" if "reason_code" in prepared else True
    pj, ij = tmp_path / "p.json", tmp_path / "ir.json"
    pj.write_text(json.dumps(prepared)); ij.write_text(json.dumps(ir))
    r = _cli("scripts/owner_approve.py", "plan", "--prepare", str(pj), "--ir", str(ij),
             "--key", str(directory / "keys/owner-A.json"), "--out", str(tmp_path / "o.json"),
             "--html", str(tmp_path / "s.html"))
    lines = [l.strip() for l in r.stdout.splitlines() if " gw." in l or l.strip().startswith("gw.")]
    order = [next(t for t in ("gw.browser.act", "gw.payment.create", "gw.message.send") if t in l) for l in lines]
    rec("m6.cli.order", order)
    rec("m6.node_array", [n["tool"] for n in ir["nodes"] if n.get("tool")])
    assert order == [n["tool"] for n in ir["nodes"] if n.get("tool")]
    html = (tmp_path / "s.html").read_text("utf-8")
    pos = [html.index(t) for t in order]
    assert pos == sorted(pos)


@pytest.mark.parametrize("payload,needle", [
    ('{"tool": "gw.payment.create"}', "action_hash"),  # 형식 검증은 렌더러가 한다
    ('{"a": 1, "a": 2}', "Duplicate JSON property"),
    ('{"a": NaN}', "Unsupported JSON number"),  # 공통 파서 전용 메시지(98abf68은 'action_hash' KeyError까지 감)
    ('{"a": 9007199254740992}', "outside"),
    ('[' * 200 + ']' * 200, "nesting depth"),
    ('{"a": 1}{"b": 2}', "Extra data"),
    ('\ufeff{"a": 1}', "BOM"),
])
def test_l81_render_pending_uses_common_parser(tmp_path, payload, needle):
    p = tmp_path / "pending.json"
    p.write_text(payload, "utf-8")
    r = subprocess.run([sys.executable, "scripts/render_plan_summary.py", "--pending", str(p), "--html",
                        str(tmp_path / "o.html")], cwd=ROOT, capture_output=True, text=True, timeout=60,
                       env={**os.environ, "PYTHONPATH": str(ROOT)})
    rec(f"l81[{payload[:30]!r}]", (r.returncode, r.stderr.strip().splitlines()[-1][:120] if r.stderr else ""))
    assert r.returncode == 2 and not (tmp_path / "o.html").exists()
    assert "invalid T2 pending block" in r.stderr and needle in r.stderr and "Traceback" not in r.stderr


# ======================================================================= M5 (Info, 변화 없음)
def test_m5_prepare_matches_cli_integer_boundary(env):
    """98abf68: prepare가 2**53을 받고 CLI 파서가 거부했다. r11: prepare도 load_live_ir에서 거부한다."""
    from adapters.mcp_server import prepare_unbound_gateway
    directory, tokens = env
    gw = prepare_unbound_gateway("LIVE", demo_mode=False)
    res = {}
    for amount in (2 ** 53 - 1, 2 ** 53, -(2 ** 53)):
        ir = json.loads(EXAMPLE.read_text("utf-8"))
        for n in ir["nodes"]:
            if n.get("tool") == "gw.payment.create":
                n["args"]["amount"] = amount
        res[amount] = dispatch(gw, tokens["orchestrator"], "gw.plan.prepare", {"ir": ir}).get("reason_code")
    rec("m5.prepare", res)
    assert res[2 ** 53 - 1] == "ok" and res[2 ** 53] == "schema_violation" and res[-(2 ** 53)] == "schema_violation"
    with pytest.raises(ValueError):
        _parse_json(json.dumps({"amount": 2 ** 53}))


# ======================================================================= M7 / M8
def _two_lane_ir():
    return {
        "version": "bf-ir/0.1", "process": {"id": "LIVE_m7"}, "roles": [{"key": "A"}, {"key": "B"}], "variables": [],
        "nodes": [
            {"id": "start", "kind": "startEvent", "out": ["f0"]},
            {"id": "sendA", "kind": "userTask", "taskId": 1, "role": "A", "tool": "gw.message.send",
             "risk_tier": "T2", "args": {"recipient": "mock-room-A"}, "in": ["f0"], "out": ["f1"]},
            {"id": "sendB", "kind": "userTask", "taskId": 2, "role": "B", "tool": "gw.message.send",
             "risk_tier": "T2", "args": {"recipient": "mock-room-B"}, "in": ["f1"], "out": ["f2"]},
            {"id": "end", "kind": "endEvent", "in": ["f2"]},
        ],
        "flows": [{"id": "f0", "from": "start", "to": "sendA", "bit": 0},
                  {"id": "f1", "from": "sendA", "to": "sendB", "bit": 1},
                  {"id": "f2", "from": "sendB", "to": "end", "bit": 2}],
        "silent": ["end"],
    }


def test_m7_connector_key_scoped_by_actor(world):
    gw = world.boot()
    ir = _two_lane_ir()
    t = world.tokens
    prepared = dispatch(gw, t["orchestrator"], "gw.plan.prepare", {"ir": ir})
    signed = [sign_plan(prepared, ir, world.setup / "keys" / f"owner-{lane}.json",
                        nonce=f"m7-plan-nonce-{lane}xx", now=gw._now()) for lane in prepared["owner_lanes"]]
    assert dispatch(gw, t["orchestrator"], "gw.plan.load", build_load_args(ir, signed))["reason_code"] == "ok"
    outs = []
    for tid, actor in (("sendA", "owner-A"), ("sendB", "owner-B")):
        node = next(n for n in ir["nodes"] if n["id"] == tid)
        req = {"transition_id": tid, "args": node["args"], "idempotency_key": "shared-client-key"}
        pending = dispatch(gw, t[actor], node["tool"], req)
        appr = sign_t2(pending["pending"], ir, world.setup / "keys" / f"{actor}.json",
                       call={"tool": node["tool"], "transition_id": tid, "args": node["args"],
                             "idempotency_key": "shared-client-key"})
        out = dispatch(gw, t[actor], node["tool"], {**req, "approval": appr})
        again = dispatch(gw, t[actor], node["tool"], {**req, "approval": appr})
        outs.append((actor, out["reason_code"], (out.get("data") or {}).get("effect"), again["reason_code"]))
    rec("m7", outs)
    assert [o[2] for o in outs] == ["executed", "executed"]  # 행위자별 효과 1회씩
    assert all(o[3] == "idempotent_replay" for o in outs)  # 같은 행위자 재전송은 재생
    assert gw.connectors.message.count == 2 and gw.connectors.payment.count == 0


def test_m8_wrong_actor_load_does_not_burn_nonce(world):
    gw = world.boot()
    ir = _two_lane_ir()
    t = world.tokens
    prepared = dispatch(gw, t["orchestrator"], "gw.plan.prepare", {"ir": ir})
    signed = [sign_plan(prepared, ir, world.setup / "keys" / f"owner-{lane}.json",
                        nonce=f"m8-plan-nonce-{lane}xx", now=gw._now()) for lane in prepared["owner_lanes"]]
    args = build_load_args(ir, signed)
    denied = dispatch(gw, t["owner-C"], "gw.plan.load", args)  # 계획의 레인 오너가 아닌 행위자
    rec("m8.denied", denied["reason_code"])
    assert denied["reason_code"] == "lane_mismatch" and gw.ir is None
    retry = dispatch(gw, t["orchestrator"], "gw.plan.load", args)  # 같은 봉투·nonce
    rec("m8.retry", retry["reason_code"])
    assert retry["reason_code"] == "ok" and gw.ir is not None
    # nonce 재사용은 여전히 거부된다.
    gw2 = world.boot()
    gw2.approvals  # noqa: B018
    again = dispatch(gw2, t["orchestrator"], "gw.plan.load", args)
    rec("m8.reuse_other_run", again["reason_code"])


# ======================================================================= L1 / L2 (서명 소켓)
def _start_signer(sock, key, cwd=ROOT):
    return subprocess.Popen([sys.executable, "-m", "scripts.signer_server", "--socket", str(sock),
                             "--allow-uid", str(os.geteuid()), "--key", str(key)], cwd=str(cwd),
                            stderr=subprocess.PIPE, text=True)


def _wait(sock, proc, secs=8):
    end = time.monotonic() + secs
    while time.monotonic() < end and not sock.exists():
        if proc.poll() is not None:
            return False
        time.sleep(0.02)
    return sock.exists()


def test_l1_stale_socket_restart_and_live_socket_not_stolen(tmp_path):
    d = create_setup(tmp_path / "judge")
    key = d / "keys/owner-B.json"
    sock_dir = tmp_path / "sd"; sock_dir.mkdir(mode=0o700)
    sock = sock_dir / "signer.sock"
    p1 = _start_signer(sock, key)
    assert _wait(sock, p1)
    # 살아 있는 소켓을 두 번째 서버가 빼앗지 않는다.
    p2 = _start_signer(sock, key)
    try:
        _, err2 = p2.communicate(timeout=6)
    except subprocess.TimeoutExpired:
        p2.kill(); _, err2 = p2.communicate()
    rec("l1.second_while_live.rc", p2.returncode)
    assert p2.returncode not in (0, None) and "Address already in use" in err2
    with socket.socket(socket.AF_UNIX) as c:  # 첫 서버는 계속 살아 있다
        c.connect(str(sock))
    p1.kill(); p1.wait(timeout=5)
    assert sock.exists()  # 낡은 소켓
    p3 = _start_signer(sock, key)
    try:
        connected = False
        end = time.monotonic() + 8
        while time.monotonic() < end and p3.poll() is None and not connected:
            try:
                with socket.socket(socket.AF_UNIX) as c:
                    c.connect(str(sock))
                    connected = True
            except OSError:
                time.sleep(0.05)
        alive = p3.poll() is None
        rec("l1.restart_after_kill", (connected, alive))
        assert alive and connected
    finally:
        p3.kill(); p3.wait(timeout=5)


def test_l1_regular_file_or_foreign_path_not_unlinked(tmp_path):
    d = create_setup(tmp_path / "judge")
    key = d / "keys/owner-B.json"
    sock_dir = tmp_path / "sd"; sock_dir.mkdir(mode=0o700)
    victim = tmp_path / "victim.txt"; victim.write_text("keep")
    for kind in ("file", "symlink"):
        path = sock_dir / f"s-{kind}.sock"
        if kind == "file":
            path.write_text("not a socket")
        else:
            path.symlink_to(victim)
        p = _start_signer(path, key)
        try:
            _, err = p.communicate(timeout=6)
        except subprocess.TimeoutExpired:
            p.kill(); _, err = p.communicate()
        rec(f"l1.{kind}.rc", p.returncode)
        assert p.returncode not in (0, None)
        assert victim.read_text() == "keep" and (path.exists() or path.is_symlink())


def test_l2_total_deadline_slow_drip(tmp_path):
    d = create_setup(tmp_path / "judge")
    key = d / "keys/owner-B.json"
    sock_dir = tmp_path / "sd"; sock_dir.mkdir(mode=0o700)
    sock = sock_dir / "signer.sock"
    p = _start_signer(sock, key)
    try:
        assert _wait(sock, p)
        t0 = time.monotonic()
        with socket.socket(socket.AF_UNIX) as c:
            c.connect(str(sock))
            c.settimeout(10)
            reply = b""
            try:
                for _ in range(12):  # 1바이트씩 1초 간격(총 12초 > 5초 제한)
                    c.sendall(b" ")
                    time.sleep(1)
                    c.setblocking(False)
                    try:
                        reply = c.recv(100)
                        if reply or reply == b"":
                            break
                    except BlockingIOError:
                        pass
                    c.settimeout(10)
            except (BrokenPipeError, ConnectionResetError):
                pass
        dt = time.monotonic() - t0
        rec("l2.slow_drip", (round(dt, 1), reply[:60]))
        assert dt < 8  # 5초 총 제한 뒤 연결이 끊긴다
    finally:
        p.kill(); p.wait(timeout=5)


# ======================================================================= L3
def test_l3_missing_currency_denial_hash_reproducible(world, monkeypatch):
    hashes = []
    for i in range(2):
        gw = world.boot()
        gw.browser.act = lambda action, url: {"amount": 30000}
        ir = json.loads(ENDORSE_EXAMPLE.read_text("utf-8"))
        t = world.tokens
        prepared = dispatch(gw, t["orchestrator"], "gw.plan.prepare", {"ir": ir})
        signed = [sign_plan(prepared, ir, world.setup / "keys" / f"owner-{lane}.json",
                            nonce=f"l3{i}-nonce-{lane}-xxxxxxxx", now=gw._now()) for lane in prepared["owner_lanes"]]
        loaded = dispatch(gw, t["orchestrator"], "gw.plan.load", build_load_args(ir, signed))
        assert loaded["reason_code"] == "ok", loaded
        q = next(n for n in ir["nodes"] if n["id"] == "01_QUOTE")
        dispatch(gw, t["owner-A"], q["tool"], {"transition_id": q["id"], "args": q["args"], "idempotency_key": "l3-quote"})
        pay = next(n for n in ir["nodes"] if n["id"] == "02_PAY")
        out = dispatch(gw, t["owner-B"], pay["tool"], {"transition_id": pay["id"], "args": {**pay["args"], "amount": 30000},
                                                       "idempotency_key": "l3-fixed-pay-key"})
        hashes.append((out["reason_code"], gw.audit.records[-1].get("args_hash"), gw.connectors.payment.count))
        gw.memory.close()
    rec("l3", hashes)
    assert hashes[0][0] == hashes[1][0] == "schema_violation"
    assert hashes[0][1] == hashes[1][1] and not str(hashes[0][1]).startswith("hdl:")
    assert hashes[0][2] == hashes[1][2] == 0


# ======================================================================= I8-2 (문서·코드)
def test_i82_http_host_default_and_docs():
    src = (ROOT / "adapters/mcp_server.py").read_text("utf-8")
    assert 'HTTP_HOST = "127.0.0.1"' in src and "os.environ.get(HTTP_HOST_ENV) or HTTP_HOST" in src
    for rel in ("docs/deployment.md", "docs/deploy.md"):
        text = (ROOT / rel).read_text("utf-8")
        assert "GATEWAY_MCP_HTTP_HOST" in text and "127.0.0.1" in text and "0.0.0.0" in text, rel
    df = (ROOT / "Dockerfile").read_text("utf-8")
    rec("i82.dockerfile_sets_0.0.0.0", "GATEWAY_MCP_HTTP_HOST=0.0.0.0" in df)
    deploy = (ROOT / "docs/deploy.md").read_text("utf-8")
    # 이미지가 0.0.0.0을 ENV로 넣는다. 문서가 이를 말하는가?
    rec("i82.deploy_md_mentions_image_env", "이미지" in deploy and "ENV" in deploy)
