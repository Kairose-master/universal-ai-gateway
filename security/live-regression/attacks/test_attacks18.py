"""r13 감사(integration/r13 52ebd3cd3fa8e280ac368cc5e0e7d327d48570c3) 경계 시험. Kakao_보안검증, 2026-12-02.

대상 계보: 36aae9f → f480c73(UI 패치) → c339e15(attacks JSON source_commit) → 52ebd3c(P23 34807d16).

실행: 감사 사본의 gateway/tests/live/ 에 test_attacks_extmcp.py와 함께 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks18.py
  scripts/ci_attacks.py는 이 파일을 test_attacks*.py 묶음으로 함께 집어 간다.

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다. FastAPI 화면 시험은
    TestClient(ASGI 프로세스 내부)만 쓴다.
  * 가짜 MCP 서버는 tmp의 로컬 stdio 스크립트(test_attacks_extmcp.Peer). 키·토큰은 테스트 값.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  F  F5 taint 선상승: 실패·예외 경로에서도 올린 taint로 판정한다(기대)
  S  C4 세션 분리: 범위 없는 관찰(off-plan 오너 달력 읽기)이 합산 taint에 남는다(V-S1)
  T  _check_trusted_file(dev6 695ba39): 끈끈이 조상 허용의 경계와 심볼릭 링크 대상 부모·링크 소유자(V-T1, V-T2)
  U  /demo/ui 화면(dev3, f480c739 패치): GET 무상태, 한 번 등록, 헤더, DEMO_MODE=0 폐쇄, 정보 노출(기대)
     CSP script-src 'none'(UI-P01, V-U1)
  U 기대 시험 중 U1·U2·U3(9건)은 UI 패치 전 36aae9f에서 실패하고 52ebd3c에서 통과한다(review-r13.md 4.3절).
"""
from __future__ import annotations

import json
import os
import socket
import stat
import tempfile
from pathlib import Path

import pytest

from gateway import external_mcp
from gateway.external_mcp import ExternalMCPConnector, _check_trusted_file
from gateway.types import ConfLevel, IntegLevel, ReasonCode as R

from tests.live import test_live_review2 as fx
from tests.live.test_attacks_extmcp import ACT, READ, Peer, load as ext_load, plan_for
from tests.live.test_generic_path_p0 import OWNER_PUB, PAY, _gw, _ir, _signed_load, _tok

TOKEN = fx.TOKEN
NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)


@pytest.fixture(autouse=True)
def _guard(monkeypatch, tmp_path):
    NET.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    for name in tuple(os.environ):
        if name.startswith(("GATEWAY_MAIL_", "GATEWAY_AUDIT_")) or name in ("GATEWAY_SEND_CONNECTOR",
                                                                             "GATEWAY_EXTERNAL_TOOLS"):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": fx.PUB}))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    yield
    assert NET == [], f"네트워크 진입점 호출: {NET}"


def _root_sticky_tmp() -> Path:
    tmp = Path("/tmp")
    meta = os.stat(tmp)
    if meta.st_uid != 0 or not meta.st_mode & stat.S_ISVTX or not meta.st_mode & 0o002:
        pytest.skip("/tmp이 root 소유 끈끈이 디렉터리가 아니다(사용자 네임스페이스 등)")
    return tmp


def _accepts(path: Path) -> bool:
    try:
        _check_trusted_file(path)
    except ValueError:
        return False
    return True


@pytest.fixture
def private_tmp():
    """/tmp 아래 0700 개인 디렉터리. 끝나면 지운다."""
    _root_sticky_tmp()
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="atk18-") as d:
        yield Path(d)


@pytest.fixture
def trusted_home():
    with tempfile.TemporaryDirectory(prefix=".atk18-", dir=Path.home()) as d:
        yield Path(d)


