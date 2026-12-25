import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/x402_mock_feed.py"
SPEC = importlib.util.spec_from_file_location(
    "x402_mock_feed_view", ROOT / "web/x402view/server.py"
)
view = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(view)

PROFILES = {"empty": 0, "heavy": 100, "missing": 8, "normal": 10}


def run_feed(*args, check=True):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        check=check,
        capture_output=True,
        timeout=15,
    )


@pytest.mark.parametrize(("profile", "count"), PROFILES.items())
def test_live_p563_profile(tmp_path, profile, count):
    """LIVE-P563."""
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    for path in (first, second):
        run_feed("--profile", profile, "--out", str(path))
    assert first.read_bytes() == second.read_bytes()

    result = json.loads(first.read_bytes())
    transactions = result["x402"]["transactions"]
    assert len(transactions) == count
    assert len({entry["id"] for entry in transactions}) == count

    totals = []
    for entry in transactions:
        amount = entry["amount"]
        stages = entry["stages"]
        assert type(amount) is int and amount >= 0
        for stage in stages.values():
            if "amount" in stage:
                assert type(stage["amount"]) is int and stage["amount"] >= 0
        status = stages.get("retry", {}).get("code")
        totals.append(amount if type(status) is int and 200 <= status < 300 else 0)

    if profile == "normal":
        assert sum(total > 0 for total in totals) > count // 2
    assert any("retry" not in entry["stages"] for entry in transactions) == (profile == "missing")
    assert type(result["payment_amount"]) is int
    assert type(result["plan"]["total"]) is int
    assert result["payment_amount"] == result["plan"]["total"] == sum(totals)

    for page in (view.render(first), view.render_page(result, recording=True)):
        start = '<section class="transactions"'
        markup = page.decode("utf-8").split(start, 1)[1].split("</main>", 1)[0]
        section = ElementTree.fromstring(start + markup)
        articles = section.findall("article")
        assert len(articles) == count
        if not count:
            assert section.findtext("p") == "거래가 없다."
        for article, entry, total in zip(articles, transactions, totals, strict=True):
            steps = article.findall("ol/li")
            assert [step.get("data-stage") for step in steps] == [
                "request", "challenge", "proof", "retry",
            ]
            for step in steps:
                if step.get("data-stage") not in entry["stages"]:
                    assert step.findtext("span") == "코드 단계 누락 · 금액 미기록"
            receipt = article.findall("section/dl/dd")
            assert receipt[0].text == entry["id"]
            assert receipt[-1].text == f'{total:,} {entry["unit"]}'


def test_live_p563_cli(tmp_path):
    """LIVE-P563."""
    names = sorted(PROFILES)
    assert run_feed("--list").stdout.decode().splitlines() == names
    assert b"Usage" in run_feed("--help").stdout
    out = tmp_path / "invalid.json"
    invalid = run_feed("--profile", "unknown", "--out", str(out), check=False)
    assert invalid.returncode == 2
    assert ", ".join(names).encode() in invalid.stderr
    assert not out.exists()
