"""Git 추적 트리로 빌더 이미지의 준비 상태를 점검한다.

빌드 컨텍스트는 저장소 루트 또는 deploy 디렉터리다.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import sysconfig
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

CHECK_NAMES = (
    "tracked-tree",
    "dockerignore",
    "copy-sources",
    "user-nonroot",
    "expose-port",
    "requirements-pin",
    "import-builder-app",
    "healthz-get",
    "healthz-head",
    "readonly-root",
)
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.+!-]*)$")
HASH = re.compile(r"--hash=sha256:[0-9a-fA-F]{64}")
ACTORS = ("orchestrator", "owner-A", "owner-B", "owner-C")
START_TIMEOUT_SECONDS = 90
IMPORT_TIMEOUT_SECONDS = 30


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="builder_git_build_check.py",
        usage="%(prog)s [--json] [--context {root,deploy}]",
        description="Git 소스 빌드가 보는 트리에서 빌더 이미지 준비를 점검한다.",
    )
    parser.add_argument("--json", action="store_true", help="JSON으로 출력한다.")
    parser.add_argument(
        "--context",
        choices=("root", "deploy"),
        default="root",
        help="빌드 컨텍스트. root는 저장소 루트, deploy는 Dockerfile이 있는 폴더.",
    )
    return parser


def _compile_pattern(pattern: str) -> re.Pattern[str]:
    """`*`, `**`, `?`를 경로 규칙으로 컴파일한다. 슬래시가 없으면 어느 디렉터리에서나 맞는다."""
    anywhere = "/" not in pattern
    body: list[str] = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            body.append("(?:[^/]*/)*")
            index += 3
            continue
        if pattern.startswith("**", index):
            body.append(".*")
            index += 2
            continue
        char = pattern[index]
        if char == "*":
            body.append("[^/]*")
        elif char == "?":
            body.append("[^/]")
        else:
            body.append(re.escape(char))
        index += 1
    expression = "".join(body)
    if anywhere:
        expression = "(?:.*/)?" + expression
    return re.compile(f"^{expression}$")


def _ignore_rules(text: str) -> list[tuple[bool, bool, re.Pattern[str]]]:
    rules = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        if negate:
            line = line[1:].strip()
        if not line:
            continue
        directory_only = line.endswith("/")
        line = line.strip("/")
        if not line:
            continue
        rules.append((negate, directory_only, _compile_pattern(line)))
    return rules


def _rule_includes(path: str, is_dir: bool, rules: list[tuple[bool, bool, re.Pattern[str]]]) -> bool:
    included = True
    for negate, directory_only, pattern in rules:
        if directory_only and not is_dir:
            continue
        if pattern.fullmatch(path):
            included = negate
    return included


def _included(path: str, is_dir: bool, rules: list[tuple[bool, bool, re.Pattern[str]]]) -> bool:
    # 포함 여부는 경로의 각 부모부터 판정한다.
    parts = path.split("/")
    acc: list[str] = []
    for index, part in enumerate(parts):
        acc.append(part)
        sub_is_dir = True if index < len(parts) - 1 else is_dir
        if not _rule_includes("/".join(acc), sub_is_dir, rules):
            return False
    return True


def _git(repo: Path, args: list[str]) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True,
    )


def _repo_root() -> Path | None:
    result = _git(Path.cwd(), ["rev-parse", "--show-toplevel"])
    if result.returncode != 0:
        return None
    text = result.stdout.decode().strip()
    if not text:
        return None
    return Path(text)


def _copy_tracked(repo: Path, tree: Path) -> bool:
    listed = _git(repo, ["ls-files", "-z"])
    if listed.returncode != 0:
        return False
    copied = 0
    for raw in listed.stdout.split(b"\0"):
        if not raw:
            continue
        relative = os.fsdecode(raw)
        source = repo / relative
        if not source.is_file():
            continue
        target = tree / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
        copied += 1
    return copied > 0


def _apply_ignore(context: Path, rules: list[tuple[bool, bool, re.Pattern[str]]]) -> None:
    files = [path for path in context.rglob("*") if path.is_file()]
    for path in files:
        relative = path.relative_to(context).as_posix()
        if not _included(relative, False, rules):
            path.unlink()
    directories = sorted(
        (path for path in context.rglob("*") if path.is_dir()),
        key=lambda path: len(path.parts),
        reverse=True,
    )
    for path in directories:
        relative = path.relative_to(context).as_posix()
        if _included(relative, True, rules):
            continue
        try:
            path.rmdir()
        except OSError:
            continue


def _logical_lines(text: str) -> list[str]:
    lines: list[str] = []
    buffer = ""
    continued = False
    for raw in text.splitlines():
        if not continued and raw.lstrip().startswith("#"):
            continue
        piece = raw.rstrip()
        if piece.endswith("\\"):
            buffer += piece[:-1] + " "
            continued = True
            continue
        buffer += piece
        lines.append(buffer.strip())
        buffer = ""
        continued = False
    if buffer.strip():
        lines.append(buffer.strip())
    return lines


def _instructions(text: str) -> list[tuple[str, str]]:
    found = []
    for line in _logical_lines(text):
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        found.append((parts[0].upper(), parts[1] if len(parts) > 1 else ""))
    return found


def _copy_steps(text: str) -> list[tuple[list[str], str]] | None:
    steps = []
    for command, body in _instructions(text):
        if command != "COPY":
            continue
        try:
            if body.lstrip().startswith("["):
                items = json.loads(body)
                if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
                    return None
            else:
                items = [item for item in shlex.split(body, posix=True) if not item.startswith("--")]
        except (json.JSONDecodeError, ValueError):
            return None
        if len(items) < 2:
            return None
        steps.append((items[:-1], items[-1]))
    return steps


def _user_non_root(text: str) -> bool:
    user = ""
    for command, body in _instructions(text):
        if command == "USER":
            user = body.split()[0] if body.split() else ""
    name = user.split(":", 1)[0]
    return bool(name) and name not in {"root", "0"}


def _builder_port(text: str) -> int | None:
    port = None
    for command, body in _instructions(text):
        if command != "ENV":
            continue
        try:
            parts = shlex.split(body, posix=True)
        except ValueError:
            return None
        if len(parts) == 2 and "=" not in parts[0]:
            pairs = [(parts[0], parts[1])]
        else:
            pairs = []
            for part in parts:
                if "=" not in part:
                    continue
                key, value = part.split("=", 1)
                pairs.append((key, value))
        for key, value in pairs:
            if key == "BUILDER_PORT":
                port = value
    if port is None:
        port = "8765"
    if port.isascii() and port.isdecimal() and 1 <= int(port) <= 65535:
        return int(port)
    return None


def _expose_matches(text: str, port: int | None) -> bool:
    if port is None:
        return False
    exposed: list[int] = []
    for command, body in _instructions(text):
        if command != "EXPOSE":
            continue
        for token in body.split():
            number = token.split("/", 1)[0]
            if not (number.isascii() and number.isdecimal()):
                return False
            exposed.append(int(number))
    return exposed == [port]


def _pins_locked(text: str | None, *, require_hashes: bool) -> bool:
    if text is None:
        return False
    pins = 0
    for line in _logical_lines(text):
        if not line:
            continue
        pin, *hashes = line.split()
        if not PIN.fullmatch(pin) or (require_hashes and not hashes):
            return False
        if any(not HASH.fullmatch(value) for value in hashes):
            return False
        pins += 1
    return pins > 0


def _site_paths() -> list[str]:
    return [
        path for path in (sysconfig.get_path("purelib"), sysconfig.get_path("platlib")) if path
    ]


def _base_env(pythonpath: list[str]) -> dict[str, str]:
    return {
        "PATH": os.defpath,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "PYTHONPATH": os.pathsep.join(pythonpath),
    }


def _stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=10)


def _run_finished(command: list[str], cwd: Path, env: dict[str, str], timeout: float) -> bool:
    process = subprocess.Popen(
        command,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        return process.wait(timeout=timeout) == 0
    except subprocess.TimeoutExpired:
        _stop(process)
        return False


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _status(port: int, method: str) -> int | None:
    opener = build_opener(ProxyHandler({}))
    request = Request(f"http://127.0.0.1:{port}/healthz", method=method)
    try:
        with opener.open(request, timeout=2) as response:
            return int(response.status)
    except HTTPError as error:
        code = int(error.code)
        error.close()
        return code
    except (URLError, TimeoutError, OSError):
        return None


def _wait_status(port: int, process: subprocess.Popen[bytes], method: str) -> int | None:
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while True:
        if process.poll() is not None:
            return None
        status = _status(port, method)
        if status is not None:
            return status
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.05)


def _start_server(context: Path, sqlite_path: Path) -> tuple[subprocess.Popen[bytes] | None, int]:
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    port = _free_port()
    env = _base_env([str(context), *_site_paths()])
    env.update({
        "DEMO_MODE": "1",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": json.dumps({actor: secrets.token_urlsafe(32) for actor in ACTORS}),
        "GATEWAY_SQLITE_PATH": str(sqlite_path),
        "TMPDIR": str(sqlite_path.parent),
        "BUILDER_PORT": str(port),
        "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
    })
    process = subprocess.Popen(
        [sys.executable, "-B", "-S", "-m", "deploy.builder_app"],
        cwd=context,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return process, port


def _make_writable(root: Path) -> None:
    if not root.exists():
        return
    for directory, _dirnames, filenames in os.walk(root):
        os.chmod(directory, 0o755)
        for name in filenames:
            file_path = Path(directory, name)
            if not file_path.is_symlink():
                os.chmod(file_path, 0o644)


def _make_readonly(root: Path) -> None:
    for directory, _dirnames, filenames in os.walk(root):
        for name in filenames:
            file_path = Path(directory, name)
            if not file_path.is_symlink():
                os.chmod(file_path, 0o444)
    for directory, _dirnames, _filenames in os.walk(root, topdown=False):
        os.chmod(directory, 0o555)


def _write_denied(root: Path) -> bool:
    probe = root / ".write-probe"
    try:
        probe.write_text("x", encoding="ascii")
    except OSError:
        return True
    try:
        probe.unlink()
    except OSError:
        return False
    return False


def _stage_image(context: Path, image: Path, steps: list[tuple[list[str], str]]) -> None:
    workdir = Path("/app")
    for sources, destination in steps:
        relative = (workdir / destination).relative_to(workdir)
        if ".." in relative.parts:
            raise ValueError("COPY 대상이 작업 디렉터리 밖이다.")
        target = image / relative
        directory_target = destination.endswith(("/", "/.")) or destination == "."
        for name in sources:
            source = context / name
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True, symlinks=True)
            else:
                output = target / source.name if directory_target or target.is_dir() else target
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, output, follow_symlinks=False)


def _evaluate(scratch: Path, context_name: str) -> list[dict[str, object]]:
    tree = scratch / "tree"
    tree.mkdir()
    repo = _repo_root()
    tracked_ok = repo is not None and _copy_tracked(repo, tree)
    if context_name == "root":
        context = tree
        dockerfile_path = tree / "deploy" / "Dockerfile"
        ignore_path = tree / "deploy" / "Dockerfile.dockerignore"
    else:
        context = tree / "deploy"
        dockerfile_path = context / "Dockerfile"
        ignore_path = context / "Dockerfile.dockerignore"
    lock_path = tree / "deploy" / "requirements.lock"
    dockerfile_text = dockerfile_path.read_text(encoding="utf-8") if dockerfile_path.is_file() else ""
    ignore_text = ignore_path.read_text(encoding="utf-8") if ignore_path.is_file() else None
    lock_text = lock_path.read_text(encoding="utf-8") if lock_path.is_file() else None
    rules = _ignore_rules(ignore_text) if ignore_text is not None else []
    if tracked_ok and context.is_dir() and ignore_text is not None:
        _apply_ignore(context, rules)

    steps = _copy_steps(dockerfile_text) if dockerfile_text else None
    missing = []
    if steps is None:
        missing.append("dockerfile")
    else:
        for sources, _destination in steps:
            for source in sources:
                path = Path(source)
                if path.is_absolute() or ".." in path.parts:
                    missing.append("outside-context")
                elif not (context / path).exists():
                    missing.append(source)
    copy_ok = not missing
    port = _builder_port(dockerfile_text) if dockerfile_text else None

    image = scratch / "app"
    import_ok = False
    if tracked_ok and copy_ok and steps:
        image.mkdir()
        try:
            _stage_image(context, image, steps)
        except (OSError, ValueError):
            copy_ok = False
        if copy_ok and (image / "deploy" / "builder_app.py").is_file():
            import_env = _base_env([str(image), *_site_paths()])
            import_ok = _run_finished(
                [sys.executable, "-B", "-S", "-c", "import deploy.builder_app"],
                image,
                import_env,
                IMPORT_TIMEOUT_SECONDS,
            )

    get_ok = False
    head_ok = False
    process: subprocess.Popen[bytes] | None = None
    if import_ok:
        process, listen = _start_server(image, scratch / "sqlite" / "gateway.sqlite3")
        try:
            get_ok = _wait_status(listen, process, "GET") == 200
            head_ok = get_ok and _wait_status(listen, process, "HEAD") == 200
        finally:
            if process is not None:
                _stop(process)

    readonly_ok = False
    if import_ok:
        _make_readonly(image)
        try:
            if _write_denied(image):
                process, listen = _start_server(image, scratch / "sqlite-ro" / "gateway.sqlite3")
                try:
                    readonly_ok = _wait_status(listen, process, "GET") == 200
                finally:
                    _stop(process)
        finally:
            _make_writable(image)

    return [
        {"name": "tracked-tree", "ok": tracked_ok},
        {"name": "dockerignore", "ok": ignore_text is not None},
        {"name": "copy-sources", "missing": missing, "ok": copy_ok},
        {"name": "user-nonroot", "ok": bool(dockerfile_text) and _user_non_root(dockerfile_text)},
        {"name": "expose-port", "ok": _expose_matches(dockerfile_text, port)},
        {"name": "requirements-pin", "ok": _pins_locked(lock_text, require_hashes="--require-hashes" in dockerfile_text)},
        {"name": "import-builder-app", "ok": import_ok},
        {"name": "healthz-get", "ok": get_ok},
        {"name": "healthz-head", "ok": head_ok},
        {"name": "readonly-root", "ok": readonly_ok},
    ]


def _render(context_name: str, checks: list[dict[str, object]], as_json: bool) -> str:
    ok = all(bool(item["ok"]) for item in checks)
    if as_json:
        payload = {"checks": checks, "context": context_name, "ok": ok}
        return json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n"
    lines = [f"context={context_name}"]
    lines.extend(
        f"{item['name']}={'pass' if item['ok'] else 'fail'}" for item in checks
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if exc.code else 0
    checks: list[dict[str, object]] = [{"name": name, "ok": False} for name in CHECK_NAMES]
    try:
        with tempfile.TemporaryDirectory(prefix="builder-git-build-") as scratch_name:
            scratch = Path(scratch_name)
            try:
                checks = _evaluate(scratch, args.context)
            finally:
                _make_writable(scratch / "tree")
    except Exception:
        checks = [{"name": name, "ok": False} for name in CHECK_NAMES]
    sys.stdout.write(_render(args.context, checks, args.json))
    return 0 if all(bool(item["ok"]) for item in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