# ================================================================ F. F5 taint 선상승(기대)
@pytest.mark.parametrize("failure", ["is_error", "connector_exception"])
def test_f_failed_external_call_keeps_raised_taint(trusted_home, monkeypatch, failure):
    """외부 READ가 실패(isError)하거나 커넥터가 일반 예외를 내도 행위자 taint는 EXTERNAL/LOW로 남고,
    같은 실행의 외부 T2는 low_integrity_t2로 막힌다. 실패 경로가 taint를 되돌리면 No Write Down 우회다."""
    peer = Peer(trusted_home, monkeypatch)
    if failure == "is_error":
        peer.update_cfg(result={"content": [{"type": "text", "text": "x"}], "isError": True})
    gw = peer.gw()
    ir = plan_for(gw, READ, ACT)
    assert ext_load(gw, ir) is R.OK
    if failure == "connector_exception":
        def boom(self, tool, args, deadline):
            raise RuntimeError("connector crashed")
        monkeypatch.setattr(ExternalMCPConnector, "execute", boom)
    try:
        out = gw.call(TOKEN, READ, transition_id="ext0")
        reason = out.reason
    except RuntimeError:
        reason = "raised"
    assert reason is not R.OK
    assert gw.actor_taint("owner-A").integ is IntegLevel.LOW, gw.actor_taint("owner-A")
    # 판정 경로: 합산 taint로 인가하는 계획 제안이 LOW를 본다.
    proposal = gw.propose_plan(TOKEN, ir)
    assert proposal.reason is R.OK and proposal.data["integ"] == "LOW", proposal
    assert peer.ncalls() <= 1


def test_f_taint_raised_before_upstream_call(trusted_home, monkeypatch):
    """상류 호출이 진행되는 순간 이미 행위자 taint가 LOW다(F5: 잠금을 푼 사이의 다른 호출 대비)."""
    peer = Peer(trusted_home, monkeypatch)
    gw = peer.gw()
    assert ext_load(gw, plan_for(gw, READ)) is R.OK
    seen = []
    real = ExternalMCPConnector.execute

    def spy(self, tool, args, deadline):
        seen.append(gw.actor_taint("owner-A").integ)
        return real(self, tool, args, deadline)
    monkeypatch.setattr(ExternalMCPConnector, "execute", spy)
    assert gw.call(TOKEN, READ, transition_id="ext0").reason is R.OK
    assert seen == [IntegLevel.LOW]


# ================================================================ S. C4 범위 없는 관찰
def _split_gateway(monkeypatch):
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": OWNER_PUB}))
    ir = _ir("live-split-quote-pay.json")
    next(n for n in ir["nodes"] if n["id"] == "PAY")["args"] = dict(PAY)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    gw.load_calendar()
    return gw, ir


def test_s_offplan_l3_read_before_split_session_is_kept(monkeypatch):
    """대조: 분리 세션 taint가 생기기 전의 오너 L3 달력 읽기는 행위자 taint에 L3로 남는다."""
    gw, _ = _split_gateway(monkeypatch)
    slot = gw.calendar["slots"][0]
    assert gw.call(_tok(), "gw.calendar.read", args={"owner": "owner-A", "slot": slot}).reason is R.OK
    assert gw.actor_taint("owner-A").conf is ConfLevel.L3_PRIVATE


def test_s_offplan_l3_read_after_split_session_is_kept(monkeypatch):
    """읽기 세션 호출(QUOTE) 뒤의 off-plan 오너 L3 달력 읽기는 감사 기록과 행위자 합산 taint에 L3_PRIVATE로 남는다."""
    gw, _ = _split_gateway(monkeypatch)
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE",
                   args={"url": "mock://merchant/quote"}).reason is R.OK
    slot = gw.calendar["slots"][0]
    out = gw.call(_tok(), "gw.calendar.read", args={"owner": "owner-A", "slot": slot})
    assert out.reason is R.OK and out.record["session_taint"]["conf"] == "L3_PRIVATE"
    assert gw.actor_taint("owner-A").conf is ConfLevel.L3_PRIVATE, gw.actor_taint("owner-A")


# ================================================================ T. _check_trusted_file
def test_t_private_dir_below_sticky_tmp_accepted_and_direct_child_rejected(private_tmp):
    script = private_tmp / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    assert _accepts(script)
    direct = Path("/tmp") / (private_tmp.name + "-direct.py")
    direct.write_text("")
    try:
        direct.chmod(0o700)
        assert not _accepts(direct)          # 파일 바로 위(/tmp)는 엄격 규칙
    finally:
        direct.unlink()


