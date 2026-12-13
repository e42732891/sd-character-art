---
name: sd-character-art
description: 仅在明确点名 $sd-character-art 时启用。为 2D 手游制作赛璐璐 Q 版战斗精灵。涵盖 ImageGen 定稿、正背分件、骨骼绑定与返修，制作走路、疾行、战斗及基建动作，检查关节、步态与遮挡，导出透明 PNG、图集和同步 GIF。
---

# 手游 SD 战斗角色美术

制作有清晰剪影和赛璐璐明暗的 2D 战斗精灵。以委托角色自己的造型、项目镜头和游戏显示尺寸为准。先确认要交付的视角、动作、格式和已选版本，从现有素材能继续的步骤开始。单张立绘、单视角、局部返修只做指定范围。

## 按已有素材开始

| 本次任务 | 从哪里开始 |
| --- | --- |
| 新角色、换装或补视角 | 区分身份参考、画风参考和编辑目标。用 ImageGen 生成或编辑所需画稿，核实真实透明度与四边留白。[造型与提示词](references/art-direction.md) · [角色锁定卡](references/art-direction.md#记录角色锁定卡) |
| 立绘拆件或已有分层图 | 对着目标动作规划遮挡和转轴，先拼回中立姿，再试弯极值。[服装分件计划](references/art-direction.md#按服装和动作定分件) · [裁切和蒙版](references/parts.md#从原画提取) |
| 已有骨架，增加或修正动作 | 读绑定结构、坐标、时序及原导出入口。先用现有部件试装，只在缺少角度或露出未画区域时[补画](references/parts.md#缺件时按目标姿势补画)。[绑定与换件](references/rig.md) |
| 已有透明帧或动作表 | 逐帧量取选区和根点，沿用项目动作名、循环和事件。直接按下表选导出流程。 |
| 游戏截图报错 | 先定位版本、视角、动作和相位。用相同裁切对照原画、导出帧与游戏画面。若只在游戏中出错，查当前贴图、镜像、绘制顺序和动作混合。只有截图时区分已观察的现象和待验证原因。 |

沿用用户确认的比例与画风，弃用的素材不再作为参考。双视角委托按[正背主图](references/art-direction.md#给转身画两套主图)分别作画，保持角色自身左右、屏幕朝向和动作时钟一致。场景配套再查[共用画风](references/battle-style.md)和[灯芯比例参照](assets/style/wick-idle.png)。随身道具沿用同一物品 ID 与造型，独立场景物件可交给 `sd-environment-art`。

## 动作与返修

新动作先用现有绑定试摆，必要时参照定稿画同风格关键姿，标出支撑侧和遮挡。先在游戏尺寸确认剪影和重心，再放大查关节。[选择骨骼或逐帧制作](references/motion.md#选择动作制作方式)

- **比例与可达范围**　按同一视角量肩肘腕、髋膝踝各段。平面转动保持轴距，透视缩短看角度稿。够不到目标时调整动作路径，保持自然颈线。[手脚剪影](references/art-direction.md#手脚和小腿的剪影) · [部件标定](references/parts.md#部件比例标定)
- **接缝与穿插**　先查骨点和父子变换，再查贴图搭接、掌向与遮挡。换层前后固定同一姿势比较，随后连看经过帧。[肩袖与双手](references/parts.md#脸旁的左右手) · [辫子和腿饰](references/parts.md#辫子袖口和腿饰的分层) · [换层检查](references/rig.md#骨长与换层检查)
- **鞋脚绑定**　鞋与脚默认完全固定，禁止鞋层单独滑动或转动。厚底靴优先随小腿整段转动，需要屈踝时让脚和鞋一起转。每套动作都要检查靴口中心与小腿轴的对齐、相对转角和实际搭接。即使鞋底贴地、骨长不变，只要小腿从靴侧穿出就要返修。[鞋脚固定与验收](references/rig.md#鞋脚固定与验收) · [蜜柑同帧对照](references/rig.md#蜜柑的靴口错位)
- **移动**　支撑时跟踪实际接触点，离地后让鞋随腿摆动。两脚要轮流前送，用移动地标核对速度。[走路与横挪排查](references/motion.md#走路与步态返修) · [疾行、起停与倒退](references/motion.md#从关键姿做跑动) · [步态脚本](references/rig.md#步态检查)
- **其他动作**　按照游戏实际允许的接法核对关键姿、插值和事件。[动作衔接](references/motion.md#动作之间的过渡) · [基建手势与坐起](references/motion.md#基建动作) · [匍匐与跳跃](references/motion.md#匍匐与跳跃) · [受击与死亡](references/motion.md#区分受击与死亡)

## 选择导出方式

按数据字段辨认格式。项目已有专用绑定或运行时，就用对应工具。以下脚本在本技能目录运行，参数和样例见各行链接。

| 输入与需求 | 工具与输出 |
| --- | --- |
| `layers` 与按动作名索引的 `actions`，需要烘焙 | [render_rig.py](references/rig.md#绑定文件) 逐项渲染已采样的姿势，输出 PNG 和下一行可用的 `export-plan.json` |
| `actions` 数组，帧内有 `source`，需要图集或逐帧预览 | [export_frames.py](references/export.md) 对齐帧，导出图集、清单与 HTML |
| `canvas_px`、`pivot_px` 与成对的 `front`、`back` 帧，需要正背对照 | [export_views.py](references/views-export.md) 读取单独的双视角清单，输出两套透明帧、游戏清单和并排 GIF |

## 验收与保留

动画按[动作验收](references/motion.md#看一遍动作再交付)连播实际结果。返修复看问题帧、相邻帧和相关衔接，检查未指定的动作是否受影响。按[工程交付](references/export.md#工程与版本交付)保留已确认版本，说明实际输出、已完成的检查及尚未验证的部分。成品和中间稿按工作区约定分开，只在用户要求时打包。

红辫修女的[早期走路实例](references/exorcist-sister-walk.md)记录连续腿片和绑带裁边，[V016 实例](references/exorcist-sister-v016.md)记录正背与基建、换层和 Godot 复核。两者各有专用绑定格式。灯芯的[正背定稿](assets/wick/battle/turnaround.png)和[跑动预览](assets/wick/battle/run.gif)可用于对照视角与节拍。案例的尺寸、装备和帧数只适用于对应版本。
