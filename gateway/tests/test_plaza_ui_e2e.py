"""LIVE-P669와 LIVE-P670의 빌더 광장의 Chromium 종단 흐름을 확인한다."""

import json
import os
import re
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOST = "127.0.0.1"
ADAPTERS = {"owner-A": "openai", "owner-B": "anthropic", "owner-C": "mcp"}
FAKE_KEY = "q822-local-test-key"
ADVANCE = "#advance:enabled"
CONFIRM = 'button[data-action="confirm"]:enabled'
DONE_STEPS = "document.querySelectorAll('.step-list .badge[data-status=done]').length"
UI_READY = "!document.querySelector('#reset:disabled')"


class MissingSetupPanel(AssertionError):
    """통합 기준 화면에 실행 설정 패널이 빠져 있다."""


# 빌더의 데모 앱과 Host 검사를 사용하고 운영체제가 포트를 배정한다.
_BUILDER = """
import uvicorn
from deploy.builder_app import build_app
from gateway.host_check import HostCheck, allowed_hosts

builder = build_app()
try:
    uvicorn.run(HostCheck(builder, allowed_hosts("127.0.0.1")),
                host="127.0.0.1", port=0, access_log=False)
finally:
    if builder._plaza_store is not None:
        builder._plaza_store.close()
        builder._plaza_directory.cleanup()
"""


def _leftover_mesh(tmp_path):
    """명령줄에 임시 폴더가 들어 있는 mesh 프로세스를 /proc에서 찾는다."""
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            args = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if str(tmp_path) in args and " mesh." in args:
            found.append((int(entry.name), args))
    return found


def _reap_group(process):
    """서버가 만든 mesh.node 자식까지 프로세스 그룹 단위로 거둔다."""
    group = process.pid
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(group, sig)
        except ProcessLookupError:
            return
        if sig == signal.SIGTERM:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                continue
            # 서버가 끝났어도 남은 자식이 있으면 곧바로 KILL 한다.
            try:
                os.killpg(group, 0)
            except ProcessLookupError:
                return


@contextmanager
def _serve(tmp_path, env, timeout):
    command = [sys.executable, "-c", _BUILDER]
    ready = re.compile(r"Uvicorn running on http://127\.0\.0\.1:(\d+)")
    log = tmp_path / "builder.log"
    with log.open("wb") as output, subprocess.Popen(
        command, cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
        start_new_session=True,
    ) as process:
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if match := ready.search(log.read_text(encoding="utf-8")):
                    yield int(match[1])
                    return
                if process.poll() is not None:
                    break
                time.sleep(0.05)
            pytest.fail(f"루프백 서버 기동 실패\n{log.read_text(encoding='utf-8')}")
        finally:
            _reap_group(process)


@pytest.fixture
def plaza(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from scripts import harness_browser_smoke as smoke

    executable = smoke.find_chromium()
    if executable is None:
        pytest.skip(smoke.SKIPPED)

    env = {
        "PATH": os.environ["PATH"],
        "LANG": "C.UTF-8",
        "DEMO_MODE": "1",
        "BUILDER_SURFACE": "demo",
        "GATEWAY_CONNECTION_TOKEN": os.environ["GATEWAY_CONNECTION_TOKEN"],
        "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
        "TMPDIR": str(tmp_path),
    }

    @contextmanager
    def open_page(base_url=None, *, key=None):
        builder_env = dict(env)
        if base_url is not None:
            builder_env.update(GATEWAY_LLM_BASE_URL=base_url, GATEWAY_LLM_MODEL="rehearsal-model")
        if key is not None:
            builder_env["OMNIROUTE_API_KEY"] = key
        with _serve(tmp_path, builder_env, smoke.TIMEOUT) as port:
            with smoke.Chromium(executable, tmp_path).open() as browser:
                browser.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                             deviceScaleFactor=1, mobile=False)
                browser.navigate(f"http://{HOST}:{port}/plaza/")
                yield browser

    yield open_page, env
    assert not _leftover_mesh(tmp_path), "시험 뒤에 mesh 프로세스가 남았다."


def _expand_setup(browser):
    if browser.evaluate("document.querySelector('#setup-toggle')?.getAttribute('aria-expanded')") == "false":
        browser.press("#setup-toggle", False)
        browser.wait("!document.querySelector('#setup-controls').hidden")


def _attach_all(browser):
    for owner, adapter in ADAPTERS.items():
        browser.choose(owner, adapter, False)
        browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
        badge = f'.owner-column[data-owner="{owner}"] [data-state=attached]'
        browser.wait(f"document.querySelector({json.dumps(badge)}) !== null")


def _select_live(browser):
    browser.evaluate(
        "(() => { const select = document.querySelector('#assistant-mode');"
        " select.value = 'live'; select.dispatchEvent(new Event('change', {bubbles: true})); })()"
    )
    assert browser.evaluate("document.querySelector('#live-banner')?.innerText") == "실제 AI: 재현 보장 없음"


def _state(browser):
    return browser.evaluate(
        "fetch('/plaza/api/state?mode=details').then(response => response.json())",
        await_promise=True,
    )


