"""Operator-pinned outbound MCP tools for the LIVE gateway.

해시 범위 무결성은 신뢰 파일 검사와 해시 고정이 지킨다.
정적 검사는 보조 수단으로 가능한 한 많이 거른다.
정적 검사 통과가 서버 코드의 안전을 보증하지 않는다.
"""

import ast
import asyncio
import builtins as _py_builtins
import hashlib
import importlib.machinery
import os
import re
import shlex
import signal
import stat
import sys
import time
from collections.abc import Mapping
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from types import MappingProxyType

import anyio
from jsonschema import Draft202012Validator
from mcp import ClientSession, types
from mcp.client.stdio import get_default_environment
from mcp.shared.message import SessionMessage
from referencing import Registry

from .crypto import hash_json
from .plan_ir import _read_json
from .types import ConfLevel, IntegLevel, ReasonCode, RiskTier

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "policies/external_tools.schema.json"
MAX_RESPONSE_BYTES = 64 * 1024
TOTAL_TIMEOUT_SECONDS = 10


def _check_trusted_file(path: Path) -> None:
    path = path.absolute()
    # Maps a path to whether that visit applied the strict rule. An ancestor can be
    # accepted under the sticky-root exception and later become the parent of a symlink
    # target, which is strict. A path-only set would skip that second check.
    checked: dict[Path, bool] = {}
    # The file and the directory directly above it must belong to root or the running user
    # and carry no group/other write bit. Farther ancestors follow the same rule, except that
    # a root-owned directory with the sticky bit (such as /tmp) is accepted.
    # Each symlink component's own owner (lstat, not the followed target) must be root or
    # the running user. The link mode is not a permission on Linux.
    strict = {path, path.parent}

    def check(entry: Path) -> None:
        as_strict = entry in strict
        previous = checked.get(entry)
        if previous is True or (previous is False and not as_strict):
            return
        checked[entry] = as_strict
        if entry != entry.parent:
            check(entry.parent)
        if entry.is_symlink():
            if os.lstat(entry).st_uid not in (0, os.geteuid()):
                raise ValueError(f"unsafe external MCP path ownership or permissions: {entry}")
            target = entry.parent / entry.readlink()
            strict.update((target, target.parent))
            check(target)
        metadata = os.stat(entry)
        if metadata.st_uid not in (0, os.geteuid()):
            raise ValueError(f"unsafe external MCP path ownership or permissions: {entry}")
        if metadata.st_mode & 0o022:
            sticky_root = (entry not in strict and metadata.st_uid == 0
                           and stat.S_ISDIR(metadata.st_mode) and metadata.st_mode & stat.S_ISVTX)
            if not sticky_root:
                raise ValueError(f"unsafe external MCP path ownership or permissions: {entry}")

    check(path)
    if not stat.S_ISREG(os.stat(path).st_mode):
        raise ValueError("external MCP path must be a regular file")


def _file_hash(path: str) -> str:
    if not Path(path).is_file():
        raise ValueError("external MCP executable must be a regular file")
    with open(path, "rb") as executable:
        return "sha256:" + hashlib.file_digest(executable, "sha256").hexdigest()


_PYTHON_NAME = re.compile(r"python\d*(?:\.\d+)?$")
_BOOL_PYTHON_OPTS = frozenset("bBdEhiIOPqSuvx")
# FileFinder checks extension suffixes before source. A sourceless match has no import graph.
_EXTENSION_SUFFIXES = tuple(importlib.machinery.EXTENSION_SUFFIXES)
# Public builtin callables. ``dir(builtins)`` supplies the closed name set.
_PY_BUILTIN_NAMES = frozenset(dir(_py_builtins))
# Loader modules stay outside ``_ALLOWED_STDLIB_MODULES``. ``imp`` has no
# install in this interpreter, so a read of that import is rejected when
# locate cannot resolve it.
_LOADER_MODULE_NAMES = frozenset({
    "builtins", "code", "codeop", "ctypes", "imp", "importlib", "marshal",
    "pickle", "pkgutil", "runpy", "zipimport",
})
# Builtin calls that load or reveal a loader. Attribute calls keep the
# receiver: ``obj.eval()`` is a method, ``builtins.eval`` is this set.
# ``_ALLOWED_BUILTIN_CALLS`` omits ``help`` and ``breakpoint``. ``help``
# imports a topic through pydoc. ``breakpoint`` calls ``sys.breakpointhook``.
_DISALLOWED_BUILTIN_CALLS = frozenset({
    "eval", "exec", "compile", "__import__", "vars", "globals", "locals",
})
# Top-level stdlib modules an MCP server may import.
# Gathered by grepping imports in gateway/fixtures, gateway/tests,
# gateway/examples, and security/live-regression server scripts, then
# filled out to ordinary stdlib use. The grep hits are a subset of this set
# (server strings use json, re, sys, os, asyncio, concurrent, functools,
# operator, pathlib, tempfile, threading, time; examples/mcp/registry.py
# uses shlex). ``_LOADER_MODULE_NAMES`` stay outside.
#
# r18 F-10 additions: ast, atexit, binascii, codecs, configparser, contextvars,
# difflib, mimetypes, selectors, tarfile, tomllib, zipfile. bisect was already
# listed. Dotted names such as os.path and collections.abc compare on the
# top-level name; ``_locate`` accepts a stdlib parent whose child is not a file
# (os.py aliases posixpath, collections.abc aliases _collections_abc).
#
# Entry points that turn a string into a module name or code, and the control:
#   logging.config          submodule import denied (_DENIED_STDLIB_IMPORTS).
#                           dictConfig and fileConfig are also rejected by call name.
#                           listen is covered by the submodule denial.
#                           logging and logging.handlers stay allowed.
#   typing.get_type_hints   call name rejected.
#   typing.ForwardRef       call name rejected (constructor compiles the string).
#   typing._eval_type       call name rejected.
#   ForwardRef._evaluate    call name rejected.
#   functools.singledispatch / singledispatchmethod
#                           call name rejected (register calls get_type_hints).
#                           functools.partial stays allowed.
#   inspect.get_annotations / inspect.signature
#                           rejected when eval_str is true or not the constant False.
# r19 F-12. Any receiver, including a local method of the same name.
#   __self__                attribute read, and the string constant in getattr,
#                           attrgetter, and methodcaller's first argument.
#                           ``len.__self__`` is the builtins module.
#   __globals__ f_builtins f_globals _getframe
#                           attribute read, from-import name, getattr string.
#   getattr_static          call name and attribute name.
#   _setoption _getcategory attribute name and from-import name.
#                           warnings filters import the named module.
#   breakpointhook __breakpointhook__
#                           attribute name. They read PYTHONBREAKPOINT.
#   help breakpoint         outside ``_ALLOWED_BUILTIN_CALLS``.
#                           ``help`` imports a topic. ``breakpoint`` calls the hook.
#   methodcaller            first string uses the attrgetter string check.
#   reduce(getattr, ..., len.__self__)
#                           closed by the ``__self__`` attribute read.
# Left off the allow list:
#   unittest                mock.patch, loadTestsFromName, discover, and
#                           main(module=...) import an arbitrary dotted name.
#                           The call names patch and main are ordinary methods.
#   multiprocessing         reduction unpickles and spawn re-executes. The call
#                           name loads collides with json.loads.
_ALLOWED_STDLIB_MODULES = frozenset({
    "abc", "argparse", "array", "ast", "asyncio", "atexit", "base64", "binascii",
    "bisect", "bz2", "calendar", "codecs", "collections", "concurrent", "configparser",
    "contextlib", "contextvars", "copy", "csv", "dataclasses", "datetime", "decimal",
    "difflib", "email", "enum", "errno", "fnmatch", "fractions", "functools", "getpass",
    "glob", "gzip", "hashlib", "heapq", "hmac", "html", "http", "inspect", "io",
    "ipaddress", "itertools", "json", "locale", "logging", "lzma", "math", "mimetypes",
    "numbers", "operator", "os", "pathlib", "platform", "pprint", "queue", "random",
    "re", "secrets", "select", "selectors", "shlex", "shutil", "signal", "socket",
    "sqlite3", "ssl", "stat", "statistics", "string", "struct", "subprocess", "sys",
    "tarfile", "tempfile", "textwrap", "threading", "time", "tomllib", "traceback",
    "types", "typing", "unicodedata", "urllib", "uuid", "warnings", "weakref", "xml",
    "zipfile", "zoneinfo", "zlib",
})
# Submodule imports denied even though the top-level name is allow-listed.
_DENIED_STDLIB_IMPORTS = frozenset({
    "logging.config",
})
# Attribute names that load or find a module. Any receiver.
_LOADER_ATTRS = frozenset({
    "import_module", "run_path", "run_module", "exec_module",
    "spec_from_file_location", "spec_from_loader", "load_module", "find_spec",
})
# Reads that reach a loader or a finder: sys.modules, sys.meta_path, sys.path_hooks.
_LOADER_ACCESS_ATTRS = frozenset({
    "modules", "meta_path", "path_hooks",
})
# Name loads of the module spec and the loader.
_LOADER_ACCESS_NAMES = frozenset({
    "__spec__", "__loader__",
})
# Attribute names that reach builtins, a frame, or a string-named import.
# Any receiver. ``len.__self__`` is the builtins module. ``__globals__``,
# ``f_builtins`` and ``f_globals`` hold that module's dict. ``_getframe``
# returns the frame. ``getattr_static`` reads an attribute by name.
# ``_setoption`` and ``_getcategory`` import the module named in a warnings
# filter. ``breakpointhook`` and ``__breakpointhook__`` read PYTHONBREAKPOINT.
_ESCAPE_ATTRS = frozenset({
    "__self__", "__globals__", "f_builtins", "f_globals", "_getframe",
    "getattr_static", "_setoption", "_getcategory",
    "breakpointhook", "__breakpointhook__",
})
# getattr's name argument. These are rejected on any receiver.
_GETATTR_ALWAYS = _LOADER_ATTRS | _LOADER_ACCESS_ATTRS | _LOADER_ACCESS_NAMES | _ESCAPE_ATTRS
# getattr's name argument rejected only when the receiver is the builtins module.
# ``getattr(re, "compile")`` stays allowed. ``help`` and ``breakpoint`` import
# by name, so a builtins receiver is rejected with the loader builtins.
_GETATTR_ON_BUILTINS = frozenset({
    "eval", "exec", "compile", "__import__", "vars", "globals", "locals",
    "help", "breakpoint",
})
# operator.attrgetter("exec") and the loader attribute names.
# methodcaller's first string uses this same set.
_ATTRGETTER_STRINGS = _GETATTR_ALWAYS | _GETATTR_ON_BUILTINS
# Calls that interpret a string as code or a module name.
_STRING_CODE_CALLS = frozenset({
    "get_type_hints", "ForwardRef", "_eval_type", "_evaluate",
    "singledispatch", "singledispatchmethod", "dictConfig", "fileConfig",
})
# Name loads rejected on sight: string-to-code calls and the F-12 escape names.
_NAME_LOAD_DENIED = _STRING_CODE_CALLS | _ESCAPE_ATTRS
# Attribute reads rejected on any receiver.
_ALWAYS_DENY_ATTRS = (
    _LOADER_ATTRS | _LOADER_ACCESS_NAMES | _STRING_CODE_CALLS | _ESCAPE_ATTRS
)
# inspect calls that eval annotations only when eval_str is true.
_EVAL_STR_FUNCS = frozenset({
    "get_annotations", "signature",
})
# Builtin calls an MCP server may make. The seven names in
# ``_DISALLOWED_BUILTIN_CALLS`` stay outside, and so do ``help`` and
# ``breakpoint``. ``getattr`` stays inside so ``getattr(re, "compile")``
# resolves the ``re`` attribute.
# Kept after review: ``input`` reads one line. ``exit`` and ``quit`` raise
# SystemExit. ``copyright``, ``credits`` and ``license`` print fixed
# interpreter text and do not import a caller-named module.
_ALLOWED_BUILTIN_CALLS = frozenset({
    "ArithmeticError", "AssertionError", "AttributeError", "BaseException",
    "BaseExceptionGroup", "BlockingIOError", "BrokenPipeError", "BufferError",
    "BytesWarning", "ChildProcessError", "ConnectionAbortedError", "ConnectionError",
    "ConnectionRefusedError", "ConnectionResetError", "DeprecationWarning", "EOFError",
    "Ellipsis", "EncodingWarning", "EnvironmentError", "Exception", "ExceptionGroup",
    "False", "FileExistsError", "FileNotFoundError", "FloatingPointError",
    "FutureWarning", "GeneratorExit", "IOError", "ImportError", "ImportWarning",
    "IndentationError", "IndexError", "InterruptedError", "IsADirectoryError",
    "KeyError", "KeyboardInterrupt", "LookupError", "MemoryError",
    "ModuleNotFoundError", "NameError", "None", "NotADirectoryError", "NotImplemented",
    "NotImplementedError", "OSError", "OverflowError", "PendingDeprecationWarning",
    "PermissionError", "ProcessLookupError", "PythonFinalizationError",
    "RecursionError", "ReferenceError", "ResourceWarning", "RuntimeError",
    "RuntimeWarning", "StopAsyncIteration", "StopIteration", "SyntaxError",
    "SyntaxWarning", "SystemError", "SystemExit", "TabError", "TimeoutError", "True",
    "TypeError", "UnboundLocalError", "UnicodeDecodeError", "UnicodeEncodeError",
    "UnicodeError", "UnicodeTranslateError", "UnicodeWarning", "UserWarning",
    "ValueError", "Warning", "ZeroDivisionError", "abs", "aiter", "all", "anext",
    "any", "ascii", "bin", "bool", "bytearray", "bytes", "callable",
    "chr", "classmethod", "complex", "copyright", "credits", "delattr", "dict", "dir",
    "divmod", "enumerate", "exit", "filter", "float", "format", "frozenset", "getattr",
    "hasattr", "hash", "hex", "id", "input", "int", "isinstance", "issubclass",
    "iter", "len", "license", "list", "map", "max", "memoryview", "min", "next",
    "object", "oct", "open", "ord", "pow", "print", "property", "quit", "range",
    "repr", "reversed", "round", "set", "setattr", "slice", "sorted", "staticmethod",
    "str", "sum", "super", "tuple", "type", "zip",
})


