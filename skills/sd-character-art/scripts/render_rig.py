"""Bake a 2D cutout rig to fixed-canvas RGBA frames and an export plan."""

import argparse
import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from uuid import uuid4

from PIL import Image

from export_frames import action_name


def number(value, field):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return value


def point(value, field, integer=False):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{field} requires [x, y]")
    for coordinate in value:
        number(coordinate, field)
        if integer and type(coordinate) is not int:
            raise ValueError(f"{field} requires integer coordinates")
    return tuple(value)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


@dataclass
class Layer:
    name: str
    image: Image.Image
    pivot: tuple
    at: tuple
    parent: Optional[str]
    z: float
    angle: float


def load_layers(specs, base):
    if not isinstance(specs, list) or not specs:
        raise ValueError("layers must contain at least one layer")
    layers = {}
    for spec in specs:
        name = spec["id"]
        if not isinstance(name, str) or not name or name in layers:
            raise ValueError(f"invalid or duplicate layer id: {name!r}")
        with Image.open(base / spec["file"]) as original:
            if original.format != "PNG" or getattr(original, "n_frames", 1) != 1:
                raise ValueError(f"{name}: use a single-frame PNG")
            if "A" not in original.getbands() and "transparency" not in original.info:
                raise ValueError(f"{name}: missing PNG alpha channel")
            image = original.convert("RGBA")
        if image.getchannel("A").getbbox() is None:
            raise ValueError(f"{name}: layer is entirely transparent")
        layers[name] = Layer(
            name, image, point(spec["pivot"], f"{name}.pivot"),
            point(spec["at"], f"{name}.at"), spec.get("parent"),
            number(spec.get("z", 0), f"{name}.z"),
            number(spec.get("angle", 0), f"{name}.angle"),
        )

    ordered = []
    visited = set()
    visiting = set()

    def visit(name):
        if name in visited:
            return
        if name in visiting or name not in layers:
            raise ValueError(f"cyclic or missing parent: {name}")
        visiting.add(name)
        parent = layers[name].parent
        if parent is not None:
            visit(parent)
        visiting.remove(name)
        visited.add(name)
        ordered.append(layers[name])

    for name in layers:
        visit(name)
    return ordered, sorted(layers.values(), key=lambda layer: layer.z)


def sin_cos(angle):
    # Remove floating-point noise at multiples of 90 degrees.
    rad = math.radians(angle % 360)
    return round(math.sin(rad), 15), round(math.cos(rad), 15)


@dataclass
class Transform:
    x: float
    y: float
    angle: float
    opacity: float


def frame_transforms(layers, pose):
    if not isinstance(pose, dict):
        raise ValueError("pose must be an object keyed by layer id")
    states = {}
    for layer in layers:
        delta = pose.get(layer.name, {})
        if not isinstance(delta, dict) or delta.keys() - {"offset", "angle", "opacity"}:
            raise ValueError(f"{layer.name}: pose accepts offset, angle and opacity")
        dx, dy = point(delta.get("offset", [0, 0]), f"{layer.name}.offset")
        x, y = layer.at[0] + dx, layer.at[1] + dy
        angle = layer.angle + number(delta.get("angle", 0), f"{layer.name}.angle")
        opacity = number(delta.get("opacity", 1), f"{layer.name}.opacity")
        if not 0 <= opacity <= 1:
            raise ValueError(f"{layer.name}: opacity must be between 0 and 1")
        if layer.parent is not None:
            parent, parent_pivot = states[layer.parent]
            local_x, local_y = x - parent_pivot[0], y - parent_pivot[1]
            sine, cosine = sin_cos(parent.angle)
            x = parent.x + cosine * local_x - sine * local_y
            y = parent.y + sine * local_x + cosine * local_y
            angle += parent.angle
        states[layer.name] = (Transform(x, y, angle, opacity), layer.pivot)
    unknown = pose.keys() - states.keys()
    if unknown:
        raise ValueError(f"pose references unknown layers: {', '.join(sorted(unknown))}")
    return states


