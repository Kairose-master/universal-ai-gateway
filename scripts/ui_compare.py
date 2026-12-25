#!/usr/bin/env python3
"""레퍼런스와 우리 화면을 한 장에 배치하고 목차를 만든다."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "media/ui-compare"
REFS = Path("handoff/ux-refs")
FONT_PATHS = (
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
    Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
)
PADDING = 24
GAP = 24
HEADER = 112


@dataclass(frozen=True)
class Pair:
    number: int
    title: str
    reference: str
    screen: str
    note: str
    source: str
    planned: bool

    @property
    def filename(self):
        title = unicodedata.normalize("NFC", self.title).lower()
        slug = re.sub(r"[^\w]+", "-", title).strip("-")[:48].rstrip("-")
        return f"{self.number:02d}-{slug or 'comparison'}.png"


def read_pairs(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("비교 쌍은 JSON 배열이어야 한다.")
    pairs = []
    for number, row in enumerate(rows, 1):
        required = ("제목", "레퍼런스", "우리 화면", "메모")
        if not isinstance(row, dict) or any(
            not isinstance(row.get(key), str) for key in required
        ):
            raise ValueError(f"{number:02d}번에 제목, 레퍼런스, 우리 화면, 메모 문자열이 필요하다.")
        if any(not row[key].strip() for key in required[:3]):
            raise ValueError(f"{number:02d}번의 제목과 이미지 경로가 비어 있다.")
        source = row.get("출처", row["레퍼런스"])
        planned = row.get("예정", False)
        if not isinstance(source, str) or not isinstance(planned, bool):
            raise ValueError(f"{number:02d}번의 출처는 문자열, 예정은 불리언이어야 한다.")
        pairs.append(Pair(number, *(row[key] for key in required), source, planned))
    return pairs


def image_path(value):
    path = Path(value)
    local = ROOT / path
    if not path.is_absolute() and path.is_relative_to(REFS) and not local.exists():
        shared = ROOT.parent / path
        if shared.is_file():
            return shared
    return local


def load_fonts(image_font):
    for path in FONT_PATHS:
        if path.is_file():
            index = 1 if path.name == "NotoSansCJK-Regular.ttc" else 0
            return (
                image_font.truetype(str(path), 26, index=index),
                image_font.truetype(str(path), 18, index=index),
            )
    raise ValueError("한글 글꼴이 필요하다. Noto Sans CJK 또는 나눔고딕을 설치한다.")


def compose(pair, target, fonts, pillow):
    image, drawing, image_ops, png = pillow
    title_font, label_font = fonts
    paths = (image_path(pair.reference), image_path(pair.screen))
    images = []
    for path in paths:
        with image.open(path) as original:
            images.append(image_ops.exif_transpose(original).convert("RGBA"))
    height = min(item.height for item in images)
    widths = [max(1, round(item.width * height / item.height)) for item in images]
    labels = [f"{side} · {path.name}" for side, path in zip(("레퍼런스", "우리 화면"), paths)]
    columns = [max(width, int(label_font.getlength(label)) + 2)
               for width, label in zip(widths, labels)]
    canvas = image.new(
        "RGB",
        (max(sum(columns) + GAP, int(title_font.getlength(pair.title)) + 2) + 2 * PADDING,
         HEADER + height + PADDING),
        "#ffffff",
    )
    draw = drawing.Draw(canvas)
    draw.text((PADDING, 24), pair.title, font=title_font, fill="#171717")
    x = PADDING
    for item, width, column, label in zip(images, widths, columns, labels):
        draw.text((x, 73), label, font=label_font, fill="#404040")
        item = item.resize((width, height), image.Resampling.LANCZOS)
        canvas.paste(item, (x, HEADER), item)
        x += column + GAP

    metadata = png.PngInfo()
    metadata.add_itxt("Title", pair.title)
    metadata.add_itxt("Description", " / ".join(labels))
    canvas.save(target, format="PNG", pnginfo=metadata)


def write_index(pairs, out):
    lines = [
        "# UI 비교 이미지", "",
        "각 이미지의 왼쪽은 레퍼런스이고 오른쪽은 우리 화면이다.",
        "예정 항목은 `pairs.json`에 실제 경로를 적고 `예정`을 `false`로 바꾸면 생성된다.",
        "상대 이미지 경로는 저장소 루트 기준이다. 공유 캡처는 작업 사본의 상위 폴더에서도 찾는다.",
        "",
        "| 번호 | 제목 | 레퍼런스 출처 | 파일 | 메모 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for pair in pairs:
        if pair.planned:
            file_link = f"예정 (`{pair.screen}`)"
        else:
            file_link = f"[{pair.filename}]({pair.filename})"
        cells = (f"{pair.number:02d}", pair.title, pair.source, file_link, pair.note)
        lines.append("| " + " | ".join(
            cell.replace("|", r"\|").replace("\r", " ").replace("\n", " ")
            for cell in cells
        ) + " |")
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pairs", type=Path, default=DEFAULT_DIR / "pairs.json",
                        help="비교 쌍 JSON 경로")
    parser.add_argument("--out", type=Path, default=DEFAULT_DIR, help="출력 폴더")
    parser.add_argument("--list", action="store_true", help="비교 쌍 목록 표시")
    parser.add_argument("--check", action="store_true", help="예정 항목을 제외한 이미지 경로 점검")
    args = parser.parse_args(argv)
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin
    except ImportError:
        print("Pillow가 필요하다. Pillow가 설치된 파이썬 환경에서 다시 실행한다.", file=sys.stderr)
        return 3

    try:
        pairs = read_pairs(args.pairs)
        if args.list:
            for pair in pairs:
                status = " (예정)" if pair.planned else ""
                print(f"{pair.number:02d} {pair.title}{status} | {pair.reference} | {pair.screen}")
            if not args.check:
                return 0

        ready = [pair for pair in pairs if not pair.planned]
        missing = [
            f"{pair.number:02d} {pair.title} · {side} · {value}"
            for pair in ready
            for side, value in (("레퍼런스", pair.reference), ("우리 화면", pair.screen))
            if not image_path(value).is_file()
        ]
        if missing:
            print("이미지 경로를 찾을 수 없다.", *missing, sep="\n", file=sys.stderr)
            return 1
        if args.check:
            print(f"경로 확인 {len(ready)}쌍, 예정 {len(pairs) - len(ready)}쌍")
            return 0

        args.out.mkdir(parents=True, exist_ok=True)
        if ready:
            fonts = load_fonts(ImageFont)
            for pair in ready:
                compose(pair, args.out / pair.filename, fonts,
                        (Image, ImageDraw, ImageOps, PngImagePlugin))
        write_index(pairs, args.out)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        print(f"비교 이미지를 처리할 수 없다. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