def _scope_error(text: str) -> ValueError:
    return ValueError(f"external MCP hash scope: {text}")


def _abspath(path: Path) -> Path:
    return Path(os.path.abspath(path))


def _is_python_basename(path: Path) -> bool:
    return _PYTHON_NAME.fullmatch(path.name) is not None


def _within(path: Path, roots: list[Path]) -> bool:
    resolved = path.resolve()
    for root in roots:
        try:
            base = root.resolve()
        except OSError:
            continue
        if resolved == base or base in resolved.parents:
            return True
    return False


def _read_pyvenv(executable: Path) -> tuple[Path, dict[str, str]] | None:
    exe_dir = _abspath(executable).parent
    prefix = exe_dir.parent
    for conf in (exe_dir / "pyvenv.cfg", prefix / "pyvenv.cfg"):
        if not conf.is_file():
            continue
        data: dict[str, str] = {}
        for line in conf.read_text(encoding="utf-8").splitlines():
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            data[key.strip().lower()] = value.strip()
        return prefix, data
    return None


def _python_version(executable: Path, cfg: dict[str, str] | None) -> tuple[int, int]:
    if cfg and cfg.get("version_info"):
        major, minor, *_rest = cfg["version_info"].split(".")
        return int(major), int(minor)
    # 표준 venv 의 pyvenv.cfg 는 version_info 대신 version 을 쓴다. X.Y 또는 X.Y.Z 만 받는다.
    match = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", (cfg or {}).get("version", ""), re.ASCII)
    if match:
        return int(match.group(1)), int(match.group(2))
    match = re.fullmatch(r"python(\d+)\.(\d+)", executable.resolve().name)
    if not match:
        raise _scope_error("python module is not resolvable")
    return int(match.group(1)), int(match.group(2))


def _stdlib_base(executable: Path, cfg: dict[str, str] | None) -> Path:
    if cfg and cfg.get("home"):
        home = Path(cfg["home"])
        return home.parent if home.name == "bin" else home
    return executable.resolve().parent.parent


@dataclass(frozen=True)
class _PyLayout:
    stdlib: tuple[Path, ...]
    site: tuple[Path, ...]
    user_site: Path | None


def _python_layout(executable: Path) -> _PyLayout:
    venv = _read_pyvenv(executable)
    cfg = venv[1] if venv else None
    version = _python_version(executable, cfg)
    base = _stdlib_base(executable, cfg)
    tag = f"{version[0]}.{version[1]}"
    stdlib_dir = base / f"lib/python{tag}"
    stdlib = (stdlib_dir, stdlib_dir / "lib-dynload")
    if venv:
        site = [venv[0] / f"lib/python{tag}/site-packages"]
        user_site = None
        if cfg.get("include-system-site-packages", "false").lower() == "true":
            site.extend(_system_site_dirs(base, tag, user=False))
    else:
        user_site = Path.home() / f".local/lib/python{tag}/site-packages"
        site = [user_site, *_system_site_dirs(base, tag, user=False)]
    return _PyLayout(stdlib=stdlib, site=tuple(site), user_site=user_site)


def _system_site_dirs(base: Path, tag: str, *, user: bool) -> list[Path]:
    dirs = [Path("/usr/local") / f"lib/python{tag}/dist-packages", base / f"lib/python{tag}/site-packages",
            base / "lib/python3/dist-packages"]
    if user:
        dirs.insert(0, Path.home() / f".local/lib/python{tag}/site-packages")
    return dirs


def _parse_python_args(args: list[str]) -> tuple[set[str], str, str]:
    flags: set[str] = set()
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--":
            index += 1
            break
        if token == "-" or not token.startswith("-"):
            break
        if token.startswith("--"):
            if token == "--check-hash-based-pycs":
                index += 2
                continue
            raise _scope_error("python option is not resolvable")
        body = token[1:]
        cursor = 0
        while cursor < len(body):
            opt = body[cursor]
            if opt in {"c", "m"}:
                inline = body[cursor + 1:]
                if inline:
                    operand = inline
                elif index + 1 < len(args):
                    operand = args[index + 1]
                else:
                    raise _scope_error("python option is not resolvable")
                return flags, "module" if opt == "m" else "code", operand
            if opt in {"W", "X"}:
                if not body[cursor + 1:]:
                    index += 1
                    if index >= len(args):
                        raise _scope_error("python option is not resolvable")
                flags.add(opt)
                break
            if opt not in _BOOL_PYTHON_OPTS:
                raise _scope_error("python option is not resolvable")
            flags.add(opt)
            cursor += 1
        index += 1
    if index >= len(args) or args[index] == "-":
        raise _scope_error("python module is not resolvable")
    return flags, "script", args[index]


def _search_dirs(layout: _PyLayout, flags: set[str], kind: str, entry_dir: Path | None) -> list[Path]:
    dirs: list[Path] = []
    if "I" not in flags and "P" not in flags:
        if kind == "script" and entry_dir is not None:
            dirs.append(entry_dir)
        elif kind in {"module", "code"}:
            dirs.append(_abspath(Path.cwd()))
    dirs.extend(layout.stdlib)
    if "S" not in flags:
        for site in layout.site:
            if layout.user_site is not None and site == layout.user_site and ("I" in flags or "s" in flags):
                continue
            if site.is_dir():
                dirs.append(site)
    return dirs


