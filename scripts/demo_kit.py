#!/usr/bin/env python3
"""하네스·광장 녹화 자료의 목록과 인계 조건을 점검한다."""

import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import sys

if __package__:
    from .ui_compare import read_pairs
else:
    from ui_compare import read_pairs


ROOT = Path(__file__).resolve().parents[1]
COMPARE = Path("media/ui-compare")
VIDEOS = COMPARE / "plaza-game-demo"
SCRIPT = Path("media/harness-plaza/script-v4.md")
HANDOFF = Path("handoff/ht-demo-video-kit.md")
LATEST_REPLAY = "plaza-record-replay-19.mp4"
SCENES = list(range(1, 18))
STEPS = 19


def asset(root, relative):
    path = root / relative
    if path.resolve() != path or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"파일이 없거나 비었거나 연결 경로다. {relative}")
    return path


def markdown(root, relative):
    return asset(root, relative).read_text(encoding="utf-8")


def media_files(root, directory, pattern):
    return sorted(path.relative_to(root) for path in (root / directory).glob(pattern))


def list_media(root):
    paths = media_files(root, COMPARE, "*.png") + media_files(root, VIDEOS, "*.mp4")
    if not paths:
        raise ValueError("비교 PNG와 녹화 MP4가 없다.")
    rows = []
    for relative in paths:
        path = asset(root, relative)
        stat = path.stat()
        timestamp = datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(
            timespec="microseconds"
        )
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        rows.append(f"| {relative} | {stat.st_size} | {timestamp} | {digest} |")
    print("| 경로 | 바이트 | 수정 시각 (UTC) | sha256 |")
    print("| --- | ---: | --- | --- |")
    print(*rows, sep="\n")


def numbered_rows(text):
    return [
        (int(number), cells)
        for number, cells in re.findall(r"^\|\s*(\d{2})\s*\|(.+)$", text, re.M)
    ]


def check_comparisons(root):
    pairs = read_pairs(asset(root, COMPARE / "pairs.json"))
    readme = markdown(root, COMPARE / "README.md")
    expected = []
    pngs = []
    for pair in pairs:
        link = f"예정 (`{pair.screen}`)"
        if not pair.planned:
            pngs.append(COMPARE / pair.filename)
            link = f"[{pair.filename}]({pair.filename})"
            for source in (pair.reference, pair.screen):
                relative = Path(source)
                refs = Path("handoff/ux-refs")
                if relative.suffix.lower() != ".png" or relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"비교 원본 PNG 경로가 올바르지 않다. {pair.number:02d}")
                base = root
                if relative.is_relative_to(refs) and not (root / relative).exists():
                    base = root.parent
                asset(base, relative)
        cells = (pair.title, pair.source, link, pair.note)
        cells = [cell.replace("|", r"\|").replace("\r", " ").replace("\n", " ") for cell in cells]
        expected.append((pair.number, " " + " | ".join(cells) + " |"))
    if not pngs or numbered_rows(readme) != expected:
        raise ValueError("pairs.json과 비교 README의 목록이 다르다.")
    for path in pngs:
        asset(root, path)
    if media_files(root, COMPARE, "*.png") != sorted(pngs):
        raise ValueError("비교 PNG 목록이 pairs.json과 다르다.")


def check_recording(root):
    video_readme = markdown(root, VIDEOS / "README.md")
    videos = re.findall(r"^\|\s*([\w-]+\.mp4)\s*\|", video_readme, re.M)
    if LATEST_REPLAY not in videos:
        raise ValueError("전체 재현 MP4가 녹화 README 목록에 없다.")
    for name in videos:
        asset(root, VIDEOS / name)
    if media_files(root, VIDEOS, "*.mp4") != sorted(VIDEOS / name for name in videos):
        raise ValueError("MP4 파일과 녹화 README의 목록이 다르다.")

    script = markdown(root, SCRIPT)
    handoff = markdown(root, HANDOFF)
    scene_table = script.partition("## 장면표\n")[2].partition("\n## ")[0]
    headings = [int(n) for n in re.findall(r"^### (\d{2})\s", script, re.M)]
    if any(numbers != SCENES for numbers in (
        [n for n, _ in numbered_rows(scene_table)],
        headings,
        [n for n, _ in numbered_rows(handoff)],
    )):
        raise ValueError("대본 장면표, 내레이션과 인계 표의 장면 번호가 다르다.")

    count = re.search(r"단계 목록은 (\d+)줄", script)
    catalog = re.search(r"(\d+)부터 (\d+)까지의 단계 이름", script)
    ranges = [re.findall(r"--steps (\d+)-(\d+)\b", doc) for doc in (video_readme, handoff)]
    replay_range = ("1", str(STEPS))
    if (not count or int(count[1]) != STEPS or not catalog or
            catalog.groups() != ("0", str(STEPS)) or
            any(entries != [replay_range] for entries in ranges)):
        raise ValueError("대본과 녹화 명령의 단계 수가 다르다.")

    pending = (
        r"실제 AI 모드는 OmniRoute가 (?:HTTP )?200일 때만",
        r"장면 09[~–-]11은 x402 결정과 M9 2-owner 결정 뒤",
    )
    if any(not re.search(condition, handoff) for condition in pending):
        raise ValueError("인계 문서에 실제 AI 또는 장면 09~11의 미결 조건이 없다.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="자료가 있는 저장소 루트")
    parser.add_argument("command", choices=("list", "check"))
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "list":
            list_media(root)
        else:
            check_comparisons(root)
            check_recording(root)
            print("녹화 자료 점검 통과.")
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, RuntimeError):
        print("녹화 자료를 읽을 수 없다.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
