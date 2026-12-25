"""LIVE-P524 단계 막대의 HTML 재현성과 실행 결과 대응을 검사한다."""

import json
from html.parser import HTMLParser
from urllib.request import urlopen

from test_mesh_entry import chat_url  # noqa: F401
from test_screen import server


class StepParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_bar = False
        self.links = []
        self.card_ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav" and attrs.get("class") == "m1-steps":
            self.in_bar = True
        if self.in_bar and tag == "a":
            self.links.append((attrs["href"], [], []))
        if tag == "article":
            self.card_ids.append(attrs["id"])
        self.tag = tag

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_bar = False
        self.tag = None

    def handle_data(self, data):
        if self.in_bar and self.tag in {"strong", "span"}:
            _, number, title = self.links[-1]
            (number if self.tag == "strong" else title).append(data)


def test_live_p524_step_bar_matches_run(chat_url, monkeypatch, tmp_path):
    fixture = server.REPO / "mesh/fixtures/m1-state.sample.json"
    run = json.loads(fixture.read_bytes())
    run["steps"][0]["summary_ko"] += ' <확인> & "재생"'
    source = tmp_path / "mesh-run.json"
    source.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("GATEWAY_MESH_STATE", str(source))

    pages = []
    for _ in range(2):
        with urlopen(chat_url + "/?scenario=M1", timeout=5) as response:
            assert response.status == 200
            pages.append(response.read())
    assert pages[0] == pages[1]

    parser = StepParser()
    parser.feed(pages[0].decode("utf-8"))
    expected = [
        (f"#step-{row['step']}", [str(row["step"])], [row["summary_ko"]])
        for row in run["steps"]
    ]
    assert parser.links == expected
    assert parser.card_ids == [href[1:] for href, _, _ in expected]