def _component(directory: Path, name: str) -> tuple[str, Path] | None:
    package_dir = directory / name
    if package_dir.is_dir():
        for suffix in _EXTENSION_SUFFIXES:
            init = package_dir / f"__init__{suffix}"
            if init.is_file():
                return "extension", init
        init_py = package_dir / "__init__.py"
        if init_py.is_file():
            return "package", init_py
    for suffix in _EXTENSION_SUFFIXES:
        module = directory / f"{name}{suffix}"
        if module.is_file():
            return "extension", module
    module_py = directory / f"{name}.py"
    if module_py.is_file():
        return "module", module_py
    if package_dir.is_dir():
        return "namespace", package_dir
    return None


def _locate(
    name: str,
    search: list[Path],
    stdlib: tuple[Path, ...] = (),
) -> tuple[str, list[tuple[Path, str | None]], Path | None]:
    if not name or not all(part.isidentifier() for part in name.split(".")):
        raise _scope_error("python module is not resolvable")
    roots = list(stdlib)

    def virtual(path: Path) -> bool:
        return bool(roots) and _within(path, roots)

    files: list[tuple[Path, str | None]] = []
    directory: Path | None = None
    parts_so_far: list[str] = []
    kind = "namespace"
    parts = name.split(".")
    for index, part in enumerate(parts):
        found = None
        if directory is None:
            for base in search:
                if base.is_dir():
                    found = _component(base, part)
                    if found is not None:
                        break
        else:
            found = _component(directory, part)
        if found is None:
            if directory is not None and virtual(directory):
                return "stdlib", [], None
            if index == 0 and len(parts) == 1 and name in sys.builtin_module_names:
                return "builtin", [], None
            raise _scope_error("python module is not resolvable")
        kind, path = found
        if kind in {"module", "extension"}:
            if index != len(parts) - 1:
                if virtual(path):
                    return "stdlib", [], None
                raise _scope_error("python module is not resolvable")
            parent = ".".join(parts_so_far) or None
            files.append((path, parent))
            return kind, files, None
        if kind == "package":
            parts_so_far.append(part)
            files.append((path, ".".join(parts_so_far)))
            directory = path.parent
            continue
        parts_so_far.append(part)
        directory = path
    return kind, files, directory


def _root_kind(files: list[Path], layout: _PyLayout) -> str:
    if not files:
        return "local"
    if any(_within(path, list(layout.site)) for path in files):
        return "site"
    if all(_within(path, list(layout.stdlib)) for path in files):
        return "stdlib"
    return "local"


def _unwrap_named(expr: ast.expr) -> ast.expr:
    while isinstance(expr, ast.NamedExpr):
        expr = expr.value
    return expr


def _arg_names(args: ast.arguments) -> set[str]:
    names = {arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs)}
    if args.vararg is not None:
        names.add(args.vararg.arg)
    if args.kwarg is not None:
        names.add(args.kwarg.arg)
    return names


def _nonstar_bound_names(tree: ast.AST) -> set[str]:
    """Names bound by a statement other than an absolute star import."""
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(node.name)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            bound.update(_arg_names(node.args))
        if isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        if isinstance(node, ast.MatchAs) and node.name:
            bound.add(node.name)
        if isinstance(node, ast.MatchStar) and node.name:
            bound.add(node.name)
        if isinstance(node, ast.MatchMapping) and node.rest:
            bound.add(node.rest)
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if any(alias.name == "*" for alias in node.names):
                continue
            for alias in node.names:
                if alias.name != "*":
                    bound.add(alias.asname or alias.name)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            bound.add(node.id)
    return bound


def _read_import_tops(tree: ast.AST) -> set[str]:
    """Top-level modules whose imported names the source actually loads.

    An absolute star import counts when a loaded name is outside
    ``_nonstar_bound_names`` and outside ``_PY_BUILTIN_NAMES``. Relative
    imports stay on the local pin path.
    """
    bound = _nonstar_bound_names(tree)
    loads = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }
    star_read = any(name not in bound and name not in _PY_BUILTIN_NAMES for name in loads)
    tops: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                if local in loads:
                    tops.add(alias.name.split(".")[0])
            continue
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        top = node.module.split(".")[0]
        if any(alias.name == "*" for alias in node.names):
            if star_read:
                tops.add(top)
            continue
        for alias in node.names:
            local = alias.asname or alias.name
            if local in loads:
                tops.add(top)
    return tops


def _imported_disallowed_names(tree: ast.AST) -> set[str]:
    """Local names bound to a disallowed builtin via ``builtins``."""
    bound: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        if node.module.split(".")[0] != "builtins":
            continue
        if any(alias.name == "*" for alias in node.names):
            bound.update(_DISALLOWED_BUILTIN_CALLS)
            continue
        for alias in node.names:
            if alias.name in _DISALLOWED_BUILTIN_CALLS:
                bound.add(alias.asname or alias.name)
    return bound


def _builtins_module_names(tree: ast.AST) -> set[str]:
    """Names that point at the builtins module or ``__builtins__``."""
    seed = {"__builtins__"}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            if alias.name.split(".")[0] == "builtins":
                seed.add(alias.asname or "builtins")
    return _close_names(
        _assignment_pairs(tree),
        seed,
        lambda value, bound: (
            isinstance(_unwrap_named(value), ast.Name) and _unwrap_named(value).id in bound
        ),
    )


@dataclass(frozen=True)
class _Scan:
    """Fixed facts for one source. ``banned`` grows during alias closure and stays a parameter."""

    builtins_names: frozenset[str]
    sys_names: frozenset[str]
    local_ids: frozenset[int]
    getattr_names: frozenset[str]
    always_strings: frozenset[str]
    builtin_strings: frozenset[str]
    attrgetter_names: frozenset[str]
    attrgetter_strings: frozenset[str]
    methodcaller_names: frozenset[str]
    functools_names: frozenset[str]
    reduce_names: frozenset[str]
    eval_str_names: frozenset[str]


def _receiver_is_name(expr: ast.expr, names: frozenset[str] | set[str]) -> bool:
    expr = _unwrap_named(expr)
    return isinstance(expr, ast.Name) and expr.id in names


def _name_is_disallowed(name: str, banned: set[str], node: ast.Name, scan: _Scan) -> bool:
    if name in banned or name == "__builtins__" or name in _STRING_CODE_CALLS:
        return True
    if id(node) in scan.local_ids:
        return False
    return name in _PY_BUILTIN_NAMES and name not in _ALLOWED_BUILTIN_CALLS


def _expr_is_disallowed(expr: ast.expr, banned: set[str], scan: _Scan) -> bool:
    expr = _unwrap_named(expr)
    if isinstance(expr, ast.Name):
        return _name_is_disallowed(expr.id, banned, expr, scan)
    if isinstance(expr, ast.Attribute):
        if expr.attr in {"__getattribute__", "__builtins__", "__dict__"}:
            return True
        if expr.attr in _ALWAYS_DENY_ATTRS:
            return True
        if expr.attr in _LOADER_ACCESS_ATTRS and _receiver_is_name(expr.value, scan.sys_names):
            return True
        return (expr.attr in _GETATTR_ON_BUILTINS
                and _receiver_is_name(expr.value, scan.builtins_names))
    if isinstance(expr, ast.Subscript):
        return _expr_is_disallowed(expr.value, banned, scan)
    if isinstance(expr, ast.Call):
        if _call_retrieves_blocked(expr, scan):
            return True
        return _expr_is_disallowed(expr.func, banned, scan)
    return False


def _value_carries_disallowed(expr: ast.expr, banned: set[str], scan: _Scan) -> bool:
    """A call argument that is disallowed, or a one-level container holding one."""
    expr = _unwrap_named(expr)
    if isinstance(expr, ast.Starred):
        expr = _unwrap_named(expr.value)
    if _expr_is_disallowed(expr, banned, scan):
        return True
    elements: list[ast.expr] = []
    if isinstance(expr, (ast.List, ast.Tuple, ast.Set)):
        elements = list(expr.elts)
    elif isinstance(expr, ast.Dict):
        elements = [item for item in (*expr.keys, *expr.values) if item is not None]
    else:
        return False
    return any(
        _expr_is_disallowed(_unwrap_named(item), banned, scan) for item in elements)


def _disallowed_bound_names(tree: ast.AST, scan: _Scan) -> set[str]:
    """Local names that point at a disallowed builtin, including assignment chains."""
    return _close_names(
        _assignment_pairs(tree),
        _imported_disallowed_names(tree),
        lambda value, bound: _expr_is_disallowed(value, bound, scan),
    )


def _assignment_pair(node: ast.AST) -> tuple[list[str], ast.expr] | None:
    if isinstance(node, ast.Assign):
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if names:
            return names, node.value
        return None
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
        return [node.target.id], node.value
    if isinstance(node, ast.NamedExpr) and isinstance(node.target, ast.Name):
        return [node.target.id], node.value
    return None


def _close_names(
    assignments: list[tuple[list[str], ast.expr]],
    seed: set[str],
    pred,
) -> set[str]:
    bound = set(seed)
    changed = True
    while changed:
        changed = False
        for names, value in assignments:
            if not pred(value, bound):
                continue
            for name in names:
                if name not in bound:
                    bound.add(name)
                    changed = True
    return bound


def _assignment_pairs(tree: ast.AST) -> list[tuple[list[str], ast.expr]]:
    pairs: list[tuple[list[str], ast.expr]] = []
    for node in ast.walk(tree):
        pair = _assignment_pair(node)
        if pair is not None:
            pairs.append(pair)
    return pairs


