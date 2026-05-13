#!/usr/bin/env python3
"""Create a blank editable-SVG scaffold using a source image's dimensions."""

from __future__ import annotations

import argparse
import html
import struct
import sys
from pathlib import Path


def png_size(data: bytes) -> tuple[int, int] | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None


def gif_size(data: bytes) -> tuple[int, int] | None:
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return struct.unpack("<HH", data[6:10])
    return None


def jpeg_size(data: bytes) -> tuple[int, int] | None:
    if not data.startswith(b"\xff\xd8"):
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        i += 2
        if marker in (0xD8, 0xD9):
            continue
        if i + 2 > len(data):
            return None
        length = struct.unpack(">H", data[i : i + 2])[0]
        if length < 2 or i + length > len(data):
            return None
        if 0xC0 <= marker <= 0xC3 or 0xC5 <= marker <= 0xC7 or 0xC9 <= marker <= 0xCB or 0xCD <= marker <= 0xCF:
            if length >= 7:
                height, width = struct.unpack(">HH", data[i + 3 : i + 7])
                return width, height
        i += length
    return None


def image_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    for reader in (png_size, gif_size, jpeg_size):
        size = reader(data)
        if size:
            return size
    raise ValueError(f"Could not determine dimensions for {path}")


def build_svg(width: int, height: int, title: str, background: bool) -> str:
    safe_title = html.escape(title)
    bg = f'  <rect id="background" width="{width}" height="{height}" fill="#ffffff"/>\n' if background else ""
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <title>{safe_title}</title>
  <desc>Editable SVG redraw scaffold. Replace placeholder groups with text and SVG shapes.</desc>
  <defs>
    <style><![CDATA[
      text {{
        font-family: "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", Arial, sans-serif;
        letter-spacing: 0;
      }}
      .label {{ font-size: 24px; font-weight: 600; fill: #111827; }}
      .muted {{ fill: #64748b; }}
    ]]></style>
  </defs>
{bg}  <g id="editable-redraw">
    <text x="{width / 2:.1f}" y="{height / 2:.1f}" class="label muted" text-anchor="middle">Editable SVG scaffold</text>
  </g>
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a blank editable SVG scaffold from an image size.")
    parser.add_argument("input_image", type=Path)
    parser.add_argument("output_svg", type=Path)
    parser.add_argument("--title", default="Editable SVG redraw")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--transparent", action="store_true", help="Do not include a white background rect.")
    args = parser.parse_args()

    if args.width and args.height:
        width, height = args.width, args.height
    else:
        width, height = image_size(args.input_image)

    args.output_svg.write_text(build_svg(width, height, args.title, not args.transparent), encoding="utf-8")
    print(args.output_svg)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"new_svg.py: {exc}", file=sys.stderr)
        raise SystemExit(1)
