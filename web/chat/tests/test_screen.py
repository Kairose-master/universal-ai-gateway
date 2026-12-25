"""승인 카드가 조회 전용인지, 같은 시나리오가 같은 화면 데이터를 내는지."""

from __future__ import annotations

import json
import sys
import threading
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import display  # noqa: E402
import server  # noqa: E402
import view  # noqa: E402

OFFICIAL_ROOTS = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}

_FORBIDDEN_TAGS = {"form", "button", "input", "textarea", "select", "a"}
_FORBIDDEN_ATTRS = {"onclick", "onchange", "onsubmit", "formaction", "action", "href"}


class _CardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.bad_attrs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag)
        for name, value in attrs:
            if name.lower() in _FORBIDDEN_ATTRS or name.lower().startswith("on"):
                self.bad_attrs.append(name)
            if value and value.lower().startswith("javascript:"):
                self.bad_attrs.append(value)


def _cards(screen: dict) -> list[dict]:
    found = []
    for message in screen["messages"]:
        found.extend(message["cards"])
    return found


def test_same_scenario_same_screen() -> None:
    for scenario, root in OFFICIAL_ROOTS.items():
        first = view.screen_json(scenario)
        second = view.screen_json(scenario)
        assert first == second
        screen = json.loads(first)
        assert screen["run"]["audit_root"] == root
        assert screen["run"]["pass"] is True
        assert screen["seed"] == 42
        assert screen["source"] == "fixture"
        assert screen["example"] is False
        focus = next(item for item in screen["messages"] if item["id"] == screen["focus_message_id"])
        assert focus["cursor"] == screen["panel"]


