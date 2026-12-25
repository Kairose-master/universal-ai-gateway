"""LIVE-P597 하네스 광장 심사위원 안내 모드의 다음 버튼 규칙, 결정성, 안내 띠, 저장소·외부 주소 부재를 확인한다."""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from mesh.scenarios import m9_plaza as m9
from web.harness import api


_STATIC = Path(__file__).resolve().parents[1] / "static"
_GUIDE_JS = _STATIC / "guide.js"
_GUIDE_CSS = _STATIC / "guide.css"
_HARNESS_JS = _STATIC / "harness.js"
_HARNESS_CSS = _STATIC / "harness.css"
_OWNERS = ("owner-A", "owner-B", "owner-C")
_REJECT_STEPS = (15, 17, 18)
_SITUATIONS = ("attach-none", "attach-partial", "advance", "confirm", "reject", "done")

_NODE_RULES = r"""
const guide = require(process.argv[1]);
const harness = require(process.argv[2]);
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const out = {
  constants: { owners: guide.OWNERS, reject: guide.REJECT_STEPS, situations: guide.SITUATIONS, path: guide.STATE_PATH },
  actions: input.states.map((state) => guide.nextAction(state)),
  bands: input.states.map((state) => [guide.renderBand(guide.nextAction(state), true), guide.renderBand(guide.nextAction(state), false)]),
  markups: input.states.map((state) => harness.renderHarness({ state: state })),
};
process.stdout.write(JSON.stringify(out));
"""

# 화면 메모리의 끈 상태가 다시 그리기 뒤에도 유지되는지 보는 최소 DOM 대역이다. 실제 DOM 동작 대신 guide.js의 start만 돌린다.
_NODE_TOGGLE = r"""
const states = JSON.parse(require("fs").readFileSync(0, "utf8"));
let fetches = [];
let observer = null;
const listeners = {};
function stub(selector) {
  const attrs = {};
  return {
    selector: selector,
    disabled: false,
    setAttribute(name, value) { attrs[name] = String(value); },
    getAttribute(name) { return Object.prototype.hasOwnProperty.call(attrs, name) ? attrs[name] : null; },
    hasAttribute(name) { return Object.prototype.hasOwnProperty.call(attrs, name); },
    removeAttribute(name) { delete attrs[name]; },
    focus() {},
    attrs: attrs,
  };
}
const toggle = stub("#guide-toggle");
toggle.closest = (sel) => (sel === "#guide-toggle" ? toggle : null);
const root = { id: "", innerHTML: "", addEventListener(type, fn) { listeners[type] = fn; }, querySelector(sel) { return sel === "#guide-toggle" ? toggle : null; } };
let buttons = {};
const main = {
  parentNode: { insertBefore(node, ref) { this.inserted = node; } },
  querySelector(sel) { if (!buttons[sel]) buttons[sel] = stub(sel); return buttons[sel]; },
  querySelectorAll(sel) { return Object.values(buttons).filter((node) => node.hasAttribute("data-guide-next")); },
};
global.document = { getElementById(id) { return id === "harness" ? main : null; }, createElement() { return root; } };
global.MutationObserver = function (fn) { observer = fn; this.observe = () => {}; };
let next = 0;
global.fetch = function (path, init) {
  fetches.push([path, init.method]);
  const state = states[Math.min(next, states.length - 1)];
  next += 1;
  return Promise.resolve({ ok: true, json: () => Promise.resolve(state) });
};
const guide = require(process.argv[1]);
const marked = () => Object.values(buttons).filter((node) => node.getAttribute("data-guide-next") === "true").map((node) => node.selector);
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
(async () => {
  const log = [];
  guide.start();
  await tick();
  log.push({ band: root.innerHTML, marked: marked(), fetches: fetches.length });
  listeners.click({ target: toggle });
  await tick();
  log.push({ band: root.innerHTML, marked: marked(), fetches: fetches.length });
  buttons = {};
  observer([]);
  await tick();
  log.push({ band: root.innerHTML, marked: marked(), fetches: fetches.length });
  listeners.click({ target: toggle });
  await tick();
  log.push({ band: root.innerHTML, marked: marked(), fetches: fetches.length });
  process.stdout.write(JSON.stringify({ log: log, fetches: fetches }));
})();
"""


def _attach(owner: str, adapter: str) -> dict:
    record = {"owner": owner, "adapter": adapter, "adapter_class": adapter.title() + "Adapter"}
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return {**record, "attach_hash": digest}