def _is_denied_stdlib(imported: str) -> bool:
    """True when ``imported`` is a denied stdlib module or a child of one."""
    for denied in _DENIED_STDLIB_IMPORTS:
        if imported == denied or imported.startswith(denied + "."):
            return True
    return False


def _module_alias_names(tree: ast.AST, module: str) -> set[str]:
    """Names that point at ``module`` through import and assignment."""
    seed: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            if alias.name.split(".")[0] == module:
                seed.add(alias.asname or module)
    return _close_names(
        _assignment_pairs(tree),
        seed,
        lambda value, bound: (
            isinstance(_unwrap_named(value), ast.Name) and _unwrap_named(value).id in bound
        ),
    )


def _const_str(expr: ast.expr) -> str | None:
    expr = _unwrap_named(expr)
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    return None


def _closed_string_names(assignments: list[tuple[list[str], ast.expr]], constants: frozenset[str]) -> set[str]:
    """Names bound to a constant in ``constants``, following assignment chains."""
    def pred(value: ast.expr, bound: set[str]) -> bool:
        value = _unwrap_named(value)
        if isinstance(value, ast.Constant) and isinstance(value.value, str) and value.value in constants:
            return True
        return isinstance(value, ast.Name) and value.id in bound

    return _close_names(assignments, set(), pred)


def _closed_component_strings(
    assignments: list[tuple[list[str], ast.expr]], constants: frozenset[str],
) -> set[str]:
    """Names bound to a string whose dot-separated piece is in ``constants``."""
    def pred(value: ast.expr, bound: set[str]) -> bool:
        value = _unwrap_named(value)
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            parts = [part for part in value.value.split(".") if part]
            if any(part in constants for part in parts):
                return True
        return isinstance(value, ast.Name) and value.id in bound

    return _close_names(assignments, set(), pred)


def _closed_attr_names(
    assignments: list[tuple[list[str], ast.expr]],
    seed: set[str],
    attrs: frozenset[str],
) -> set[str]:
    """Seed names plus aliases copied from those names or from a matching attribute."""
    def pred(value: ast.expr, bound: set[str]) -> bool:
        value = _unwrap_named(value)
        if isinstance(value, ast.Name) and value.id in bound:
            return True
        return isinstance(value, ast.Attribute) and value.attr in attrs

    return _close_names(assignments, set(seed), pred)


def _from_import_seed(tree: ast.AST, module: str, name: str) -> set[str]:
    """Local names bound to ``module.name`` by a from-import, including ``*``."""
    seed: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        if node.module.split(".")[0] != module:
            continue
        if any(alias.name == "*" for alias in node.names):
            seed.add(name)
        for alias in node.names:
            if alias.name == name:
                seed.add(alias.asname or alias.name)
    return seed


def _attrgetter_seed(tree: ast.AST) -> set[str]:
    return _from_import_seed(tree, "operator", "attrgetter")


def _methodcaller_seed(tree: ast.AST) -> set[str]:
    return _from_import_seed(tree, "operator", "methodcaller")


def _reduce_seed(tree: ast.AST) -> set[str]:
    return _from_import_seed(tree, "functools", "reduce")


_SENSITIVE_VALUE_NAMES = _DISALLOWED_BUILTIN_CALLS | _LOADER_ACCESS_NAMES
_COMP_TYPES = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_FUNCTION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def _collect_function_locals(node: ast.AST) -> set[str]:
    """Names the function compiler treats as local.

    Nested function, class, lambda, and comprehension bodies are their own scopes.
    A walrus inside a comprehension still binds the enclosing function. ``global``
    and ``nonlocal`` names stay out of this set.
    """
    names = set(_arg_names(node.args)) if isinstance(node, _FUNCTION_TYPES) else set()
    declared: set[str] = set()

    def add_stores(target: ast.AST) -> None:
        for child in ast.walk(target):
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                names.add(child.id)

    def visit_comp(comp: ast.AST) -> None:
        for child in ast.walk(comp):
            if isinstance(child, ast.NamedExpr):
                add_stores(child.target)

    def visit_arguments(args: ast.arguments) -> None:
        for default in (*args.defaults, *args.kw_defaults):
            if default is not None:
                visit(default)
        parts = [*args.posonlyargs, *args.args, *args.kwonlyargs]
        if args.vararg is not None:
            parts.append(args.vararg)
        if args.kwarg is not None:
            parts.append(args.kwarg)
        for arg in parts:
            if arg.annotation is not None:
                visit(arg.annotation)

    def visit(child: ast.AST) -> None:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(child.name)
            for deco in child.decorator_list:
                visit(deco)
            visit_arguments(child.args)
            if child.returns is not None:
                visit(child.returns)
            return
        if isinstance(child, ast.ClassDef):
            names.add(child.name)
            for deco in child.decorator_list:
                visit(deco)
            for base in (*child.bases, *(kw.value for kw in child.keywords)):
                visit(base)
            return
        if isinstance(child, ast.Lambda):
            visit_arguments(child.args)
            return
        if isinstance(child, _COMP_TYPES):
            visit_comp(child)
            return
        if isinstance(child, (ast.Global, ast.Nonlocal)):
            declared.update(child.names)
            return
        if isinstance(child, ast.Import):
            for alias in child.names:
                names.add(alias.asname or alias.name.split(".")[0])
            return
        if isinstance(child, ast.ImportFrom):
            if any(alias.name == "*" for alias in child.names):
                return
            for alias in child.names:
                if alias.name != "*":
                    names.add(alias.asname or alias.name)
            return
        if isinstance(child, ast.ExceptHandler):
            if child.name:
                names.add(child.name)
            for item in ast.iter_child_nodes(child):
                visit(item)
            return
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            names.add(child.id)
        if isinstance(child, ast.MatchAs) and child.name:
            names.add(child.name)
        if isinstance(child, ast.MatchStar) and child.name:
            names.add(child.name)
        if isinstance(child, ast.MatchMapping) and child.rest:
            names.add(child.rest)
        for item in ast.iter_child_nodes(child):
            visit(item)

    body = node.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else [node.body]
    for stmt in body:
        visit(stmt)
    return names - declared


class _Scope:
    """Sequential module/class bindings, or a function whose locals are known up front."""

    def __init__(
        self,
        *,
        kind: str,
        is_class: bool,
        bound: set[str],
        func_locals: set[str],
        func_stack: tuple[frozenset[str], ...],
        module_bound: frozenset[str],
        unsafe: frozenset[str],
        found: set[int],
    ) -> None:
        self.kind = kind
        self.is_class = is_class
        self.bound = bound
        self.func_locals = func_locals
        self.func_stack = func_stack
        self.module_bound = module_bound
        self.unsafe = unsafe
        self.found = found

    def branch(self) -> "_Scope":
        return _Scope(
            kind=self.kind,
            is_class=self.is_class,
            bound=set(self.bound),
            func_locals=self.func_locals,
            func_stack=self.func_stack,
            module_bound=self.module_bound,
            unsafe=self.unsafe,
            found=self.found,
        )

    def bind_name(self, name: str) -> None:
        if self.kind == "seq":
            self.bound.add(name)

    def bind_target(self, target: ast.AST) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                self.bind_name(node.id)

    def resolves_safe(self, name: str) -> bool:
        if self.kind == "func" and name in self.func_locals:
            return True
        if any(name in frame for frame in self.func_stack):
            return True
        if name in self.unsafe:
            return False
        return name in self.bound or name in self.module_bound

    def for_function(self, func_name: str | None, locals_: set[str]) -> "_Scope":
        if self.kind == "func":
            stack = (*self.func_stack, frozenset(self.func_locals))
            module = self.module_bound
        elif self.is_class:
            stack = self.func_stack
            module = self.module_bound
        else:
            stack = ()
            module_names = set(self.bound)
            if func_name is not None:
                module_names.add(func_name)
            module = frozenset(module_names)
        return _Scope(
            kind="func",
            is_class=False,
            bound=set(),
            func_locals=set(locals_),
            func_stack=stack,
            module_bound=module,
            unsafe=self.unsafe,
            found=self.found,
        )

    def for_class(self) -> "_Scope":
        if self.kind == "func":
            stack = (*self.func_stack, frozenset(self.func_locals))
            module = self.module_bound
        elif self.is_class:
            stack = self.func_stack
            module = self.module_bound
        else:
            stack = ()
            module = frozenset(self.bound)
        return _Scope(
            kind="seq",
            is_class=True,
            bound=set(),
            func_locals=set(),
            func_stack=stack,
            module_bound=module,
            unsafe=self.unsafe,
            found=self.found,
        )


def _consider_load(node: ast.Name, scope: _Scope) -> None:
    """Reject a sensitive builtin, spec, or loader name that still reaches the builtin."""
    name = node.id
    if name in scope.unsafe or (name in _SENSITIVE_VALUE_NAMES and not scope.resolves_safe(name)):
        raise _scope_error("dynamic code load is rejected")
    if name in _SENSITIVE_VALUE_NAMES and scope.resolves_safe(name):
        scope.found.add(id(node))


def _walk_type_params(params: list[ast.AST], scope: _Scope) -> None:
    for param in params:
        for attr in ("bound", "default_value"):
            value = getattr(param, attr, None)
            if value is not None:
                _walk_expr(value, scope)


def _walk_arguments(args: ast.arguments, scope: _Scope) -> None:
    for default in (*args.defaults, *args.kw_defaults):
        if default is not None:
            _walk_expr(default, scope)
    parts = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    if args.vararg is not None:
        parts.append(args.vararg)
    if args.kwarg is not None:
        parts.append(args.kwarg)
    for arg in parts:
        if arg.annotation is not None:
            _walk_expr(arg.annotation, scope)


