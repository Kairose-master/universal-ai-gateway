"""390px 모바일 화면의 LIVE-P675 계약을 검사한다."""

import importlib.util
import json
import re
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]


def _load_ui_shots():
    """gateway/scripts 패키지와 이름이 겹치지 않게 저장소 루트의 scripts/ui_shots.py를 경로로 불러온다."""
    name = "ui_shots_q828"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/ui_shots.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ui_shots = _load_ui_shots()
MOBILE_RULES = {
    "web/chat/static/mobile.css": r"button, select, summary,[^{]*",
    "web/harness/static/harness.css": r"#nav-toggle",
    "web/harness/static/audit_view.css": r"\.av-field select",
    "web/mesh/static/memory_map.css": r"button, summary",
    "web/status/index.html": r"header a",
    "web/x402view/index.html": r"\.transaction-controls select",
}
GEOMETRY = """(() => {
  const root = document.documentElement;
  const small = [...document.querySelectorAll('button, select, summary, a[href], input:not([type=hidden])')]
    .filter(node => node.getClientRects().length && getComputedStyle(node).visibility === 'visible')
    .flatMap(node => {
      const { width, height } = node.getBoundingClientRect();
      return width < 44 || height < 44
        ? [[node.id || node.textContent.trim(), width, height]]
        : [];
    });
  return { viewport: innerWidth, document: Math.max(root.scrollWidth, document.body.scrollWidth), small };
})()"""


def check_mobile_css():
    for path, selector in MOBILE_RULES.items():
        source = (ROOT / path).read_text(encoding="utf-8")
        matched = False
        for media in re.finditer(r"@media (?:screen and )?\(max-width: (\d+)px\)\s*\{", source):
            if not 390 <= int(media[1]) <= 799:
                continue
            end = source.index("\n" + ("  " if path.endswith(".html") else "") + "}", media.end())
            rule = re.search(selector + r"\s*\{([^}]+)\}", source[media.end():end])
            if rule:
                height = re.search(r"min-height:\s*(\d+)px", rule[1])
                matched |= height is not None and int(height[1]) >= 44
        assert matched, path


@contextmanager
def serve(server):
    with server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def check_drawer(browser):
    browser.click("#open-sidebar")
    browser.wait("document.querySelector('#sidebar').classList.contains('open')")
    assert browser.evaluate("""(() => {
      const sidebar = document.querySelector('#sidebar');
      const {left, right, top, bottom} = sidebar.getBoundingClientRect();
      const composer = document.querySelector('#composer').getBoundingClientRect();
      const x = (Math.max(left, composer.left) + Math.min(right, composer.right)) / 2;
      const y = (Math.max(top, composer.top) + Math.min(bottom, composer.bottom)) / 2;
      return sidebar.contains(document.elementFromPoint(x, y));
    })()""")
    browser.click("#close-sidebar")
    browser.wait("!document.querySelector('#sidebar').classList.contains('open')")


def test_live_p675_mobile_390_layout(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    executable = ui_shots.find_chromium()
    if executable is None:
        check_mobile_css()
        return

    from web.status.server import Server as StatusServer
    from web.x402view.server import Server as PaymentServer

    result = tmp_path / "b3.json"
    with result.open("w", encoding="utf-8") as output:
        subprocess.run(
            [sys.executable, "gateway/scripts/scenario_b3_copurchase.py",
             "--seed", "42", "--payment", "x402", "--json"],
            cwd=ROOT, stdout=output, check=True, timeout=60,
        )
    with ExitStack() as stack:
        urls = stack.enter_context(ui_shots.boot_servers(("chat", "harness", "mesh")))
        status = stack.enter_context(serve(StatusServer(0, {
            "mesh": ui_shots.MESH_STATE, "x402": result, "chat": tmp_path / "chat.json",
        })))
        payment = stack.enter_context(serve(PaymentServer(0, result)))
        pages = {
            "chat": (urls["chat"] + "/?scenario=W2", ui_shots.READY["chat"]),
            "harness": (urls["harness"], ui_shots.READY["harness"]),
            "mesh": (urls["mesh"] + "/?step=15", ui_shots.READY["mesh"]),
            "audit": (urls["harness"] + "#audit", "Boolean(document.querySelector('#audit .av-filters'))"),
            "status": (status, "document.querySelectorAll('main section').length === 3"),
            "x402": (payment + "?layout=rec", "Boolean(document.querySelector('.rec .transaction'))"),
        }
        browser = stack.enter_context(ui_shots.Browser(executable, tmp_path / "chrome"))
        for theme in ui_shots.THEMES:
            for name, (url, ready) in pages.items():
                browser.prepare(390, 810, theme)
                browser.navigate(url)
                browser.wait(f"location.href === {json.dumps(url)} && document.readyState === 'complete' && ({ready})")
                browser.settle()
                geometry = browser.evaluate(GEOMETRY)
                assert geometry == {"viewport": 390, "document": 390, "small": []}, (name, theme, geometry)
                if name == "chat":
                    check_drawer(browser)
