import json
from xml.etree import ElementTree

import pytest

from .test_host_network import recording  # noqa: F401
from .test_view import server


def transaction(number, *, missing=False):
    amount = 2**53 + number
    stages = {
        "retry": {"code": 200, "amount": amount},
        "proof": {"code": "PAYMENT-SIGNATURE", "amount": amount},
        "challenge": {"code": 402, "amount": amount},
        "request": {"code": "GET", "amount": 0},
    }
    if missing:
        del stages["retry"]
    return {"id": f"mock-<{number}>", "amount": amount, "unit": "KRW", "stages": stages}


@pytest.mark.parametrize(("count", "missing"), [(0, False), (1, False), (1, True), (20, False)])
def test_live_p550_receipt_timeline(recording, tmp_path, count, missing):
    """LIVE-P550."""
    transactions = [transaction(number, missing=missing) for number in range(1, count + 1)]
    recording["x402"]["transactions"] = transactions
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(recording), encoding="utf-8")

    for render in (
        lambda: server.render(result_file),
        lambda: server.render_page(json.loads(result_file.read_bytes()), recording=True),
    ):
        page = render()
        assert page == render()
        start = '<section class="transactions"'
        markup = page.decode().split(start, 1)[1].split("</main>", 1)[0]
        section = ElementTree.fromstring(start + markup)
        articles = section.findall("article")
        assert len(articles) == count
        if count == 0:
            assert section.findtext("p") == "거래가 없다."

        for number, (article, entry) in enumerate(zip(articles, transactions, strict=True), 1):
            assert article.find("input").get("aria-controls") == f"receipt-{number}"
            steps = article.findall("ol/li")
            assert [step.get("data-stage") for step in steps] == [
                "request", "challenge", "proof", "retry",
            ]
            assert [step.findtext("strong") for step in steps] == [
                "요청", "결제 요구(402)", "결제 증빙", "재요청 성공",
            ]
            assert steps[0].findtext("span") == "코드 GET · 금액 0 KRW"
            assert steps[1].findtext("span") == f'코드 402 · 금액 {entry["amount"]:,} KRW'
            if missing:
                assert steps[3].findtext("span") == "코드 단계 누락 · 금액 미기록"

            details = dict(zip(
                (node.text for node in article.findall("section/dl/dt")),
                (node.text for node in article.findall("section/dl/dd")),
                strict=True,
            ))
            expected_total = 0 if missing else entry["amount"]
            assert details == {
                "거래 번호": entry["id"],
                "금액": f'{entry["amount"]:,} KRW',
                "요청": "GET",
                "결제 요구(402)": "402",
                "결제 증빙": "PAYMENT-SIGNATURE",
                "재요청 성공": "단계 누락" if missing else "200",
                "합계": f"{expected_total:,} KRW",
            }
