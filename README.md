# 2D 手游战斗美术 Skills

角色与场景共用同一份赛璐璐画风参考。角色 Skill 负责随角色动作的部件和装备。场景 Skill 负责建筑、地面物品和道具的破坏状态。

| Skill | 主要用途 | 示例 |
| --- | --- | --- |
| [SD 角色美术](skills/sd-character-art/SKILL.md) | 绘制正背两套 Q 版精灵，按服装拆件，制作骨骼动画和透明帧 | [灯芯正背面](skills/sd-character-art/assets/wick/battle/turnaround.png) · [跑动 GIF](skills/sd-character-art/assets/wick/battle/run.gif) · [手臂试装](skills/sd-character-art/assets/wick/joints/elbow-fit.png) |
| [场景与物件美术](skills/sd-environment-art/SKILL.md) | 从场景参考中提取建筑、道具和遮挡层，区分可摧毁和不可摧毁的物件 | [木箱破坏前后、固定路桩与角色比例](skills/sd-environment-art/assets/street-props/scale-review.png) |

## 安装到项目

克隆仓库后，从 `skills/` 将需要的完整子目录复制到目标项目的 `.agents/skills/`。角色 Skill 安装后的入口是 `.agents/skills/sd-character-art/SKILL.md`，场景 Skill 的入口是 `.agents/skills/sd-environment-art/SKILL.md`。两者可以独立安装。

角色 Skill 需要在请求中明确写出 `$sd-character-art`，以免和其他角色美术工具同时触发。[走路绑定](skills/sd-character-art/references/exorcist-sister-walk.md)和[全动作复核](skills/sd-character-art/references/exorcist-sister-v016.md)记录了红辫修女项目的制作过程。文中的本机路径仅供参考，复现案例需要另备原工程。使用自己的角色时可以直接按[绑定指南](skills/sd-character-art/references/rig.md)操作。

> 用 $sd-character-art 给这个角色绘制正背两套跑动动作，检查每一步裙摆与鞋的遮挡，输出透明 PNG。

> 用 $sd-environment-art 解析这张街区参考图。木箱可以打碎，路桩固定，请按角色比例绘制它们在游戏里的样子。

## 维护共用画风

仓库中的示例选用可直接打开的 PNG 或 GIF。实际项目的素材按项目目录交付，检查预览和中间稿放进工作区约定的临时目录。需要分发压缩包时再按委托打包。

修改[战斗画风规范](shared/battle-style.md)或替换[灯芯待机参考](shared/wick-idle.png)后，在仓库根目录运行 `python tools/sync_style.py` 更新两份 Skill 中的副本。运行 `python tools/sync_style.py --check` 可核对是否同步。
