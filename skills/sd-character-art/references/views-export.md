# 正背双视角的透明帧与对照 GIF

`export_views.py` 负责已对齐的正背 PNG。两张图共用画布和虚拟根点，保留画面内的离地和下落。要切原图或改锚点，先分别走[单视角对齐流程](export.md)。

## 输入清单

将两套帧置于同一目录下的不同子目录，在共同父目录新建 `views-plan.json`。从图集流程接入时，按动作名和相位配对独立 PNG，确认帧时长、事件和循环设置一致，再把各自的 `file` 路径改写成相对此清单的 `front` 和 `back`。图集的 `manifest.json` 不能直接用作本脚本输入。

```json
{
  "canvas_px": [448, 320],
  "pivot_px": [214, 289],
  "origin": "top-left",
  "x_axis": "right",
  "y_axis": "down",
  "alpha": "straight",
  "actions": {
    "attack": {
      "loop": false,
      "frames": [
        {"front": "attack/front/000.png", "back": "attack/back/000.png", "duration_ms": 120},
        {"front": "attack/front/001.png", "back": "attack/back/001.png", "duration_ms": 90, "events": ["pulse"]}
      ]
    }
  }
}
```

- `canvas_px` 和 `pivot_px` 分别是共同画布尺寸和根点坐标。每张 PNG 必须与画布同尺寸，含可见像素和全透明留白。脚本原样复制文件，画面注册需在输入前完成。
- `actions` 是按动作名索引的对象。每帧用两条不同的相对路径，层级用 `/`，文件须在清单目录内。两面共用正整数 `duration_ms`、帧起点的 `events` 和播放进度。
- 按项目设置每段的 `loop`。例如单次起势和收势为 `false`，中间可重复的动作段为 `true`。切换视角时保留当前时间，避免重复触发事件。

## 运行与检查

将项目的正背透明帧和清单准备好，在 Skill 根目录运行以下命令。两个路径分别替换为该项目的实际清单和新输出目录。

```sh
python -B scripts/export_views.py character/battle/views-plan.json character/review-v1
```

打开 `previews/attack.gif`，左侧正面、右侧背面。审样 GIF 使用实色背景，所有动作循环展示。时长按累计时间换算到 10 ms 单位，量化后连续相同的画面可能合并。单次动作在末帧额外停留 400 ms。逐帧定位和事件验收以游戏清单为准。

游戏读取 `game/manifest.json`。它保留输入清单的原始字段与时间，透明 PNG 也按原相对路径存放在 `game/`。用户要求压缩包时才加 `--zip`，额外输出 `game-sprites.zip`。
