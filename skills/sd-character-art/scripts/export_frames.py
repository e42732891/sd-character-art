"""Align painted PNG frames and export animation frames, sheets and local previews."""

import argparse
import json
import math
import shutil
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from PIL import Image


def numbers(value, count, field):
    if (not isinstance(value, list) or len(value) != count
            or any(type(number) is not int for number in value)):
        raise ValueError(f"{field} needs {count} integer coordinates")
    return tuple(value)


def entries(value, field):
    if not isinstance(value, list) or not value or not all(isinstance(i, dict) for i in value):
        raise ValueError(f"{field} must be a nonempty array of objects")
    return value


def action_name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("action name must be a nonempty string")
    if (value.endswith((" ", ".")) or any(ord(c) < 32 or c in '<>:"/\\|?*' for c in value)
            or value.split(".")[0].upper() in WINDOWS_RESERVED):
        raise ValueError(f"action name must be a portable filename: {value!r}")
    return value


WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    prefix + suffix for prefix in ("COM", "LPT") for suffix in "123456789¹²³"
}


@lru_cache(maxsize=1)
def read_png(path):
    with Image.open(path) as original:
        if original.format != "PNG" or getattr(original, "is_animated", False):
            raise ValueError(f"{path} must be a single-frame PNG")
        if "A" not in original.getbands() and "transparency" not in original.info:
            raise ValueError(f"{path} has no alpha channel or PNG transparency")
        return original.convert("RGBA")


def align_frame(frame, base, canvas, pivot):
    source = frame.get("source")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source needs a PNG file path")
    sprite = read_png((base / source).resolve())
    if "rect" in frame:
        left, top, width, height = numbers(frame["rect"], 4, "rect")
        if (min(left, top) < 0 or min(width, height) < 1
                or left + width > sprite.width or top + height > sprite.height):
            raise ValueError(f"source rect falls outside {source} ({sprite.size})")
        sprite = sprite.crop((left, top, left + width, top + height))

    if "anchor" in frame:
        anchor = numbers(frame["anchor"], 2, "anchor")
    elif sprite.size == canvas:
        anchor = pivot
    else:
        raise ValueError("supply anchor for a source region whose size differs from canvas")

    alpha = sprite.getchannel("A")
    bounds = alpha.getbbox()
    if bounds is None:
        raise ValueError("empty frame, all pixels are transparent")
    if alpha.getextrema()[0] != 0:
        raise ValueError("source region has no fully transparent pixel; check its background")
    dx, dy = pivot[0] - anchor[0], pivot[1] - anchor[1]
    l, t, r, b = bounds
    if l + dx < 0 or t + dy < 0 or r + dx > canvas[0] or b + dy > canvas[1]:
        raise ValueError("alignment would clip visible pixels; enlarge canvas or correct anchor")
    aligned = Image.new("RGBA", canvas)
    aligned.paste(sprite, (dx, dy))
    return aligned


def make_sheets(root, name, frames, canvas, sheet_limit):
    gutter = 2
    cell_w, cell_h = canvas[0] + 2 * gutter, canvas[1] + 2 * gutter
    max_cols, max_rows = sheet_limit // cell_w, sheet_limit // cell_h
    if min(max_cols, max_rows) < 1:
        raise ValueError("sheet_limit must fit one canvas plus a 2-pixel gutter on every side")
    capacity = max_cols * max_rows
    sheets = []
    for start in range(0, len(frames), capacity):
        page = frames[start:start + capacity]
        count = len(page)
        cols = min(count, max_cols, max(math.ceil(count / max_rows),
                                        math.ceil(math.sqrt(count * cell_h / cell_w))))
        sheet = Image.new("RGBA", (cols * cell_w, math.ceil(count / cols) * cell_h))
        index = len(sheets) + 1
        path = (f"sheets/{name}.png" if index == 1
                else f"sheets/pages/{name}/{index:03d}.png")
        for i, frame in enumerate(page):
            x, y = i % cols * cell_w + gutter, i // cols * cell_h + gutter
            with Image.open(root / frame["file"]) as image:
                sheet.paste(image, (x, y))
            frame.update(sheet=path, rect=[x, y, *canvas])
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(root / path)
        sheets.append(path)
    return sheets