def _walk_expr(node: ast.expr, scope: _Scope) -> None:
    if isinstance(node, ast.NamedExpr):
        _walk_expr(node.value, scope)
        scope.bind_target(node.target)
        return
    if isinstance(node, ast.Name):
        if isinstance(node.ctx, ast.Load):
            _consider_load(node, scope)
        return
    if isinstance(node, ast.Lambda):
        _walk_arguments(node.args, scope)
        _walk_expr(node.body, scope.for_function(None, _collect_function_locals(node)))
        return
    if isinstance(node, _COMP_TYPES):
        generators = node.generators
        if generators:
            _walk_expr(generators[0].iter, scope)
        comp_locals: set[str] = set()
        for gen in generators:
            for target in ast.walk(gen.target):
                if isinstance(target, ast.Name) and isinstance(target.ctx, ast.Store):
                    comp_locals.add(target.id)
        inner = scope.for_function(None, comp_locals)
        for index, gen in enumerate(generators):
            if index:
                _walk_expr(gen.iter, inner)
            for test in gen.ifs:
                _walk_expr(test, inner)
        if isinstance(node, ast.DictComp):
            _walk_expr(node.key, inner)
            _walk_expr(node.value, inner)
        else:
            _walk_expr(node.elt, inner)
        return
    if isinstance(node, ast.Call):
        _walk_expr(node.func, scope)
        for arg in node.args:
            _walk_expr(arg, scope)
        for keyword in node.keywords:
            _walk_expr(keyword.value, scope)
        return
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.expr):
            _walk_expr(child, scope)
        elif isinstance(child, ast.keyword):
            _walk_expr(child.value, scope)


def _walk_target_loads(target: ast.AST, scope: _Scope) -> None:
    for node in ast.walk(target):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            _consider_load(node, scope)
        elif isinstance(node, ast.NamedExpr):
            _walk_expr(node.value, scope)


def _walk_body(stmts: list[ast.stmt], scope: _Scope) -> None:
    for stmt in stmts:
        _walk_stmt(stmt, scope)


def _walk_function(node: ast.FunctionDef | ast.AsyncFunctionDef, scope: _Scope) -> None:
    for deco in node.decorator_list:
        _walk_expr(deco, scope)
    _walk_type_params(getattr(node, "type_params", []), scope)
    _walk_arguments(node.args, scope)
    if node.returns is not None:
        _walk_expr(node.returns, scope)
    inner = scope.for_function(node.name, _collect_function_locals(node))
    _walk_body(node.body, inner)
    scope.bind_name(node.name)


def _walk_class(node: ast.ClassDef, scope: _Scope) -> None:
    for deco in node.decorator_list:
        _walk_expr(deco, scope)
    _walk_type_params(getattr(node, "type_params", []), scope)
    for base in node.bases:
        _walk_expr(base, scope)
    for keyword in node.keywords:
        _walk_expr(keyword.value, scope)
    _walk_body(node.body, scope.for_class())
    scope.bind_name(node.name)


def _walk_match_pattern(pattern: ast.pattern, scope: _Scope) -> None:
    if isinstance(pattern, ast.MatchAs) and pattern.name:
        scope.bind_name(pattern.name)
    if isinstance(pattern, ast.MatchStar) and pattern.name:
        scope.bind_name(pattern.name)
    if isinstance(pattern, ast.MatchMapping) and pattern.rest:
        scope.bind_name(pattern.rest)
    for child in ast.iter_child_nodes(pattern):
        if isinstance(child, ast.pattern):
            _walk_match_pattern(child, scope)
        elif isinstance(child, ast.expr):
            _walk_expr(child, scope)


def _walk_stmt(stmt: ast.stmt, scope: _Scope) -> None:
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        _walk_function(stmt, scope)
        return
    if isinstance(stmt, ast.ClassDef):
        _walk_class(stmt, scope)
        return
    if isinstance(stmt, ast.Assign):
        _walk_expr(stmt.value, scope)
        for target in stmt.targets:
            _walk_target_loads(target, scope)
            scope.bind_target(target)
        return
    if isinstance(stmt, ast.AnnAssign):
        _walk_expr(stmt.annotation, scope)
        if stmt.value is not None:
            _walk_expr(stmt.value, scope)
            _walk_target_loads(stmt.target, scope)
            scope.bind_target(stmt.target)
        return
    if isinstance(stmt, ast.AugAssign):
        _walk_expr(stmt.value, scope)
        if isinstance(stmt.target, ast.Name):
            if stmt.target.id in _SENSITIVE_VALUE_NAMES and not scope.resolves_safe(stmt.target.id):
                raise _scope_error("dynamic code load is rejected")
            if stmt.target.id in scope.unsafe:
                raise _scope_error("dynamic code load is rejected")
        else:
            _walk_target_loads(stmt.target, scope)
        return
    if isinstance(stmt, ast.Return):
        if stmt.value is not None:
            _walk_expr(stmt.value, scope)
        return
    if isinstance(stmt, ast.Delete):
        for target in stmt.targets:
            _walk_target_loads(target, scope)
            if scope.kind == "seq":
                for node in ast.walk(target):
                    if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Del, ast.Store)):
                        scope.bound.discard(node.id)
        return
    if isinstance(stmt, (ast.Expr, ast.Expression)):
        _walk_expr(stmt.value, scope)
        return
    if isinstance(stmt, ast.If):
        _walk_expr(stmt.test, scope)
        _walk_body(stmt.body, scope.branch())
        _walk_body(stmt.orelse, scope.branch())
        return
    if isinstance(stmt, (ast.For, ast.AsyncFor)):
        _walk_expr(stmt.iter, scope)
        _walk_target_loads(stmt.target, scope)
        body = scope.branch()
        body.bind_target(stmt.target)
        _walk_body(stmt.body, body)
        _walk_body(stmt.orelse, scope.branch())
        return
    if isinstance(stmt, ast.While):
        _walk_expr(stmt.test, scope)
        _walk_body(stmt.body, scope.branch())
        _walk_body(stmt.orelse, scope.branch())
        return
    if isinstance(stmt, (ast.With, ast.AsyncWith)):
        body = scope.branch()
        for item in stmt.items:
            _walk_expr(item.context_expr, scope)
            if item.optional_vars is not None:
                _walk_target_loads(item.optional_vars, scope)
                body.bind_target(item.optional_vars)
        _walk_body(stmt.body, body)
        return
    if isinstance(stmt, (ast.Try, ast.TryStar)):
        _walk_body(stmt.body, scope.branch())
        for handler in stmt.handlers:
            if handler.type is not None:
                _walk_expr(handler.type, scope)
            arm = scope.branch()
            if handler.name:
                arm.bind_name(handler.name)
            _walk_body(handler.body, arm)
        _walk_body(stmt.orelse, scope.branch())
        _walk_body(stmt.finalbody, scope.branch())
        return
    if isinstance(stmt, ast.Match):
        _walk_expr(stmt.subject, scope)
        for case in stmt.cases:
            arm = scope.branch()
            _walk_match_pattern(case.pattern, arm)
            if case.guard is not None:
                _walk_expr(case.guard, arm)
            _walk_body(case.body, arm)
        return
    if isinstance(stmt, ast.Raise):
        if stmt.exc is not None:
            _walk_expr(stmt.exc, scope)
        if stmt.cause is not None:
            _walk_expr(stmt.cause, scope)
        return
    if isinstance(stmt, ast.Assert):
        _walk_expr(stmt.test, scope)
        if stmt.msg is not None:
            _walk_expr(stmt.msg, scope)
        return
    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
        if isinstance(stmt, ast.ImportFrom) and any(alias.name == "*" for alias in stmt.names):
            return
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                scope.bind_name(alias.asname or alias.name.split(".")[0])
            return
        for alias in stmt.names:
            if alias.name != "*":
                scope.bind_name(alias.asname or alias.name)
        return
    if isinstance(stmt, ast.Global) or isinstance(stmt, ast.Nonlocal) or isinstance(stmt, (ast.Pass, ast.Break, ast.Continue)):
        return
    if isinstance(stmt, ast.TypeAlias):
        _walk_type_params(getattr(stmt, "type_params", []), scope)
        _walk_expr(stmt.value, scope)
        if isinstance(stmt.name, ast.Name):
            scope.bind_name(stmt.name.id)
        return
    branch = scope.branch()
    for child in ast.iter_child_nodes(stmt):
        if isinstance(child, ast.stmt):
            _walk_stmt(child, branch)
        elif isinstance(child, ast.expr):
            _walk_expr(child, branch)


def _local_rebind_ids(tree: ast.AST) -> frozenset[int]:
    """Ids of sensitive loads that resolve to a local rebind.

    A load that still reaches the builtin, ``__spec__``, or ``__loader__`` raises.
    ``if`` / ``for`` / ``try`` / ``with`` do not publish their assignments to the parent.
    """
    found: set[int] = set()
    scope = _Scope(
        kind="seq",
        is_class=False,
        bound=set(),
        func_locals=set(),
        func_stack=(),
        module_bound=frozenset(),
        unsafe=frozenset(_imported_disallowed_names(tree)),
        found=found,
    )
    _walk_body(getattr(tree, "body", []), scope)
    return frozenset(found)


