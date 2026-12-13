"""Inspect a gait loop or check boot binding in any action. Frames are zero-based."""

import argparse
import json
import math
from pathlib import Path

from PIL import Image

from export_frames import action_name
from render_rig import draw_layer, frame_transforms, load_layers, number, point, sin_cos, unique_keys


def joints(states, ids):
    hip, knee, ankle = (states[name][0] for name in ids[:3])
    thigh = math.hypot(knee.x - hip.x, knee.y - hip.y)
    shin = math.hypot(ankle.x - knee.x, ankle.y - knee.y)
    return thigh, shin, knee.x, ankle.x


def binding(states, ids, cuff):
    knee, foot, boot = (states[name][0] for name in ids[1:])
    dx, dy = foot.x - knee.x, foot.y - knee.y
    span = math.hypot(dx, dy)
    if not span:
        raise ValueError(f"{ids[3]}: zero-length shin")
    # A sliding pivot can preserve bone length by moving around the knee.
    s, c = sin_cos(knee.angle)
    ankle = (c * dx + s * dy, c * dy - s * dx)
    # The knee-to-ankle axis is independent of the rotation assigned to the foot.
    tilt = boot.angle - math.degrees(math.atan2(dy, dx))
    lateral = None
    if cuff is not None:
        px, py = states[ids[3]][1]
        s, c = sin_cos(boot.angle)
        x = boot.x - foot.x + c * (cuff[0] - px) - s * (cuff[1] - py)
        y = boot.y - foot.y + s * (cuff[0] - px) + c * (cuff[1] - py)
        lateral = (x * dy - y * dx) / span
    # Express the boot pivot in foot space so whole-leg motion cancels out.
    s, c = sin_cos(foot.angle)
    x, y = boot.x - foot.x, boot.y - foot.y
    return tilt, lateral, (c * x + s * y, c * y - s * x), boot.angle - foot.angle, ankle


def binding_drift(rest, current, separate, direct):
    tilt, lateral, offset, angle, ankle = current
    tilt0, lateral0, offset0, angle0, ankle0 = rest
    return {
        "ankle_deg": abs(math.remainder(tilt - tilt0, 360)),
        "ankle_drift_px": math.dist(ankle, ankle0) if direct else None,
        "cuff_offset_px": lateral,
        "cuff_drift_px": None if lateral is None else abs(lateral - lateral0),
        "boot_drift_px": math.dist(offset, offset0) if separate else None,
        "boot_drift_deg": abs(math.remainder(angle - angle0, 360)) if separate else None,
    }


