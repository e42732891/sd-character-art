"""Extract named RGBA parts from an illustrated sheet or artist-drawn masks."""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageChops


WINDOWS_RESERVED = {"AUX", "CON", "PRN", "NUL"} | {
    f"{device}{i}" for device in ("COM", "LPT") for i in range(1, 10)
}


def checked_rect(values, size):
    if not isinstance(values, list) or len(values) != 4 or any(type(v) is not int for v in values):
        raise ValueError("rect must be [left, top, width, height] in integer pixels")
    x, y, w, h = values
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > size[0] or y + h > size[1]:
        raise ValueError(f"rect outside sheet {size}: {values}")
    return x, y, x + w, y + h


def apply_mask(part, mask_file):
    with Image.open(mask_file) as mask:
        if mask.size != part.size:
            raise ValueError(f"{mask_file}: mask size must match the crop before resizing")
        if mask.mode in ("L", "1"):
            coverage = mask.convert("L")
        elif "A" in mask.getbands():
            coverage = mask.getchannel("A")
        else:
            raise ValueError(f"{mask_file}: use a grayscale mask or an alpha channel")
        part.putalpha(ImageChops.multiply(part.getchannel("A"), coverage))


def extract(plan_path, output):
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    entries = plan["parts"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("parts must contain at least one entry")
    if output.exists() or output.is_symlink():
        raise ValueError(f"choose a new output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    source = plan_path.parent / plan["source"]
    with Image.open(source) as opened:
        image = opened.convert("RGBA")
    names = set()
    stage = output.parent / (".sd-parts-" + uuid4().hex)
    stage.mkdir()
    try:
        for entry in entries:
            name = entry["id"]
            if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
                raise ValueError("part id must start with a lowercase letter and use a-z, 0-9, - or _")
            if name in names or name.upper() in WINDOWS_RESERVED:
                raise ValueError(f"duplicate or reserved part id: {name}")
            names.add(name)
            box = checked_rect(entry["rect"], image.size)
            part = image.crop(box)
            if "mask" in entry:
                apply_mask(part, plan_path.parent / entry["mask"])
            noise = entry.get("clear_alpha_at_most", 0)
            if type(noise) is not int or not 0 <= noise < 255:
                raise ValueError(f"{name}: clear_alpha_at_most must be 0..254")
            if noise:
                part.putalpha(part.getchannel("A").point(lambda a: 0 if a <= noise else a))
            if "width" in entry:
                width = entry["width"]
                if type(width) is not int or width < 1:
                    raise ValueError(f"{name}: width must be a positive integer")
                height = max(1, round(part.height * width / part.width))
                part = part.resize((width, height), Image.Resampling.LANCZOS)
            low, high = part.getchannel("A").getextrema()
            if low != 0 or high == 0:
                raise ValueError(f"{name}: need both transparent background and visible pixels; check crop/mask")
            part.save(stage / f"{name}.png")
        if output.exists() or output.is_symlink():
            raise ValueError(f"output already exists: {output}")
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON file with source and parts")
    parser.add_argument("output", type=Path, help="new directory for the PNGs")
    args = parser.parse_args()
    try:
        extract(args.plan, args.output)
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(f"extract_parts: {error}")
    print(f"Parts saved to {args.output}")


if __name__ == "__main__":
    main()
