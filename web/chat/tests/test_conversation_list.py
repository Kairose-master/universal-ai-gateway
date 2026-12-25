"""Q395 대화 목록의 서버 카탈로그 및 조회 경로 계약."""

import json
import subprocess
import sys
import threading
from pathlib import Path
from urllib.request import urlopen

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import server  # noqa: E402
import view  # noqa: E402


@pytest.fixture
def chat_url():
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        try:
            yield f"http://{host}:{port}"
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


# Run the served scripts with a small DOM stub and record each click's fetch.
_RENDER_AND_CLICK = """
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { scripts, conversations } = JSON.parse(fs.readFileSync(0, "utf8"));

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.dataset = {};
  }
  append(...children) { this.children.push(...children); }
  replaceChildren() { this.children = []; }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(name, listener) { this[name] = listener; }
  set innerHTML(value) { throw new Error("Unexpected HTML insertion"); }
}

const list = new Element("ul");
const requests = [];
const context = vm.createContext({
  document: {
    createElement: (tag) => new Element(tag),
    querySelector: (selector) => selector === "#conv-list" ? list : new Element(selector),
    documentElement: new Element("html"),
    addEventListener: () => {},
  },
  chatA11y: { preserveListFocus: () => () => {}, syncDrawers: () => {}, makeMessageSelectable: () => {} },
  localStorage: { getItem: () => "light" },
  window: {},
  fetch: (url, options) => {
    if (url === "/api/bootstrap") return new Promise(() => {});
    requests.push({ url, method: options?.method ?? "GET" });
    return Promise.resolve({ ok: true, json: () => ({}) });
  },
  conversations,
});
for (const script of scripts) vm.runInContext(script, context);
vm.runInContext(`
  renderTabs = renderThread = closeDrawers = () => {};
  state.conversations = conversations;
  renderConversations(conversations, conversations[0].id);
`, context);

const buttons = list.children.flatMap((item) => item.children);
const byId = new Map(conversations.map((row) => [row.id, row]));
assert.equal(buttons.length, byId.size);
assert.equal(buttons[0]["aria-current"], "true");
const items = buttons.map((button) => {
  const id = button.dataset.id;
  assert.equal(button.type, "button");
  assert.equal(button.children[0].textContent, byId.get(id).title);
  assert.equal(button.children[0].children.length, 0);
  const offset = requests.length;
  button.click();
  assert.equal(requests.length, offset + 1);
  return { id, ...requests[offset] };
});
process.stdout.write(JSON.stringify(items));
"""


def test_q395_conversation_list_matches_catalog_and_opens_existing_get_routes(chat_url):
    with urlopen(chat_url + "/api/bootstrap", timeout=10) as response:
        conversations = json.load(response)["conversations"]
    with urlopen(chat_url + "/", timeout=10) as response:
        index = response.read().decode()

    script_paths = ("/static/conversation_list.js", "/static/error_banner.js", "/static/app.js")
    tags = [f'<script src="{path}" defer></script>' for path in script_paths]
    assert all(tag in index for tag in tags)
    assert index.index(tags[0]) < index.index(tags[2])
    assert index.index(tags[1]) < index.index(tags[2])
    scripts = []
    for path in script_paths:
        with urlopen(chat_url + path, timeout=10) as response:
            scripts.append(response.read().decode())

    expected = set(view.SCENARIOS) | set(server.WORKFLOWS)
    assert {row["scenario"] for row in conversations} == expected
    # Markup-like titles must remain text in the list.
    conversations[0]["title"] = "<img src=x onerror=alert(1)>"
    result = subprocess.run(
        ["node", "-e", _RENDER_AND_CLICK],
        input=json.dumps({"scripts": scripts, "conversations": conversations}),
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    items = json.loads(result.stdout)
    assert {item["id"] for item in items} == expected
    assert len(items) == len(expected)
    for item in items:
        assert item["url"] == f"/api/sessions/{item['id']}"
        assert item["method"] == "GET"
        with urlopen(chat_url + item["url"], timeout=120) as response:
            assert response.status == 200
            assert json.load(response)["id"] == item["id"]