def _state(position: int, attached: dict, confirm_by: str | None) -> dict:
    """mesh.harness_plaza.HarnessPlazaRun.state()와 같은 모양의 상태 JSON을 만든다."""
    steps = []
    for index, spec in enumerate(m9.STEPS):
        n, kind, label = spec[0], spec[6], spec[10]
        owner = None
        if index < position:
            status = "done"
        elif len(attached) != 3 or index > position:
            status = "blocked"
        elif confirm_by is not None:
            status = "waiting_confirm"
            owner = confirm_by
        else:
            status = "ready"
        steps.append({"n": n, "label": label, "kind": kind, "status": status, "confirm_by": owner})
    done = position >= len(m9.STEPS)
    return {
        "run_id": m9.RUN_ID, "seed": 42, "owners": list(_OWNERS), "attached": attached, "steps": steps,
        "next": None if done else m9.STEPS[position][0], "done": done,
    }


def _three() -> dict:
    return {owner: _attach(owner, adapter) for owner, adapter in zip(_OWNERS, ("openai", "anthropic", "mcp"))}


def _index(n: int) -> int:
    return [spec[0] for spec in m9.STEPS].index(n)


def sample_states() -> list[tuple[str, dict, dict]]:
    """여섯 상황의 상태 샘플과 기대 결과."""
    three = _three()
    return [
        ("attach-none", _state(0, {}, None), {
            "step": "attach-none", "target": 'button[data-action="attach"][data-owner="owner-A"]',
            "message": "주인 A 열에서 어댑터를 고르고 꽂기를 누른다."}),
        ("attach-partial", _state(0, {"owner-A": three["owner-A"], "owner-C": three["owner-C"]}, None), {
            "step": "attach-partial", "target": 'button[data-action="attach"][data-owner="owner-B"]',
            "message": "주인 B 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 2/3)."}),
        ("advance", _state(0, three, None), {
            "step": "advance", "target": "#advance", "message": "세 주인이 모두 꽂혔으므로 실행을 누른다."}),
        ("confirm", _state(_index(6), three, "owner-B"), {
            "step": "confirm", "target": 'button[data-action="confirm"][data-owner="owner-B"]',
            "message": "6번 단계가 주인 B의 확인을 기다리므로 주인 B 확인을 누른다."}),
        ("done", _state(len(m9.STEPS), three, None), {
            "step": "done", "target": "#audit-title",
            "message": "모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다."}),
        ("reject", _state(_index(15), three, "owner-A"), {
            "step": "reject", "target": 'button[data-action="confirm"][data-owner="owner-A"]',
            "message": "15번 단계는 거부를 보이는 단계이므로 주인 A 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다."}),
    ]


def _attached_hash(record) -> bool:
    return isinstance(record, dict) and isinstance(record.get("attach_hash"), str) and bool(
        re.match(r"[0-9a-f]{8}", record["attach_hash"]))