def _reject_sys_loader_imports(tree: ast.AST) -> None:
    """``from sys import modules`` reaches the same dict as ``sys.modules``."""
    loads = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }
    bound = _nonstar_bound_names(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level or node.module != "sys":
            continue
        starred = any(alias.name == "*" for alias in node.names)
        if starred:
            for name in _LOADER_ACCESS_ATTRS:
                if name in loads and name not in bound:
                    raise _scope_error("dynamic code load is rejected")
            continue
        for alias in node.names:
            if alias.name not in _LOADER_ACCESS_ATTRS:
                continue
            local = alias.asname or alias.name
            if local in loads:
                raise _scope_error("dynamic code load is rejected")


def _reject_escape_imports(tree: ast.AST) -> None:
    """A from-import of an escape name, including an alias, when that local name is loaded.

    An unread binding stays on the static pin path.
    """
    loads = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if any(alias.name == "*" for alias in node.names):
            continue
        for alias in node.names:
            if alias.name not in _ESCAPE_ATTRS:
                continue
            local = alias.asname or alias.name
            if local in loads:
                raise _scope_error("dynamic code load is rejected")


def _reject_loader_attributes(tree: ast.AST, sys_names: frozenset[str]) -> None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in _NAME_LOAD_DENIED:
            raise _scope_error("dynamic code load is rejected")
        if not isinstance(node, ast.Attribute) or not isinstance(node.ctx, ast.Load):
            continue
        if node.attr in _ALWAYS_DENY_ATTRS:
            raise _scope_error("dynamic code load is rejected")
        if node.attr in _LOADER_ACCESS_ATTRS and _receiver_is_name(node.value, sys_names):
            raise _scope_error("dynamic code load is rejected")


def _call_name_and_receiver(call: ast.Call) -> tuple[str | None, bool]:
    """Return the called name and whether the callee is an attribute."""
    func = _unwrap_named(call.func)
    if isinstance(func, ast.Name):
        return func.id, False
    if isinstance(func, ast.Attribute):
        return func.attr, True
    return None, False


def _keyword_value(call: ast.Call, name: str) -> ast.expr | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


def _call_is_getattr_blocked(call: ast.Call, scan: _Scan) -> bool:
    called, is_attr = _call_name_and_receiver(call)
    if called is None:
        return False
    if is_attr:
        if called != "getattr":
            return False
    elif called not in scan.getattr_names:
        return False
    name_expr = call.args[1] if len(call.args) >= 2 else _keyword_value(call, "name")
    if name_expr is None:
        return False
    text = _const_str(name_expr)
    name_id = _unwrap_named(name_expr)
    bound_name = name_id.id if isinstance(name_id, ast.Name) else None
    always = (text in _GETATTR_ALWAYS) or (bound_name in scan.always_strings)
    builtin_word = (text in _GETATTR_ON_BUILTINS) or (bound_name in scan.builtin_strings)
    if always:
        return True
    if not builtin_word:
        return False
    receiver = call.args[0] if call.args else _keyword_value(call, "object")
    if receiver is None:
        return False
    return _receiver_is_name(receiver, scan.builtins_names)


def _expr_is_attrgetter_string(expr: ast.expr, scan: _Scan) -> bool:
    text = _const_str(expr)
    if text is not None:
        return any(part in _ATTRGETTER_STRINGS for part in text.split(".") if part)
    name = _unwrap_named(expr)
    return isinstance(name, ast.Name) and name.id in scan.attrgetter_strings


def _call_is_attrgetter_blocked(call: ast.Call, scan: _Scan) -> bool:
    called, is_attr = _call_name_and_receiver(call)
    if called is None:
        return False
    if is_attr:
        if called != "attrgetter":
            return False
    elif called not in scan.attrgetter_names:
        return False
    values = list(call.args)
    values.extend(keyword.value for keyword in call.keywords if keyword.arg is not None)
    return any(_expr_is_attrgetter_string(value, scan) for value in values)


def _call_is_methodcaller_blocked(call: ast.Call, scan: _Scan) -> bool:
    """methodcaller's first string uses the attrgetter string check.

    Later arguments are the values passed to that method.
    """
    called, is_attr = _call_name_and_receiver(call)
    if called is None:
        return False
    if is_attr:
        if called != "methodcaller":
            return False
    elif called not in scan.methodcaller_names:
        return False
    if not call.args:
        return False
    return _expr_is_attrgetter_string(call.args[0], scan)


def _expr_is_getattr_value(expr: ast.expr, scan: _Scan) -> bool:
    """True when ``expr`` is the builtin ``getattr`` or an alias of it."""
    expr = _unwrap_named(expr)
    if isinstance(expr, ast.Name):
        return expr.id == "getattr" or expr.id in scan.getattr_names
    if isinstance(expr, ast.Attribute):
        return expr.attr == "getattr"
    return False


def _call_is_reduce_getattr_blocked(call: ast.Call, scan: _Scan) -> bool:
    """``functools.reduce(getattr, seq, ...)`` when ``seq`` holds a denied name.

    ``len.__self__`` as the initial value is already rejected as an attribute
    read. A sequence element ``"__self__"`` does not pass through getattr's
    own argument check, so this call is rejected on its own.
    ``reduce(operator.add, ...)`` and ``reduce(getattr, ["stdout"], sys)`` stay.
    """
    called, is_attr = _call_name_and_receiver(call)
    if called is None:
        return False
    if is_attr:
        if called != "reduce":
            return False
        func = _unwrap_named(call.func)
        if not isinstance(func, ast.Attribute) or not _receiver_is_name(func.value, scan.functools_names):
            return False
    elif called not in scan.reduce_names:
        return False
    function = call.args[0] if call.args else _keyword_value(call, "function")
    sequence = call.args[1] if len(call.args) >= 2 else _keyword_value(call, "sequence")
    if function is None or sequence is None or not _expr_is_getattr_value(function, scan):
        return False
    sequence = _unwrap_named(sequence)
    if not isinstance(sequence, (ast.List, ast.Tuple, ast.Set)):
        return False
    return any(_expr_is_attrgetter_string(item, scan) for item in sequence.elts)


def _call_retrieves_blocked(call: ast.Call, scan: _Scan) -> bool:
    return (_call_is_getattr_blocked(call, scan)
            or _call_is_attrgetter_blocked(call, scan)
            or _call_is_methodcaller_blocked(call, scan)
            or _call_is_reduce_getattr_blocked(call, scan))


def _call_eval_str_blocks(call: ast.Call, scan: _Scan) -> bool:
    called, is_attr = _call_name_and_receiver(call)
    if called is None:
        return False
    if is_attr:
        if called not in _EVAL_STR_FUNCS:
            return False
    elif called not in scan.eval_str_names:
        return False
    value = _keyword_value(call, "eval_str")
    if value is None:
        return False
    constant = _unwrap_named(value)
    if isinstance(constant, ast.Constant) and constant.value is False:
        return False
    return True


def _reject_dynamic(source: str) -> set[str]:
    """호출을 검사하고, 이름이 읽힌 import의 최상위 모듈 집합을 반환한다.

    해시 범위 무결성은 신뢰 파일 검사와 해시 고정이 지킨다.
    정적 검사는 보조 수단으로 가능한 한 많이 거른다.
    정적 검사 통과가 서버 코드의 안전을 보증하지 않는다.

    거부 (``dynamic code load is rejected``):

    * ``import importlib`` 뒤에 ``importlib`` 이름을 읽음. pkgutil, pickle,
      marshal, code, codeop, runpy, builtins, zipimport, ctypes 도 같다.
      ``import imp`` 뒤에 이름을 읽으면 같은 메시지다. 이 인터프리터의 모듈 검색은 ``imp`` 를 해석하지 못한다.
    * ``from importlib import import_module`` 과 ``from importlib import import_module as im``
      에서 그 지역 이름을 읽음. ``from importlib import *`` 의 공개 이름을 읽음.
    * ``logging.config`` 와 그 하위 모듈 import. ``dictConfig`` ``fileConfig`` 호출.
    * 적재 속성 이름 ``import_module`` ``run_path`` ``run_module`` ``exec_module``
      ``spec_from_file_location`` ``spec_from_loader`` ``load_module`` ``find_spec``.
      수신자가 무엇이든 그 속성 읽기를 거부한다.
    * ``sys.modules`` ``sys.meta_path`` ``sys.path_hooks`` 읽기. ``sys`` 별칭과
      ``from sys import modules`` 를 포함한다.
    * ``__spec__`` ``__loader__`` 읽기.
    * ``getattr`` 의 이름 인자가 위 속성의 상수일 때. 수신자가 ``builtins`` 일 때
      ``eval`` ``exec`` ``compile`` ``__import__`` ``vars`` ``globals`` ``locals``
      ``help`` ``breakpoint`` 상수.
    * ``operator.attrgetter`` 인자의 점 구분 조각이 그 이름일 때.
    * ``operator.methodcaller`` 의 첫 문자열이 그 이름일 때. 뒤 인자는 메서드에 넘기는 값이다.
    * ``__self__`` 속성 읽기. 수신자와 무관하다. ``len.__self__`` 는 builtins 모듈이다.
      ``getattr`` ``attrgetter`` ``methodcaller`` 의 문자열 상수 ``__self__`` 도 거부한다.
    * ``__globals__`` ``f_builtins`` ``f_globals`` ``_getframe`` 의 속성 읽기,
      from-import 이름, ``getattr`` 상수.
    * ``getattr_static`` 호출 이름과 속성 이름.
    * ``_setoption`` ``_getcategory`` 속성 이름과 from-import 이름.
    * ``breakpointhook`` ``__breakpointhook__`` 속성 이름.
    * 내장 ``help`` ``breakpoint`` 호출.
    * ``functools.reduce(getattr, ..., len.__self__)`` 는 ``__self__`` 속성 읽기로 닫힌다.
      시퀀스 원소가 거부 이름인 ``reduce(getattr, ["__self__"], obj)`` 도 거부한다.
      ``reduce(operator.add, ...)`` 와 ``reduce(getattr, ["stdout"], sys)`` 는 통과한다.
    * ``eval`` ``exec`` ``compile`` ``__import__`` ``vars`` ``globals`` ``locals`` 를
      호출 위치 밖에서 값으로 읽음. 클래스 속성, 기본 인자, 반환값, 딕셔너리 값,
      ``fns = [eval]`` 이 여기 든다.
    * ``from builtins import eval`` 과 ``from builtins import eval as ev`` 의 지역 이름 읽기.
    * ``get_type_hints`` ``ForwardRef`` ``_eval_type`` ``_evaluate``
      ``singledispatch`` ``singledispatchmethod`` 호출.
    * ``get_annotations`` ``signature`` 에서 ``eval_str`` 가 ``False`` 상수 외의 값.
    * ``obj.__getattribute__(...)``, ``obj.__dict__[k]``, ``obj.__builtins__``.
    * 위 식을 한 단계 리스트·튜플·집합·딕셔너리에 넣어 호출 인자로 넘김.
      ``map(eval, ...)`` 과 ``print([eval])`` 가 여기 든다.

    통과:

    * ``_ALLOWED_STDLIB_MODULES`` 안의 표준 모듈. 파일 해시는 인터프리터 고정에 둔다.
      ``os.path`` ``collections.abc`` 는 최상위 이름으로 대조한다.
    * ``import helper_dyn`` 같은 지역 모듈. LIVE-P55 로 해시 고정한다.
    * ``from importlib import import_module`` 과 ``import helper_dyn`` 만 있는 파일.
      helper_dyn.py 를 LIVE-P55 로 고정한다.
    * ``import mcp``. 메시지는 ``site-packages code is rejected`` 이다.
    * 지역 객체의 ``model.eval()``, ``getattr(re, "compile")``.
    * 같은 이름의 지역 재바인딩. ``eval = len`` 다음의 ``eval`` 적재.
    * ``logging`` ``logging.handlers``. ``codecs.lookup``. ``ast.parse``.
    * ``warnings.warn``. ``operator.methodcaller("join", ...)``.
      ``functools.reduce(operator.add, ...)``.
    * ``get_annotations`` ``signature`` 의 ``eval_str`` 기본값과 ``False`` 상수.
    * ``functools.partial``.
    * 내장 ``input`` ``exit`` ``quit`` ``copyright`` ``credits`` ``license``.
    * 지역 객체의 ``help()`` 메서드. 수신자가 builtins 모듈일 때의 ``help`` 는 거부한다.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise _scope_error("python module is not resolvable") from exc
    local_ids = _local_rebind_ids(tree)
    _reject_sys_loader_imports(tree)
    _reject_escape_imports(tree)
    read_tops = _read_import_tops(tree)
    builtins_names = frozenset(_builtins_module_names(tree))
    sys_names = frozenset(_module_alias_names(tree, "sys"))
    _reject_loader_attributes(tree, sys_names)
    assignments = _assignment_pairs(tree)
    scan = _Scan(
        builtins_names=builtins_names,
        sys_names=sys_names,
        local_ids=local_ids,
        getattr_names=frozenset(_closed_attr_names(assignments, {"getattr"}, frozenset({"getattr"}))),
        always_strings=frozenset(_closed_string_names(assignments, _GETATTR_ALWAYS)),
        builtin_strings=frozenset(_closed_string_names(assignments, _GETATTR_ON_BUILTINS)),
        attrgetter_names=frozenset(_closed_attr_names(assignments, _attrgetter_seed(tree), frozenset({"attrgetter"}))),
        attrgetter_strings=frozenset(_closed_component_strings(assignments, _ATTRGETTER_STRINGS)),
        methodcaller_names=frozenset(
            _closed_attr_names(assignments, _methodcaller_seed(tree), frozenset({"methodcaller"}))),
        functools_names=frozenset(_module_alias_names(tree, "functools")),
        reduce_names=frozenset(_closed_attr_names(assignments, _reduce_seed(tree), frozenset({"reduce"}))),
        eval_str_names=frozenset(_closed_attr_names(assignments, set(_EVAL_STR_FUNCS), _EVAL_STR_FUNCS)),
    )
    banned = _disallowed_bound_names(tree, scan)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _expr_is_disallowed(node.func, banned, scan) or _call_retrieves_blocked(node, scan):
            raise _scope_error("dynamic code load is rejected")
        if _call_eval_str_blocks(node, scan):
            raise _scope_error("dynamic code load is rejected")
        values = list(node.args)
        values.extend(keyword.value for keyword in node.keywords)
        if any(_value_carries_disallowed(value, banned, scan) for value in values):
            raise _scope_error("dynamic code load is rejected")
    return read_tops


def _queue_resolved(
    imported: str,
    mandatory: bool,
    search: list[Path],
    layout: _PyLayout,
    read_tops: set[str],
) -> list[tuple[Path, str | None]] | None:
    """Local files to pin. None leaves the import off the hash pin.

    A read of a stdlib or builtin module outside ``_ALLOWED_STDLIB_MODULES``
    raises dynamic code load. ``_LOADER_MODULE_NAMES`` that this interpreter
    cannot locate take the same message when the allow list excludes them.
    Site-packages code keeps its own message.
    """
    top = imported.split(".")[0]
    if top in read_tops and _is_denied_stdlib(imported):
        raise _scope_error("dynamic code load is rejected")
    try:
        kind, files, _package_dir = _locate(imported, search, layout.stdlib)
    except ValueError:
        if (mandatory and top in read_tops and top in _LOADER_MODULE_NAMES
                and top not in _ALLOWED_STDLIB_MODULES):
            raise _scope_error("dynamic code load is rejected")
        if mandatory:
            raise
        return None
    if kind in {"builtin", "stdlib"}:
        if top in read_tops and top not in _ALLOWED_STDLIB_MODULES:
            raise _scope_error("dynamic code load is rejected")
        return None
    located = [item for item, _package in files]
    root = _root_kind(located, layout)
    if root == "site":
        raise _scope_error("site-packages code is rejected")
    if root == "stdlib":
        if top in read_tops and top not in _ALLOWED_STDLIB_MODULES:
            raise _scope_error("dynamic code load is rejected")
        return None
    return files


def _import_names(source: str, package: str | None) -> tuple[list[str], list[str]]:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise _scope_error("python module is not resolvable") from exc
    required: list[str] = []
    optional: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            required.extend(alias.name for alias in node.names)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and node.module is None:
            for alias in node.names:
                if alias.name != "*":
                    required.append(_absolute_import(package, node.level, alias.name))
            continue
        base = _absolute_import(package, node.level, node.module)
        required.append(base)
        for alias in node.names:
            if alias.name != "*":
                optional.append(f"{base}.{alias.name}")
    return required, optional


def _absolute_import(package: str | None, level: int, module: str | None) -> str:
    if level == 0:
        if not module:
            raise _scope_error("python module is not resolvable")
        return module
    if not package:
        raise _scope_error("relative import is not resolvable")
    parent = package.split(".")
    if level - 1 > len(parent):
        raise _scope_error("relative import is not resolvable")
    prefix = parent[: len(parent) - (level - 1)]
    if module:
        prefix.extend(module.split("."))
    if not prefix:
        raise _scope_error("relative import is not resolvable")
    return ".".join(prefix)


def _closure(entry: list[tuple[Path, str | None]], search: list[Path], layout: _PyLayout) -> list[Path]:
    """Pin source that load can name. Stdlib imports stay on the interpreter pin."""
    pinned: list[Path] = []
    seen: set[Path] = set()
    queue = list(entry)
    entry_ids = {path for path, _package in entry}
    while queue:
        path, package = queue.pop(0)
        if not path.is_file():
            raise _scope_error("python module is not resolvable")
        identity = _abspath(path)
        if identity in seen:
            continue
        seen.add(identity)
        if _within(path, list(layout.site)):
            raise _scope_error("site-packages code is rejected")
        in_stdlib = _within(path, list(layout.stdlib))
        if in_stdlib and path not in entry_ids:
            continue
        # The registered executable may be a shebang script without a .py suffix.
        if path.suffix != ".py" and path not in entry_ids:
            raise _scope_error("python module is not resolvable")
        pinned.append(path)
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeError as exc:
            raise _scope_error("python module is not resolvable") from exc
        read_tops = _reject_dynamic(source)
        if in_stdlib:
            continue
        required, optional = _import_names(source, package)
        discovered = [(item, True) for item in required] + [(item, False) for item in optional]
        for imported, mandatory in discovered:
            queued = _queue_resolved(imported, mandatory, search, layout, read_tops)
            if queued is not None:
                queue.extend(queued)
    return pinned


def _module_entry(name: str, search: list[Path], layout: _PyLayout) -> list[tuple[Path, str | None]]:
    kind, files, package_dir = _locate(name, search, layout.stdlib)
    if kind == "builtin":
        raise _scope_error("python module is not resolvable")
    located = [path for path, _package in files]
    if _root_kind(located, layout) == "site" or (package_dir is not None and _within(package_dir, list(layout.site))):
        raise _scope_error("site-packages code is rejected")
    if kind == "module":
        return files
    if package_dir is None:
        raise _scope_error("python module is not resolvable")
    main = package_dir / "__main__.py"
    if not main.is_file():
        raise _scope_error("python module is not resolvable")
    package = name if kind != "module" else None
    return [*files, (main, package)]


def _shebang_python(script: Path) -> tuple[Path, set[str]] | None:
    try:
        with script.open("rb") as handle:
            line = handle.readline(512)
    except OSError:
        return None
    if not line.startswith(b"#!"):
        return None
    try:
        tokens = shlex.split(line[2:].decode("utf-8", "replace").strip())
    except ValueError:
        return None
    if not tokens:
        return None
    if Path(tokens[0]).name == "env":
        tokens = tokens[1:]
        if tokens and tokens[0] == "-S":
            tokens = tokens[1:]
    if not tokens or not Path(tokens[0]).is_absolute() or not _is_python_basename(Path(tokens[0])):
        return None
    if len(tokens) == 1:
        return Path(tokens[0]), set()
    try:
        flags, _kind, _operand = _parse_python_args(tokens[1:])
    except ValueError:
        flags = set()
        for token in tokens[1:]:
            if token.startswith("-") and not token.startswith("--"):
                flags.update(opt for opt in token[1:] if opt in _BOOL_PYTHON_OPTS)
            else:
                break
    return Path(tokens[0]), flags


def _extra_code_files(command: tuple[str, ...] | list[str]) -> list[Path]:
    """Code files named by resolving the command at load, beyond the legacy absolute-file pin.

    Relative arguments that are not the Python entry source stay out of this set so an existing
    registration hash keeps the absolute executable and absolute file arguments only.
    """
    executable = Path(command[0])
    if _is_python_basename(executable):
        layout = _python_layout(executable)
        flags, kind, operand = _parse_python_args(list(command[1:]))
        if kind == "code":
            read_tops = _reject_dynamic(operand)
            required, optional = _import_names(operand, None)
            search = _search_dirs(layout, flags, "code", None)
            virtual = [(item, True) for item in required] + [(item, False) for item in optional]
            files: list[Path] = []
            for imported, mandatory in virtual:
                queued = _queue_resolved(imported, mandatory, search, layout, read_tops)
                if queued is not None:
                    files.extend(_closure(queued, search, layout))
            return files
        if kind == "module":
            search = _search_dirs(layout, flags, "module", None)
            return _closure(_module_entry(operand, search, layout), search, layout)
        script = _abspath(Path(operand))
        if not script.is_file():
            raise _scope_error("relative code path is not resolvable")
        search = _search_dirs(layout, flags, "script", script.parent)
        entry = [(script, None)]
        pinned = _closure(entry, search, layout)
        if Path(operand).is_absolute():
            return [path for path in pinned if _abspath(path) != script]
        return pinned
    shebang = _shebang_python(executable)
    if shebang is None or not executable.is_file():
        return []
    interpreter, flags = shebang
    layout = _python_layout(interpreter)
    script = _abspath(executable)
    search = _search_dirs(layout, flags, "script", None if "I" in flags or "P" in flags else script.parent)
    pinned = _closure([(script, None)], search, layout)
    return [path for path in pinned if _abspath(path) != script]


def _command_hashes(command: tuple[str, ...] | list[str], *, check_permissions: bool = False) -> dict:
    legacy = [arg for arg in command[1:] if Path(arg).is_absolute() and Path(arg).is_file()]
    extra = [str(_abspath(path)) for path in _extra_code_files(command)]
    paths = dict.fromkeys([*legacy, *extra])
    if check_permissions:
        for path in (command[0], *paths):
            _check_trusted_file(Path(path))
    hashes = {"executable_hash": _file_hash(command[0])}
    if paths:
        hashes["argument_hashes"] = {path: _file_hash(path) for path in paths}
    return hashes


@dataclass(frozen=True)
class ExternalTool:
    command: tuple[str, ...]
    executable_hash: str
    argument_hashes: Mapping[str, str]
    upstream_name: str
    definition_hash: str
    tier: RiskTier
    conf: ConfLevel
    integ: IntegLevel
    cedar_action: str
    binding: str
    compensation: str | None


def load_external_tools(path: str | Path | None = None) -> Mapping[str, ExternalTool]:
    if path is None:
        configured = os.environ.get("GATEWAY_EXTERNAL_TOOLS")
        path = Path(configured) if configured else ROOT / "policies/external_tools.json"
        if not configured and not path.exists():
            return MappingProxyType({})
    _check_trusted_file(Path(path))
    raw = _read_json(path)
    Draft202012Validator(_read_json(SCHEMA)).validate(raw)
    tools = {}
    actions = set()
    for server in raw["servers"]:
        command = tuple(server["command"])
        if not Path(command[0]).is_absolute():
            raise ValueError("external MCP command must use an absolute executable path")
        hashes = _command_hashes(command, check_permissions=True)
        upstream_names = set()
        for tool in server["tools"]:
            name, action = tool["name"], tool["cedar_action"]
            if name in tools or action in actions:
                raise ValueError("duplicate external MCP tool or Cedar action")
            upstream_name = tool["upstream_name"]
            if upstream_name in upstream_names:
                raise ValueError("duplicate upstream MCP tool name")
            upstream_names.add(upstream_name)
            actions.add(action)
            tools[name] = ExternalTool(
                command=command,
                executable_hash=hashes["executable_hash"],
                argument_hashes=MappingProxyType(hashes.get("argument_hashes", {})),
                upstream_name=upstream_name,
                definition_hash=tool["definition_hash"],
                tier=RiskTier(tool["tier"]),
                conf=ConfLevel(tool["conf"]),
                integ=IntegLevel(tool["integ"]),
                cedar_action=action,
                binding=hash_json({"transport": server["transport"], "command": list(command),
                                   "tool": tool, **hashes}),
                compensation=tool.get("compensation"),
            )
    return MappingProxyType(tools)


def definition_hash(tool: dict, command: list[str] | tuple[str, ...]) -> str:
    return _definition_hash(tool, command, _command_hashes(command))


def _definition_hash(tool: dict, command: list[str] | tuple[str, ...], hashes: dict) -> str:
    return hash_json({"tool": tool, "command": list(command), **hashes})


@asynccontextmanager
async def _bounded_stdio(command: tuple[str, ...]):
    process = await asyncio.create_subprocess_exec(
        *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, env=get_default_environment(),
        limit=MAX_RESPONSE_BYTES, start_new_session=True,
    )
    incoming, read = anyio.create_memory_object_stream[SessionMessage | Exception](0)
    write, outgoing = anyio.create_memory_object_stream[SessionMessage](0)

    async def receive():
        remaining = MAX_RESPONSE_BYTES
        async with incoming:
            while True:
                line = await process.stdout.readline()
                if not line:
                    return
                remaining -= len(line)
                if remaining < 0 or not line.endswith(b"\n"):
                    raise ValueError("external MCP response budget exceeded")
                message = types.jsonrpc_message_adapter.validate_json(line, by_name=False)
                await incoming.send(SessionMessage(message))

    async def send():
        async with outgoing:
            async for message in outgoing:
                line = message.message.model_dump_json(by_alias=True, exclude_unset=True)
                process.stdin.write(line.encode() + b"\n")
                await process.stdin.drain()

    try:
        async with anyio.create_task_group() as tasks:
            tasks.start_soon(receive)
            tasks.start_soon(send)
            async with read, write:
                try:
                    yield read, write
                finally:
                    tasks.cancel_scope.cancel()
    finally:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.stdin.close()
        # Drain buffered stdout so asyncio can reap a killed writer even at its pipe limit.
        with anyio.move_on_after(0.25, shield=True):
            while await process.stdout.read(MAX_RESPONSE_BYTES):
                pass
            await process.wait()


class _ToolPage(types.PaginatedResult):
    # Keep the full wire definition, including extension fields.
    tools: list[dict]


class ExternalMCPError(Exception):
    def __init__(self, reason: ReasonCode):
        self.reason = reason
        super().__init__(reason.value)


class ExternalMCPConnector:
    _slots = BoundedSemaphore(2)

    def execute(self, tool: ExternalTool, args: dict, deadline: float) -> dict:
        if not self._slots.acquire(timeout=max(0, deadline - time.monotonic())):
            raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED)
        try:
            return asyncio.run(self._execute(tool, args, deadline))
        finally:
            self._slots.release()

    async def _execute(self, tool: ExternalTool, args: dict, deadline: float) -> dict:
        try:
            async with asyncio.timeout(deadline - time.monotonic()):
                try:
                    # Recheck the hashes stored at load. An absolute argument that
                    # becomes a file after registration stays outside that set.
                    unchanged = (_file_hash(tool.command[0]) == tool.executable_hash
                                 and all(_file_hash(path) == digest
                                         for path, digest in tool.argument_hashes.items()))
                    extra = [str(_abspath(path)) for path in _extra_code_files(tool.command)]
                except (OSError, ValueError):
                    raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_DEFINITION_CHANGED) from None
                if not unchanged or any(path not in tool.argument_hashes for path in extra):
                    raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_DEFINITION_CHANGED)
                check_deadline(deadline)
                async with _bounded_stdio(tool.command) as streams:
                    async with ClientSession(*streams) as session:
                        await session.initialize()
                        await self._check_definition(session, tool, args)
                        result = await session.send_request(
                            types.CallToolRequest(params=types.CallToolRequestParams(
                                name=tool.upstream_name, arguments=args)),
                            types.CallToolResult,
                        )
                        if result.is_error:
                            raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED)
                        return result.model_dump(mode="json", by_alias=True, exclude_unset=True)
        except Exception as exc:
            while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
                exc = exc.exceptions[0]
            if isinstance(exc, ExternalMCPError):
                raise exc from None
            raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED) from None

    @staticmethod
    async def _check_definition(session: ClientSession, tool: ExternalTool, args: dict) -> None:
        matches = []
        cursor = None
        for _ in range(32):
            params = types.PaginatedRequestParams(cursor=cursor) if cursor else None
            page = await session.send_request(types.ListToolsRequest(params=params), _ToolPage)
            matches.extend(item for item in page.tools if item.get("name") == tool.upstream_name)
            cursor = page.next_cursor
            if not cursor:
                break
        hashes = {"executable_hash": tool.executable_hash}
        if tool.argument_hashes:
            hashes["argument_hashes"] = dict(tool.argument_hashes)
        if (cursor or len(matches) != 1
                or _definition_hash(matches[0], tool.command, hashes) != tool.definition_hash):
            raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_DEFINITION_CHANGED)
        schema = types.Tool.model_validate(matches[0]).input_schema
        if not Draft202012Validator(schema, registry=Registry()).is_valid(args):
            raise ExternalMCPError(ReasonCode.SCHEMA_VIOLATION)


def check_deadline(deadline: float) -> None:
    if time.monotonic() >= deadline:
        raise ExternalMCPError(ReasonCode.EXTERNAL_MCP_FAILED)