PREVIEW = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>动作预览</title>
<style>body{background:#242832;color:#fff;font:16px system-ui;margin:24px}img{display:block;
max-width:100%;height:auto;background:repeating-conic-gradient(#bec1c4 0 25%,#e5e7e9 0 50%) 0/20px 20px}
img.light{background:#fafafa}img.dark{background:#181a20}
button,select{padding:.4rem .6rem;margin:.5rem .5rem .5rem 0}p{min-height:1.5em}</style>
<h1></h1><img alt="当前动画帧"><button id="play">播放</button><button id="next">下一帧</button><p></p>
<label>底色 <select id="back"><option value="">棋盘</option><option value="light">浅色</option>
<option value="dark">深色</option></select></label>
<label>画布宽度 <select id="size"><option value="">原始</option><option value="128px">128 px</option>
<option value="96px">96 px</option><option value="64px">64 px</option></select></label>
<script>
const action = __ACTION__;
const image = document.querySelector('img'), status = document.querySelector('p');
const play = document.querySelector('#play');
const images = action.frames.map(frame => { const asset = new Image(); asset.src = frame.url; return asset; });
let index = 0, timer = null, finished = false;
document.querySelector('h1').textContent = action.name;
function draw() {
  const frame = action.frames[index];
  image.src = images[index].src;
  status.textContent = (index+1)+' / '+images.length+' · '+frame.duration_ms+' ms'
    +(frame.events.length ? ' · '+frame.events.join(', ') : '');
}
function pause() { clearTimeout(timer); timer = null; play.textContent = '播放'; }
function tick() {
  draw();
  play.textContent = '暂停';
  timer = setTimeout(() => {
    if (index === images.length-1 && !action.loop) { finished = true; pause(); return; }
    index = (index+1) % images.length; tick();
  }, action.frames[index].duration_ms);
}
play.onclick = () => {
  if (timer !== null) { pause(); return; }
  if (finished) { finished = false; index = 0; }
  tick();
};
document.querySelector('#next').onclick = () => {
  pause(); finished = false; index = (index+1) % images.length; draw();
};
document.querySelector('#back').onchange = event => { image.className = event.target.value; };
document.querySelector('#size').onchange = event => { image.style.width = event.target.value; };
tick();
</script></html>
"""


def render_action(action, name, root, base, canvas, pivot, limit):
    loop = action.get("loop")
    if type(loop) is not bool:
        raise ValueError(f"{name}: loop must be true or false")
    (root / "frames" / name).mkdir(parents=True)
    frames = []
    for i, frame in enumerate(entries(action.get("frames"), f"{name}.frames")):
        try:
            duration = frame.get("duration_ms")
            if type(duration) is not int or not 1 <= duration <= 2147483647:
                raise ValueError("duration_ms needs a positive millisecond integer within timer range")
            events = frame.get("events", [])
            if not isinstance(events, list) or not all(isinstance(e, str) and e.strip() for e in events):
                raise ValueError("events must be an array of nonempty event names")
            image = align_frame(frame, base, canvas, pivot)
            path = f"frames/{name}/{i:03d}.png"
            image.save(root / path)
            frames.append(dict(file=path, duration_ms=duration, events=events))
        except (ValueError, OSError) as exc:
            raise ValueError(f"{name} frame {i}: {exc}") from exc
    sheets = make_sheets(root, name, frames, canvas, limit)
    preview = f"previews/{name}.html"
    preview_data = dict(name=name, loop=loop, frames=[
        dict(url="../" + quote(f["file"]), duration_ms=f["duration_ms"], events=f["events"])
        for f in frames
    ])
    data = json.dumps(preview_data, ensure_ascii=True).replace("<", "\\u003c")
    (root / preview).parent.mkdir(exist_ok=True)
    (root / preview).write_text(PREVIEW.replace("__ACTION__", data), encoding="utf-8")
    return dict(name=name, loop=loop, frames=frames, sheets=sheets, preview=preview)


def export(plan_file, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"output already exists: {destination}; choose a new directory")
    plan = json.loads(plan_file.read_text(encoding="utf-8-sig"))
    if not isinstance(plan, dict):
        raise ValueError("expected a JSON object at the top level")
    canvas = numbers(plan.get("canvas"), 2, "canvas")
    pivot = numbers(plan.get("pivot"), 2, "pivot")
    if min(canvas) < 1 or not (0 <= pivot[0] <= canvas[0] and 0 <= pivot[1] <= canvas[1]):
        raise ValueError("canvas must have positive dimensions and pivot must lie on the canvas")
    limit = plan.get("sheet_limit", max(2048, max(canvas) + 4))
    if type(limit) is not int or limit < max(canvas) + 4:
        raise ValueError("sheet_limit must fit the canvas plus 4 pixels")
    actions = entries(plan.get("actions"), "actions")
    names = [action_name(action.get("name")) for action in actions]
    if len(set(name.casefold() for name in names)) != len(names):
        raise ValueError("action names must be unique even when case is ignored")

    destination.parent.mkdir(parents=True, exist_ok=True)
    root = destination.parent / (".sd-frames-" + uuid4().hex)
    root.mkdir()
    try:
        manifest = dict(schema_version=1, canvas=canvas, pivot=pivot, actions=[
            render_action(action, name, root, plan_file.parent, canvas, pivot, limit)
            for action, name in zip(actions, names)
        ])
        (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)
                                             + "\n", encoding="utf-8")
        if destination.exists() or destination.is_symlink():
            raise ValueError(f"output was created during export: {destination}")
        root.rename(destination)
    finally:
        if root.exists():
            shutil.rmtree(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON plan; source paths are relative to this file")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        export(args.plan.resolve(), args.output.absolute())
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")
    print(args.output.absolute() / "manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
