from pathlib import Path
import re
import subprocess


MESH = Path(__file__).resolve().parents[1]
STATIC = MESH / "static"


def run_display_check(script):
    subprocess.run(
        ["node", "-e", """
          const assert = require("node:assert/strict");
          const { drawItems, layout, entryCaption, visibleEntries } = require(process.argv[1]);
          const m4 = require(process.argv[2]);
          const m9 = require(process.argv[3]);
        """ + script, str(STATIC / "memory_map.js"),
         str(MESH / "fixtures/m4-state.json"), str(MESH / "fixtures/m9-state.json")],
        check=True,
    )


def test_live_p636_owner_names_and_hashes():
    run_display_check("""
        const view = drawItems(m9, m9.steps.length, "?view=trio");
        for (const [index, owner] of ["A", "B", "C"].entries()) {
          const entry = view.entries[index];
          assert.ok(entry.caption.includes(`주인 ${owner} 승인`));
          assert.ok(entry.caption.includes(m9.shared_entries[index].content_hash.slice(7, 19)));
          assert.ok(!entry.caption.includes("000000000000"));
        }
        assert.ok(!view.entries.flatMap(({caption}) => caption).some((value) => value.includes("owner-")));
        assert.deepEqual(entryCaption({}), ["기록 없음"]);
        assert.deepEqual(entryCaption({prev_hash: "sha256:" + "0".repeat(64)}), ["기록 없음"]);
        assert.ok(view.nodes.every(({root}) => root !== "000000000000"));
    """)


def test_live_p636_m4_revoke_stages():
    run_display_check("""
        const reasons = [
          "허용", "규칙이 만드는 키라 직접 쓸 수 없어요", "요청한 버전과 현재 버전이 달라요",
          "주인이 아니라 거부 · 항목의 주인만 철회할 수 있다.", "허용", "허용",
        ];
        for (const mode of ["", "?view=split", "?view=trio"]) {
          for (const [index, reason] of reasons.entries()) {
            const step = index + 1;
            const view = layout(m4, step, mode);
            assert.equal(view.reason, reason);
            assert.equal(view.current.decision, m4.steps[index].decision);
            assert.equal(view.current.reason_code, m4.steps[index].reason_code);
            assert.deepEqual(view.entries.map(({key}) => key), step < 5 ? ["avail-tue-pm"] : []);
          }
        }
        const before = [{op: "shared.commit", decision: "allow"}, {op: "shared.commit", decision: "allow"}];
        const result = visibleEntries([{key: "a"}, {key: "b"}],
          [...before, {op: "shared.revoke", decision: "allow", key: "b"}],
          ({op}) => op === "shared.commit");
        assert.deepEqual(result, [{key: "a"}]);
    """)


def test_live_p636_no_external_urls():
    external = re.compile(r"""https?://[^\s"'<>]+|(?:["']|url\()\s*//[^\s"'<>]+""", re.I)
    for asset in sorted(STATIC.iterdir()):
        text = asset.read_text(encoding="utf-8")
        # SVG 이름공간 식별자는 네트워크 요청에 사용되는 주소가 아니다.
        if asset.name == "memory_map.js":
            text = text.replace('createElementNS("http://www.w3.org/2000/svg",', 'createElementNS("",')
        assert external.findall(text) == [], asset.name
