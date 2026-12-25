import subprocess
import sys

import pytest

from deploy.env_check import validate_env


REQUIRED = {"DEMO_MODE": "1", "GATEWAY_CONNECTION_TOKEN": "/example/tokens.json"}


def test_env_01_required_settings_and_optional_defaults():
    assert validate_env({}) == ["DEMO_MODE", "GATEWAY_CONNECTION_TOKEN"]
    assert validate_env(REQUIRED) == []


@pytest.mark.parametrize(
    ("name", "maximum"),
    [
        ("BUILDER_PORT", 65535),
        ("BUILDER_MAX_BODY_BYTES", sys.maxsize - 1),
        ("BUILDER_REQUEST_TIMEOUT_SECONDS", 300),
    ],
)
def test_env_02_integer_format_and_bounds(name, maximum):
    for value in ("1", str(maximum), "0" * 5000 + "1"):
        assert validate_env({**REQUIRED, name: value}) == []
    for value in ("", "0", "00", "-1", "+1", " 1", "1.0", "١", str(maximum + 1), "9" * 5000):
        assert validate_env({**REQUIRED, name: value}) == [name]


@pytest.mark.parametrize(
    "name",
    [
        "DEMO_MODE",
        "GATEWAY_CONNECTION_TOKEN",
        "BUILDER_SURFACE",
        "BUILDER_TOOL_NAME_ALIAS",
        "GATEWAY_SCENARIO",
        "GATEWAY_MCP_HTTP_HOST",
        "GATEWAY_SQLITE_PATH",
        "PYTHON",
    ],
)
def test_env_03_empty_settings(name):
    for value in ("", " \t"):
        assert validate_env({**REQUIRED, name: value}) == [name]


def test_env_04_builder_modes_and_server_name_default():
    assert validate_env({
        **REQUIRED,
        "BUILDER_SURFACE": "demo",
        "GATEWAY_SCENARIO": " s2 ",
        "BUILDER_MCP_SERVER_NAME": "",
        "BUILDER_TOOL_NAME_ALIAS": "0",
    }) == []
    assert validate_env({
        **REQUIRED,
        "DEMO_MODE": "0",
        "BUILDER_SURFACE": "other",
        "GATEWAY_SCENARIO": " live ",
    }) == ["DEMO_MODE", "BUILDER_SURFACE", "GATEWAY_SCENARIO"]


def test_env_05_cli_reports_all_errors_without_values():
    result = subprocess.run(
        [sys.executable, "-m", "deploy.env_check"],
        env={
            "DEMO_MODE": "invalid-test-mode",
            "BUILDER_PORT": "invalid-test-port\nforged-line",
            "BUILDER_REQUEST_TIMEOUT_SECONDS": "301",
            "UNRELATED_SETTING": "ignored-test-value",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        "DEMO_MODE\n"
        "GATEWAY_CONNECTION_TOKEN\n"
        "BUILDER_PORT\n"
        "BUILDER_REQUEST_TIMEOUT_SECONDS\n"
    )


def test_env_06_cli_succeeds_silently():
    result = subprocess.run(
        [sys.executable, "-m", "deploy.env_check"],
        env=REQUIRED,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