def _advance_to(browser, target):
    for _ in range(33):
        control = browser.wait(f"""{UI_READY} && (
            {DONE_STEPS} >= {target} ? 'done' :
            document.querySelector('{CONFIRM}') ? '{CONFIRM}' :
            document.querySelector('{ADVANCE}') ? '{ADVANCE}' : null
        )""")
        if control == "done":
            return
        browser.press(control, False)
    pytest.fail(f"{target}단계 실행 완료에 도달하지 못했다.")


def test_live_p669_setup_panel(plaza):
    open_page, _ = plaza
    with open_page() as browser:
        if not browser.evaluate("Boolean(document.querySelector('#setup-toggle'))"):
            raise MissingSetupPanel
        assert browser.evaluate("document.querySelector('#setup-toggle').getAttribute('aria-expanded')") == "false"
        _expand_setup(browser)
        assert browser.evaluate("document.querySelector('#setup-toggle').getAttribute('aria-expanded')") == "true"


def test_live_p669_replay(plaza, tmp_path):
    from mesh.scenarios.m9_plaza import verify_nodes

    open_page, env = plaza
    with open_page() as browser:
        _expand_setup(browser)
        assert browser.evaluate("document.querySelector('#assistant-mode').value") == "replay"
        assert _state(browser)["seed"] == 42
        _attach_all(browser)
        _advance_to(browser, 19)

        browser.press('a[href="/plaza/#audit"]', False)
        browser.wait("location.hash === '#audit'")
        assert browser.evaluate("document.querySelector('#audit [data-verdict]').dataset.verdict") == "ok"
        assert browser.evaluate("document.querySelectorAll('#audit tbody tr[data-av-key]').length") == 55
        assert browser.evaluate("Number(document.querySelectorAll('#audit .audit-summary dd')[1].textContent)") == 17
        roots = browser.evaluate("""Object.fromEntries(
            [...document.querySelectorAll('#audit .node-roots li')].map(row =>
                [row.querySelector('.node-name').textContent, row.querySelector('code').textContent])
        )""")
        audit_dir, = tmp_path.glob("builder-plaza-*/run-0")
        browser_audit = verify_nodes(audit_dir)
        assert browser_audit["ok"], browser_audit["errors"]

    auto = subprocess.run(
        [sys.executable, "-m", "mesh.harness_plaza", "--auto", "--json",
         "--seed", "42", "--dir", str(tmp_path / "cli-run")],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True, timeout=90,
    )
    expected = json.loads(auto.stdout)["audit"]["nodes"]
    assert expected
    assert browser_audit["nodes"] == expected
    # 감사 요약은 접두어를 포함한 앞 16자를 보내고 화면은 접두어를 뺀다.
    assert roots == {node: info["audit_root"][:16].removeprefix("sha256:") for node, info in expected.items()}


@pytest.fixture
def fake_openai(plaza):
    from scripts.fake_openai_server import Server

    with Server(0, "none", 0, 42, FAKE_KEY) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/v1"
        finally:
            server.shutdown()
            worker.join()


def test_live_p669_live(plaza, fake_openai):
    open_page, _ = plaza
    with open_page(fake_openai, key=FAKE_KEY) as browser:
        _expand_setup(browser)
        _select_live(browser)
        _expand_setup(browser)
        _attach_all(browser)
        before = _state(browser)
        assert before["assistant_mode"] == "live"
        assert before["live_ai"]["enabled"] is True
        assert set(before["attached"]) == set(ADAPTERS)

        browser.press(ADVANCE, False)
        browser.wait(UI_READY)
        after_advance = _state(browser)
        assert after_advance["run_id"] == before["run_id"]
        assert after_advance["attached"] == before["attached"]
        assert [step["n"] for step in after_advance["steps"] if step["status"] == "done"] == [1, 2]
        assert [step["n"] for step in after_advance["steps"] if step["status"] == "waiting_confirm"] == [3]

        browser.press(CONFIRM, False)
        browser.wait(UI_READY)
        state = _state(browser)
        assert state["assistant_mode"] == "live"
        assert [step["n"] for step in state["steps"] if step["status"] == "done"][:3] == [1, 2, 3]
        marks = browser.evaluate("""[...document.querySelectorAll(
            '.step-list .badge[data-status=done]')].slice(0, 3).map(badge => badge.dataset.mark)""")
        assert marks == ["ok", "wait", "ok"]


def test_live_p669_missing_key(plaza, fake_openai):
    open_page, _ = plaza
    with open_page(fake_openai) as browser:
        _expand_setup(browser)
        _select_live(browser)
        _expand_setup(browser)
        _attach_all(browser)
        before = _state(browser)
        browser.press(ADVANCE, False)
        alert = browser.wait("document.querySelector('[role=alert]')?.innerText", check_alert=False)
        assert "키가 없어 실제 AI를 쓸 수 없다" in alert
        assert browser.evaluate("document.querySelector('#assistant-mode').value") == "live"
        assert browser.evaluate(DONE_STEPS) == 0
        assert _state(browser) == before
