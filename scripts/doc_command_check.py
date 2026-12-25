#!/usr/bin/env python3
"""운영 문서의 저장소 경로와 명령 인터페이스를 검사한다."""

import argparse
from dataclasses import asdict, dataclass
from functools import cache
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CODE = re.compile(
    r"(?m)^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<block>.*?)"
    r"^ {0,3}(?P=fence)[`~]*[ \t]*$|(?P<ticks>`+)(?P<inline>[^`\n]+)(?P=ticks)",
    re.DOTALL,
)
PATH = re.compile(r"(?<![\w./$-])(?:\./)?((?:gateway/scripts|scripts|web|deploy)/[\w./-]*)")
MODULE = re.compile(r"(?:^|\s)-m\s+((?:mesh|deploy|web)(?:\.\w+)+)(?![\w.<])")
OPTION = re.compile(r"(?<![\w/-])--[a-zA-Z][\w-]*")
ENV_NAME = re.compile(
    r"\b(?:(?:BUILDER|GATEWAY|GATE|MESH|GITLEAKS|DEMO)_[A-Z0-9_]+|PYTHON)\b"
)
ASSIGNMENT = re.compile(r"([A-Z][A-Z0-9_]*)=")
DYNAMIC_ENV = re.compile(
    r'os\.environ\[f"([A-Z_]+)\{(\w+)\.upper\(\)\}([A-Z_]+)"\]'
    r'\)\s+for \2 in \(([^)]+)\)'
)
COMMAND_PREFIX = re.compile(
    r"(?:^|\s)(?:\S*/)?(?:python[\d.]*|bash|sh|\$PY)(?:\s+-[BEIsu])*\s+['\"]?$"
)
SUBCOMMANDS = re.compile(r"\{([a-z][\w-]*(?:,[a-z][\w-]*)*)\}")


@dataclass(frozen=True)
class Check:
    document: str
    line: int
    kind: str
    target: str
    ok: bool


def snippets(source):
    for match in CODE.finditer(source):
        group = "block" if match["block"] is not None else "inline"
        line = source.count("\n", 0, match.start(group)) + 1
        for logical_line in re.finditer(r"(?:[^\n]*?\\\n)*[^\n]+", match[group]):
            command = logical_line[0].replace("\\\n", " ")
            offset = match[group].count("\n", 0, logical_line.start())
            yield line + offset, command.split(" #", 1)[0].strip()


def environment_sources(root, names):
    """추적되는 실행 소스에서 이름만 수집한다."""
    if not names:
        return set()
    files = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True,
    ).stdout.decode().split("\0")
    pattern = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(names))) + r")\b")
    found = set()
    for name in files:
        path = root / name
        if (
            "tests" in path.relative_to(root).parts
            or not path.resolve().is_relative_to(root)
            or not path.is_file()
            or path.is_symlink()
        ):
            continue
        if path.suffix in {".py", ".sh", ".yml", ".yaml"} or path.name == "Dockerfile":
            source = path.read_text(encoding="utf-8")
            found.update(pattern.findall(source))
            for prefix, _, suffix, choices in DYNAMIC_ENV.findall(source):
                found.update(
                    f"{prefix}{choice.upper()}{suffix}"
                    for choice in re.findall(r'"([a-z]+)"', choices)
                    if f"{prefix}{choice.upper()}{suffix}" in names
                )
    return found


def check_documents(root, documents):
    @cache
    def help_text(argv):
        # 도움말 프로세스에는 호출자의 환경 변수 값을 전달하지 않는다.
        try:
            result = subprocess.run(
                [*argv, "--help"], cwd=root, env={
                    "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin",
                    "PYTHONPATH": f"{root / 'gateway'}:{root}",
                    "LC_ALL": "C.UTF-8",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    # 값만 채운다. 호출자의 HOME·키·토큰은 넘기지 않는다.
                    "HOME": "/tmp",
                }, stdin=subprocess.DEVNULL, capture_output=True,
                text=True, encoding="utf-8", timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout + result.stderr if result.returncode == 0 else None

    checks = []
    env_references = []
    for document in documents:
        source = (root / document).read_text(encoding="utf-8")
        for line, command in snippets(source):
            def record(kind, target, ok):
                checks.append(Check(str(document), line, kind, target, ok))

            names = set(ENV_NAME.findall(command))
            try:
                words = shlex.split(command)
            except ValueError:
                words = []
            for index, word in enumerate(words):
                assignment = ASSIGNMENT.match(word)
                if assignment and (
                    index < len(words) - 1 or words[index - 1:index] in (["export"], ["-e"])
                ):
                    names.add(assignment[1])
            env_references.extend((str(document), line, name) for name in names)

            argv = None
            arguments = ""
            for match in PATH.finditer(command):
                name = match[1].rstrip(".")
                path = root / name
                exists = path.resolve().is_relative_to(root) and path.exists()
                record("경로", name, exists)
                if argv is None and exists and path.is_file() and (
                    COMMAND_PREFIX.search(command[:match.start()]) or match.start() == 0
                ):
                    interpreter = {".py": sys.executable, ".sh": "/bin/bash"}.get(path.suffix)
                    if interpreter:
                        argv = (interpreter, name)
                        arguments = command[match.end():]

            if (
                argv is None
                and (module := MODULE.search(command))
                and COMMAND_PREFIX.search(command[:module.start() + 1])
            ):
                argv = (sys.executable, "-m", module[1])
                arguments = command[module.end():]

            options = set(OPTION.findall(arguments))
            if not argv or not options:
                continue
            target = " ".join(argv[1:])
            output = help_text(argv)
            if output is None:
                record("도움말", target, False)
                continue
            supported = set(OPTION.findall(output))
            for group in SUBCOMMANDS.findall(output):
                choices = group.split(",")
                selected = next((word for word in arguments.split() if word in choices), None)
                if selected:
                    sub_help = help_text((*argv, selected))
                    if sub_help is None:
                        record("도움말", f"{target} {selected}", False)
                    else:
                        supported.update(OPTION.findall(sub_help))
                    break
            for option in sorted(options):
                record("옵션", f"{target} {option}", option in supported)

    known = environment_sources(root, {name for _, _, name in env_references})
    checks.extend(Check(doc, line, "환경 변수", name, name in known)
                  for doc, line, name in env_references)
    return sorted(set(checks), key=lambda row: (row.document, row.line, row.kind, row.target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("documents", nargs="*", type=Path, help="검사할 문서")
    parser.add_argument("--root", type=Path, default=ROOT, help="저장소 루트")
    parser.add_argument("--json", action="store_true", help="JSON 배열로 출력한다")
    args = parser.parse_args()
    root = args.root.resolve()
    documents = args.documents or [
        Path("README.md"), Path("mesh/README.md"),
        *(path.relative_to(root) for path in sorted((root / "deploy").glob("*.md"))),
        Path("handoff/builder-open-guide.md"),
    ]
    rows = check_documents(root, documents)
    if args.json:
        print(json.dumps([asdict(row) for row in rows], ensure_ascii=False, indent=2))
    else:
        print("| 문서 | 줄 | 항목 | 대상 | 판정 |")
        print("| --- | --- | --- | --- | --- |")
        for row in rows:
            print(f"| {row.document} | {row.line} | {row.kind} | {row.target} | "
                  f"{'통과' if row.ok else '실패'} |")
    return int(any(not row.ok for row in rows))


if __name__ == "__main__":
    sys.exit(main())