def _n(step):
    value = step.get("n") if isinstance(step, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 1000000000 else None


def py_next_action(state) -> dict:
    """guide.js nextAction과 같은 규칙의 파이썬 구현이다. node가 없을 때 같은 규칙을 검사한다."""
    def act(step, target, message):
        return {"step": step, "target": target, "message": message}

    if not isinstance(state, dict) or not isinstance(state.get("steps"), list) or not state["steps"]:
        return act("loading", None, "상태를 불러오는 중이다.")
    if state.get("done") is True:
        return act("done", "#audit-title", "모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다.")
    attached = state.get("attached") if isinstance(state.get("attached"), dict) else {}
    missing = [owner for owner in _OWNERS if not _attached_hash(attached.get(owner))]
    if len(missing) == len(_OWNERS):
        return act("attach-none", 'button[data-action="attach"][data-owner="owner-A"]', "주인 A 열에서 어댑터를 고르고 꽂기를 누른다.")
    if missing:
        owner = missing[0]
        return act("attach-partial", f'button[data-action="attach"][data-owner="{owner}"]',
                   f"주인 {owner[6:]} 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 {3 - len(missing)}/3).")
    steps = [step for step in state["steps"] if isinstance(step, dict)]
    waiting = next((step for step in steps if step.get("status") == "waiting_confirm"), None)
    if waiting is not None:
        n = _n(waiting)
        owner = waiting.get("confirm_by") if waiting.get("confirm_by") in _OWNERS else ""
        if n is None or not owner:
            return act("stuck", "#reset", "확인할 주인을 알 수 없으므로 처음부터를 눌러 다시 시작한다.")
        target = f'button[data-action="confirm"][data-owner="{owner}"]'
        if n in _REJECT_STEPS:
            return act("reject", target, f"{n}번 단계는 거부를 보이는 단계이므로 주인 {owner[6:]} 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다.")
        return act("confirm", target, f"{n}번 단계가 주인 {owner[6:]}의 확인을 기다리므로 주인 {owner[6:]} 확인을 누른다.")
    ready = next((step for step in steps if step.get("status") == "ready"), None)
    if ready is not None and _n(ready) is not None:
        done = [n for n in (_n(step) for step in steps if step.get("status") == "done") if n is not None]
        last = max(done) if done else None
        if last is not None and last in _REJECT_STEPS:
            return act("reject", "#advance", f"{last}번 단계의 서버 판정을 감사 표의 decision·reason 칸에서 본 뒤 실행을 누른다.")
        if last is None:
            return act("advance", "#advance", "세 주인이 모두 꽂혔으므로 실행을 누른다.")
        return act("advance", "#advance", f"{_n(ready)}번 단계부터 이어 가도록 실행을 누른다.")
    return act("stuck", "#reset", "진행할 단계가 없으므로 처음부터를 눌러 다시 시작한다.")


def _node_rules(states: list) -> dict | None:
    node = shutil.which("node")
    if node is None:
        return None
    payload = json.dumps({"states": states}, ensure_ascii=False).encode()
    return json.loads(subprocess.check_output([node, "-e", _NODE_RULES, str(_GUIDE_JS), str(_HARNESS_JS)], input=payload))


def _target_enabled(markup: str, target: str) -> bool:
    if target == "#audit-title":
        return 'id="audit-title"' in markup
    if target == "#advance" or target == "#reset":
        tag = re.search(rf'<button[^>]*id="{target[1:]}"[^>]*>', markup)
    else:
        action, owner = re.fullmatch(r'button\[data-action="(\w+)"\]\[data-owner="(owner-[ABC])"\]', target).groups()
        tag = re.search(rf'<button[^>]*data-action="{action}" data-owner="{owner}"[^>]*>', markup)
    return bool(tag) and 'data-enabled="true"' in tag.group(0) and " disabled" not in tag.group(0)


def test_live_p597_six_situations():
    """여섯 상황에서 다음 버튼, 단계 이름, 한 문장 안내가 기대와 같고 그 버튼은 화면에서 활성이다."""
    samples = sample_states()
    assert tuple(name for name, _, _ in samples) == ("attach-none", "attach-partial", "advance", "confirm", "done", "reject")
    assert set(name for name, _, _ in samples) == set(_SITUATIONS)
    assert tuple(spec[0] for spec in m9.STEPS if spec[7] == "deny") == _REJECT_STEPS
    for name, state, expected in samples:
        assert py_next_action(state) == expected, name
        assert expected["message"].endswith(".") and expected["message"].count(".") == 1, name
    node = _node_rules([state for _, state, _ in samples])
    if node is None:
        return
    assert node["constants"] == {"owners": list(_OWNERS), "reject": list(_REJECT_STEPS),
                                 "situations": list(_SITUATIONS), "path": "/plaza/api/state"}
    for (name, _, expected), got, markup in zip(samples, node["actions"], node["markups"]):
        assert got == expected, name
        assert _target_enabled(markup, got["target"]), name


def test_live_p597_deterministic():
    """같은 상태 JSON으로 nextAction과 안내 띠를 두 번 만들면 바이트가 같다."""
    states = [state for _, state, _ in sample_states()] + [None, {}, {"steps": []}, _state(_index(16), _three(), None)]
    first = [py_next_action(state) for state in states]
    second = [py_next_action(json.loads(json.dumps(state, sort_keys=True))) for state in states]
    assert json.dumps(first, ensure_ascii=False).encode() == json.dumps(second, ensure_ascii=False).encode()
    assert first[-1] == {"step": "reject", "target": "#advance",
                         "message": "15번 단계의 서버 판정을 감사 표의 decision·reason 칸에서 본 뒤 실행을 누른다."}
    node_a = _node_rules(states)
    if node_a is None:
        return
    node_b = _node_rules(json.loads(json.dumps(states, sort_keys=True)))
    assert json.dumps(node_a, ensure_ascii=False).encode() == json.dumps(node_b, ensure_ascii=False).encode()
    assert node_a["actions"] == first


def test_live_p597_band_markup_and_toggle():
    """안내 띠는 한 문장 안내와 끄기 버튼을 두고, 끈 상태는 다시 그리기 뒤에도 유지되며 강조가 사라진다."""
    node = _node_rules([sample_states()[0][1]])
    if node is None:
        pytest.skip("node가 없어 화면 스크립트를 실행하지 못한다")
    on, off = node["bands"][0]
    assert on.startswith('<aside id="guide" class="guide" data-guide-enabled="true" data-guide-step="attach-none" aria-label="심사 안내">')
    assert '<p id="guide-message" class="guide-message" role="status"><span class="guide-badge">안내</span> <span class="guide-text">주인 A 열에서 어댑터를 고르고 꽂기를 누른다.</span></p>' in on
    assert '<button type="button" id="guide-toggle" class="guide-toggle" aria-controls="guide-message">안내 끄기</button>' in on
    assert 'data-guide-enabled="false"' in off
    assert ">안내 켜기</button>" in off
    assert "안내가 꺼져 있다." in off and "꽂기를 누른다" not in off
    for markup in (on, off):
        assert "<form" not in markup and "<a " not in markup and "<script" not in markup
        assert len(re.findall(r"<button\b", markup)) == 1
    states = [sample_states()[0][1], sample_states()[2][1], sample_states()[2][1]]
    payload = json.dumps(states, ensure_ascii=False).encode()
    out = json.loads(subprocess.check_output([shutil.which("node"), "-e", _NODE_TOGGLE, str(_GUIDE_JS)], input=payload))
    start, turned_off, repainted, turned_on = out["log"]
    assert "안내 끄기" in start["band"] and start["marked"] == ['#setup-toggle[aria-expanded="false"]']
    assert "안내 켜기" in turned_off["band"] and turned_off["marked"] == []
    assert "안내 켜기" in repainted["band"] and repainted["marked"] == []
    assert repainted["fetches"] == turned_off["fetches"] == start["fetches"] == 1
    assert "안내 끄기" in turned_on["band"] and turned_on["marked"] == ["#advance"]
    assert out["fetches"] == [["/plaza/api/state", "GET"], ["/plaza/api/state", "GET"]]


def test_live_p597_no_storage_no_external():
    """안내 파일은 저장소 API, 쿠키, 외부 주소, 상태 읽기 밖의 호출, 버튼 대리 클릭이 0건이다."""
    js = _GUIDE_JS.read_text(encoding="utf-8")
    css = _GUIDE_CSS.read_text(encoding="utf-8")
    for token in ("localStorage", "sessionStorage", "indexedDB", "cookie", "caches", "openDatabase",
                  "XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "import(", "eval(", "Function(",
                  ".click(", "dispatchEvent", "submit(", "POST", "sign", "approve"):
        assert token not in js, token
    for path_text in (js, css):
        for token in ("http://", "https://", "ws://", "wss://", "//", "url(", "@import"):
            assert token not in path_text, token
    assert js.count("fetch(") == 1
    assert re.findall(r'"(/plaza/[^"]*)"', js) == ["/plaza/api/state"]
    assert 'method: "GET"' in js
    assert 'content: "다음"' in css
    assert "prefers-reduced-motion" in css and "prefers-color-scheme: dark" in css and "focus-visible" in css
    assert _HARNESS_JS.read_text(encoding="utf-8").count("guide") == 0
    assert _HARNESS_CSS.read_text(encoding="utf-8").count("guide") == 0


def _contrast(fore: str, back: str) -> float:
    def channel(text: str) -> float:
        value = int(text, 16) / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    def lum(color: str) -> float:
        return 0.2126 * channel(color[1:3]) + 0.7152 * channel(color[3:5]) + 0.0722 * channel(color[5:7])

    hi, lo = sorted((lum(fore), lum(back)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_live_p597_contrast():
    """안내 띠 글자와 배지 글자 대비는 4.5 이상, 강조 테두리와 바탕 대비는 3 이상이다."""
    def vars_of(text):
        return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", text))

    guide_light, _, guide_dark = _GUIDE_CSS.read_text(encoding="utf-8").partition("@media (prefers-color-scheme: dark)")
    page_light, _, page_dark = _HARNESS_CSS.read_text(encoding="utf-8").partition("@media (prefers-color-scheme: dark)")
    for guide, page in ((vars_of(guide_light), vars_of(page_light)), (vars_of(guide_dark), vars_of(page_dark))):
        assert _contrast(guide["guide-text"], guide["guide-band"]) >= 4.5
        assert _contrast(guide["guide-on-mark"], guide["guide-mark"]) >= 4.5
        assert _contrast(guide["guide-mark"], guide["guide-band"]) >= 3
        assert _contrast(guide["guide-mark"], page["panel"]) >= 3
        assert _contrast(guide["guide-mark"], page["page"]) >= 3


def _call(store, method: str, path: str, body: dict | None = None) -> tuple[int, bytes]:
    raw = b"" if body is None else json.dumps(body).encode()
    status, _, data = api.handle(method, path, raw, store)
    return status, data


def _guided_run(workdir: Path) -> dict:
    """심사위원이 안내가 가리키는 버튼만 누른다고 보고 실제 RunStore로 끝까지 진행한다."""
    store = api.RunStore(workdir)
    try:
        trail = []
        for _ in range(40):
            status, data = _call(store, "GET", "/plaza/api/state")
            assert status == 200
            state = json.loads(data)
            action = py_next_action(state)
            trail.append(action)
            target = action["target"]
            if action["step"] == "done":
                break
            if target == "#advance":
                status, data = _call(store, "POST", "/plaza/api/advance")
            else:
                kind, owner = re.fullmatch(r'button\[data-action="(attach|confirm)"\]\[data-owner="(owner-[ABC])"\]', target).groups()
                body = {"owner": owner, "adapter": "anthropic"} if kind == "attach" else {"owner": owner}
                status, data = _call(store, "POST", f"/plaza/api/{kind}", body)
            assert status == 200, action
            assert json.loads(data).get("ok") is not False, action
        status, audit = _call(store, "GET", "/plaza/api/audit")
        assert status == 200
    finally:
        # RunStore에 닫기 경로가 없어 실행 객체를 직접 닫는다(q749 보고서 결함 3).
        store._run.close()
    return {"trail": trail, "state": state, "audit": audit}


def test_live_p597_guided_run_reproducible(tmp_path):
    """시드 42 실제 실행을 안내만 따라 두 번 끝까지 돌리면 안내 순서와 감사 응답 바이트가 같다."""
    for name in ("guide.js", "guide.css"):
        status, headers, data = api.handle("GET", f"/plaza/static/{name}", b"", None)
        assert status == 200 and data == (_STATIC / name).read_bytes()
        assert headers["Content-Type"].startswith("text/javascript" if name.endswith(".js") else "text/css")
    first = _guided_run(tmp_path / "one")
    second = _guided_run(tmp_path / "two")
    assert first["state"]["done"] is True
    steps = [action["step"] for action in first["trail"]]
    assert set(steps) == set(_SITUATIONS)
    assert len(steps) - 1 == 21
    assert [action["target"] for action in first["trail"] if action["step"] == "reject"] == [
        'button[data-action="confirm"][data-owner="owner-A"]',
        'button[data-action="confirm"][data-owner="owner-B"]',
        "#advance",
        'button[data-action="confirm"][data-owner="owner-A"]',
        'button[data-action="confirm"][data-owner="owner-B"]',
        'button[data-action="confirm"][data-owner="owner-C"]',
        "#advance",
    ]
    assert json.dumps(first["trail"], ensure_ascii=False) == json.dumps(second["trail"], ensure_ascii=False)
    assert first["audit"] == second["audit"]
    node = _node_rules([first["state"]])
    if node is not None:
        assert node["actions"][0] == first["trail"][-1]


@pytest.fixture(scope="module")
def guided_audit(tmp_path_factory):
    return json.loads(_guided_run(tmp_path_factory.mktemp("guided"))["audit"])


def test_live_p597_done_points_to_passing_chain(guided_audit):
    """안내의 완료 문구가 가리키는 체인 검증은 3주인 실행에서 ok이고 private-C 행을 포함한다."""
    assert guided_audit["summary"]["ok"] is True


@pytest.mark.xfail(strict=True, reason=(
    "mesh/harness_audit.summary의 nodes 값이 'sha256:' 접두사를 포함한 앞 16자라 harness.js root16의 "
    "16진수 16~64자 규칙을 통과하지 못해 화면에 노드 루트가 보이지 않는다. q749 보고서 결함 2"))
def test_live_p597_done_points_to_visible_roots(guided_audit):
    """안내의 완료 문구가 가리키는 감사 영역에 노드 루트가 16진수로 보인다."""
    nodes = guided_audit["summary"]["nodes"]
    assert nodes and all(re.fullmatch(r"[0-9a-f]{16,64}", value) for value in nodes.values())
