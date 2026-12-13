# 手游 SD 战斗角色美术 Skill

用 ImageGen 为同一个角色绘制正背两个视角的 2D 赛璐璐精灵。按服装和动作规划关节分件、补画和遮挡，再用骨骼动画或逐帧替换制作游戏需要的动作。制作流程见 [SKILL.md](SKILL.md)。

## 灯芯示例

| 打开素材 | 看什么 |
| --- | --- |
| [正背造型 PNG](assets/wick/battle/turnaround.png) | 从正面转到背面后，发型、斜背带和浮灯的位置 |
| [正背跑动 GIF](assets/wick/battle/run.gif) | 对照两个视角的接地、抬脚和腾空节拍 |
| [手臂量尺 PNG](assets/wick/joints/arm-measurements.png) | 肩、肘、腕的测量位置，以及上臂和前臂各自的长度 |
| [肘部试装 PNG](assets/wick/joints/elbow-fit.png) | 从伸直到微屈时，观察上臂袖片怎样盖住前臂接缝 |

## 安装与使用

将仓库中的 `skills/sd-character-art/` 整个复制到项目的 `.agents/skills/`。安装后在项目中调用 `$sd-character-art`，并附角色设定图或已确认的造型。

> 用 $sd-character-art 给这个角色制作待机和跑动。正背两套素材保持一致，补上起跑过渡，服装和头发按移动方向摆动。交付透明 PNG 和 GIF 预览。

角色分件、绑定及导出工具使用 Python 和 Pillow。在本 Skill 目录运行 `python -m pip install -r requirements.txt` 安装依赖。处理自己项目的素材时，可查阅[服装与分件](references/parts.md)、[骨骼绑定](references/rig.md)和[正背视角导出格式](references/views-export.md)。
