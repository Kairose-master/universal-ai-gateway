#!/usr/bin/env python3
"""Render a LIVE IR or gateway T2 pending block as owner-facing HTML."""

import argparse
import os
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from gateway.live_summary_view import render_pending_t2, render_plan_summary
from gateway.plan_ir import load_ir
from scripts.owner_approve import _parse_json

_WIDTH, _HEIGHT = 1280, 720
_PNG_IHDR = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def _capture_png(html: str, output: Path) -> None:
    with TemporaryDirectory() as directory:
        page = Path(directory) / "summary.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                os.environ.get("GATEWAY_CHROME", "/usr/bin/google-chrome"),
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                f"--user-data-dir={Path(directory) / 'profile'}",
                f"--window-size={_WIDTH},{_HEIGHT}",
                f"--screenshot={output.resolve()}",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                page.as_uri(),
            ],
            check=True,
            timeout=60,
        )

    with output.open("rb") as png:
        header = png.read(24)
    if len(header) != 24 or not header.startswith(_PNG_IHDR):
        raise ValueError(f"Invalid PNG header in {output}")
    dimensions = struct.unpack(">II", header[16:24])
    if dimensions != (_WIDTH, _HEIGHT):
        raise ValueError(f"Expected {_WIDTH}x{_HEIGHT} PNG, got {dimensions[0]}x{dimensions[1]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("ir", type=Path, nargs="?", help="LIVE IR JSON")
    source.add_argument("--pending", type=Path, help="pending block from a gateway T2 response")
    parser.add_argument("--html", type=Path, required=True)
    parser.add_argument("--png", type=Path)
    args = parser.parse_args()

    if args.pending is not None:
        try:
            html = render_pending_t2(_parse_json(args.pending.read_text("utf-8")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            parser.error(f"invalid T2 pending block: {exc}")
    else:
        html = render_plan_summary(load_ir(args.ir).raw)
    args.html.write_bytes(html.encode("utf-8"))
    if args.png is not None:
        _capture_png(html, args.png)


if __name__ == "__main__":
    main()