@pytest.mark.parametrize("bits", [0o020, 0o002])
def test_t_writable_file_or_parent_rejected_under_sticky(private_tmp, bits):
    script = private_tmp / "peer.py"
    script.write_text("")
    script.chmod(0o700 | bits)
    assert not _accepts(script)
    script.chmod(0o700)
    private_tmp.chmod(0o700 | bits)
    try:
        assert not _accepts(script)
    finally:
        private_tmp.chmod(0o700)


def test_t_symlink_target_in_writable_dir_rejected(private_tmp):
    """링크 대상의 부모가 그룹·기타 쓰기면 거부한다(대상과 대상 부모는 엄격)."""
    open_dir = private_tmp / "open"
    open_dir.mkdir(mode=0o700)
    target = open_dir / "real.py"
    target.write_text("")
    target.chmod(0o700)
    open_dir.chmod(0o770)
    link = private_tmp / "link.py"
    link.symlink_to(target)
    assert not _accepts(link)
    open_dir.chmod(0o700)
    target.chmod(0o722)
    assert not _accepts(link)


def test_t_relative_symlink_to_direct_sticky_child_rejected(private_tmp):
    """상대 링크(../x)로 /tmp 바로 아래 파일을 가리키면 거부된다(대조: 아래 V-T1의 절대 링크)."""
    direct = Path("/tmp") / (private_tmp.name + "-rel.py")
    direct.write_text("")
    try:
        direct.chmod(0o700)
        link = private_tmp / "rel.py"
        link.symlink_to("../" + direct.name)
        assert not _accepts(link)
    finally:
        direct.unlink()


def _fake_stat(monkeypatch, target: Path, *, uid=None, mode=None):
    """target의 os.stat 결과에서 st_uid·st_mode만 바꾼다(다른 사용자·root 소유를 흉내 내는 모의)."""
    real_stat = os.stat

    def fake(path, *a, **kw):
        result = real_stat(path, *a, **kw)
        if os.fspath(path) == os.fspath(target):
            fields = list(result)
            if mode is not None:
                fields[0] = mode
            if uid is not None:
                fields[4] = uid
            return os.stat_result(fields)
        return result
    monkeypatch.setattr(os, "stat", fake)


def test_t_regular_file_required(private_tmp):
    """변이 TF-9: 대상이 일반 파일이 아니면(FIFO, 디렉터리) 거부한다."""
    fifo = private_tmp / "peer.fifo"
    os.mkfifo(fifo, 0o600)
    sub = private_tmp / "sub"
    sub.mkdir(mode=0o700)
    assert not _accepts(fifo) and not _accepts(sub)


@pytest.mark.parametrize("which", ["file", "parent", "ancestor"])
def test_t_foreign_owner_rejected(private_tmp, monkeypatch, which):
    """변이 TF-8: 파일·부모·조상 중 하나라도 root·실행 사용자 외 소유면 거부한다(소유자 모의)."""
    mid = private_tmp / "mid"
    (mid / "sub").mkdir(parents=True, mode=0o700)
    script = mid / "sub" / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    assert _accepts(script)
    _fake_stat(monkeypatch, {"file": script, "parent": script.parent, "ancestor": mid}[which], uid=4242)
    assert not _accepts(script)


@pytest.mark.parametrize("sticky,expected", [(False, False), (True, True)])
def test_t_root_world_writable_ancestor_needs_sticky(private_tmp, monkeypatch, sticky, expected):
    """변이 TF-4: root 소유 0777 조상은 끈끈이 비트가 있을 때만 받아들인다(root 소유·모드 모의)."""
    mid = private_tmp / "mid"
    (mid / "sub").mkdir(parents=True, mode=0o700)
    script = mid / "sub" / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    _fake_stat(monkeypatch, mid, uid=0, mode=stat.S_IFDIR | 0o777 | (stat.S_ISVTX if sticky else 0))
    assert _accepts(script) is expected


