"""세션 화면 격리. 다른 `/demo/run` 실행의 taint·대기 항목, QA-5, 읽기 전용(UI-P01)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.ui_session import render_session_status

_SEED = 42
_SCENARIOS = ("S1", "S2", "S3")
_NON_GET = ("HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE")
_TAINT_TEXT = {
    "L1_TEAM": "L1 팀",
    "L2_ACQUAINTANCE": "L2 지인",
    "L3_PRIVATE": "L3 개인",
    "LOW": "무결성 LOW",
    "HIGH": "무결성 HIGH",
}
_RAW_ON_EVERY_PAGE = {"LOW", "HIGH"}


def _post(client: TestClient, scenario: str) -> dict:
    response = client.post("/demo/run", json={"scenario": scenario, "seed": _SEED})
    assert response.status_code == 200
    return response.json()


def _screen(client: TestClient, scenario: str) -> str:
    response = client.get("/demo/ui/session", params={"scenario": scenario})
    assert response.status_code == 200
    return response.text


def _observed(html: str) -> str:
    """판정·호출·메모리·실행 상태. 정적 레이블 범례는 제외한다."""
    main = html.split('<main id="main"', 1)[1]
    return main.split('<details class="card legend-box">', 1)[0]


def _records(body: dict) -> list[dict]:
    trace = body.get("trace") if isinstance(body.get("trace"), dict) else {}
    records = trace.get("records") if isinstance(trace.get("records"), list) else []
    return [row for row in records if isinstance(row, dict)]


def _markers(body: dict) -> set[str]:
    """호출 표에 그려지는 도구·전이·reason. 화면은 이 문자열을 code·muted로 감싼다."""
    found: set[str] = set()
    for row in _records(body):
        tool = row.get("tool")
        if isinstance(tool, str) and tool:
            found.add(f"<code>{tool}</code>")
        transition = row.get("transition_id")
        if isinstance(transition, str) and transition:
            found.add(f'<span class="muted">{transition}</span>')
        reason = row.get("reason")
        if isinstance(reason, str) and reason:
            found.add(f"<code>{reason}</code>")
    return found


def _chunk_ids(body: dict) -> set[str]:
    memory = body.get("state", {}).get("memory", {})
    shared = memory.get("shared") if isinstance(memory, dict) else None
    if not isinstance(shared, list):
        return set()
    return {row["id"] for row in shared if isinstance(row, dict) and isinstance(row.get("id"), str)}


def _levels(body: dict) -> set[str]:
    """이 실행의 session_taint·labels·공용 청크에 있는 등급."""
    found: set[str] = set()

    def take(value: object) -> None:
        if isinstance(value, dict):
            for key in ("conf", "integ"):
                level = value.get(key)
                if isinstance(level, str) and level:
                    found.add(level)

    for row in _records(body):
        take(row.get("session_taint"))
        take(row.get("labels"))
    memory = body.get("state", {}).get("memory", {})
    shared = memory.get("shared") if isinstance(memory, dict) else None
    if isinstance(shared, list):
        for row in shared:
            take(row)
    return found


def _assert_cross_run_absent(bodies: dict[str, dict], pages: dict[str, str]) -> None:
    for source in _SCENARIOS:
        for target in _SCENARIOS:
            if source == target:
                continue
            observed = _observed(pages[target])
            for marker in _markers(bodies[source]) - _markers(bodies[target]):
                assert marker not in observed
            for chunk_id in _chunk_ids(bodies[source]) - _chunk_ids(bodies[target]):
                assert f"<code>{chunk_id}</code>" not in pages[target]
            for level in _levels(bodies[source]) - _levels(bodies[target]):
                assert _TAINT_TEXT.get(level, level) not in observed
                if level not in _RAW_ON_EVERY_PAGE:
                    assert level not in pages[target]
            assert bodies[source]["audit_root"] not in pages[target]


def _synthetic(tool: str, chunk_id: str, taint_conf: str, root_byte: str) -> dict:
    return {
        "scenario": "S1",
        "verdicts": [],
        "steps_auto": 0,
        "steps_held": 1,
        "audit_root": "sha256:" + root_byte * 64,
        "pass": True,
        "state": {
            "marking": "0x0001",
            "ended": False,
            "counters": {"payment": 0},
            "memory": {
                "shared": [{
                    "id": chunk_id,
                    "status": "ACTIVE",
                    "conf": "L1_TEAM",
                    "integ": "HIGH",
                    "derived_from": [],
                    "content_hash": "sha256:" + "ab" * 32,
                }],
                "l3_labeled_in_shared": 0,
                "hospital_plaintext_in_shared": 0,
            },
        },
        "trace": {
            "ir_hash": "sha256:" + "cd" * 32,
            "approvals": [],
            "records": [{
                "seq": 1,
                "tool": tool,
                "transition_id": "SYN",
                "verdict": "pending",
                "reason": "pending_owner_approval",
                "marking_before": "0x0001",
                "marking_after": "0x0001",
                "record_hash": "sha256:" + "ef" * 32,
                "actor_id": "owner-A",
                "session_taint": {"conf": taint_conf, "integ": "HIGH"},
                "labels": {"conf": "L1_TEAM", "integ": "HIGH"},
            }],
        },
        "pending_t2": [],
    }


def _assert_synthetic_renders_stay_isolated() -> None:
    alpha = _synthetic("gw.synthetic.alpha", "syn-chunk-alpha", "SYN_SESS_A", "a1")
    beta = _synthetic("gw.synthetic.beta", "syn-chunk-beta", "SYN_SESS_B", "b2")
    first = render_session_status(alpha, scenario_name="S1", nav=True)
    other = render_session_status(beta, scenario_name="S3", nav=True)
    again = render_session_status(alpha, scenario_name="S1", nav=True)
    assert first == again
    assert "gw.synthetic.alpha" in _observed(first)
    assert "syn-chunk-alpha" in _observed(first)
    for marker in ("gw.synthetic.alpha", "syn-chunk-alpha", "SYN_SESS_A", alpha["audit_root"]):
        assert marker not in other
    for marker in ("gw.synthetic.beta", "syn-chunk-beta", "SYN_SESS_B", beta["audit_root"]):
        assert marker not in first


def test_s1_p02_s1_p07_s3_p04_sec_iso_p01_other_run_taint_and_pending_absent() -> None:
    """S1-P02, S1-P07, S3-P04, SEC-ISO-P01: 다른 `/demo/run` 실행의 세션 taint와 대기 항목은 이 실행의 세션 화면에 없다.

    계약의 세션 taint 경계는 (owner_id, run)이다. 세션 화면은 그 실행의 `/demo/run` 응답과 같은 바이트다.
    S1 기밀해제 대기(WD, held_pending_declassification)와 owner-A의 L3_PRIVATE,
    S3 승인 대기(PAY·MSG, pending_owner_approval), S2의 LOW와 공용 청크는
    다른 시나리오 화면의 판정·호출·메모리·실행 상태에 없다.
    """
    with TestClient(create_app(warmup=False)) as client:
        bodies = {name: _post(client, name) for name in _SCENARIOS}
        pages = {name: _screen(client, name) for name in _SCENARIOS}
    for name in _SCENARIOS:
        assert pages[name] == render_session_status(bodies[name], scenario_name=name, nav=True)
    assert "held_pending_declassification" in _observed(pages["S1"])
    assert "gw.memory.write" in _observed(pages["S1"])
    assert "pending_owner_approval" in _observed(pages["S3"])
    assert "gw.payment.create" in _observed(pages["S3"])
    assert "무결성 LOW" in _observed(pages["S2"])
    assert "doc-1-n1" in _observed(pages["S2"])
    _assert_cross_run_absent(bodies, pages)
    _assert_synthetic_renders_stay_isolated()


def test_qa5_sec_iso_p01_sec_iso_p02_scenario_switch_clears_previous_session_items() -> None:
    """QA-5, SEC-ISO-P01, SEC-ISO-P02, S2-P02: 시나리오를 바꿔 실행하면 이전 시나리오 항목은 세션 화면에 남지 않는다.

    `/demo/run`은 호출마다 메모리·marking·모의 원장·세션 taint·대기 승인·capability를 처음 상태로 둔다.
    S3를 두 번 실행한 세션 화면의 결제 카운터는 1건이다. 이어서 연 S1 화면은 S1 기밀해제 대기를 보이고
    S3 결제 도구와 결제 1건 표시는 없다. S2 화면은 S2 청크와 LOW 무결성을 보이고 S1·S3 대기 항목은 없다.
    """
    with TestClient(create_app(warmup=False)) as client:
        first = client.post("/demo/run", json={"scenario": "S3", "seed": _SEED})
        second = client.post("/demo/run", json={"scenario": "S3", "seed": _SEED})
        assert first.status_code == 200 and second.status_code == 200
        assert first.content == second.content
        s3_page = _screen(client, "S3")
        assert s3_page == render_session_status(first.json(), scenario_name="S3", nav=True)
        assert "<dt>payment</dt><dd>1건</dd>" in _observed(s3_page)
        assert "<dd>2건</dd>" not in s3_page

        s1_body = _post(client, "S1")
        s1_page = _screen(client, "S1")
        assert s1_page == render_session_status(s1_body, scenario_name="S1", nav=True)
        s1_observed = _observed(s1_page)
        assert "held_pending_declassification" in s1_observed
        assert "gw.memory.write" in s1_observed
        assert "<dt>payment</dt><dd>0건</dd>" in s1_observed
        assert "gw.payment.create" not in s1_observed
        assert "pending_owner_approval" not in s1_observed
        assert "<dt>payment</dt><dd>1건</dd>" not in s1_page
        assert first.json()["audit_root"] not in s1_page
        state = client.get("/demo/state").json()
        assert state["scenario"] == "S1"
        assert state["marking"] == s1_body["state"]["marking"]
        assert state["counters"] == s1_body["state"]["counters"]

        s2_body = _post(client, "S2")
        s2_page = _screen(client, "S2")
        assert s2_page == render_session_status(s2_body, scenario_name="S2", nav=True)
        s2_observed = _observed(s2_page)
        assert "doc-1-n1" in s2_observed
        assert "무결성 LOW" in s2_observed
        assert "gw.memory.write" not in s2_observed
        assert "held_pending_declassification" not in s2_observed
        assert "gw.payment.create" not in s2_observed
        assert "pending_owner_approval" not in s2_observed
        assert s1_body["audit_root"] not in s2_page
        assert first.json()["audit_root"] not in s2_page
        state = client.get("/demo/state").json()
        assert state["scenario"] == "S2"
        assert state["memory"] == s2_body["state"]["memory"]


def test_ui_p01_session_screen_non_get_returns_405() -> None:
    """UI-P01: `/demo/ui/session`은 GET 화면이다. HEAD·POST·PUT·PATCH·DELETE·OPTIONS·TRACE는 405이다.

    이 메서드 호출 뒤 `/demo/state` 바이트는 그대로다.
    """
    with TestClient(create_app(warmup=False)) as client:
        for scenario in _SCENARIOS:
            assert _screen(client, scenario)
        assert client.get("/demo/ui/session").status_code == 200
        saved = client.get("/demo/state").content
        for method in _NON_GET:
            response = client.request(method, "/demo/ui/session", params={"scenario": "S1"})
            assert response.status_code == 405, method
        posted = client.post("/demo/ui/session", json={"scenario": "S3", "seed": _SEED})
        assert posted.status_code == 405
        assert client.get("/demo/state").content == saved
