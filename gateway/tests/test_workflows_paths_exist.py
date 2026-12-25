"""LIVE-P514 워크플로의 저장소 경로와 트리거 필터를 검사한다."""

import glob
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.DOTALL)
_PATH_TOKEN = re.compile(
    r"""(?:^|[\s"'=(])(?:\./)?((?:scripts|gateway|deploy|web|mesh)/[^\s"'();|&<>,]+)"""
)
_DYNAMIC_OR_GLOB = re.compile(r"[$*?\[\]{}]")
_PATHS_KEY = re.compile(r"^( +)paths:\s*(.*)$")
_LIST_ITEM = re.compile(r"""'([^']+)'|"([^"]+)"|([^,\s]+)""")


def _without_comment(line):
    return re.split(r"(?:^|\s)#", line, maxsplit=1)[0].rstrip()


def _path_filters(lines):
    for index, line in enumerate(lines):
        key = _PATHS_KEY.fullmatch(line)
        if not key:
            continue
        indent, value = key.groups()
        if value:
            assert value.startswith("[") and value.endswith("]"), line
            entries = [value[1:-1]]
        else:
            entries = []
            for item in lines[index + 1:]:
                if not item:
                    continue
                item_indent = len(item) - len(item.lstrip())
                if item_indent < len(indent) or not item.lstrip().startswith("- "):
                    break
                entries.append(item.lstrip()[2:])
        assert entries, f"paths 필터가 비어 있다. 줄 {index + 1}"
        for entry in entries:
            for match in _LIST_ITEM.finditer(entry):
                yield index + 1, next(group for group in match.groups() if group is not None)


def test_live_p514_workflow_paths_exist():
    failures = []
    token_count = 0
    filter_count = 0
    for workflow in sorted((_ROOT / ".github/workflows").glob("*.yml")):
        location = workflow.relative_to(_ROOT)
        source = workflow.read_text(encoding="utf-8")
        # 표현식 밖에서 바로 이어지는 경로 부분도 같은 토큰으로 처리한다.
        masked = _EXPRESSION.sub(lambda match: "$" + "\n" * match[0].count("\n"), source)
        lines = [_without_comment(line) for line in masked.splitlines()]
        for number, line in enumerate(lines, 1):
            for token in _PATH_TOKEN.findall(line):
                if _DYNAMIC_OR_GLOB.search(token):
                    continue
                token_count += 1
                if not (_ROOT / token).exists():
                    failures.append(f"{location}:{number}: {token}")
        for number, pattern in _path_filters(lines):
            filter_count += 1
            # 제외 패턴도 실제 파일에 적용되는지 확인한다.
            matches = glob.iglob(pattern.removeprefix("!"), root_dir=_ROOT, recursive=True,
                                 include_hidden=True)
            if not any((_ROOT / match).is_file() for match in matches):
                failures.append(f"{location}:{number}: paths 필터 {pattern}")

    assert not failures, "찾을 수 없는 워크플로 경로\n" + "\n".join(failures)
    assert token_count >= 5, f"경로 토큰 {token_count}개를 검사했다. 최소 5개가 필요하다."
    assert filter_count >= 6, f"paths 필터 {filter_count}개를 검사했다. 최소 6개가 필요하다."