def test_t_absolute_symlink_to_direct_sticky_child_rejected(private_tmp):
    """절대 링크(/tmp/<개인>/abs.py -> /tmp/x.py)의 대상 부모 /tmp는 엄격 규칙으로 다시 검사되어 거부된다.
    링크 경로의 조상으로 먼저 끈끈이 예외를 받은 경로도 대상 부모가 되면 엄격 여부를 다시 본다."""
    direct = Path("/tmp") / (private_tmp.name + "-abs.py")
    direct.write_text("")
    try:
        direct.chmod(0o700)
        link = private_tmp / "abs.py"
        link.symlink_to(direct)
        assert not _accepts(link)
    finally:
        direct.unlink()


def test_t_symlink_component_owned_by_other_user_rejected(private_tmp, monkeypatch):
    """경로 구성요소인 심볼릭 링크의 lstat 소유자가 root 또는 실행 사용자 밖이면 거부한다.
    링크 소유자는 대상을 바꿀 수 있다. 소유자는 lstat의 st_uid 모의로 둔다.
    (이 호스트는 fs.protected_symlinks=1이라 커널이 따라가기를 막을 수 있다. 다층 방어 항목이다.)"""
    real_dir = private_tmp / "real"
    real_dir.mkdir(mode=0o700)
    script = real_dir / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    hop = private_tmp / "hop"
    hop.symlink_to(real_dir)
    real_lstat = os.lstat

    def fake_lstat(path, *a, **kw):
        result = real_lstat(path, *a, **kw)
        if os.fspath(path) == os.fspath(hop):
            fields = list(result)
            fields[4] = 4242  # st_uid
            return os.stat_result(fields)
        return result
    monkeypatch.setattr(os, "lstat", fake_lstat)
    assert not _accepts(hop / "peer.py")


# ================================================================ U. /demo/ui 화면
UI_PAGES = ["/demo/ui", "/demo/ui/approval", "/demo/ui/approval?state=denied", "/demo/ui/plan",
            "/demo/ui/plan?scenario=S2", "/demo/ui/session?scenario=S3", "/demo/ui/audit?scenario=S2",
            "/demo/ui/mcp"]


@pytest.fixture
def demo_client(monkeypatch):
    from fastapi.testclient import TestClient
    from gateway import api
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setattr(api, "_last_state", None)
    with TestClient(api.create_app(warmup=False), raise_server_exceptions=False) as client:
        yield client


def test_u1_get_pages_do_not_change_demo_state(demo_client):
    """U1: 화면 GET은 /demo/state를 바꾸지 않는다(내부 POST에 X-Demo-Read-Only: 1)."""
    c = demo_client
    assert c.post("/demo/run", json={"scenario": "S1", "seed": 42}).status_code == 200
    saved = c.get("/demo/state").content
    for path in UI_PAGES:
        assert c.get(path).status_code == 200, path
        assert c.get("/demo/state").content == saved, path


def test_u1_read_only_header_only_suppresses_state_update(demo_client):
    """X-Demo-Read-Only는 마지막 상태 갱신만 끈다. 값을 빼거나 바꿔도 응답 바이트는 같고, 다른 효과는 없다."""
    c = demo_client
    body = {"scenario": "S3", "seed": 42}
    plain = c.post("/demo/run", json=body)
    variants = [c.post("/demo/run", json=body, headers={"X-Demo-Read-Only": v}) for v in ("1", "0", "true", "")]
    assert all(v.status_code == 200 and v.content == plain.content for v in variants)
    assert plain.json()["audit_root"] == ("sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0")


def test_u2_plan_and_mcp_registered_once_and_branch_on_accept(demo_client):
    """U2: /demo/ui/plan·/demo/ui/mcp는 한 번만 등록되고, JSON·HTML 분기는 같은 데이터에서 나온다."""
    c = demo_client
    paths = [r.path for r in c.app.routes]
    assert paths.count("/demo/ui/plan") == 1 and paths.count("/demo/ui/mcp") == 1
    for path in ("/demo/ui/plan", "/demo/ui/mcp"):
        assert c.get(path).headers["content-type"].startswith("text/html")
        for headers, query in (({"accept": "application/json"}, ""), ({}, "?format=json")):
            r = c.get(path + query, headers=headers)
            assert r.headers["content-type"].startswith("application/json"), (path, headers, query)
            json.loads(r.content)
    plan = c.get("/demo/ui/plan?format=json").json()
    assert plan["ir_hash"] in c.get("/demo/ui/plan").text


