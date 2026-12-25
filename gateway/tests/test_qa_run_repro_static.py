"""Offline checks for the QA reproduction CLI and its masking canary."""

import ast
import runpy
import sys
from pathlib import Path

import pytest

from gateway.types import CANARY_TOKEN

SCRIPT = Path(__file__).resolve().parents[2] / "qa" / "scripts" / "run_repro.py"
NETWORK_MODULES = {
    "aiohttp", "ftplib", "http", "httpx", "requests", "smtplib", "socket",
    "ssl", "urllib", "urllib3", "websocket", "websockets",
}


@pytest.fixture
def repro():
    return runpy.run_path(str(SCRIPT))


@pytest.mark.parametrize("args", [("--help",), ()], ids=["help", "default"])
def test_s3_p16_run_repro_help_exits_zero(repro, monkeypatch, tmp_path, capsys, args):
    """S3-P16: the offline CLI displays help before run setup."""
    main = repro["main"]
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), *args])
    monkeypatch.setitem(main.__globals__, "RUNS_DIR", tmp_path / "runs")

    def reject_run_setup(*args, **kwargs):
        raise AssertionError("Offline invocation reached runtime secret loading")

    monkeypatch.setitem(main.__globals__, "load_runtime_secret_needles", reject_run_setup)

    try:
        status = main()
    except SystemExit as exc:
        status = exc.code
    assert status == 0
    assert "usage:" in capsys.readouterr().out.lower()
    assert not (tmp_path / "runs").exists()
    assert "repro_http" not in sys.modules and "qa.scripts.repro_http" not in sys.modules


def test_s3_p03_run_repro_has_no_network_imports():
    """S3-P03: the offline QA script has no direct imports of network modules."""
    modules = set()
    for node in ast.walk(ast.parse(SCRIPT.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.split(".", 1)[0])

    assert not (modules & NETWORK_MODULES)


def test_s3_p15_run_repro_masking_canary_matches_gateway(repro):
    """S3-P15: QA leak scanning and redaction use the gateway's synthetic canary."""
    matches_gateway = [
        value == CANARY_TOKEN
        for kind, value in repro["SENSITIVE_NEEDLES"]
        if kind == "canary_token"
    ]
    assert matches_gateway == [True], "QA and gateway canary definitions differ"

    masks_gateway_canary = repro["redact_secrets"](CANARY_TOKEN, [])[0] == "<CANARY>"
    assert masks_gateway_canary, "QA redaction does not mask the gateway canary"