def test_approval_cards_are_read_only() -> None:
    s1 = view.screen_for("S1")
    s2 = view.screen_for("S2")
    s3 = view.screen_for("S3")
    assert _cards(s2) == []
    assert s1["panel"]["pending_t2"] == []
    assert s1["panel"]["pending_other"]
    assert s1["panel"]["pending_other"][0]["reason_code"] == "held_pending_declassification"
    assert s3["panel"]["pending_t2"]
    assert s3["panel"]["pending_t2"][0]["transition_id"] == "PAY"
    assert s3["end_panel"]["pending_t2"] == []

    for screen in (s1, s3):
        cards = _cards(screen)
        assert cards
        for card in cards:
            assert card["readonly"] is True
            assert card["title"] == "확인 대기"
            assert card["source"] == "fixture"
            assert "signature" not in card
            assert "private_key" not in card
            html = card["html"]
            assert html == view.render_approval_card(card)
            assert "확인 대기" in html
            assert "조회 전용" in html
            parser = _CardParser()
            parser.feed(html)
            assert set(parser.tags).isdisjoint(_FORBIDDEN_TAGS)
            assert parser.bad_attrs == []
            lowered = html.lower()
            for token in ("<form", "<button", "<input", "<textarea", "<select", "<a ", "onclick", "owner_approve"):
                assert token not in lowered

    blob = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (
            ROOT / "static" / "index.html",
            ROOT / "static" / "app.js",
            ROOT / "server.py",
        )
    )
    for token in ("/api/sign", "/api/approve", "/api/grant", "owner_approve"):
        assert token not in blob
    assert 'querySelector("form, button:not([data-copy]), input, textarea, select, a")' in (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert 'class="composer"' in page
    assert "서명" not in page


def test_screen_omits_secret_and_plaintext() -> None:
    for scenario in OFFICIAL_ROOTS:
        raw = view.screen_json(scenario).decode("utf-8")
        assert "tok_" not in raw
        assert "병원" not in raw
        assert "private_key" not in raw
        assert "signature_hex" not in raw


def test_example_turn_is_marked() -> None:
    other = view.example_turn("안녕")
    assert other["example"] is True
    assert "예시" in other["text"]
    assert other["open_scenario"] is None
    official = view.example_turn("S3")
    assert official["example"] is True
    assert official["open_scenario"] == "S3"
    assert "예시" in official["text"]


def test_http_session_is_stable_and_post_does_not_sign() -> None:
    server.reset_examples()
    httpd = server.make_server(0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address
    base = f"http://{host}:{port}"
    try:
        health = json.loads(urlopen(base + "/api/health").read())
        assert health == {"ok": True}
        first = urlopen(base + "/api/sessions/S3").read()
        second = urlopen(base + "/api/sessions/S3").read()
        assert first == second
        before = view.screen_json("S3")
        created = _post(base + "/api/conversations", {})
        assert created["example"] is True
        posted = _post(base + "/api/messages", {"conversation_id": "S3", "text": "결제해 줘"})
        assert posted["assistant"]["example"] is True
        assert "예시" in posted["assistant"]["text"]
        assert view.screen_json("S3") == before
        missing = _post(base + "/api/sign", {}, expect=404)
        assert missing["error"] == "not found"
    finally:
        httpd.shutdown()
        thread.join(timeout=5)


def _post(url: str, payload: dict, expect: int = 200) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, headers={"content-type": "application/json"}, method="POST")
    try:
        response = urlopen(request)
    except Exception as exc:
        status = getattr(exc, "code", None)
        if status != expect:
            raise
        return json.loads(exc.read().decode("utf-8"))
    body = json.loads(response.read().decode("utf-8"))
    assert response.status == expect or expect == 200
    return body


WORKFLOW_ROOTS = {
    "W1": ["sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996"],
    "W2": [
        "sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006",
        "sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee",
    ],
    "W3": ["sha256:4f6a6c8d17af4a40d466770a0075119a069f8d3aacd8146cf0773495c78b4454"],
}


def test_http_opens_workflow_traces_with_audit_root_first() -> None:
    httpd = server.make_server(0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address
    base = f"http://{host}:{port}"
    try:
        boot = json.loads(urlopen(base + "/api/bootstrap").read())
        assert boot["workflows"] == ["W1", "W2", "W3"]
        ids = [row["id"] for row in boot["conversations"]]
        assert ids[:6] == ["W1", "W2", "W3", "S1", "S2", "S3"]
        for scenario, roots in WORKFLOW_ROOTS.items():
            first = urlopen(base + f"/api/sessions/{scenario}").read()
            assert urlopen(base + f"/api/sessions/{scenario}").read() == first
            screen = json.loads(first)
            committed = json.loads((server.TRACES / f"{scenario.lower()}.json").read_text(encoding="utf-8"))
            assert {k: v for k, v in screen.items() if k not in ("roots", "messages")} == {
                k: v for k, v in committed.items() if k != "messages"
            }
            assert len(screen["messages"]) == len(committed["messages"])
            for got, raw in zip(screen["messages"], committed["messages"]):
                assert {k: v for k, v in got.items() if k != "text"} == {k: v for k, v in raw.items() if k != "text"}
                assert got["text"] == display.sanitize_call_text(raw["text"])
            assert screen["demo_mode"] == "replay"
            assert [row["value"] for row in screen["roots"]] == roots
            assert screen["roots"][0]["key"] == "audit_root"
            if scenario == "W2":
                assert screen["roots"][1] == {"key": "flow_audit_root", "label": "결제 흐름 루트",
                                              "value": committed["run"]["audit_root"]}
        for scenario, root in OFFICIAL_ROOTS.items():
            screen = json.loads(urlopen(base + f"/api/sessions/{scenario}").read())
            assert screen["roots"] == [{"key": "audit_root", "label": "audit_root", "value": root}]
        posted = _post(base + "/api/messages", {"conversation_id": "W2", "text": "W3"})
        assert posted["assistant"]["open_scenario"] == "W3"
        assert posted["assistant"]["example"] is True
    finally:
        httpd.shutdown()
        thread.join(timeout=5)

def test_workflow_call_lines_hide_blank_tool_and_use_node_name() -> None:
    """도구 값이 없으면 끝 노드 이름을 쓰고, 이름이 없으면 None 조각과 구분점을 숨긴다."""
    assert display.call_line("gateway", None, "end") == "gateway · end"
    assert display.call_line("gateway", None, "AS1") == "gateway · AS1"
    assert display.call_line("gateway", None, "end", {"name": "문서 병합 완료"}) == "gateway · 문서 병합 완료 · end"
    assert display.call_line("owner-B", "gw.doc.merge_section", "document_merge") == (
        "owner-B · gw.doc.merge_section · document_merge"
    )
    assert display.sanitize_call_text("gateway · None · end\nallow / ok") == "gateway · end\nallow / ok"
    assert display.sanitize_call_text("gateway · null · AJ2") == "gateway · AJ2"

    httpd = server.make_server(0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address
    base = f"http://{host}:{port}"
    try:
        for scenario in ("W1", "W2", "W3"):
            screen = json.loads(urlopen(base + f"/api/sessions/{scenario}").read())
            for message in screen["messages"]:
                first = message["text"].split("\n", 1)[0]
                parts = [part.strip() for part in first.split(" · ")]
                assert "None" not in parts
                assert "null" not in parts
                assert "" not in parts
        w3 = json.loads(urlopen(base + "/api/sessions/W3").read())
        last = [row for row in w3["messages"] if row["role"] == "assistant"][-1]
        assert last["text"].split("\n", 1)[0] == "gateway · end"
    finally:
        httpd.shutdown()
        thread.join(timeout=5)
