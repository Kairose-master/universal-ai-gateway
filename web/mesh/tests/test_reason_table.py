from pathlib import Path
import subprocess


MESH = Path(__file__).resolve().parents[1]


def test_live_p350_fixture_reason_display():
    fixtures = sorted((MESH / "fixtures").glob("m*-state.json"))
    assert fixtures
    subprocess.run(
        ["node", "-e", r"""
            const assert = require("node:assert/strict");
            const fs = require("node:fs");
            const mapPath = process.argv[1];
            const { layout } = require(mapPath);
            const source = fs.readFileSync(mapPath, "utf8");
            const table = source.match(/const reasons = new Map\(\[([\s\S]*?)\]\);/);
            assert.ok(table, "사유 표 배열을 찾을 수 없다");
            const known = new Set(
                Array.from(table[1].matchAll(/^\s*\[\s*"([^"]+)"\s*,/gm), ([, code]) => code)
            );
            assert.ok(known.size, "사유 표에서 코드를 찾을 수 없다");
            const unknownCode = "future_reason";
            assert.ok(!known.has(unknownCode), unknownCode);
            function* reasonCodes(value) {
                if (value === null || typeof value !== "object") return;
                for (const [key, child] of Object.entries(value)) {
                    if (key === "reason_code") yield child;
                    else yield* reasonCodes(child);
                }
            }
            for (const path of process.argv.slice(2)) {
                const state = JSON.parse(fs.readFileSync(path, "utf8"));
                const [first, ...rest] = state.steps;
                const codes = new Set([...reasonCodes(state), ...known, unknownCode]);
                for (const code of codes) {
                    const steps = [{ ...first, reason_code: code }, ...rest];
                    const view = layout({ ...state, steps }, first.step);
                    const context = `${path}: ${code}`;
                    if (known.has(code)) {
                        assert.notEqual(view.reason, "사유 확인 필요", context);
                        assert.match(view.reason, /[가-힣]/, context);
                    } else {
                        assert.equal(view.reason, "사유 확인 필요", context);
                    }
                    assert.equal(view.current.reason_code, code, context);
                }
            }
        """, str(MESH / "static/memory_map.js"), *map(str, fixtures)],
        check=True,
    )
