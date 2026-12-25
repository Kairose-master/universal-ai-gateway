"""LIVE-P270 문서의 감사 루트와 M1 재실행 결과를 핀에 대조한다."""

import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_DOC_PATHS = ("README.md", "docs/", "mesh/README.md", "mesh/DESIGN.md", "proposal/", "security/")
_DIGEST = r"sha256:[0-9a-f]{64}(?![0-9a-f])"
_NON_ROOT = re.compile(
    r"(?<![\w-])(?:approval_action_hash|args_hash|content_hash|definition_hash|"
    r"executable_hash|external_binding|idempotency_key|ir_hash|node_record_hash|"
    r"prev_hash|record_hash|result_hash|summary_hash)[`\"]*\s*[:=]\s*[`\"]*"
    + _DIGEST,
    re.IGNORECASE,
)


def _node_audits(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    return {node["id"]: (node["audit_root"], node["records"]) for node in data["nodes"]}


def test_live_p270_doc_roots_are_pinned(tmp_path):
    expected = runpy.run_path(str(_ROOT / "scripts/ci_audit_roots.py"))["EXPECTED"]
    pins = {values[0] for values in expected.values()}
    for directory in ("mesh/fixtures", "web/mesh/fixtures"):
        for fixture in (_ROOT / directory).glob("m*-state*.json"):
            pins.update(root for root, _ in _node_audits(fixture).values())

    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *_DOC_PATHS], cwd=_ROOT
    ).decode().split("\0")
    unpinned = []
    for name in paths:
        if Path(name).suffix.lower() not in {".md", ".rst", ".txt", ".html", ".adoc"}:
            continue
        for number, line in enumerate((_ROOT / name).read_text(encoding="utf-8").splitlines(), 1):
            for digest in re.findall(_DIGEST, _NON_ROOT.sub("", line), re.IGNORECASE):
                if digest.lower() not in pins:
                    unpinned.append(f"{name}:{number} {digest}")
    assert not unpinned, "문서에 핀에 없는 감사 루트가 있다.\n" + "\n".join(unpinned)

    expected_m1 = _node_audits(_ROOT / "mesh/fixtures/m1-state.sample.json")
    for index in (1, 2):
        output = tmp_path / f"m1-{index}"
        subprocess.run(
            [sys.executable, "-m", "mesh.run_demo", "--dir", str(output),
             "--seed", "42", "--run-id", "m1"],
            cwd=_ROOT,
            env={**os.environ, "PYTHONPATH": "gateway:."},
            check=True,
            timeout=60,
        )
        assert _node_audits(output / "mesh-run.json") == expected_m1
