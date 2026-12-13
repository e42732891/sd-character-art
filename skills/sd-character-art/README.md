# 手游 SD 战斗角色美术 Skill

用 ImageGen 为同一个角色绘制正背两个视角的 2D 赛璐璐精灵。按服装和动作规划关节分件、补画和遮挡，再用骨骼动画或逐帧替换制作游戏需要的动作。制作流程见 [SKILL.md](SKILL.md)。

## 荒野侦察员

[播放 60 fps 动作合集](assets/scout/motion/actions-60fps.mp4) · [正背站姿 PNG](assets/scout/standing.png) · [举镜原画 PNG](assets/scout/binoculars.png) · [造型与提示词](assets/scout/README.md)

每格左边是前侧，右边是后侧，两边都朝画面右方。下表自动播放 WebP，点击动图可打开对应的 GIF。

| 跑动 | 跳跃 |
| :---: | :---: |
| [![跑动的正背视角，双脚交替触地和腾空](assets/scout/motion/run.webp)](assets/scout/motion/run.gif) | [![跳跃的正背视角，从下蹲蓄力到落地缓冲](assets/scout/motion/jump.webp)](assets/scout/motion/jump.gif) |
| **蹲下** | **匍匐前进** |
| [![蹲下的正背视角，屈膝停留后站起](assets/scout/motion/crouch.webp)](assets/scout/motion/crouch.gif) | [![匍匐前进的正背视角，双手交替向前伸](assets/scout/motion/crawl.webp)](assets/scout/motion/crawl.gif) |
| **站姿原画** | **举镜观察** |
| [![荒野侦察员的正背站姿](assets/scout/standing.png)](assets/scout/standing.png) | [![双手把望远镜从胸前举到眼前，观察后放下](assets/scout/motion/look.webp)](assets/scout/motion/look.gif) |

[看手臂特写](assets/scout/motion/hands-60fps.mp4)。前 3.8 秒跟着两只手看望远镜从胸前抬起、贴眼和放下。后半段看匍匐换手，掌心朝地，指腹先后接触地面。[逐个查看帧数、时长和检查要点](assets/scout/README.md#动作预览)。

## 安装与使用

将仓库中的 `skills/sd-character-art/` 整个复制到项目的 `.agents/skills/`。安装后在项目中调用 `$sd-character-art`，并附角色设定图或已确认的造型。

> 用 $sd-character-art 给这个角色制作待机和跑动。正背两套素材保持一致，补上起跑过渡，服装和头发按移动方向摆动。交付透明 PNG 和 GIF 预览。

角色分件、绑定及导出工具使用 Python 和 Pillow。在本 Skill 目录运行 `python -m pip install -r requirements.txt` 安装依赖。处理自己项目的素材时，可查阅[服装与分件](references/parts.md)、[骨骼绑定](references/rig.md)和[正背视角导出格式](references/views-export.md)。
