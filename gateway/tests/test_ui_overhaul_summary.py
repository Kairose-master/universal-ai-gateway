"""LIVE-P663. 심사 문서의 파일 링크, 키 형태, 재현 실행을 검사한다."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCUMENT = ROOT / "handoff/ui-overhaul-summary.md"
MEDIA = ROOT / "media/ui-compare"
MARKDOWN_LINK = re.compile(r"\[[^\]\n]+\]\(([^\s)]+)\)")
KEY_SHAPES = (
    r"\bsk-[A-Za-z0-9_-]{8,}",
    r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    r"\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{16,}",
    r"\b(?:api[_-]?key|secret|token|password|authorization)\s*[:=]\s*[\"']?[A-Za-z0-9._/-]{8,}",
)


@pytest.fixture
def repo_imports(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))


def local_links(document):
    for destination in MARKDOWN_LINK.findall(document.read_text(encoding="utf-8")):
        url = urlsplit(destination)
        if not url.scheme and not url.netloc and url.path:
            yield (document.parent / unquote(url.path)).resolve()


def test_live_p663_cited_paths():
    paths = list(local_links(DOCUMENT))
    assert MEDIA / "plaza-game-demo/plaza-game-polish.mp4" in paths
    for path in paths + list(local_links(MEDIA / "README.md")):
        assert path.is_relative_to(ROOT) and path.is_file(), path


@pytest.fixture
def comparison_pairs(repo_imports):
    from scripts.ui_compare import read_pairs

    return [pair for pair in read_pairs(MEDIA / "pairs.json") if not pair.planned]


def test_live_p663_comparison_pairs(comparison_pairs):
    expected = [pair.filename for pair in comparison_pairs]
    assert expected
    for document in (DOCUMENT, MEDIA / "README.md"):
        text = document.read_text(encoding="utf-8")
        names = re.findall(r"`([^`/\n]+\.png)`", text)
        assert names == expected, document


def test_live_p663_png_metadata(comparison_pairs):
    existing = [pair for pair in comparison_pairs if (MEDIA / pair.filename).exists()]
    if not existing:
        pytest.skip("제3자 화면이 포함된 비교 PNG는 공개본에서 제외했다.")

    from PIL import Image

    for pair in existing:
        path = MEDIA / pair.filename
        with Image.open(path) as image:
            assert image.format == "PNG"
            image.verify()
            assert image.info["Title"] == pair.title
            assert image.info["Description"] == (
                f"레퍼런스 · {Path(pair.reference).name} / 우리 화면 · {Path(pair.screen).name}"
            )


@pytest.mark.parametrize("pattern", KEY_SHAPES, ids=[
    "provider", "bearer", "private-key", "cloud-access", "github", "assignment",
])
def test_live_p663_no_key_shapes(pattern):
    if re.search(pattern, DOCUMENT.read_text(encoding="utf-8"), re.I):
        pytest.fail("심사 문서에서 키 형태 문자열을 찾았다.", pytrace=False)


def replay(directory):
    from mesh.scenarios.m9_plaza import verify_nodes
    from web.harness.api import RunStore, handle

    store = RunStore(directory)

    def request(method, operation, payload=None):
        status, _, body = handle(
            method, f"/plaza/api/{operation}",
            b"" if payload is None else json.dumps(payload).encode(),
            store,
        )
        assert status == 200, operation
        return body

    try:
        state = json.loads(request("GET", "state"))
        assert state["seed"] == 42
        for owner, adapter in zip(state["owners"], ("openai", "anthropic", "mcp"), strict=True):
            request("POST", "attach", {"owner": owner, "adapter": adapter})
        for _ in state["steps"]:
            state = json.loads(request("GET", "state"))
            if state["done"]:
                break
            step = next(step for step in state["steps"] if step["n"] == state["next"])
            if step["status"] == "waiting_confirm":
                request("POST", "confirm", {"owner": step["confirm_by"]})
            else:
                request("POST", "advance")
        exported = request("GET", "export")
        result = json.loads(exported)
        assert result["state"]["done"]
        assert result["audit"]["summary"]["ok"]
        verified = verify_nodes(store._run.audit_dir())
        assert verified["ok"]
        return exported, {node: chain["audit_root"] for node, chain in verified["nodes"].items()}
    finally:
        store.close()


def test_live_p663_same_seed_same_audit_root(tmp_path, repo_imports):
    first_export, first_roots = replay(tmp_path / "first")
    second_export, second_roots = replay(tmp_path / "second")
    assert first_roots and first_roots == second_roots
    assert first_export == second_export


class AdvanceTabError(Exception):
    """세 비서를 꽂은 뒤 실행 버튼에 키보드로 도달하지 못했다."""


def test_live_p663_harness_keyboard_advance(tmp_path, repo_imports):
    from scripts.harness_browser_smoke import Chromium, SmokeError, find_chromium, run_flow, serve

    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일을 찾지 못했다.")
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        try:
            run_flow(browser, url, keyboard=True)
        except SmokeError as error:
            if str(error) == "실행: 탭 탐색에서 조작 대상을 찾지 못했다":
                raise AdvanceTabError from error
            raise