@pytest.mark.parametrize("query", ["S9", "s1", "S1%20", "LIVE", "", "..%2fS1"])
def test_u2_unknown_scenario_is_400_in_both_branches(demo_client, query):
    c = demo_client
    for extra in ("", "&format=json"):
        r = c.get(f"/demo/ui/plan?scenario={query}{extra}")
        assert r.status_code == 400 and r.json() == {"error": "unknown scenario"}, (query, extra, r.text[:80])


def test_u3_every_ui_html_response_carries_demo_headers(demo_client):
    """U3: 모든 화면 HTML 응답에 DEMO_HTML_HEADERS(CSP·nosniff)가 붙는다. 오류 응답은 HTML이 아니다."""
    from gateway.demo_views import DEMO_HTML_HEADERS
    c = demo_client
    for path in UI_PAGES + ["/demo/approval"]:
        r = c.get(path)
        assert r.headers["content-type"].startswith("text/html"), path
        for key, value in DEMO_HTML_HEADERS.items():
            assert r.headers.get(key) == value, (path, key)
        lowered = r.text.lower()
        assert "<script" not in lowered and "<form" not in lowered and " on" + "click" not in lowered, path
    for path in ("/demo/ui/plan?scenario=S9", "/demo/ui/session?scenario=S9", "/demo/ui/approval?state=x",
                 "/demo/ui/assets/fonts/x.woff2", "/demo/ui/none"):
        r = c.get(path)
        assert r.status_code in (400, 404) and not r.headers["content-type"].startswith("text/html"), path


def test_u4_demo_mode_off_closes_demo_routes(monkeypatch):
    from fastapi.testclient import TestClient
    from gateway import api
    monkeypatch.setenv("DEMO_MODE", "0")
    with TestClient(api.create_app(warmup=False)) as c:
        for path in UI_PAGES + ["/demo/ui/plan?format=json", "/demo/ui/mcp?format=json", "/demo/approval"]:
            assert c.get(path).status_code == 404, path
        assert c.post("/demo/run", json={"scenario": "S1", "seed": 42}).status_code == 404


def test_u5_trace_and_pages_hold_levels_not_raw_values(demo_client, monkeypatch):
    """U5: /demo/run trace의 labels·session_taint는 수준 값만 갖고, 화면과 응답에 연결 토큰 값이 없다."""
    c = demo_client
    levels = {e.value for e in ConfLevel} | {e.value for e in IntegLevel}
    from gateway import types as gtypes
    tokens = [t for t in getattr(gtypes, "TOKEN_TO_OWNER", {}) if isinstance(t, str) and len(t) >= 8]
    for scenario in ("S1", "S2", "S3"):
        body = c.post("/demo/run", json={"scenario": scenario, "seed": 42}, headers={"X-Demo-Read-Only": "1"})
        for record in body.json()["trace"]["records"]:
            for key in ("labels", "session_taint"):
                value = record.get(key)
                if value is None:
                    continue
                assert set(value) <= {"conf", "integ"} and set(value.values()) <= levels, (scenario, key, value)
        texts = [body.text] + [c.get(p).text for p in UI_PAGES]
        for token in tokens:
            assert not any(token in t for t in texts), scenario


def test_u6_ui_csp_forbids_scripts(demo_client):
    """UI-P01: 화면에는 스크립트가 없다. CSP는 script-src 'none'(또는 default-src 'none')으로 스크립트를 막는다.
    style-src 'unsafe-inline'은 인라인 CSS에 남아 있다."""
    csp = demo_client.get("/demo/ui").headers["content-security-policy"]
    directives = {d.strip().split(" ")[0]: d.strip() for d in csp.split(";") if d.strip()}
    script = directives.get("script-src") or directives.get("default-src")
    assert script is not None and "'none'" in script, csp
    assert "frame-ancestors" in directives, csp
