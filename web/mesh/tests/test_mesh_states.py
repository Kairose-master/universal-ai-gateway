"""(속성 ID 없음) LIVE-P690의 메시 지도 상태, 키보드, 줄바꿈을 확인한다."""

from pathlib import Path


_STATIC = Path(__file__).resolve().parents[1] / "static"


def test_live_p690_mesh_state_copy():
    """(속성 ID 없음) LIVE-P690의 메시 빈·로딩·오류 문구와 다시 시도를 확인한다."""
    js = (_STATIC / "memory_map.js").read_text(encoding="utf-8")
    replay = (_STATIC / "replay.js").read_text(encoding="utf-8")
    assert "아직 단계가 없어요" in js
    assert "상태를 불러오는 중…" in js
    assert "메모리 지도 상태를 불러오지 못했어요" in js
    assert "등록된 노드가 없다." in js
    assert "기록된 이벤트가 없다." in js
    assert "mesh-retry" in js
    assert "mesh-state" in js
    assert "mesh-empty" in js
    assert "주인 A" in js and "주인 B" in js and "주인 C" in js
    assert '{ color: "ok", icon: "✓", text: "허용" }' in js
    assert '{ color: "deny", icon: "✕", text: "거부" }' in js
    assert '{ color: "pending", icon: "⏳", text: "확인 대기" }' in js
    assert "재생 기록을 불러오지 못했다." in replay
    assert "재생 기록을 불러오는 중…" in replay
    assert "mesh-retry" in replay
    assert replay.count("start(params)") == 2


def test_live_p690_mesh_keyboard_and_wrap():
    """(속성 ID 없음) LIVE-P690의 메시 Esc, 포커스 링, 줄바꿈을 확인한다."""
    js = (_STATIC / "memory_map.js").read_text(encoding="utf-8")
    css = (_STATIC / "memory_map.css").read_text(encoding="utf-8")
    assert "Escape" in js
    assert "mesh-details" in js
    assert "owner-card" in js
    assert "setOpen(false)" in js
    assert ":focus-visible" in css
    assert ".mesh-retry" in css
    assert "white-space: normal" in css
    assert "overflow-wrap: anywhere" in css
    assert "text-overflow: ellipsis" not in css
    assert "outline-offset: 2px" in css
