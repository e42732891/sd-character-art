"""从共享时间轴导出游戏透明帧、清单与正背同步 GIF，可按需附加 ZIP。"""

import argparse
import json
import shutil
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFont

from export_frames import action_name, entries, numbers


def checked_path(value, base):
    """解析相对清单目录的帧路径；ZIP 使用同一套跨平台路径。"""
    if not isinstance(value, str) or not value.lower().endswith(".png"):
        raise ValueError("帧路径应为相对 PNG 路径")
    parts = value.split("/")  # 清单和 ZIP 都以正斜杠分隔层级。
    for part in parts:
        action_name(part)  # 复用动作名对空名、保留名及非法字符的检查。
    path = base.joinpath(*parts).resolve(strict=True)
    if not path.is_relative_to(base):
        raise ValueError(f"帧文件超出清单目录：{value}")
    return path


def sprite(value, base, canvas, game, members):
    """把游戏帧原样写入 game 目录，复用同一张图绘制预览。"""
    if not isinstance(value, str):
        raise ValueError("每帧需要 front 和 back 两条 PNG 路径")
    key = value.casefold()  # 避免不同路径在 Windows 上对应同一个文件。
    if key in members:
        if members[key] != value:
            raise ValueError(f"帧路径只有大小写不同：{value}")
        data = (game / value).read_bytes()
    else:
        data = checked_path(value, base).read_bytes()
        destination = game / value  # 通过 checked_path 验证的相对路径，与输入清单一致。
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as target:
            target.write(data)
        members[key] = value
    with Image.open(BytesIO(data)) as source:
        if source.format != "PNG" or getattr(source, "is_animated", False):
            raise ValueError(f"需要单帧 PNG：{value}")
        if source.size != canvas:
            raise ValueError(f"帧画布 {source.size} 与清单 {canvas} 不一致：{value}")
        if "A" not in source.getbands() and "transparency" not in source.info:
            raise ValueError(f"缺少 PNG 透明通道：{value}")
        image = source.convert("RGBA")
    low, high = image.getchannel("A").getextrema()
    if low != 0 or high == 0:
        raise ValueError(f"没有透明背景或整帧为空：{value}")
    return image