def draw_layer(canvas, layer, transform):
    if transform.opacity == 0:
        return
    px, py = layer.pivot
    tx, ty = transform.x - px, transform.y - py
    if transform.angle % 360 == 0 and int(tx) == tx and int(ty) == ty:
        tile = layer.image
        left, top = int(tx), int(ty)
    else:
        sine, cosine = sin_cos(transform.angle)
        # Render the entire transformed support so clipping tests see off-canvas ink.
        l, t, r, b = layer.image.getchannel("A").getbbox()
        corners = [(x - px, y - py) for x in (l - 2, r + 2) for y in (t - 2, b + 2)]
        xs = [transform.x + cosine * x - sine * y for x, y in corners]
        ys = [transform.y + sine * x + cosine * y for x, y in corners]
        left, top = math.floor(min(xs)), math.floor(min(ys))
        size = (math.ceil(max(xs)) - left, math.ceil(max(ys)) - top)
        dx, dy = left - transform.x, top - transform.y
        inverse = (cosine, sine, px + cosine * dx + sine * dy,
                   -sine, cosine, py - sine * dx + cosine * dy)
        tile = layer.image.convert("RGBa").transform(
            size, Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC
        ).convert("RGBA")

    if transform.opacity != 1:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda a: round(a * transform.opacity)))
    bounds = tile.getchannel("A").getbbox()
    if bounds is None:
        return
    l, t, r, b = bounds
    if left + l < 0 or top + t < 0 or left + r > canvas.width or top + b > canvas.height:
        raise ValueError(f"{layer.name}: visible pixels fall outside the canvas")
    canvas.alpha_composite(tile.crop(bounds), (left + l, top + t))


def render_plan(rig, base, staging):
    canvas = point(rig["canvas"], "canvas", integer=True)
    pivot = point(rig["pivot"], "pivot", integer=True)
    if min(canvas) <= 0 or not (0 <= pivot[0] <= canvas[0] and 0 <= pivot[1] <= canvas[1]):
        raise ValueError("canvas must be positive and the pivot must lie on the canvas")
    ordered, draw_order = load_layers(rig["layers"], base)
    actions = rig["actions"]
    if not isinstance(actions, dict) or not actions:
        raise ValueError("actions must be a nonempty object")
    names = [action_name(name).casefold() for name in actions]
    if len(set(names)) != len(names):
        raise ValueError("action names must also be unique when case is ignored")
    plan = {"canvas": canvas, "pivot": pivot, "actions": []}
    for action_index, (name, action) in enumerate(actions.items()):
        frames = action["frames"]
        loop = action["loop"]
        if not name or type(loop) is not bool or not isinstance(frames, list) or not frames:
            raise ValueError(f"{name}: provide an action name, a boolean loop and a nonempty frames array")
        target = staging / "frames" / f"{action_index:03d}"
        target.mkdir(parents=True)
        entries = []
        for frame_index, frame in enumerate(frames):
            duration = frame["duration_ms"]
            if type(duration) is not int or not 1 <= duration <= 2147483647:
                raise ValueError(f"{name}[{frame_index}]: duration_ms exceeds the supported positive timer range")
            events = frame.get("events", [])
            if not isinstance(events, list) or any(not isinstance(e, str) or not e.strip() for e in events):
                raise ValueError(f"{name}[{frame_index}]: invalid frame events")
            out = Image.new("RGBA", canvas)
            try:
                states = frame_transforms(ordered, frame.get("pose", {}))
                for layer in draw_order:
                    draw_layer(out, layer, states[layer.name][0])
                low, high = out.getchannel("A").getextrema()
                if high == 0 or low != 0:
                    raise ValueError("frame must contain both visible pixels and transparent background")
            except ValueError as error:
                raise ValueError(f"{name}[{frame_index}]: {error}") from error
            path = target / f"{frame_index:03d}.png"
            out.save(path)
            entry = {"source": path.relative_to(staging).as_posix(), "duration_ms": duration}
            if events:
                entry["events"] = events
            entries.append(entry)
        plan["actions"].append({"name": name, "loop": loop, "frames": entries})
    (staging / "export-plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def run(source, output):
    rig = json.loads(source.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"choose a new output directory: {output}")
    staging = output.parent.resolve() / f".rig-bake-{uuid4().hex}"
    staging.mkdir()
    try:
        render_plan(rig, source.parent, staging)
        output.mkdir()  # Claim the destination only after all frames have passed.
        published = []
        try:
            for name in ("frames", "export-plan.json"):
                (staging / name).rename(output / name)
                published.append(name)
        except OSError:
            for name in reversed(published):
                (output / name).rename(staging / name)
            output.rmdir()
            raise
    finally:
        if staging.resolve().parent == output.parent.resolve() and not staging.is_symlink():
            shutil.rmtree(staging)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rig", type=Path, help="UTF-8 rig JSON")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        run(args.rig, args.output)
    except (KeyError, OSError, TypeError, ValueError, OverflowError, Image.DecompressionBombError) as error:
        parser.exit(1, f"Rig bake failed: {error}\n")
    print(args.output / "export-plan.json")


if __name__ == "__main__":
    main()
