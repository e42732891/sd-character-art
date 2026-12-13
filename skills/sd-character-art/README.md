# 手游 SD 战斗角色美术 Skill

将 `skills/sd-character-art/` 整个复制到项目的 `.agents/skills/`。在请求中写明 `$sd-character-art`，提供设定或现有素材，并说明本次要制作或检查的范围。详见[制作流程](SKILL.md)。

分件、绑定和导出脚本使用 Python 和 Pillow。在本 Skill 目录运行 `python -m pip install -r requirements.txt` 安装依赖。

## 检查清单

只查本次交付涉及的项目。造型、动作与输出规格以当前项目的定稿和要求为准。

| 阶段 | 检查点 |
| --- | --- |
| [定稿](references/art-direction.md) | 按实际显示尺寸看轮廓和比例。切换视角或解除遮挡后，复核表情、左右侧和配件数量。 |
| [分件](references/parts.md) | 拼回中立姿，再看半屈和最大屈曲。检查肘膝外缘是否重线、内侧是否断开，掌根能否接回同侧前臂。 |
| [绑定](references/rig.md) | 分开检查骨长、相对转角和图层顺序。手脚接触点正确时，仍要核对腕口、鞋口与肢体的搭接。 |
| [动作](references/motion.md#看一遍动作再交付) | 左右两侧分别从肩看到指尖、从髋看到脚底。核对手掌朝向、握持、支撑、换层和动作衔接。 |
| [导出](references/export.md#验收与返修) | 回放交付文件，复核透明边缘、根点、时长、事件和循环。交付[双视角](references/views-export.md)时按同一时刻比对两面。 |
