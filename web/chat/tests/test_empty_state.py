"""대화 빈 상태의 정적 화면 계약."""

import re
import threading
from urllib.request import urlopen

from test_screen import server


def test_q393_empty_state_assets_are_local_and_korean() -> None:
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        base = f"http://{host}:{port}"
        try:
            def read(path: str) -> str:
                with urlopen(base + path, timeout=5) as response:
                    return response.read().decode("utf-8")

            page = read("/")
            script = read("/static/empty_state.js")
            app = read("/static/app.js")
        finally:
            httpd.shutdown()
            thread.join(timeout=5)

    assert '<template id="empty-state">' in page
    assert '<section data-empty-state aria-label="대화 시작 안내">' in page
    assert "<p>아직 대화가 없습니다.</p>" in page
    assert 'data-empty-state-guide>시나리오를 선택해 대화를 시작하세요.</p>' in page
    assert "<div data-empty-state-scenarios></div>" in page
    scripts = re.findall(r'<script src="([^"]+)" defer></script>', page)
    assert "/static/empty_state.js" in scripts
    assert scripts.index("/static/empty_state.js") < scripts.index("/static/app.js")
    assert all(src.startswith("/static/") and src.endswith(".js") for src in scripts)

    assert 'querySelector("#empty-state").content.cloneNode(true)' in script
    assert '"선택할 수 있는 시나리오가 없습니다."' in script
    assert "button.textContent = scenario" in script
    assert 'button.addEventListener("click", () => openScenario(scenario))' in script
    assert "els.messages.replaceChildren(content)" in script
    assert not re.search(r"""(?i)\b[a-z][a-z0-9+.-]*://|["'`]//""", script)
    assert "fetch(" not in script
    assert "innerHTML" not in script
    for condition in ("data.conversations", "messages", "screen.messages"):
        assert re.search(rf"if \({re.escape(condition)}\.length === 0\) {{\s+renderEmptyState\(\);", app)
