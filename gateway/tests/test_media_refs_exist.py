"""LIVE-P517 녹화 문서의 미디어 파일 참조를 검사한다."""

import re
import subprocess
from pathlib import Path, PurePosixPath

_ROOT = Path(__file__).resolve().parents[2]
_FINAL_ORDER = "handoff/memory-split/recording-order-r22-final.md"
_SHOTLIST = "handoff/memory-split/rerecord-shotlist.md"
_EXTERNAL_PREFIX = "/workspace/kakao-gateway/media/"
_CODE_SPAN = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
_FILE_REF = re.compile(r"([\w./-]+\.([\w]+))(?::\d+(?:-\d+)?)?")
_SUFFIXES = {"png", "html", "srt", "vtt"}
_MIN_CHECKED_FILES = 13

KNOWN_MISSING = {
    (_FINAL_ORDER, "media/explainer/tools/scenes_v2.py"): "촬영용 조립 스크립트다.",
    (_SHOTLIST, "media/explainer/tools/scenes_v2.py"): "촬영용 조립 스크립트다.",
    (_FINAL_ORDER, "media/explainer/scenes-v2/term-replay-1.png"): "기존 영상의 장면 07 자료다.",
    (_FINAL_ORDER, "media/explainer/scenes-v2/term-replay-2.png"): "기존 영상의 장면 07 자료다.",
    (_FINAL_ORDER, "media/explainer/scenes-v2/d08-audit.png"): "기존 영상의 장면 07 자료다.",
    (_FINAL_ORDER, "media/explainer/scenes-v2/d10-mesh.png"): "기존 영상의 장면 08 자료다.",
}


def _references():
    documents = sorted((_ROOT / "handoff/memory-split").rglob("*.md"))
    documents.append(_ROOT / "handoff/recording-order-check.md")
    for document in documents:
        location = document.relative_to(_ROOT).as_posix()
        for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
            for span in _CODE_SPAN.findall(line):
                if span.startswith(_EXTERNAL_PREFIX):
                    continue
                match = _FILE_REF.fullmatch(span)
                if match is None:
                    continue
                path, suffix = match.groups()
                if path.startswith("media/"):
                    yield location, number, path
                elif suffix.lower() in _SUFFIXES:
                    if path.startswith("scenes-v2/") or "/" not in path:
                        directory = "media/explainer/"
                        if "/" not in path and suffix.lower() in {"png", "html"}:
                            directory += "scenes-v2/"
                        yield location, number, directory + path


def test_live_p517_media_refs_exist():
    """LIVE-P517 녹화 문서가 참조하는 저장소 미디어 파일을 확인한다."""
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z", "--", "media"], cwd=_ROOT, text=True,
    ).split("\0"))
    checked = set()
    missing = []
    for document, number, path in _references():
        if (document, path) in KNOWN_MISSING and path not in tracked:
            continue
        checked.add(path)
        target = _ROOT / path
        if (
            path not in tracked
            or ".." in PurePosixPath(path).parts
            or not target.resolve().is_relative_to(_ROOT / "media")
            or not target.is_file()
        ):
            missing.append(f"{document}:{number} {path}")

    assert not missing, "미디어 파일 누락\n" + "\n".join(missing)
    assert len(checked) >= _MIN_CHECKED_FILES, (
        f"미디어 파일 검사 수 {len(checked)}개, 하한 {_MIN_CHECKED_FILES}개"
    )
