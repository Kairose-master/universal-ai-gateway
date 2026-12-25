import json
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    ("args", "code", "action"),
    [
        ([], 2, "sign-declass 또는 sign-meetup을 지정한다."),
        (["sign-declass", "--bundle", "missing", "--proposal", "proposal.json"], 1,
         "--bundle에 생성된 owner-A 같은 주인 묶음 디렉터리를 지정한다."),
        (["sign-declass", "--bundle", "owner-A", "--proposal", "proposal.json"], 2,
         "묶음을 다시 생성하고 --bundle에 완성된 주인 묶음을 지정한다."),
        (["unknown-command"], 2, "sign-declass 또는 sign-meetup을 지정한다."),
    ],
    ids=["no-args", "missing-bundle", "missing-token-table", "unknown-command"],
)
def test_live_p532_owner_cli_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str], code: int, action: str,
) -> None:
    bundle = tmp_path / "owner-A"
    bundle.mkdir()
    (bundle / "topology.json").write_text('{"marker":"fixture-content"}', encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[2]))
    command = [sys.executable, "-m", "mesh.owner_cli", *args]
    first, second = [
        subprocess.run(command, cwd=tmp_path, capture_output=True)
        for _ in range(2)
    ]

    assert first.returncode == second.returncode == code
    assert (first.stdout, first.stderr) == (second.stdout, second.stderr)
    assert b"fixture-content" not in first.stdout + first.stderr
    assert b"unknown-command" not in first.stderr
    if first.stdout:
        assert not first.stderr
        error = json.loads(first.stdout)
        assert error["ok"] is False
        assert error["reason_code"] == "no_approval_key"
        message = error["message"]
    else:
        message = first.stderr.decode("utf-8").strip()
    cause, separator, actual_action = message.partition(". ")
    assert cause and separator
    assert actual_action == action
