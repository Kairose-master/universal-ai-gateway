"""LIVE-P496 핀 목록을 저장값과 감사 명령 출력에 대조한다."""

import json
import re
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_WORKFLOW = ".github/workflows/live-p23.yml"
_AUDIT = "scripts/ci_audit_roots.py"
_M1 = "mesh/fixtures/m1-state.sample.json"
_SCENARIOS = "scripts/scenario_roots.json"


def _read(path):
    return (_ROOT / path).read_text(encoding="utf-8")


def _inventory_rows():
    inventory = _read("handoff/pins-inventory.md")
    sections = re.split(r"^## (\d+)\. .*\n", inventory, flags=re.M)
    tables = {}
    for section, body in zip(sections[1::2], sections[2::2]):
        if section not in {"1", "2", "3", "4"}:
            continue
        rows = []
        for line in body.splitlines():
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) != 7 or cells[0] in {"이름", "---"}:
                continue
            name, location, prefix = cells[:3]
            path, _, line_number = location.rpartition(":")
            assert path and line_number.isdecimal(), f"핀 위치 형식 오류 {location}"
            rows.append((name, path, prefix))
        tables[section] = rows
    return tables


def _audit_roots(path):
    output = subprocess.check_output(
        [sys.executable, str(_ROOT / path)],
        cwd=_ROOT / "gateway",
        text=True,
        timeout=60,
    )
    return dict(re.findall(r"^(S[1-3]) OK root=(sha256:[0-9a-f]{64}) ", output, re.M))


def _check_prefixes(rows, expected_path, roots):
    assert rows, f"{expected_path}의 핀 목록이 비어 있다."
    for name, path, prefix in rows:
        assert path == expected_path, f"{name}의 핀 위치 {path}, 기대 위치 {expected_path}"
        assert name in roots, f"{path}에 {name} 핀이 없다."
        root = roots[name]
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", root), f"{path}의 {name} 핀 형식 오류"
        assert prefix == root[:16], f"{path}의 {name} 접두사 {prefix}, 실제 값 {root[:16]}"


def test_live_p496_pins_inventory():
    tables = _inventory_rows()

    [(name, workflow, prefix)] = tables["1"]
    assert (name, workflow, prefix) == ("gateway 트리", _WORKFLOW, "V-P23 출력")
    trees = re.findall(r"^\s*expected_tree=([0-9a-f]{40})[ \t]*$", _read(workflow), re.M)
    assert len(trees) == 1, f"{workflow}에 expected_tree 핀이 한 개 있어야 한다."

    roots = _audit_roots(_AUDIT)
    assert roots.keys() == {"S1", "S2", "S3"}
    assert _audit_roots(_AUDIT) == roots, "같은 시드의 공식 감사 루트가 일치해야 한다."
    assert sorted(name for name, _, _ in tables["2"]) == sorted(roots)
    _check_prefixes(tables["2"], _AUDIT, roots)

    nodes = json.loads(_read(_M1))["nodes"]
    roots = {f"{node['id']} records {node['records']}": node["audit_root"] for node in nodes}
    assert sorted(name for name, _, _ in tables["3"]) == sorted(roots)
    _check_prefixes(tables["3"], _M1, roots)

    scenarios = json.loads(_read(_SCENARIOS))
    roots = {
        f"{scenario} {key}": value
        for scenario, pins in scenarios.items()
        for key, value in pins.items()
    }
    _check_prefixes(tables["4"], _SCENARIOS, roots)
