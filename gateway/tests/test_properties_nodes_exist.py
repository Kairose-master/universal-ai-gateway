"""속성 ID: LIVE-P502."""

import ast
import re
from functools import cache
from pathlib import Path

PROPERTIES = Path(__file__).resolve().parents[2] / "security" / "properties.md"
TEST_PREFIXES = ("gateway/tests/", "web/", "security/live-regression/", "mesh/", "deploy/")
KNOWN_NO_TEST: dict[str, str] = {}


def _test_rows():
    test_column = None
    for line_number, line in enumerate(PROPERTIES.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            test_column = None
            continue

        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        if not cells:
            continue
        if cells[0] == "ID":
            test_column = next(
                (index for index, cell in enumerate(cells) if cell in {"테스트", "시험"}),
                None,
            )
        elif test_column is not None and not re.fullmatch(r":?-+:?", cells[0]):
            yield line_number, cells[0], cells[test_column] if test_column < len(cells) else ""


@cache
def _syntax_tree(path: Path) -> ast.Module:
    return ast.parse(path.read_bytes(), filename=str(path))


def _has_node(path: Path, node: str) -> bool:
    body = _syntax_tree(path).body
    parts = node.split("::")
    for class_name in parts[:-1]:
        for definition in body:
            if isinstance(definition, ast.ClassDef) and definition.name == class_name:
                body = definition.body
                break
        else:
            return False
    return any(
        isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and definition.name == parts[-1]
        for definition in body
    )


def test_live_p502_properties_nodes_exist():
    errors = []
    seen_ids = set()
    checked = 0
    for line_number, property_id, test_cell in _test_rows():
        seen_ids.add(property_id)
        if property_id in KNOWN_NO_TEST:
            continue
        location = f"security/properties.md:{line_number} {property_id}"
        references = re.findall(r"`([^`]+)`", test_cell)
        if not references:
            errors.append(f"{location} | 시험 참조 없음")
        for reference in references:
            checked += 1
            file_name, separator, node = reference.partition("::")
            path = PROPERTIES.parent.parent / file_name
            if not file_name.startswith(TEST_PREFIXES):
                reason = "시험 경로 접두사 불일치"
            elif not path.is_file():
                reason = "파일 없음"
            elif separator and not _has_node(path, node.split("[", 1)[0]):
                reason = "노드 정의 없음"
            else:
                continue
            errors.append(f"{location} | {reference} | {reason}")

    assert checked, "검사할 시험 참조가 없다."
    assert KNOWN_NO_TEST.keys() <= seen_ids, "예외 목록에 속성 표에 없는 ID가 있다."
    assert not errors, "\n" + "\n".join(errors)
