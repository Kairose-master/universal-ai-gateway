"""빌더 이미지의 복사 파일로 광장 HTTP 흐름을 점검한다."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import sysconfig
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
PLAZA_MODULES = ("web.harness.api", "mesh.harness_plaza", "mesh.harness_audit",
                 "sdk.assistant_adapters.plaza_attach")
ATTACHMENTS = (("owner-A", "openai"), ("owner-B", "anthropic"), ("owner-C", "mcp"))


def _ignore_rules(path):
    rules = []
    for line in path.read_text(encoding="utf-8").splitlines():
        pattern = line.strip()
        if not pattern or pattern.startswith("#"):
            continue
        include = pattern.startswith("!")
        pattern = pattern.removeprefix("!").strip("/")
        # Docker의 일반 별표는 경로 구분자를 넘지 않는다.
        parts = re.split(r"(\*\*/|\*\*|\*|\?)", pattern)
        wildcards = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
        regex = "".join(wildcards.get(part, re.escape(part)) for part in parts)
        rules.append((re.compile(regex), include))
    return rules


def copy_image(image: Path) -> int:
    from deploy.tests import test_dockerfile_copy_imports as layout

    rules = _ignore_rules(ROOT / "deploy/Dockerfile.dockerignore")

    def included(source):
        relative = Path(source).relative_to(ROOT)
        candidates = (relative, *relative.parents)
        allowed = True
        for pattern, include in rules:
            if any(pattern.fullmatch(path.as_posix()) for path in candidates):
                allowed = include
        return allowed

    def copy_file(source, target):
        if included(source):
            shutil.copy2(source, target, follow_symlinks=False)

    def ignored_files(directory, names):
        files = (Path(directory) / name for name in names)
        return [
            path.name for path in files
            if (path.is_symlink() or not path.is_dir()) and not included(path)
        ]

    def copy_directory(source, target, **kwargs):
        # 제외 디렉터리 안에도 뒤의 재포함 규칙이 적용될 수 있다.
        shutil.copytree(source, target, ignore=ignored_files, symlinks=True, **kwargs)

    copier = SimpleNamespace(copy2=copy_file, copytree=copy_directory)
    with patch.object(layout, "shutil", copier):
        layout._copy_image_files(image)
    return sum(path.is_file() for path in image.rglob("*"))


def _http_steps(base, process):
    opener = build_opener(ProxyHandler({}))
    steps = []

    def request(name, path, check, *, payload=None, ready=False):
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        data = json.dumps(payload).encode() if payload is not None else None
        deadline = time.monotonic() + 30
        status, body, value = None, b"", None
        while True:
            try:
                with opener.open(Request(base + path, data=data, headers=headers), timeout=35) as response:
                    status, body = response.status, response.read()
                    if response.headers.get_content_type() == "application/json":
                        value = json.loads(body)
                break
            except HTTPError as error:
                status = error.code
                error.close()
                break
            except (OSError, URLError):
                if not ready or process.poll() is not None or time.monotonic() >= deadline:
                    break
                time.sleep(0.05)
            except ValueError:
                break
        passed = status == 200 and check(body, value)
        steps.append({"step": name, "status": status, "result": "PASS" if passed else "FAIL"})
        return value if passed else {}

    request("healthz", "/healthz", lambda _, v: v == {"ok": True, "mode": "demo-fixed"}, ready=True)
    request("plaza", "/plaza/", lambda body, _: b'id="harness"' in body)
    request("plaza-css", "/plaza/static/harness.css", lambda body, _: bool(body))
    request("plaza-js", "/plaza/static/harness.js", lambda body, _: bool(body))
    request("state", "/plaza/api/state",
            lambda _, v: isinstance(v, dict) and v.get("seed") == 42
            and v.get("done") is False and v.get("attached") == {}
            and v.get("owners") == [owner for owner, _ in ATTACHMENTS])
    for owner, adapter in ATTACHMENTS:
        request(f"attach-{owner}", "/plaza/api/attach",
                lambda _, v: isinstance(v, dict) and v.get("owner") == owner
                and v.get("adapter") == adapter
                and bool(re.fullmatch(r"[0-9a-f]{64}", str(v.get("attach_hash")))),
                payload={"owner": owner, "adapter": adapter})
    advanced = request("advance", "/plaza/api/advance",
                       lambda _, v: isinstance(v, dict) and v.get("ok") is True
                       and v.get("status") == "waiting_confirm" and bool(v.get("steps")),
                       payload={})
    waiting = next((step["confirm_by"] for step in advanced.get("state", {}).get("steps", [])
                    if step.get("status") == "waiting_confirm"), ATTACHMENTS[0][0])
    request("confirm", "/plaza/api/confirm",
            lambda _, v: isinstance(v, dict) and v.get("ok") is True and bool(v.get("steps")),
            payload={"owner": waiting})
    audit = request("audit", "/plaza/api/audit",
                    lambda _, v: isinstance(v, dict) and v.get("summary", {}).get("ok") is True
                    and bool(v["summary"].get("nodes")) and bool(v.get("rows"))
                    and v["summary"].get("rows") == len(v["rows"]))
    return steps, audit.get("summary", {}).get("nodes", {})


def _run_builder(image, scratch):
    from deploy.local_support import write_token_table

    token_path = scratch / "tokens.json"
    write_token_table(token_path)
    paths = dict.fromkeys(sysconfig.get_path(key) for key in ("purelib", "platlib"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {
        "PATH": os.defpath,
        "DEMO_MODE": "1",
        "BUILDER_SURFACE": "demo",
        "BUILDER_PORT": str(port),
        "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": str(token_path),
        "GATEWAY_SQLITE_PATH": str(scratch / "gateway.sqlite3"),
        "PYTHONPATH": os.pathsep.join((str(image), *paths)),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
    }
    with (scratch / "builder.log").open("w+b") as log:
        with subprocess.Popen([sys.executable, "-B", "-S", "-m", "deploy.builder_app"],
                              cwd=image, env=env, stdout=log, stderr=subprocess.STDOUT) as process:
            try:
                steps, roots = _http_steps(f"http://127.0.0.1:{port}", process)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        log.seek(0)
        missing = set(re.findall(rb"ModuleNotFoundError: No module named '([\w.]+)'", log.read()))
    names = {name.decode("ascii") for name in missing}
    # 빌더는 광장 API 모듈 누락을 HTTP 404로 처리한다.
    for name in PLAZA_MODULES:
        if not (image / name.replace(".", "/")).with_suffix(".py").is_file():
            names.add(name)
    return steps, roots, sorted(names)


def run_smoke():
    sys.path.insert(0, str(ROOT))
    try:
        with tempfile.TemporaryDirectory(prefix="image-tree-smoke-") as directory:
            scratch = Path(directory)
            image = scratch / "app"
            image.mkdir()
            count = copy_image(image)
            steps, roots, missing = _run_builder(image, scratch)
    finally:
        sys.path.pop(0)
    return {
        "ok": not missing and all(step["result"] == "PASS" for step in steps),
        "file_count": count,
        "steps": steps,
        "audit_roots": roots,
        "missing_modules": missing,
    }


class UsageFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


def main(argv=None, *, run=run_smoke):
    parser = argparse.ArgumentParser(usage="%(prog)s [--json]", formatter_class=UsageFormatter)
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력한다.")
    args = parser.parse_args(argv)
    result = run()
    if args.json:
        print(json.dumps(result, sort_keys=True, ensure_ascii=False))
    else:
        print("| 단계 | 판정 | HTTP |")
        print("| --- | --- | --- |")
        for step in result["steps"]:
            print(f"| {step['step']} | {step['result']} | {step['status'] or '-'} |")
        print(f"복사 파일 수 {result['file_count']}")
        if result["missing_modules"]:
            print("누락 모듈 " + ", ".join(result["missing_modules"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