def inspect(args):
    rig = json.loads(args.rig.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(rig, dict) or not {"layers", "actions"} <= rig.keys():
        raise ValueError("expected a render_rig.py rig with layers and actions")
    size = point(rig["canvas"], "canvas", integer=True)
    x, y = point(rig["pivot"], "pivot", integer=True)
    if min(size) <= 0 or not (0 <= x <= size[0] and 0 <= y <= size[1]):
        raise ValueError("invalid canvas or global pivot")
    ground = y if args.ground_y is None else args.ground_y
    if not 0 <= ground <= size[1]:
        raise ValueError("ground-y must lie on the canvas")
    for key in ("contact_px", "length_px", "cuff_px", "ankle_deg", "boot_deg"):
        if number(getattr(args, key), key) < 0:
            raise ValueError(f"{key} must be nonnegative")
    if not isinstance(rig["actions"], dict) or action_name(args.action) not in rig["actions"]:
        raise ValueError("action not found in actions")
    action = rig["actions"][args.action]
    frames = action["frames"]
    if not isinstance(frames, list) or not frames or type(action["loop"]) is not bool:
        raise ValueError("expected at least one frame and a boolean loop flag")
    if args.mode != "binding" and (not action["loop"] or len(frames) < 2):
        raise ValueError("select a complete loop with at least two frames")

    ordered, _ = load_layers(rig["layers"], args.rig.parent)
    layers = {layer.name: layer for layer in ordered}
    rest = frame_transforms(ordered, {})
    legs = {"left": args.left, "right": args.right}
    common = set(args.left) & set(args.right)
    if common and not (args.left[0] == args.right[0] and common == {args.left[0]}):
        raise ValueError("only a shared hip pivot can appear on both sides")
    marks = rig.get("boot_cuffs", {})
    if not isinstance(marks, dict):
        raise ValueError("boot_cuffs must map boot layer IDs to [x, y]")
    lengths, cuffs, baseline = {}, {}, {}
    rows, errors, warnings = [], [], []
    for side, ids in legs.items():
        if len(set(ids[:3])) != 3 or ids[3] in ids[:2] or set(ids) - layers.keys():
            raise ValueError(f"{side}: supply valid hip, knee, ankle, boot IDs; only ankle and boot may coincide")
        lengths[side] = joints(rest, ids)[:2]
        if min(lengths[side]) <= 0:
            raise ValueError(f"{side}: zero-length rest bone")
        mark = getattr(args, side + "_cuff")
        if mark is None:
            mark = marks.get(ids[3])
        if mark is not None:
            mark = point(mark, side + " cuff")
            w, h = layers[ids[3]].image.size
            if not (0 <= mark[0] <= w and 0 <= mark[1] <= h):
                raise ValueError(f"{side}: cuff must be inside the boot PNG")
        else:
            warnings.append(f"{side}: no boot cuff coordinates; cuff alignment unchecked")
        cuffs[side] = mark
        baseline[side] = binding(rest, ids, mark)
        if mark is not None and abs(baseline[side][1]) > args.cuff_px + 1e-8:
            errors.append(f"rest {side}: cuff off shin axis by {baseline[side][1]:.3f}px")

    sign = 1 if args.direction == "right" else -1
    limits = {"ankle_deg": args.ankle_deg, "ankle_drift_px": args.length_px,
              "boot_drift_px": args.length_px, "boot_drift_deg": args.boot_deg,
              "cuff_offset_px": args.cuff_px, "cuff_drift_px": args.cuff_px}
    for i, frame in enumerate(frames):
        try:
            duration = frame.get("duration_ms") if isinstance(frame, dict) else None
            if type(duration) is not int or not 1 <= duration <= 2147483647:
                raise ValueError("expected a frame with positive integer duration_ms")
            events = frame.get("events", [])
            if not isinstance(events, list) or any(not isinstance(e, str) or not e.strip() for e in events):
                raise ValueError("invalid frame events")
            states = frame_transforms(ordered, frame.get("pose", {}))
            row = {"frame": i, "duration_ms": duration, "support": []}
            for side, ids in legs.items():
                thigh, shin, knee_x, ankle_x = joints(states, ids)
                t0, s0 = lengths[side]
                # Bake the isolated boot with the same pivot, rotation, filtering
                # and opacity as the exporter. Ignore transparent padding.
                boot = Image.new("RGBA", size)
                draw_layer(boot, layers[ids[3]], states[ids[3]][0])
                bounds = boot.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()
                if not bounds:
                    raise ValueError(f"{side}: no boot pixels at alpha >= 128; check the selected layer")
                gap = ground - bounds[3]
                row[side] = {"gap_px": gap, "ankle_x": ankle_x, "ankle_ahead_of_knee_px": sign * (ankle_x - knee_x),
                             "thigh_drift_px": abs(thigh - t0), "shin_drift_px": abs(shin - s0)}
                drift = binding_drift(baseline[side], binding(states, ids, cuffs[side]),
                                      ids[2] != ids[3], layers[ids[2]].parent == ids[1])
                row[side].update(drift)
                for metric, value in drift.items():
                    if value is not None and abs(value) > limits[metric] + 1e-8:
                        errors.append(f"frame {i} {side}: {metric}={value:.4f} (limit {limits[metric]:g})")
                if max(abs(thigh - t0), abs(shin - s0)) > args.length_px + 1e-8:
                    errors.append(f"frame {i} {side}: bone length changed")
                if args.mode != "binding" and gap < -args.contact_px:
                    errors.append(f"frame {i} {side}: boot below ground by {-gap:g}px")
                if abs(gap) <= args.contact_px:
                    row["support"].append(side)
            dx = sign * (row["left"]["ankle_x"] - row["right"]["ankle_x"])
            row["lead"] = None if abs(dx) < 1e-8 else ("left" if dx > 0 else "right")
            rows.append(row)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            raise ValueError(f"frame {i}: {exc}") from exc

    report = {"action": args.action, "mode": args.mode, "direction": args.direction, "ground_y": ground,
              "contact_px": args.contact_px, "length_px": args.length_px, "errors": errors, "warnings": warnings,
              "binding_limits": limits, "boot_cuffs": cuffs,
              "scope": "Sampled poses and isolated boots at alpha >=128. Null means unmeasured or shared layer. "
                       "Review cuff marker placement, occlusion, in-betweens and ground speed separately.",
              "flight_frames": None, "landings": None, "frames": rows}
    if args.mode == "binding":
        return report
    flight = [i for i, row in enumerate(rows) if all(row[s]["gap_px"] > args.contact_px for s in legs)]
    landings = [(i, s) for i, row in enumerate(rows) for s in row["support"]
                if rows[i - 1][s]["gap_px"] > args.contact_px]
    if flight and args.mode == "walk":
        warnings.append("walk has frames with both feet airborne")
    if not flight and args.mode == "run":
        warnings.append("run has no sampled flight frame")
    for side in legs:
        leads = [r for r in rows if r["lead"] == side]
        if not leads:
            warnings.append(f"{side}: ankle never leads the other ankle")
        elif not any(r[side]["ankle_ahead_of_knee_px"] > 1e-8 for r in leads):
            warnings.append(f"{side}: leading ankle never passes its own knee; review forward swing")
        if not any(s == side for _, s in landings):
            warnings.append(f"{side}: no transition into support")
    for j, (i, side) in enumerate(landings):
        if len(landings) > 1 and (side == landings[j - 1][1] or i == landings[j - 1][0]):
            warnings.append(f"frame {i}: repeated or simultaneous landings")
    report.update(flight_frames=flight, landings=landings)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rig", type=Path)
    parser.add_argument("action")
    parser.add_argument("--mode", choices=("walk", "run", "binding"), required=True,
                        help="binding checks bones and boots without gait or ground requirements")
    for side in ("left", "right"):
        parser.add_argument("--" + side, nargs=4, required=True, metavar=("HIP", "KNEE", "ANKLE", "BOOT"))
        parser.add_argument("--" + side + "-cuff", nargs=2, type=float, metavar=("X", "Y"),
                            help="cuff center in boot PNG pixels, overriding rig.boot_cuffs[boot ID]")
    parser.add_argument("--direction", choices=("left", "right"), default="right")
    parser.add_argument("--ground-y", type=float, help="floor row boundary, default global pivot Y")
    parser.add_argument("--contact-px", type=float, default=1, help="ground tolerance in pixels (default 1)")
    parser.add_argument("--length-px", type=float, default=0.25, help="bone and boot pivot drift in px (default 0.25)")
    parser.add_argument("--cuff-px", type=float, default=2, help="cuff lateral offset and drift in px (default 2)")
    parser.add_argument("--ankle-deg", type=float, default=12, help="boot rotation relative to shin from rest (default 12)")
    parser.add_argument("--boot-deg", type=float, default=0.5, help="separate boot rotation on foot from rest (default 0.5)")
    args = parser.parse_args()
    try:
        report = inspect(args)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (KeyError, OSError, TypeError, ValueError, OverflowError, Image.DecompressionBombError) as exc:
        parser.error(f"{args.action}: {exc}")
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
