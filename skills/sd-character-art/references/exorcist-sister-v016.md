# 红辫修女 V016 全动作复核

本机素材根目录为 `D:/work/assets/game-asset-library/characters/exorcist-sister/2d/sd-cel/`。本例工程在 `animations/crimson-vigil/v016/`。V012 是独立保留的早期可用版本。两套工程均可直接打开 `index.html`。本文记录 V016 的处理方法，换角色时重新确定骨点、姿态和遮挡侧。

## 选择正确的输入

| 识别字段 | 制作与检查入口 |
| --- | --- |
| `layers`、`actions` | 本技能 [render_rig.py](../scripts/render_rig.py) 和 [check_stride.py](../scripts/check_stride.py)，见[步态检查](rig.md#步态检查) |
| `bones`、`jointed_legs`、`slots_back_to_front` | [早期走路工程](exorcist-sister-walk.md)的 `source/render.py` |
| `fps`、`parts`、`sets` | V016 的 `source/build.py` 由拆件和动作源码生成 `source/rig.json`，再由 `source/export.py` 导出 Godot 资源 |

V016 正面、背面、基建各 11 段，共用 77 张贴图。动作的同名 ID 可能代表不同的步态。例如战斗组 `Move` 是疾行，基建组 `Move` 是散步。先在播放地址的片段中指定组和动作，例如 `index.html#front/Move`、`index.html#back/Move` 和 `index.html#base/Pray`。空格暂停，左右方向键逐帧，B 看骨架，M 看网格。返修前确认具体视角和问题相位。

## 返修时先看哪里

| 问题 | 先看成品 | 处理和复查 |
| --- | --- | --- |
| 比例失真、手脚大小不一 | `source/art/pose-b3.png`、`preview/parts.png` | 保留选中的头身和袖宽。手、靴稍大，小腿用平顺轮廓，鞋面朝前且略露侧面。姿势草稿先与定稿同尺度叠看。 |
| 靴口偏斜，交叉时脚似乎脱开 | `preview/steps.mp4`、`qa/rigid-legs.json` | `source/boots14.js` 将靴口中心对准小腿轴。髋膝、膝至靴口、靴口至鞋底分别为 207、139、136 个原画单位。区分整段随腿后收的倾角和靴相对小腿的偏角。 |
| 后摆、举臂时接缝显眼 | `preview/joints.png`、`qa/seams.json` | 先检查两段的公共关节，再看内部封口线和外缘。正背分别确定近臂与远臂。共同持物的双腕用物体局部坐标检查，保持各自相对位置。 |
| 祈祷像握拳、伸展时袖子突然压住头发 | `preview/details.gif`、`preview/braids.png` | `source/braid15.js` 把每侧发辫分为上中下段、发带、发尾。`source/rigging.js` 安排手腕先经过发尾再收向胸前。合掌看掌面接触，伸展保持颈线，在臂长允许的位置停下。 |
| 坐下时腿片从腰后穿出 | `preview/contacts.png`、`qa/seat-clearance.json` | 保持双膝靠近，待裙摆遮住大腿上端后切换同轴裁片。起身先前倾再伸腿，检查坐下、小憩与起身的中间姿势。 |
| 招手显得僵硬或身体后仰 | `preview/wave-run.mp4`、`qa/wave-run.json` | 站稳后舒展挥手侧手臂，幅度来自肩、肘和手腕的协调，头和躯干保持平衡。 |

`qa/layer-transitions.json` 在祈祷、伸展、坐下与起身的 6 个切换点，用同一姿势分别渲染前后层序，并对照相邻采样帧。可定位一闪而过的遮挡跳变。若同姿势对比一致，动作仍然穿插，回查运动路径。

例如复查合掌时袖片突然盖住发辫，先定位 `base/Pray` 的零基第 4→5 和 55→56 帧。检查 `source/rigging.js` 的 `armTrack` 在收手与放手时是否都让腕绕开发尾，再看 `A.gather > .207` 触发的层序变化是否落在安全时机。用 `qa/gesture-layers.json` 核对图层，用 `qa/base-poses.json` 核对掌面接触。这个阈值由本版的编发轮廓和手臂路径决定，换造型后需要重新定位。

## 区分换脚和向前跑

`preview/run.gif` 以移动地标展示同速正背面。`source/stride16.js` 分别记录鞋底中心横坐标、真实鞋底最低点离地量、靴与两段腿骨的角度。只把支撑期的受力位置对准地面，提踵后让接触点滚向前掌。回收时脚跟向后，随后膝盖前送、小腿展开，前脚越过本侧膝点再落下。躯干随髋整体前倾。

本例每秒 30 帧，起步和急停各 12 帧，循环 24 帧，两腿相差 12 帧。先跟踪每条腿是否有领先相位，再检查领先时是否向前伸。即使两脚已轮换，若两条小腿长期并排向后，也会读成横挪。用换脚时的脚底高度差检查遮挡，允许画面投影短暂重叠。

`qa/run-gait.json` 在局部变换插值后每帧采 8 次。正背面各 192 个循环样本，双脚离地约占 26%，小腿同向且夹角不超过 10° 的样本约占 7%。起步、循环、急停相接的关节位置差为零，仍需检查速度连续性。以上数据只解释这个角色的结果。换帧率、视角或步速时，按新画稿重判节拍。

## 复核与导出

从 V016 目录运行下面的检查，依赖 Python、NumPy、Pillow。输入只读，报告写到临时目录，保留原有验收记录。

```powershell
python -X utf8 -B source/run_check16.py . --out D:/work/temp/sd-art-checks/qa-v016-recheck.json
```

需要改动时先在工作副本编辑 `source/motion.js`、`source/rigging.js` 或对应部件脚本。修改动作源码后，直接重建，手改烘焙出的 JSON 会在下次构建时丢失。另需 Playwright、Chrome，视频预览需要 FFmpeg。按副本的 README 运行预览导出。下列命令在副本根目录执行，遇到失败先处理对应报告。

```powershell
python -X utf8 -B source/build.py
if ($LASTEXITCODE -ne 0) { throw '检查 qa 目录中的构建报告' }
python -X utf8 -B source/export.py .
if ($LASTEXITCODE -ne 0) { throw '导出失败' }
python -X utf8 -B source/viewer_check.py
```

用 Godot 4.7.2 在副本的 `godot/` 中执行 `godot --headless --import` 和 `godot --headless --script res://verify.gd`。如果 Godot 未加入 PATH，在 PowerShell 中用 `& "实际的 Godot 控制台程序完整路径"` 代替每条命令中的 `godot`。保留与 `godot/` 同级的 `source/rig.json` 供验证。用 `qa/alignment.json` 中的 `rig_sha256` 确认检查对应当前的 `source/rig.json`。查看验证程序输出的动作数、关节与顶点误差，另在播放器中看实际合成和起停。原工程的 `qa/godot.log` 记录了 33 段动作、1,266 个源姿势。只改走跑时，应另比对未指定动作的数据。
