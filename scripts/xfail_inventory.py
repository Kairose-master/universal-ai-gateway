"""gateway/tests, mesh/tests, web, deploy, sdk의 xfail 표시를 AST로 모아 출력한다."""

import argparse
import ast
import json
import sys
from dataclasses import dataclass
from pathlib import Path

SCOPES = ("gateway/tests", "mesh/tests", "web", "deploy", "sdk")


class Unresolved(Exception):
    pass


class ScanError(Exception):
    pass


@dataclass(frozen=True)
class Item:
    node: str
    path: str
    line: int
    reason: str
    strict: bool
    raises: str | None


@dataclass(frozen=True)
class MarkCall:
    path: str
    line: int
    function: str
    kind: str
    strict: bool | None
    reason: str | None
    reason_nonempty: bool
    raises: str | None


@dataclass(frozen=True)
class _Spec:
    ident: str | None
    line: int
    reason: str
    strict: bool
    raises: str | None


@dataclass(frozen=True)
class _Applied:
    call: ast.Call
    bindings: dict


@dataclass
class _Module:
    path: str
    functions: dict
    env: dict
    pytest_modules: set
    mark_aliases: set
    param_aliases: set


def _fail(message):
    raise ScanError(message)


def _imports(tree):
    pytest_modules = set()
    mark_aliases = set()
    param_aliases = set()
    xfail_aliases = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "pytest":
                    pytest_modules.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module == "pytest":
            for alias in node.names:
                bound = alias.asname or alias.name
                if alias.name == "mark":
                    mark_aliases.add(bound)
                elif alias.name == "param":
                    param_aliases.add(bound)
                elif alias.name == "xfail":
                    xfail_aliases.add(bound)
    return pytest_modules, mark_aliases, param_aliases, xfail_aliases


def _is_pytest_attr(node, names, attr):
    return (
        isinstance(node, ast.Attribute)
        and node.attr == attr
        and isinstance(node.value, ast.Name)
        and node.value.id in names
    )


def _is_mark_attr(node, module, attr):
    if not isinstance(node, ast.Attribute) or node.attr != attr:
        return False
    value = node.value
    if isinstance(value, ast.Name) and value.id in module.mark_aliases:
        return True
    return (
        isinstance(value, ast.Attribute)
        and value.attr == "mark"
        and isinstance(value.value, ast.Name)
        and value.value.id in module.pytest_modules
    )


def _is_mark_xfail(node, module):
    return isinstance(node, ast.Call) and _is_mark_attr(node.func, module, "xfail")


def _is_bare_xfail(node, module):
    return _is_mark_attr(node, module, "xfail")


def _is_imperative(node, module, xfail_aliases):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in xfail_aliases:
        return True
    return isinstance(node, ast.Call) and _is_pytest_attr(node.func, module.pytest_modules, "xfail")


def _is_param(node, module):
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name) and func.id in module.param_aliases:
        return True
    return _is_pytest_attr(func, module.pytest_modules, "param")


def _is_parametrize(node, module):
    return isinstance(node, ast.Call) and _is_mark_attr(node.func, module, "parametrize")


def _keyword(node, name):
    for keyword in node.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