def pair_image(frame, base, canvas, game, members):
    """把同一时刻的正面与背面画到带有视角标签的纯色审样底板。"""
    if isinstance(frame.get("front"), str) and frame["front"] == frame.get("back"):
        raise ValueError("front 与 back 指向了同一文件，请指定两个视角的画稿")
    width, height = canvas
    panel = max(width, 48)  # 小尺寸原图的标签也能完整显示。
    header = 20
    pair = Image.new("RGB", (panel * 2, height + header), "#d6dedd")
    draw = ImageDraw.Draw(pair)
    draw.line((panel, 2, panel, pair.height - 2), fill="#b3c0be")
    font = ImageFont.load_default()
    for i, view in enumerate(("front", "back")):
        image = sprite(frame.get(view), base, canvas, game, members)
        label = view.upper()
        label_width = draw.textlength(label, font=font)
        left = i * panel
        draw.text((left + (panel - label_width) / 2, 3), label, font=font, fill="#394b48")
        pair.paste(image, (left + (panel - width) // 2, header), image.getchannel("A"))
    return pair


def save_gif(images, durations, loop, destination):
    """同一动作共用调色板；GIF 时间按累计毫秒取整，游戏时间保持原值。"""
    samples = images[::max(1, (len(images) + 31) // 32)]  # 均匀选取至多 32 个关键时刻。
    colors = Image.new("RGB", (96, 64 * len(samples)), "#d6dedd")
    for index, image in enumerate(samples):
        colors.paste(image.resize((96, 64), Image.Resampling.LANCZOS), (0, 64 * index))
    palette = colors.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = []  # 连续相同的审样画面合并时长，清单仍保留每个事件帧。
    ticks = []
    elapsed, previous_tick = 0, 0
    for image, ms in zip(images, durations):
        elapsed += ms
        end_tick = max(previous_tick + 1, (elapsed + 5) // 10)
        duration_ticks = end_tick - previous_tick
        previous_tick = end_tick
        painted = image.quantize(palette=palette, dither=Image.Dither.NONE)
        if indexed and painted.tobytes() == indexed[-1].tobytes():
            ticks[-1] += duration_ticks
        else:
            indexed.append(painted)
            ticks.append(duration_ticks)
    if not loop:
        ticks[-1] += 40  # 单次动作的 GIF 额外停留 400 ms，便于检查结束姿势。
    if max(ticks) > 65535:
        raise ValueError(f"{destination.stem} 的单张 GIF 显示时间超出格式上限")
    display_ms = [tick * 10 for tick in ticks]
    indexed[0].save(destination, format="GIF", save_all=True, append_images=indexed[1:],
                    duration=display_ms if len(indexed) > 1 else display_ms[0],
                    disposal=1, optimize=False, loop=0)


def export(manifest_path, output, include_zip=False):
    """一次发布帧目录与预览，调用方指定 include_zip 时附加压缩包。"""
    supplied = manifest_path.read_bytes()  # 原始清单中的时长、事件及自定义字段逐字节保留。
    manifest = json.loads(supplied.decode("utf-8-sig"))
    if not isinstance(manifest, dict):
        raise ValueError("清单应为 JSON 对象")
    canvas = numbers(manifest.get("canvas_px"), 2, "canvas_px")
    pivot = numbers(manifest.get("pivot_px"), 2, "pivot_px")
    if min(canvas) <= 0 or not (0 <= pivot[0] <= canvas[0] and 0 <= pivot[1] <= canvas[1]):
        raise ValueError("共同画布须大于零，公共根点须在画布内或边缘上")
    if max(2 * max(canvas[0], 48), canvas[1] + 20) > 65535:
        raise ValueError("并排后的画布超出 GIF 像素尺寸上限")
    actions = manifest.get("actions")
    if not isinstance(actions, dict) or not actions:
        raise ValueError("actions 需要至少一个动作")
    names = [action_name(name).casefold() for name in actions]
    if len(names) != len(set(names)):
        raise ValueError("动作名不能仅靠大小写区分")
    if output.exists() or output.is_symlink():
        raise ValueError(f"请选择全新的输出目录：{output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = output.parent / (".sd-views-" + uuid4().hex)
    stage.mkdir()
    try:
        previews = stage / "previews"
        previews.mkdir()
        game = stage / "game"  # 该目录可以整体交给引擎，清单中的相对路径保持有效。
        game.mkdir()
        (game / "manifest.json").write_bytes(supplied)
        members = {}  # 同张透明帧被多次引用时，只在游戏目录存一份。
        for name, clip in actions.items():
            if not isinstance(clip, dict) or type(clip.get("loop")) is not bool:
                raise ValueError(f"{name}: loop 需要 true 或 false")
            pictures, durations = [], []
            for i, frame in enumerate(entries(clip.get("frames"), f"{name}.frames")):
                ms = frame.get("duration_ms")
                events = frame.get("events", [])
                if type(ms) is not int or ms < 1:
                    raise ValueError(f"{name}[{i}]：duration_ms 需要正整数")
                if not isinstance(events, list) or not all(isinstance(e, str) and e.strip() for e in events):
                    raise ValueError(f"{name}[{i}]：events 需要事件名数组")
                try:
                    pictures.append(pair_image(frame, manifest_path.parent, canvas, game, members))
                except (ValueError, OSError) as exc:
                    raise ValueError(f"{name}[{i}]：{exc}") from exc
                durations.append(ms)
            save_gif(pictures, durations, clip["loop"], previews / (name + ".gif"))
        if include_zip:
            with ZipFile(stage / "game-sprites.zip", "w", compression=ZIP_DEFLATED) as archive:
                for relative in ["manifest.json", *members.values()]:
                    archive.write(game / relative, relative)
        if output.exists() or output.is_symlink():
            raise ValueError(f"输出目录已被占用：{output}")
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    """命令行接收清单与新目录，错误信息包含有问题的动作或帧。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="与帧目录放在一起的 manifest.json")
    parser.add_argument("output", type=Path, help="新的输出目录")
    parser.add_argument("--zip", action="store_true", help="额外生成可分发的 game-sprites.zip")
    args = parser.parse_args()
    try:
        export(args.manifest.resolve(), args.output.absolute(), include_zip=args.zip)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"导出失败：{exc}\n")
    print(args.output.absolute() / ("game-sprites.zip" if args.zip else "game"))


if __name__ == "__main__":
    main()
