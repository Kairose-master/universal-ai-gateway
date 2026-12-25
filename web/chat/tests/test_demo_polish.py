"""LIVE-P553 시연 말풍선의 라벨, 접힘, 오류 조치와 출력 재현성을 확인한다."""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import live  # noqa: E402

SECRET = "sk-q712-demo-key-value"
CASES = {
    "zero": [],
    "one": [{"id": "u1", "role": "user", "text": "안녕"}],
    "five": [
        {"id": "t1", "role": "user", "text": "견적을 조회해 줘."},
        {
            "id": "t2",
            "role": "assistant",
            "text": "견적 도구를 호출한다.",
            "tool_calls": [{
                "name": "gw.quote",
                "arguments": {"merchant": "mock-merchant-01", "amount": 30000, "token": SECRET},
            }],
        },
        {"id": "t3", "role": "tool", "text": "견적 30000 KRW"},
        {"id": "t4", "role": "user", "text": "그 금액으로 결제를 만들어 줘."},
        {
            "id": "t5",
            "role": "agent",
            "text": "결제 호출을 남긴다.",
            "tool_calls": [
                {"name": "gw.payment.create", "arguments": {"amount": 30000}},
                {"name": "gw.payment.notify", "args": {"channel": "mock"}},
            ],
        },
    ],
    "three": [
        {"id": "e1", "role": "user", "text": "결제를 진행해 줘."},
        {
            "id": "e2",
            "role": "assistant",
            "text": "요청을 처리하지 못했다.",
            "error": {
                "code": "timeout",
                "token": SECRET,
                "key": SECRET,
                "action": f"키 {SECRET}를 복사해 다시 시도한다.",
            },
        },
        {
            "id": "e3",
            "role": "tool",
            "text": "도구 응답 없음",
            "error": {"code": "bad-response", "api_key": SECRET},
        },
    ],
}
EXPECTED_LABELS = {
    "zero": [],
    "one": ["사용자"],
    "five": ["사용자", "에이전트", "도구", "사용자", "에이전트"],
    "three": ["사용자", "에이전트", "도구"],
}
EXPECTED_ACTIONS = (
    ("timeout", "잠시 뒤 같은 요청을 다시 보낸다."),
    ("connection-refused", "연결 대상을 확인한 뒤 다시 시도한다."),
    ("bad-response", "응답 형식을 확인한 뒤 다시 시도한다."),
    ("unavailable", "잠시 뒤 다시 시도한다."),
)


class _DemoHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.labels: list[str] = []
        self.details: list[dict[str, str]] = []
        self.summaries = 0
        self.errors: list[tuple[str, str]] = []
        self._who = False
        self._error = False
        self._code = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "p" and values.get("class") == "who":
            self._who = True
            self._buf = []
        if tag == "details":
            self.details.append({key: item or "" for key, item in values.items()})
        if tag == "summary":
            self.summaries += 1
        if tag == "section" and values.get("id") == "demo-error":
            self._error = True
        if self._error and tag == "code":
            self._code = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self._who:
            self.labels.append("".join(self._buf))
            self._who = False
        if tag == "code" and self._code:
            self.errors.append(("".join(self._buf), ""))
            self._code = False
            self._buf = []
        if tag == "p" and self._error and self.errors and self.errors[-1][1] == "":
            self.errors[-1] = (self.errors[-1][0], "".join(self._buf).strip())
        if tag == "section" and self._error:
            self._error = False

    def handle_data(self, data: str) -> None:
        if self._who or self._code or (self._error and not self._code):
            self._buf.append(data)


def test_live_p553_demo_polish() -> None:
    """LIVE-P553 역할 라벨, 접힘 기본값, 오류 조치, 키 값 부재, 두 번 렌더의 바이트 일치를 확인한다."""
    app = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="demo-error"' in page
    for role, label in (("user", "사용자"), ("assistant", "에이전트"), ("agent", "에이전트"), ("tool", "도구")):
        assert f'{role}: "{label}"' in app
    assert "who.textContent = roleLabel(message.role);" in app

    block = app.split("function toolCallBlock(", 1)[1].split("\nfunction ", 1)[0]
    assert 'document.createElement("details")' in block
    assert 'document.createElement("summary")' in block
    assert 'event.key !== "Enter"' in block
    assert 'event.key !== " "' in block
    assert "details.open = !details.open" in block
    assert "details.open = true" not in block

    stick = app.split("function stickToBottom()", 1)[1].split("\nfunction ", 1)[0]
    assert "if (!followLatest)" in stick
    assert "scrollTop = node.scrollHeight" in stick

    for code, action in EXPECTED_ACTIONS:
        assert action in app
        assert live.DEMO_ERROR_ACTIONS[code] == action
    assert live.DEMO_ERROR_ACTION_DEFAULT == "오류 코드를 확인한 뒤 다시 시도한다."

    for name, messages in CASES.items():
        first = live.render_demo_thread(messages)
        second = live.render_demo_thread(json_copy(messages))
        assert first == second
        assert SECRET.encode() not in first
        parsed = _DemoHTML()
        parsed.feed(first.decode("utf-8"))
        assert parsed.labels == EXPECTED_LABELS[name]
        assert parsed.summaries == len(parsed.details)
        assert all("open" not in attrs for attrs in parsed.details)
        assert all(attrs.get("class") == "tool-call" for attrs in parsed.details)
        if name == "zero":
            assert parsed.details == []
            assert parsed.errors == []
        if name == "five":
            assert len(parsed.details) == 3
        if name == "three":
            assert parsed.errors == [
                ("timeout", "잠시 뒤 같은 요청을 다시 보낸다."),
                ("bad-response", "응답 형식을 확인한 뒤 다시 시도한다."),
            ]
            assert "복사해" not in first.decode("utf-8")


def json_copy(value):
    if isinstance(value, list):
        return [json_copy(item) for item in value]
    if isinstance(value, dict):
        return {key: json_copy(item) for key, item in value.items()}
    return value