def _eval(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise Unresolved(node.id)
    if isinstance(node, ast.Tuple):
        return tuple(_eval(elt, env) for elt in node.elts)
    if isinstance(node, ast.List):
        return [_eval(elt, env) for elt in node.elts]
    if isinstance(node, ast.Set):
        return {_eval(elt, env) for elt in node.elts}
    if isinstance(node, ast.Dict):
        return {
            _eval(key, env): _eval(value, env)
            for key, value in zip(node.keys, node.values, strict=True)
            if key is not None
        }
    if isinstance(node, ast.JoinedStr):
        return "".join(_formatted(part, env) for part in node.values)
    if isinstance(node, ast.FormattedValue):
        return _formatted(node, env)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _eval(node.left, env) + _eval(node.right, env)
    if isinstance(node, ast.IfExp):
        branch = node.body if _eval(node.test, env) else node.orelse
        return _eval(branch, env)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval(node.operand, env)
    if isinstance(node, ast.BoolOp):
        values = [_eval(value, env) for value in node.values]
        if isinstance(node.op, ast.And):
            return all(values)
        if isinstance(node.op, ast.Or):
            return any(values)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left = _eval(node.left, env)
        right = _eval(node.comparators[0], env)
        op = node.ops[0]
        if isinstance(op, ast.Is):
            return left is right
        if isinstance(op, ast.IsNot):
            return left is not right
        if isinstance(op, ast.Eq):
            return left == right
        if isinstance(op, ast.NotEq):
            return left != right
        if isinstance(op, ast.In):
            return left in right
        if isinstance(op, ast.NotIn):
            return left not in right
    if isinstance(node, ast.Call):
        return _eval_call(node, env)
    raise Unresolved(type(node).__name__)


def _formatted(node, env):
    if isinstance(node, ast.Constant):
        return str(node.value)
    if not isinstance(node, ast.FormattedValue):
        raise Unresolved(type(node).__name__)
    value = _eval(node.value, env)
    if node.conversion == 114:
        text = repr(value)
    elif node.conversion == 97:
        text = ascii(value)
    else:
        text = value if isinstance(value, str) else str(value)
    if node.format_spec is not None:
        text = format(value, _eval(node.format_spec, env))
    return text


def _eval_call(node, env):
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == "get" and isinstance(func.value, ast.Name):
        obj = env.get(func.value.id, None)
        if func.value.id not in env or not isinstance(obj, dict):
            raise Unresolved(func.attr)
        default = _eval(node.args[1], env) if len(node.args) > 1 else None
        try:
            key = _eval(node.args[0], env) if node.args else None
        except Unresolved:
            if obj == {}:
                return default
            raise
        if not node.args:
            raise Unresolved("get")
        return obj.get(key, default)
    raise Unresolved("call")


def _module_env(tree):
    env = {}
    for node in tree.body:
        targets = []
        value = None
        if isinstance(node, ast.Assign):
            targets = node.targets
            value = node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
            value = node.value
        if value is None:
            continue
        try:
            evaluated = _eval(value, env)
        except Unresolved:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                env[target.id] = evaluated
    return env


def _literal_text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                parts.append("")
            else:
                return None
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _literal_text(node.left)
        right = _literal_text(node.right)
        if left is None or right is None:
            return None
        return left + right
    return None


def _reason_expr(call, kind):
    keyword = _keyword(call, "reason")
    if keyword is not None:
        return keyword
    if kind == "imperative" and call.args:
        return call.args[0]
    return None


def _raises_name(node):
    if node is None:
        return None
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _raises_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    if isinstance(node, (ast.Tuple, ast.List)):
        return ", ".join(_raises_name(elt) or "" for elt in node.elts)
    return None


def _strict_value(call, env):
    node = _keyword(call, "strict")
    if node is None:
        return None
    try:
        value = _eval(node, env)
    except Unresolved:
        return None
    if isinstance(value, bool):
        return value
    return None


def _reason_state(expr, env):
    if expr is None:
        return None, False
    try:
        value = _eval(expr, env)
    except Unresolved:
        value = None
    if isinstance(value, str):
        return value, bool(value.strip())
    literal = _literal_text(expr)
    if literal is not None:
        return None, bool(literal.strip())
    if isinstance(expr, ast.Constant) and expr.value == "":
        return "", False
    return None, True


def _mark_fields(call, env, kind):
    reason, nonempty = _reason_state(_reason_expr(call, kind), env)
    return _strict_value(call, env), reason, nonempty, _raises_name(_keyword(call, "raises"))


def _resolved_mark(call, env, path, function):
    strict, reason, nonempty, raises = _mark_fields(call, env, "mark")
    if reason is None and nonempty:
        _fail(f"{path}:{call.lineno} {function}의 사유를 계산하지 못한다")
    return _Spec(None, call.lineno, reason or "", strict is True, raises)


def _parent_map(tree):
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    return parents


def _fold_locals(func, env):
    local = dict(env)
    for stmt in func.body:
        targets = []
        value = None
        if isinstance(stmt, ast.Assign):
            targets = stmt.targets
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            targets = [stmt.target]
            value = stmt.value
        if value is None:
            continue
        try:
            evaluated = _eval(value, local)
        except Unresolved:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                local[target.id] = evaluated
    return local


def _bindings_from_test(test, env):
    terms = test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) else [test]
    extra = {}
    names = None
    collection = None
    for term in terms:
        if not isinstance(term, ast.Compare) or len(term.ops) != 1:
            return None
        op = term.ops[0]
        comparator = term.comparators[0]
        if isinstance(op, ast.Is) and isinstance(term.left, ast.Name):
            try:
                if _eval(comparator, env) is None:
                    extra[term.left.id] = None
                    continue
            except Unresolved:
                return None
            return None
        if isinstance(op, ast.In):
            if isinstance(term.left, ast.Tuple) and all(isinstance(elt, ast.Name) for elt in term.left.elts):
                names = [elt.id for elt in term.left.elts]
            elif isinstance(term.left, ast.Name):
                names = [term.left.id]
            else:
                return None
            try:
                collection = _eval(comparator, {**env, **extra})
            except Unresolved:
                return None
            continue
        return None
    if names is None:
        return [extra] if extra else None
    if isinstance(collection, dict):
        elements = list(collection)
    elif isinstance(collection, (set, list, tuple)):
        elements = list(collection)
    else:
        return None
    bindings = []
    for element in elements:
        if len(names) == 1:
            values = (element,)
        elif isinstance(element, tuple) and len(element) == len(names):
            values = element
        else:
            return None
        bindings.append({**extra, **dict(zip(names, values, strict=True))})
    return bindings


