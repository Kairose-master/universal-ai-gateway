"""KM-P1~KM-P5. 로컬 카카오 채널 모의의 허용 목록, 인증, 멱등, 루프백, 재현성."""

from __future__ import annotations

import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from gateway.kakao_mock.server import KakaoChannelMock, send

_TOKEN = "km-test-token-9c1e"
_PACKAGE = Path(__file__).resolve().parents[2] / "gateway" / "kakao_mock"
_MARKERS = ("kakao.com", "kakaoapi")
_URL = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": "Bearer " + token}


def _post(client: TestClient, token: str, room: str, text: str, request_id: str):
    return client.post(
        "/v1/channel/messages",
        json={"room": room, "text": text, "request_id": request_id},
        headers=_auth(token),
    )


def _messages(client: TestClient, token: str) -> list[dict]:
    response = client.get("/v1/channel/messages", headers=_auth(token))
    assert response.status_code == 200
    body = response.json()
    assert token not in response.text
    return body["messages"]


def _loopback_host(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def test_km_p1_room_outside_allowlist_is_forbidden():
    """KM-P1 허용 목록 밖 room은 403 room_not_allowed이고 저장은 0건이다."""
    server = KakaoChannelMock(_TOKEN, ["team-room"])
    with TestClient(server.app) as client:
        for room, request_id in (("other-room", "km-p1-a"), ("", "km-p1-b")):
            response = _post(client, _TOKEN, room, "한 줄 공지", request_id)
            assert response.status_code == 403
            assert response.json() == {"code": -5, "msg": "room_not_allowed"}
            assert _TOKEN not in response.text
        assert _messages(client, _TOKEN) == []


def test_km_p2_missing_or_wrong_token_is_unauthorized():
    """KM-P2 토큰이 없거나 다르면 401이고 저장은 0건이다."""
    server = KakaoChannelMock(_TOKEN, ["team-room"])
    wrong = "km-test-token-wrong"
    header_sets = (
        {},
        {"Authorization": ""},
        {"Authorization": "Bearer " + wrong},
        {"Authorization": "Basic " + _TOKEN},
        {"Authorization": "bearer " + _TOKEN},
    )
    with TestClient(server.app) as client:
        for headers in header_sets:
            response = client.post(
                "/v1/channel/messages",
                json={"room": "team-room", "text": "한 줄 공지", "request_id": "km-p2"},
                headers=headers,
            )
            assert response.status_code == 401
            assert response.json() == {"code": -401, "msg": "invalid_token"}
            assert _TOKEN not in response.text
            assert wrong not in response.text
            assert _messages(client, _TOKEN) == []
        listed = client.get("/v1/channel/messages", headers={"Authorization": "Bearer " + wrong})
        assert listed.status_code == 401
        assert _TOKEN not in listed.text
        assert wrong not in listed.text


def test_km_p3_same_request_id_stores_once():
    """KM-P3 같은 request_id 재전송은 첫 응답을 돌려주고 저장은 1건이다."""
    calls = {"n": 0}

    def clock() -> int:
        calls["n"] += 1
        return 1000 + calls["n"]

    server = KakaoChannelMock(_TOKEN, ["team-room"], clock=clock)
    with TestClient(server.app) as client:
        first = _post(client, _TOKEN, "team-room", "첫 공지", "km-p3")
        second = _post(client, _TOKEN, "team-room", "다른 본문", "km-p3")
        assert first.status_code == 200
        assert second.status_code == 200
        assert second.json() == first.json()
        assert first.json()["code"] == "200"
        assert first.json()["cid"] == "km-p3"
        assert first.json()["result"] == {"detail_code": "NRM0000", "detail_message": "성공"}
        stored = _messages(client, _TOKEN)
        assert len(stored) == 1
        assert stored[0]["text"] == "첫 공지"
        assert stored[0]["request_id"] == "km-p3"
        assert stored[0]["received_at"] == 1001
        assert calls["n"] == 1
        assert _TOKEN not in first.text
        assert _TOKEN not in json.dumps(stored, ensure_ascii=False)


def test_km_p4_non_loopback_bind_and_url_rejected(monkeypatch):
    """KM-P4 127.0.0.1 이외 바인드와 비루프백 URL은 거부되고 소스의 외부 도메인은 0건이다."""
    server = KakaoChannelMock(_TOKEN, ["team-room"])
    for host in ("0.0.0.0", "203.0.113.5", "localhost", "::1"):
        with pytest.raises(ValueError):
            server.serve(host, 9)

    opened: list[dict] = []

    class Client:
        def __init__(self, *args, **kwargs):
            opened.append(kwargs)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            opened.append({"url": url, "json": kwargs.get("json"), "headers": kwargs.get("headers")})
            raise RuntimeError("stop before network")

    monkeypatch.setattr("httpx.Client", Client)
    for url in (
        "http://203.0.113.5/v1/channel/messages",
        "https://example.com/v1/channel/messages",
        "http://localhost.example/v1/channel/messages",
        "http://evil.example@127.0.0.1/v1/channel/messages",
        "http://127.0.0.1.example/v1/channel/messages",
    ):
        with pytest.raises(ValueError):
            send(url, _TOKEN, "team-room", "한 줄", "km-p4")
    assert opened == []

    loopback = "http://127.0.0.1:9/v1/channel/messages"
    with pytest.raises(RuntimeError, match="stop before network"):
        send(loopback, _TOKEN, "team-room", "한 줄", "km-p4")
    assert opened[0]["follow_redirects"] is False
    assert opened[0]["trust_env"] is False
    assert opened[1]["url"] == loopback
    assert opened[1]["json"] == {
        "room": "team-room",
        "text": "한 줄",
        "request_id": "km-p4",
    }
    assert _TOKEN not in json.dumps(opened[1]["json"], ensure_ascii=False)

    hits: list[str] = []
    sources = sorted(_PACKAGE.rglob("*.py"))
    assert sources
    for path in sources:
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        for marker in _MARKERS:
            if marker in lowered:
                hits.append(f"{path.name}:{marker}")
        for match in _URL.finditer(text):
            raw = match.group(0).rstrip(").,")
            host = urlsplit(raw).hostname
            if host is None or not _loopback_host(host):
                hits.append(f"{path.name}:{raw}")
    assert hits == []


def test_km_p5_same_input_order_same_stored_list():
    """KM-P5 같은 시계와 같은 입력 순서면 저장 목록이 같다."""
    sequence = (
        ("room-a", "하나", "r1"),
        ("room-b", "둘", "r2"),
        ("room-a", "셋", "r3"),
    )
    stamps = (10, 20, 30)

    def run() -> dict:
        cursor = {"i": 0}

        def clock() -> int:
            value = stamps[cursor["i"]]
            cursor["i"] += 1
            return value

        server = KakaoChannelMock(_TOKEN, ["room-a", "room-b"], clock=clock)
        with TestClient(server.app) as client:
            for room, text, request_id in sequence:
                response = _post(client, _TOKEN, room, text, request_id)
                assert response.status_code == 200
            listed = client.get("/v1/channel/messages", headers=_auth(_TOKEN))
            assert listed.status_code == 200
            assert cursor["i"] == len(stamps)
            return listed.json()

    first = run()
    second = run()
    assert first == second
    assert [item["received_at"] for item in first["messages"]] == list(stamps)
    assert [item["text"] for item in first["messages"]] == ["하나", "둘", "셋"]
    assert [item["uid"] for item in first["messages"]] == ["1", "2", "3"]
    assert [item["room"] for item in first["messages"]] == ["room-a", "room-b", "room-a"]
    assert _TOKEN not in json.dumps(first, ensure_ascii=False)
