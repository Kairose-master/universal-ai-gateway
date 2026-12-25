import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "gateway/scripts/scenario_b3_copurchase.py"
DEMO = ROOT / "handoff/memory-split/x402-demo-script.md"
ERROR = (
    "scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 "
    "--x402-network eip155:84532로 다시 실행한다."
)
OPTIONS = ["--seed", "42", "--payment", "x402", "--x402-version", "1"]


def test_live_p736_v1_mock_reject(tmp_path):
    command = ["--x402-network", "mock:test", "--json"]
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *OPTIONS, *command],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT)))},
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )

    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.splitlines()[-1] == ERROR
    assert list(tmp_path.iterdir()) == []

    demo_command = " ".join(
        ['"$PY"', SCRIPT.relative_to(ROOT).as_posix(), *OPTIONS, *command]
    )
    recovery = demo_command.replace("--x402-network mock:test", "--x402-network eip155:84532")
    matching_rows = [
        row.split(" | ")
        for row in DEMO.read_text(encoding="utf-8").splitlines()
        if row.startswith("| ") and f" | `{demo_command}` | " in row
    ]
    (row,) = matching_rows
    assert row[3] == (
        f"종료 코드 {result.returncode}. 표준 오류 마지막 줄 `{ERROR}` "
        "결과 파일은 생기지 않는다."
    )
    assert f"`{recovery}`" in row[4]