def _bindings_for_call(call, func, env, parents):
    node = call
    while node is not func:
        parent = parents[node]
        if isinstance(parent, ast.IfExp) and (parent.body is node or parent.orelse is node):
            try:
                taken = bool(_eval(parent.test, _fold_locals(func, env)))
            except Unresolved:
                return None
            if taken != (parent.body is node):
                return []
            return [_fold_locals(func, env)]
        if isinstance(parent, ast.If) and (node in parent.body or node in parent.orelse):
            if node in parent.orelse:
                return None
            return _bindings_from_test(parent.test, env)
        node = parent
    return None


def _applied_marks(func, env):
    calls = [node for node in ast.walk(func) if isinstance(node, ast.Call) and _is_mark_xfail(node, env["module"])]
    if not calls:
        return []
    parents = _parent_map(func)
    applied = []
    for call in calls:
        bindings = _bindings_for_call(call, func, env, parents)
        if bindings is None:
            return None
        applied.extend(_Applied(call, binding) for binding in bindings)
    return applied


def _functions(tree):
    found = {}

    def visit(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[node.name] = node
            elif isinstance(node, ast.ClassDef):
                visit(node.body)

    visit(tree.body)
    return found


def _ascii_id(value):
    return value.encode("unicode_escape").decode("ascii")


def _id_part(value, name, index):
    if isinstance(value, str):
        if len(value) <= 100:
            return _ascii_id(value)
        return f"{name}{index}"
    if isinstance(value, bytes):
        if len(value) <= 100:
            return _ascii_id(value.decode("ascii", "backslashreplace"))
        return f"{name}{index}"
    if value is None or isinstance(value, (bool, int, float, complex)):
        return str(value)
    return f"{name}{index}"


def _auto_id(values, argnames, index):
    return "-".join(
        _id_part(value, name, index)
        for value, name in zip(values, argnames, strict=True)
    )


def _argnames(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [part.strip() for part in node.value.split(",") if part.strip()]
    if isinstance(node, (ast.List, ast.Tuple)):
        names = []
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                names.append(elt.value)
            else:
                raise Unresolved("argname")
        return names
    raise Unresolved("argnames")


def _xfail_calls_from_marks(node, module):
    if node is None:
        return []
    if _is_mark_xfail(node, module):
        return [node]
    if isinstance(node, (ast.List, ast.Tuple)):
        calls = []
        for elt in node.elts:
            calls.extend(_xfail_calls_from_marks(elt, module))
        return calls
    return []


def _param_calls(func, module):
    found = []
    for node in ast.walk(func):
        if isinstance(node, (ast.Yield, ast.Return)) and _is_param(node.value, module):
            found.append(node.value)
    return found


def _assigned_name(call, func):
    parents = _parent_map(func)
    node = call
    while node is not func:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            return node.targets[0].id
        node = parents[node]
    return None


def _specs_from_applied(func, module, env, applied, rel):
    if not applied:
        return []
    params = _param_calls(func, module)
    specs = []
    for mark in applied:
        name = _assigned_name(mark.call, func)
        matches = []
        for param in params:
            marks = _keyword(param, "marks")
            if name is not None and isinstance(marks, ast.Name) and marks.id == name:
                matches.append(param)
            elif _is_mark_xfail(marks, module) and marks is mark.call:
                matches.append(param)
        if len(matches) != 1:
            _fail(f"{rel}:{mark.call.lineno} {func.name}의 xfail이 매개변수 하나에 연결되지 않는다")
        ident_node = _keyword(matches[0], "id")
        if ident_node is None:
            _fail(f"{rel}:{mark.call.lineno} {func.name}의 xfail 매개변수에 id가 없다")
        local = {**env, **mark.bindings}
        try:
            ident = _eval(ident_node, local)
        except Unresolved as exc:
            _fail(f"{rel}:{mark.call.lineno} {func.name}의 id를 계산하지 못한다 ({exc})")
        if not isinstance(ident, str):
            _fail(f"{rel}:{mark.call.lineno} {func.name}의 id가 문자열이 아니다")
        info = _resolved_mark(mark.call, local, rel, func.name)
        specs.append(_Spec(_ascii_id(ident), info.line, info.reason, info.strict, info.raises))
    return specs


def _contains_xfail(node, module):
    for child in ast.walk(node):
        if isinstance(child, ast.Call) and (_is_mark_xfail(child, module) or _is_imperative(child, module, module.xfail_aliases)):
            return True
        if _is_bare_xfail(child, module):
            return True
    return False


def _sequence_specs(elts, module, env, argnames, rel):
    specs = []
    for index, elt in enumerate(elts):
        if _is_param(elt, module):
            values = []
            for arg in elt.args:
                try:
                    values.append(_eval(arg, env))
                except Unresolved:
                    values.append(None)
            ident_node = _keyword(elt, "id")
            if ident_node is None:
                try:
                    ident = _auto_id(values, argnames, index)
                except ValueError as exc:
                    _fail(f"{rel}:{elt.lineno} 매개변수 id를 만들지 못한다 ({exc})")
            else:
                try:
                    ident = _eval(ident_node, env)
                except Unresolved as exc:
                    _fail(f"{rel}:{elt.lineno} 매개변수 id를 계산하지 못한다 ({exc})")
                if not isinstance(ident, str):
                    _fail(f"{rel}:{elt.lineno} 매개변수 id가 문자열이 아니다")
                ident = _ascii_id(ident)
            for call in _xfail_calls_from_marks(_keyword(elt, "marks"), module):
                info = _resolved_mark(call, env, rel, "")
                specs.append(_Spec(ident, info.line, info.reason, info.strict, info.raises))
            continue
        if _contains_xfail(elt, module):
            _fail(f"{rel}:{getattr(elt, 'lineno', 0)} 매개변수 식의 xfail을 펼치지 못한다")
    return specs


def _expand_values(node, module, env, argnames, rel):
    if isinstance(node, (ast.List, ast.Tuple)):
        direct = []
        calls = []
        for elt in node.elts:
            if isinstance(elt, ast.Call) and isinstance(elt.func, ast.Name) and elt.func.id in module.functions and not elt.args and not elt.keywords:
                calls.append(elt)
            else:
                direct.append(elt)
        if calls and direct:
            _fail(f"{rel}:{node.lineno} 매개변수 목록의 xfail 호출을 펼치지 못한다")
        if calls:
            specs = []
            for elt in calls:
                specs.extend(_specs_from_applied(
                    module.functions[elt.func.id], module, env,
                    _require_applied(module.functions[elt.func.id], module, env, rel), rel,
                ))
            return specs
        return _sequence_specs(node.elts, module, env, argnames, rel)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "list" and len(node.args) == 1:
        inner = node.args[0]
        if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name) and inner.func.id in module.functions and not inner.args and not inner.keywords:
            func = module.functions[inner.func.id]
            return _specs_from_applied(func, module, env, _require_applied(func, module, env, rel), rel)
    if isinstance(node, ast.ListComp) and isinstance(node.elt, ast.Call) and isinstance(node.elt.func, ast.Name):
        func = module.functions.get(node.elt.func.id)
        if func is not None:
            applied = _require_applied(func, module, env, rel)
            if not applied:
                return []
            _fail(f"{rel}:{node.lineno} {func.name}의 xfail 매개변수를 펼치지 못한다")
    if _contains_xfail(node, module):
        _fail(f"{rel}:{getattr(node, 'lineno', 0)} xfail 매개변수를 펼치지 못한다")
    return []


def _require_applied(func, module, env, rel):
    local_env = dict(env)
    local_env["module"] = module
    applied = _applied_marks(func, local_env)
    if applied is None:
        _fail(f"{rel}:{func.lineno} {func.name}의 xfail 조건을 펼치지 못한다")
    return applied


def _items_for_function(func, qualname, module, env, rel):
    own = []
    for decorator in func.decorator_list:
        if _is_mark_xfail(decorator, module):
            own.append(decorator)
        elif _is_bare_xfail(decorator, module):
            own.append(decorator)
    parametrizes = [decorator for decorator in func.decorator_list if _is_parametrize(decorator, module)]
    if own and parametrizes:
        _fail(f"{rel}:{func.lineno} {qualname}의 함수 xfail과 parametrize를 함께 펼치지 못한다")
    if len(parametrizes) > 1:
        if any(_contains_xfail(decorator, module) for decorator in parametrizes):
            _fail(f"{rel}:{func.lineno} {qualname}의 parametrize가 둘 이상이다")
        return []
    items = []
    if own:
        for decorator in own:
            if not isinstance(decorator, ast.Call):
                items.append(Item(f"{rel}::{qualname}", rel, decorator.lineno, "", False, None))
                continue
            info = _resolved_mark(decorator, env, rel, qualname)
            items.append(Item(f"{rel}::{qualname}", rel, info.line, info.reason, info.strict, info.raises))
        return items
    if not parametrizes:
        return items
    if len(parametrizes[0].args) < 2:
        _fail(f"{rel}:{parametrizes[0].lineno} {qualname}의 parametrize 인자가 부족하다")
    try:
        argnames = _argnames(parametrizes[0].args[0])
    except Unresolved as exc:
        _fail(f"{rel}:{parametrizes[0].lineno} {qualname}의 매개변수 이름을 읽지 못한다 ({exc})")
    for spec in _expand_values(parametrizes[0].args[1], module, env, argnames, rel):
        node = f"{rel}::{qualname}" if spec.ident is None else f"{rel}::{qualname}[{spec.ident}]"
        items.append(Item(node, rel, spec.line, spec.reason, spec.strict, spec.raises))
    return items


def _scan_tree(tree, rel):
    pytest_modules, mark_aliases, param_aliases, xfail_aliases = _imports(tree)
    module = _Module(rel, _functions(tree), _module_env(tree), pytest_modules, mark_aliases, param_aliases)
    module.xfail_aliases = xfail_aliases
    env = module.env
    items = []
    calls = []

    def visit(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = f"{prefix}{node.name}"
                items.extend(_items_for_function(node, qualname, module, env, rel))
            elif isinstance(node, ast.ClassDef):
                visit(node.body, f"{prefix}{node.name}::")

    visit(tree.body, "")

    def walk(node, function):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            function = node.name if not isinstance(node, ast.ClassDef) else function
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for decorator in node.decorator_list:
                    if _is_bare_xfail(decorator, module):
                        calls.append(MarkCall(
                            rel, decorator.lineno, node.name, "mark", None, None, False, None,
                        ))
        if isinstance(node, ast.Call) and _is_mark_xfail(node, module):
            strict, reason, nonempty, raises = _mark_fields(node, env, "mark")
            calls.append(MarkCall(rel, node.lineno, function, "mark", strict, reason, nonempty, raises))
        elif isinstance(node, ast.Call) and _is_imperative(node, module, xfail_aliases):
            strict, reason, nonempty, raises = _mark_fields(node, env, "imperative")
            calls.append(MarkCall(rel, node.lineno, function, "imperative", strict, reason, nonempty, raises))
        for child in ast.iter_child_nodes(node):
            next_function = node.name if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else function
            walk(child, next_function)

    walk(tree, "")
    return items, calls


def python_files(root):
    files = []
    for scope in SCOPES:
        base = root / scope
        if not base.is_dir():
            continue
        files.extend(path for path in base.rglob("*.py") if path.is_file())
    return sorted(files)


def scan(root):
    root = Path(root)
    items = []
    calls = []
    for path in python_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            _fail(f"{rel}을 읽지 못한다 ({exc})")
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as exc:
            _fail(f"{rel}:{exc.lineno} 구문 오류")
        found_items, found_calls = _scan_tree(tree, rel)
        items.extend(found_items)
        calls.extend(found_calls)
    items = sorted(items, key=lambda item: (item.path, item.line, item.node, item.reason, item.raises or ""))
    calls = sorted(calls, key=lambda call: (call.path, call.line, call.function, call.kind))
    return items, calls


def collect_items(root):
    try:
        items, _calls = scan(root)
    except ScanError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
    return items


def collect_calls(root):
    try:
        _items, calls = scan(root)
    except ScanError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
    return calls


def _cell(value):
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def markdown(items):
    lines = [
        f"건수: {len(items)}",
        "",
        "| 노드 | 줄 | strict | raises | 사유 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in items:
        raises = "" if item.raises is None else item.raises
        lines.append(
            f"| {_cell(item.node)} | {item.line} | {str(item.strict).lower()} | {_cell(raises)} | {_cell(item.reason)} |"
        )
    return "\n".join(lines) + "\n"


def json_text(items):
    payload = {
        "count": len(items),
        "items": [
            {
                "line": item.line,
                "node": item.node,
                "path": item.path,
                "raises": item.raises,
                "reason": item.reason,
                "strict": item.strict,
            }
            for item in items
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parent.parent
    try:
        items, _calls = scan(root)
    except ScanError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    sys.stdout.write(json_text(items) if args.json else markdown(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
