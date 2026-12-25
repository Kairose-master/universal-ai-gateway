"""(속성 ID 없음) 속성 표에 기록한 시험 파일과 함수의 실존을 확인한다."""

import ast
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_ROW = re.compile(r"^\s*\|\s*(LIVE-P\d+[a-z]?(?:-lite)?)\s*\|")
_TEST_PATH = re.compile(r"(.+?\.py)(?:::(\w+))?")


def test_live_p460_properties_test_paths_exist():
    properties = _ROOT / "security/properties.md"
    missing = []
    for number, line in enumerate(properties.read_text(encoding="utf-8").splitlines(), 1):
        row = _ROW.match(line)
        if row is None or not line.rstrip().endswith("|"):
            continue
        test_cell = line.rstrip().rsplit("|", 2)[1]
        for token in re.findall(r"`([^`]+)`", test_cell):
            reference = _TEST_PATH.fullmatch(token)
            if reference is None:
                continue
            filename, function = reference.groups()
            path = (_ROOT / filename).resolve()
            location = f"security/properties.md:{number} ({row[1]})"
            if not path.is_relative_to(_ROOT) or not path.is_file():
                missing.append(f"{location} 시험 파일 누락: {filename}")
                continue
            if function:
                tree = ast.parse(path.read_bytes(), filename=filename)
                if not any(
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == function
                    for node in tree.body
                ):
                    missing.append(f"{location} 시험 함수 누락: {filename}::{function}")

    assert not missing, "\n".join(missing)
