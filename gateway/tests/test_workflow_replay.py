"""Workflow and replay contract regressions for gateway-only checkouts."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.workflows import run_workflows


def test_workflow_hashes():
    expected = {
        "W1": (
            "sha256:abc88c6800c41725cdbc0eacaf85ee5da2266a38e9df20fb408cbfb5486bd881",
            "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
            None,
        ),
        "W2": (
            "sha256:cb7c923bc3cbaf40455eb369c46cfd8f35859648c8dc2769712c0a42ed182d83",
            "sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006",
            "sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee",
        ),
        "W3": (
            "sha256:3a1ff7091a2e5b5d699937a42e8100285948f8929b71372618a9e3fe6801f74a",
            "sha256:4f6a6c8d17af4a40d466770a0075119a069f8d3aacd8146cf0773495c78b4454",
            "sha256:4f6a6c8d17af4a40d466770a0075119a069f8d3aacd8146cf0773495c78b4454",
        ),
    }
    runs = run_workflows()
    assert [result["scenario"] for result, _ in runs] == list(expected)
    for result, _ in runs:
        assert result["pass"]
        assert tuple(result.get(key) for key in ("result_hash", "audit_root", "flow_audit_root")) == (
            expected[result["scenario"]]
        )


def test_replay_screen_schema_and_cursors():
    schema = json.loads((Path(__file__).resolve().parents[1] / "scripts/replay.schema.json").read_text("utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for result, screen in run_workflows():
        validator.validate(screen)
        assert screen["id"] == screen["scenario"] == result["scenario"]
        records = screen["trace"]["records"]
        assert records[-1]["record_hash"] == screen["run"]["audit_root"]
        assert screen["messages"][0]["role"] == "user"
        for index, message in enumerate(screen["messages"]):
            assert message["cursor"]["audit_count"] == index
            assert message["cursor"]["audit"] == records[max(0, index - 8):index]
            if message["cards"]:
                assert message["cards"][0]["action_hash"] == records[index - 1]["approval_action_hash"]
        focus = next(message for message in screen["messages"] if message["id"] == screen["focus_message_id"])
        assert focus["cursor"] == screen["panel"]
        assert screen["end_panel"] == screen["messages"][-1]["cursor"]
