# 2D 手游战斗美术 Skills

这两个 Skill 共用一套赛璐璐画风规范。角色 Skill 制作随人物运动的部件和装备，场景 Skill 制作建筑、地面物件和道具的破坏状态。

## 角色示例 · 荒野侦察员

[播放 60 fps 动作合集](skills/sd-character-art/assets/scout/motion/actions-60fps.mp4) · [正背站姿 PNG](skills/sd-character-art/assets/scout/standing.png) · [举镜原画 PNG](skills/sd-character-art/assets/scout/binoculars.png) · [造型与提示词](skills/sd-character-art/assets/scout/README.md)

每格左边是前侧，右边是后侧，两边都朝画面右方。下表自动播放 WebP，点击动图可打开对应的 GIF。[手臂特写](skills/sd-character-art/assets/scout/motion/hands-60fps.mp4)放大展示举镜时的握法和匍匐时的换手。

| 跑动 | 跳跃 |
| :---: | :---: |
| [![跑动的正背视角，双脚交替触地和腾空](skills/sd-character-art/assets/scout/motion/run.webp)](skills/sd-character-art/assets/scout/motion/run.gif) | [![跳跃的正背视角，从下蹲蓄力到落地缓冲](skills/sd-character-art/assets/scout/motion/jump.webp)](skills/sd-character-art/assets/scout/motion/jump.gif) |
| **蹲下** | **匍匐前进** |
| [![蹲下的正背视角，屈膝停留后站起](skills/sd-character-art/assets/scout/motion/crouch.webp)](skills/sd-character-art/assets/scout/motion/crouch.gif) | [![匍匐前进的正背视角，双手交替向前伸](skills/sd-character-art/assets/scout/motion/crawl.webp)](skills/sd-character-art/assets/scout/motion/crawl.gif) |
| **站姿原画** | **举镜观察** |
| [![荒野侦察员的正背站姿](skills/sd-character-art/assets/scout/standing.png)](skills/sd-character-art/assets/scout/standing.png) | [![双手把望远镜从胸前举到眼前，观察后放下](skills/sd-character-art/assets/scout/motion/look.webp)](skills/sd-character-art/assets/scout/motion/look.gif) |

> 用 $sd-character-art 把这张角色设定画成朝右的 Q 版战斗小人，保持闭口浅笑。按每秒 60 帧制作跑动、跳跃、蹲下、匍匐前进和举镜观察。正背两面同步，每个动作各导出一张循环 GIF。

## 选择 Skill

| Skill | 主要用途 | 示例与指南 |
| --- | --- | --- |
| [SD 角色美术](skills/sd-character-art/SKILL.md) | 绘制正背两套 Q 版精灵，按服装拆件，制作骨骼动画和透明帧 | [角色分件](skills/sd-character-art/references/parts.md) · [蜜柑的靴口修正](skills/sd-character-art/references/rig.md#蜜柑的靴口错位) |
| [场景与物件美术](skills/sd-environment-art/SKILL.md) | 从场景参考中提取建筑、道具和遮挡层，区分可摧毁和不可摧毁的物件 | [维修铺拆解](skills/sd-environment-art/references/scene-analysis.md) · [物件破坏前后](skills/sd-environment-art/references/prop-states.md) |

## 安装到项目

克隆仓库后，从 `skills/` 将需要的完整子目录复制到目标项目的 `.agents/skills/`。角色 Skill 安装后的入口是 `.agents/skills/sd-character-art/SKILL.md`，场景 Skill 的入口是 `.agents/skills/sd-environment-art/SKILL.md`。两者可以独立安装。

角色 Skill 需要在请求中明确写出 `$sd-character-art`，以免和其他角色美术工具同时触发。[走路绑定](skills/sd-character-art/references/exorcist-sister-walk.md)和[全动作复核](skills/sd-character-art/references/exorcist-sister-v016.md)记录了红辫修女项目的制作过程。文中的本机路径仅供参考，复现案例需要另备原工程。使用自己的角色时可以直接按[绑定指南](skills/sd-character-art/references/rig.md)操作。

> 用 $sd-character-art 给这个角色绘制正背两套跑动动作，检查每一步裙摆与鞋的遮挡，输出透明 PNG。

> 用 $sd-environment-art 解析这张街区参考图。木箱可以打碎，路桩固定，请按角色比例绘制它们在游戏里的样子。

## 维护共用画风

修改[战斗画风规范](shared/battle-style.md)后，在仓库根目录运行 `python tools/sync_style.py` 更新两个 Skill 里的副本。运行 `python tools/sync_style.py --check` 可核对是否同步。项目的角色比例和装备以各自的定稿为准。
