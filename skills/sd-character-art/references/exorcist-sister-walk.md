# 红辫修女的两次走路绑定

这两个版本属于早期独立走路项目 `battle-chibi-walk`。它们保留了拆件和返修方法。需要当前全动作造型时，使用[全动作 V016](exorcist-sister-v016.md)的定稿与拆件。不同项目里的相同版本号没有对应关系。

本机素材根目录为 `D:/work/assets/game-asset-library/characters/exorcist-sister/2d/sd-cel/`。以下路径从这里算起。其他机器可在资产库中按相同的角色 ID 和画风查找。

## 初次拆件 v001

在 `sprites/battle-chibi-study/v004/` 中，`sister-walk-key-pose.png` 记录走路关键姿，`parts.json` 记录白袜底稿、独立腿饰和裙摆遮挡位置。先锁掌宽、左右拇指、略宽的小腿与短筒靴的剪影。原稿上的腿饰向裙摆上移约 40 个原稿像素，给弯膝留出空间。补齐肩袖后的衣料和完整辫梢，清掉袖片上残留的发丝、挎包和裙边。

`rigs/battle-chibi-walk/v001/source/rig.json` 用 `thigh_near/far` 与 `shin_near/far` 分别控制两侧髋和膝。每条腿共用连续贴图，膝周约 132 个原稿像素内过渡，离开膝区后刚性转动。靴筒连小腿，直臂后摆用一体袖手，腿饰跟随对应大腿。局部造型变化大时应按[关节搭接](rig.md#屈膝与关节搭接)增加独立关节。

本例画布 504 × 720，地面约 y=688。每轮 40 帧，每帧 30 毫秒，左右差半轮，单侧支撑约占 58%。用两段腿骨求解承重时的脚位，身体轻微起伏。前后脚交换时检查两侧是否都向前踏出、裙摆是否仍盖住髋根。原始预览在同版本的 `preview/index.html`、`preview/walk.mp4` 和 `preview/key-poses.png`。

## 走路定稿 v011

`rigs/battle-chibi-walk/v011/` 是 2026-12-08 确认的朝右原地循环，沿用 40 帧、1.2 秒与上述画布。绑定和部件在 `source/`，从 `preview/index.html` 看常速、慢放和骨骼，`preview/walk.mp4` 用于连播。下表裁图的路径相对 `rigs/battle-chibi-walk/`，帧号沿用原检查图的标记。

| 现象 | 回看位置 | 返修办法 |
| --- | --- | --- |
| 远侧手后摆时不见了 | `v008/preview/rear-arm-comparison.png`，第 22 帧 | 从最终合成看兔子包与手的位置。调整肩轴投影和后摆路径，使手和袖口从包后露出，保持手臂原长。 |
| 两侧腿的粗细看起来不同 | `v009/preview/leg-detail.png`，第 21 帧 | 在同角度、无遮挡时对比两侧腿靴的缩放与边线。膝周按相对转角过渡，补全上端隐藏轮廓，远侧显示绑带背面。 |
| 近侧带尾露白 | `v011/preview/strap-detail.png`，第 16 帧 | 对照前版的问题帧，用近侧腿的实际轮廓重裁带身，扣与带尾共用腿片变换。复查整轮，尤其是伸腿、过腿和最高抬膝。 |

## 复烘走路

进入相应版本目录，使用该版本的 `source/render.py`。需要 Python、Pillow、NumPy 和 SciPy。以下为 v011 的示例。复烘 v001 时换到 v001 目录，并另用一个空输出路径。

```powershell
python -B source/render.py walk D:/work/temp/exorcist-sister/battle-chibi-walk-v011-rebake
```

重放两个循环并拖到目标帧，在相同裁切下对照姿势。接入其他角色时重新测量关节、遮挡与支撑时长。上面的像素值和帧号是本例的复现数据。
