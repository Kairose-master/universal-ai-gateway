"""(속성 ID 없음) LIVE-P611 광장 꽂기 예제의 출력과 재현을 확인한다."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from assistant_adapters.filter import model_json, verdict_body
from assistant_adapters.plaza_attach import ATTACHABLE, attach_record, propose_for
from assistant_adapters.session import ScriptedGateway
from gateway.types import ConfLevel
from mesh.scenarios.m9_plaza import PRIVATE_TEXTS

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / "sdk" / "examples" / "plaza_attach_example.py"
_OWNER = "owner-A"
_SLOT = "sat-1500"
_PENDING = model_json(verdict_body(
    ScriptedGateway.pending(_OWNER, "").outcome,
    clearance=ConfLevel.L1_TEAM,
))
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}:\d{2}")


def _run(args: list[str], tmp_path: Path, *, isolated_python: bool = False):
    command = [sys.executable]
    if isolated_python:
        command.append("-S")
    command.extend(["-B", str(_SCRIPT), *args])
    return subprocess.run(
        command,
        cwd=tmp_path,
        env={"HOME": str(tmp_path), "LANG": "C.UTF-8", "PATH": os.environ.get("PATH", "")},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _expected(adapter: str) -> str:
    record = attach_record(_OWNER, adapter)
    proposal = propose_for(_OWNER, adapter, _SLOT)
    lines = (
        f"adapter {adapter}",
        f"attach_hash8 {record['attach_hash'][:8]}",
        "proposal_keys " + ",".join(proposal),
        f"verdict {_PENDING}",
    )
    return "\n".join(lines) + "\n"


def _assert_public(text: str, record: dict, proposal: dict) -> None:
    for private in PRIVATE_TEXTS.values():
        assert private not in text
    assert record["attach_hash"] not in text
    digest = proposal["intent_hash"].removeprefix("sha256:")
    assert proposal["intent_hash"] not in text
    assert digest not in text
    assert "signature" not in text.casefold()
    assert "/" not in text
    assert "\\" not in text
    assert _DATE.search(text) is None
    assert _SLOT not in text
    assert _OWNER not in text


def test_live_p611_help(tmp_path):
    """(속성 ID 없음) --help와 -h는 Usage와 종료 코드 0이다."""
    for flag in (["--help"], ["-h"]):
        result = _run(flag, tmp_path, isolated_python=True)
        assert result.returncode == 0
        assert result.stdout.startswith("Usage: python plaza_attach_example.py\n")
        assert result.stderr == ""
        assert list(tmp_path.iterdir()) == []
        _assert_public(result.stdout, {"attach_hash": "f" * 64}, {"intent_hash": "sha256:" + "a" * 64})
    source = _SCRIPT.read_text(encoding="utf-8")
    for name in ("urllib", "http.client", "socket", "requests"):
        assert name not in source


def test_live_p611_every_adapter_repeats(tmp_path):
    """(속성 ID 없음) 연결 가능한 어댑터는 두 번 실행해도 표준 출력이 같다."""
    default = _run([], tmp_path)
    named = _run(["--adapter", ATTACHABLE[0]], tmp_path)
    assert default.returncode == named.returncode == 0
    assert default.stderr == named.stderr == ""
    assert default.stdout == named.stdout == _expected(ATTACHABLE[0])
    for adapter in ATTACHABLE:
        first = _run(["--adapter", adapter], tmp_path)
        second = _run(["--adapter", adapter], tmp_path)
        assert first.returncode == second.returncode == 0
        assert first.stderr == second.stderr == ""
        assert first.stdout == second.stdout == _expected(adapter)
        assert list(tmp_path.iterdir()) == []


def test_live_p611_unknown_adapter(tmp_path):
    """(속성 ID 없음) 알 수 없는 어댑터와 인자는 원인·조치와 종료 코드 2이다."""
    for name in ("webhook", "missing", "no-such"):
        result = _run(["--adapter", name], tmp_path)
        assert result.returncode == 2
        assert result.stdout == ""
        assert result.stderr == (
            "광장에 연결할 수 없는 어댑터다.\n"
            "조치로 --adapter에 연결 가능한 이름을 지정한다.\n"
        )
        assert list(tmp_path.iterdir()) == []
    result = _run(["--nope"], tmp_path)
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr == (
        "인자를 읽지 못했다.\n"
        "조치로 --help로 사용법을 확인한다.\n"
    )


def test_live_p611_output_omits_forbidden(tmp_path):
    """(속성 ID 없음) 출력에 시각, 경로, 개인 원문, 서명값이 없다."""
    for adapter in ATTACHABLE:
        result = _run(["--adapter", adapter], tmp_path)
        record = attach_record(_OWNER, adapter)
        proposal = propose_for(_OWNER, adapter, _SLOT)
        assert result.returncode == 0
        _assert_public(result.stdout + result.stderr, record, proposal)
        assert record["attach_hash"][:8] in result.stdout
