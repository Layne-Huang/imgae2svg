#!/usr/bin/env python3
"""Crop named image regions and emit PNG files plus a base64 manifest."""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path

from PIL import Image


REGION_RE = re.compile(
    r"^(?P<name>[A-Za-z0-9_.-]+):(?P<x>-?\d+(?:\.\d+)?),(?P<y>-?\d+(?:\.\d+)?),(?P<w>\d+(?:\.\d+)?),(?P<h>\d+(?:\.\d+)?)$"
)


def parse_region(value: str) -> tuple[str, int, int, int, int]:
    match = REGION_RE.match(value)
    if not match:
        raise argparse.ArgumentTypeError(
            f"Invalid region {value!r}; expected name:x,y,w,h, for example icon-cell:10,20,80,80"
        )
    name = match.group("name")
    x = round(float(match.group("x")))
    y = round(float(match.group("y")))
    w = round(float(match.group("w")))
    h = round(float(match.group("h")))
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError(f"Region {name!r} must have positive width and height")
    return name, x, y, w, h


def clamp_box(x: int, y: int, w: int, h: int, width: int, height: int) -> tuple[int, int, int, int]:
    left = max(0, x)
    top = max(0, y)
    right = min(width, x + w)
    bottom = min(height, y + h)
    if right <= left or bottom <= top:
        raise ValueError(f"Crop box is outside image bounds: {(x, y, w, h)} for image {(width, height)}")
    return left, top, right, bottom


def main() -> int:
    parser = argparse.ArgumentParser(description="Crop named regions from an image for hybrid editable SVG output.")
    parser.add_argument("--input", required=True, type=Path, help="Source raster image")
    parser.add_argument("--regions", required=True, nargs="+", type=parse_region, help="Regions as name:x,y,w,h")
    parser.add_argument("--out-dir", required=True, type=Path, help="Directory for cropped PNG assets")
    parser.add_argument("--manifest", type=Path, help="Optional JSON manifest path; defaults to out-dir/manifest.json")
    parser.add_argument("--prefix", default="", help="Optional filename prefix for generated crops")
    args = parser.parse_args()

    image = Image.open(args.input).convert("RGBA")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.manifest or (args.out_dir / "manifest.json")

    manifest = []
    for name, x, y, w, h in args.regions:
        box = clamp_box(x, y, w, h, image.width, image.height)
        crop = image.crop(box)
        filename = f"{args.prefix}{name}.png"
        output = args.out_dir / filename
        crop.save(output, format="PNG", optimize=True)
        encoded = base64.b64encode(output.read_bytes()).decode("ascii")
        manifest.append(
            {
                "name": name,
                "file": str(output),
                "relative_file": filename,
                "bbox": [x, y, w, h],
                "clamped_bbox": [box[0], box[1], box[2] - box[0], box[3] - box[1]],
                "width": crop.width,
                "height": crop.height,
                "data_uri": f"data:image/png;base64,{encoded}",
            }
        )

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(manifest_path)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"crop_icons.py: {exc}", file=sys.stderr)
        raise SystemExit(1)
