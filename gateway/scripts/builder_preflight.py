"""Check builder deployment references using only local repository sources."""

import argparse
import ast
import json
from pathlib import Path
import re
import shlex
from urllib.parse import urlsplit


def _environment_reads(source):
    tree = ast.parse(source)
    readers = {"os.getenv", "os.environ.get", "os.environ.setdefault"}
    # The builder's integer parser forwards its first argument to os.environ.get.
    for definition in tree.body:
        if not isinstance(definition, ast.FunctionDef) or definition.name != "_int_env":
            continue
        if definition.args.args and any(
            isinstance(call, ast.Call)
            and ast.unparse(call.func) == "os.environ.get"
            and call.args
            and isinstance(call.args[0], ast.Name)
            and call.args[0].id == definition.args.args[0].arg
            for call in ast.walk(definition)
        ):
            readers.add(definition.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            if ast.unparse(node.func) in readers:
                key = node.args[0]
            else:
                continue
        elif (
            isinstance(node, ast.Subscript)
            and isinstance(node.ctx, ast.Load)
            and ast.unparse(node.value) == "os.environ"
        ):
            key = node.slice
        else:
            continue
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            yield key.value


def _read(root, path):
    if not path.resolve().is_relative_to(root):
        raise ValueError("check input is outside the repository")
    return path.read_text(encoding="utf-8")


def _environment(root):
    doc = _read(root, root / "docs/builder.md")
    section = re.search(r"^## 환경변수\s*\n(.*?)(?=^#{1,2} |\Z)", doc, re.M | re.S)
    names = set(re.findall(r"^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|", section[1], re.M)) if section else set()
    reads = set()
    for directory in ("gateway/gateway", "gateway/scripts"):
        for path in (root / directory).rglob("*.py"):
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                continue
            reads.update(_environment_reads(path.read_text(encoding="utf-8")))
        for path in (root / directory).rglob("*.sh"):
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.lstrip().startswith("#"):
                    reads.update(re.findall(r'(?<!\\)\$\{?([A-Z][A-Z0-9_]*)\b', line))
    builder = root / "deploy/builder_app.py"
    if not builder.is_symlink() and builder.is_file():
        reads.update(_environment_reads(_read(root, builder)))
    return sorted(names - reads) if names else ["docs/builder.md: environment variable table"]


def _docker_instructions(root, path):
    lines = iter(re.sub(r"\\\n", " ", _read(root, path)).splitlines())
    for line in lines:
        match = re.match(r"^\s*(COPY|RUN|HEALTHCHECK)\s+(.+)$", line, re.I)
        if match is None:
            continue
        instruction, arguments = match.groups()
        heredoc = re.match(r"""<<-?['"]?([\w]+)['"]?(?:\s|$)""", arguments)
        if heredoc:
            for body in lines:
                if body.strip() == heredoc[1]:
                    break
        yield instruction.upper(), arguments


def _copy_sources(root):
    gateway = root / "gateway"
    sources = set()
    for instruction, arguments in _docker_instructions(root, gateway / "Dockerfile"):
        if instruction != "COPY":
            continue
        flags = []
        while arguments.startswith("--"):
            flag, arguments = arguments.split(maxsplit=1)
            flags.append(flag)
        if any(flag.startswith("--from=") for flag in flags):
            continue
        operands = json.loads(arguments) if arguments.startswith("[") else shlex.split(arguments)
        if len(operands) < 2:
            return ["gateway/Dockerfile: COPY requires a source and destination"]
        sources.update(operands[:-1])
    if not sources:
        return ["gateway/Dockerfile: local COPY sources"]
    return sorted(
        source for source in sources
        if ".." in Path(source).parts or not any(
            path.resolve().is_relative_to(gateway) and path.exists()
            for path in gateway.glob(source.lstrip("/").rstrip("/") or ".")
        )
    )


def _route_comparison(node):
    match node:
        case ast.Compare(
            left=ast.Name(id=name), ops=[ast.Eq()], comparators=[ast.Constant(value=str(value))]
        ):
            return name, value
    return None, None


def _builder_get_routes(root):
    tree = ast.parse(_read(root, root / "deploy/builder_app.py"))
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or cls.name != "BuilderApp":
            continue
        for handler in cls.body:
            if not isinstance(handler, ast.AsyncFunctionDef) or handler.name != "__call__":
                continue
            for statement in handler.body:
                # The adapter dispatches its own routes using literal path and method guards.
                match statement:
                    case ast.If(test=ast.BoolOp(op=ast.And(), values=[left, right])):
                        guard = dict(map(_route_comparison, (left, right)))
                        path = guard.get("path", "")
                        if guard.get("method") == "GET" and path.startswith("/"):
                            yield path


def _healthcheck(root):
    probes = [
        arguments for instruction, arguments in _docker_instructions(root, root / "deploy/Dockerfile")
        if instruction == "HEALTHCHECK"
    ]
    paths = {
        urlsplit(url).path or "/"
        for probe in probes
        for url in re.findall(r"""https?://[^\s'"\x60)\],]+""", probe)
    }
    return sorted(paths - set(_builder_get_routes(root))) if paths else ["Dockerfile: HTTP HEALTHCHECK URL"]


def _deploy_scripts(root):
    gateway = root / "gateway"
    doc = _read(root, gateway / "docs/deploy.md")
    paths = {
        gateway / path
        for path in re.findall(r"(?<![\w./-])(?:\./)?(scripts/[\w./-]+\.(?:py|sh))\b", doc)
    }
    for line in doc.splitlines():
        base = root if "저장소 루트에서" in line else gateway
        for module in re.findall(r"\bpython(?:3)?\s+-m\s+scripts\.([\w.]+)\b", line):
            paths.add(base / ("scripts/" + module.replace(".", "/") + ".py"))
    if not paths:
        return ["gateway/docs/deploy.md: script references"]
    return sorted(
        path.relative_to(root).as_posix() for path in paths
        if not path.resolve().is_relative_to(root) or not path.is_file()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    root = parser.parse_args().root.resolve()
    checks = {
        "environment_variables": _environment,
        "docker_copy_sources": _copy_sources,
        "healthcheck_route": _healthcheck,
        "deploy_scripts": _deploy_scripts,
    }
    results = {}
    for name, check in checks.items():
        try:
            missing = check(root)
        except (OSError, SyntaxError, ValueError) as error:
            missing = [f"{error.__class__.__name__}: check input could not be read or parsed"]
        results[name] = {"status": "fail" if missing else "ok", "missing": missing}
    print(json.dumps(results, sort_keys=True))
    return int(any(result["status"] == "fail" for result in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
