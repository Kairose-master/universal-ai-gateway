"""LIVE-P10: N-E8c 동등 조건의 계약 시험.

S1 은 variable_labels 기록자가 enforce.py 한 곳이고 기록 값에 EXTERNAL_LOW 가 있는 조건이다.
S2 는 결제 호출에 참조 키를 얹으면 호출 키 집합 일치 검사가 args_not_in_plan 으로 거절하는 조건이다.
S3 는 tests.live.test_live_endorse.test_p40_other_low_labels_cannot_be_endorsed
(id L3-LOW-EXTERNAL)가 맡는다. 그 시험이 LOW 라벨의 보증 경로를 실행한다.
노드 키는 live_plan.TOOL_ARG_KEYS 의 gw.payment.create 집합이다.
호출처는 enforce 모듈 안의 _policy 호출 한 곳이다.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from gateway.enforce import REF_KEYS, REFS_KEYS
from gateway.live import EXTERNAL_LOW
from gateway.live_plan import TOOL_ARG_KEYS
from gateway.types import ConfLevel
from tests.live.test_live_endorse import flow  # noqa: F401

PRODUCT = Path(__file__).resolve().parents[2] / "gateway"
# 탐침과 같은 기록 줄. 대입·제자리 대입·dict 변경 메서드만 모은다.
_WRITE = re.compile(
    r"variable_labels(\[[^\]]+\])?\s*(=|\|=)[^=]|variable_labels\.(update|setdefault|pop|clear)"
)


def _covers(node: ast.AST, lineno: int) -> bool:
    start = getattr(node, "lineno", None)
    end = getattr(node, "end_lineno", start)
    return start is not None and end is not None and start <= lineno <= end


def _root_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _root_name(node.value)
    return None


def _variable_label_writes(root: Path) -> list[tuple[Path, int, str]]:
    found: list[tuple[Path, int, str]] = []
    for path in sorted(root.rglob("*.py")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "variable_labels" in line and _WRITE.search(line):
                found.append((path, lineno, line.strip()))
    return found


def _enclosing_function(tree: ast.AST, lineno: int) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    found = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _covers(node, lineno):
            if found is None or node.lineno >= found.lineno:
                found = node
    return found


def _targets_variable_labels(node: ast.AST) -> bool:
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        targets = [node.target]
    else:
        return False
    return any(_root_name(target) == "variable_labels" for target in targets)


def _call_targets_variable_labels(node: ast.Call) -> bool:
    func = node.func
    return (
        isinstance(func, ast.Attribute)
        and func.attr in {"update", "setdefault", "pop", "clear"}
        and _root_name(func.value) == "variable_labels"
    )


def _writer_at(tree: ast.AST, lineno: int) -> ast.AST | None:
    found = None
    for node in ast.walk(tree):
        if not _covers(node, lineno):
            continue
        matches = False
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and _targets_variable_labels(node):
            matches = True
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and _call_targets_variable_labels(node.value):
            matches = True
        if matches and (found is None or node.lineno >= found.lineno):
            found = node
    return found


def _writer_value(node: ast.AST) -> ast.AST | None:
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        return node.value
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        return node.value
    return None


def _bound_to_external_label(fn: ast.AST, name: str, lineno: int) -> bool:
    found = None
    for node in ast.walk(fn):
        if _enclosing_function(fn, getattr(node, "lineno", -1)) is not fn:
            continue
        value = None
        target_name = None
        if isinstance(node, ast.Assign) and node.end_lineno < lineno and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                target_name = target.id
                value = node.value
        elif isinstance(node, ast.AnnAssign) and node.end_lineno < lineno and node.value is not None:
            if isinstance(node.target, ast.Name):
                target_name = node.target.id
                value = node.value
        if target_name != name or value is None:
            continue
        if found is None or node.lineno >= found.lineno:
            found = value
    if not isinstance(found, ast.Call):
        return False
    func = found.func
    if isinstance(func, ast.Attribute):
        return func.attr == "_external_label"
    return isinstance(func, ast.Name) and func.id == "_external_label"


def _live_external_label_return(source: str) -> str:
    tree = ast.parse(source)
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != "LiveGateway":
            continue
        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name == "_external_label":
                texts = [
                    ast.unparse(inner.value)
                    for inner in ast.walk(item)
                    if isinstance(inner, ast.Return) and inner.value is not None
                ]
                return " ".join(texts)
    return ""


def _written_label_text(path: Path, lineno: int) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    writer = _writer_at(tree, lineno)
    if writer is None:
        return ""
    value = _writer_value(writer)
    if value is None:
        return ""
    rendered = ast.unparse(value)
    if "EXTERNAL_LOW" in rendered:
        return rendered
    if isinstance(value, ast.Name):
        fn = _enclosing_function(tree, lineno)
        if fn is not None and _bound_to_external_label(fn, value.id, lineno):
            return _live_external_label_return((path.parent / "live.py").read_text(encoding="utf-8"))
    return rendered


def _policy_call_count(tree: ast.AST) -> int:
    count = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == "_policy":
            count += 1
        elif isinstance(func, ast.Attribute) and func.attr == "_policy":
            count += 1
    return count


@pytest.mark.parametrize("key", [*REF_KEYS, *REFS_KEYS, "ids"])
def test_live_p10_reference_key_rejected(flow, key):  # noqa: F811
    """LIVE-P10: S2. 결제 호출에 참조 키를 얹으면 reason_code 가 args_not_in_plan 이고 pending 이 없으며 payment 횟수는 0이다."""
    _, _, start = flow
    gw, invoke, pay = start()
    value = ["doc-1"] if key in REFS_KEYS or key == "ids" else "doc-1"
    req = {**pay, "args": {**pay["args"], key: value}}
    out = invoke(req)
    assert out["reason_code"] == "args_not_in_plan", out
    assert "pending" not in out
    assert gw.connectors.payment.count == 0


def test_live_p10_variable_label_writer_records_external_low():
    """LIVE-P10: S1. variable_labels 기록자는 enforce.py 한 곳이고 기록 값에 EXTERNAL_LOW 가 있다."""
    writes = _variable_label_writes(PRODUCT)
    name = ""
    value = ""
    if len(writes) == 1:
        path, lineno, _line = writes[0]
        name = path.name
        value = _written_label_text(path, lineno)
    assert (name, len(writes), "EXTERNAL_LOW" in value) == ("enforce.py", 1, True), writes
    assert EXTERNAL_LOW.conf is ConfLevel.L1_TEAM


def test_live_p10_payment_argument_keys_fixed():
    """LIVE-P10: 노드 키. gw.payment.create 인자 키는 amount, currency, payee 이다."""
    keys = TOOL_ARG_KEYS["gw.payment.create"]
    assert keys == frozenset({"amount", "currency", "payee"})


def test_live_p10_enforce_policy_call_site_is_one():
    """LIVE-P10: 호출처. enforce 모듈 안에서 _policy 호출은 하나다."""
    tree = ast.parse((PRODUCT / "enforce.py").read_text(encoding="utf-8"))
    assert _policy_call_count(tree) == 1
