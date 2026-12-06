# 给下一位 AI 的开发交接

**第一件事是从首页直进第四篇。** 用这个动作确认手里打开的是本版工程。用户要求四篇首开任选，角色来自指定奶蛙参考，首页沿用荷塘亭影与左侧竖题。交付物既要能直接玩，也要让后来的人从源码重建。

本版地图与玩法变更及调参入口请先读同目录的《地图与玩法更新.md》。新增专项测试 `tools/route_test.gd` 已接入 Test。

## 1　认准正在修改的工程

离线交付副本在 `03 Godot完整工程`，入口是 `project.godot`。`01 可玩Demo` 是该版本的 Windows 导出物，运行时自带 PCK。用户原桌面上的「奶蛙 Demo」经 `play.bat` 启动另一份 Godot 工作工程。继续修改时可先在交付副本实验；交付新版本时，核对两份工程以及最终 EXE 的版本。仅替换 EXE 时，原快捷方式仍读取原工程脚本。

先读工程 README 并执行 `tools/project.ps1 -Action Test`，命令还需要 `-Godot` 参数指定编辑器路径。测试基准随包提供。改变玩法后先在编辑器复测，再从新导出的 EXE 打开首页。渲染与音效调整需要有显示输出的运行，规则和存档入口可在 headless 下检查。

## 2　沿一次点击追到一局结束

1. `main.tscn` 的根节点加载 `PondLevel.gd`。它继承 `Main.gd`，提供荷塘的环境、边界、地面与光照实现。`Main._ready()` 载入 JSON 和成绩，组装玩家、相机、音频和 UI，最后调 `_on_menu()`。
2. `UI._build_menu()` 实例化 `FolioMenu.gd`。每个 Button 绑定一个稳定 ID。鼠标经过或键盘切换时 `_select()` 更新金色标记和纪录，点击或按 Enter 时 `_activate()` 发出 `chapter_pressed(id)`。
3. `Main.select_mode(id)` 同时查 `cfg` 和 `MODES`。二者都存在才启动。新旧档、最好成绩、之前是否完成，由 `ConfigFile` 分别保存；四篇的进入条件只取决于 ID 已注册。首页标签与右侧状态直接从名称和玩法短语生成。
4. `_start_round()` 先清理上一局，设置场地、出生点、相机、体力与计时，实例化对应模式并调用 `setup(self, cfg[id])`。约 1.2 秒的开场后允许输入，随后 `begin()`。每次物理更新调用 `mode.tick(dt)`，HUD 从当前模式读取数据。
5. 对局结束调 `_end_round(win)`。此时记录 `finished`，胜局再更新最快时间和最高分。主控统一处理结算与庆祝。`_on_menu()` 释放临时模式节点、恢复正常时间倍率和鼠标，刷新首页。

### 以送花为例

收集对象是带球形碰撞区的 `Area3D`。`Collectible.gd` 将接触交给当前模式的 `can_take()` 和 `on_pickup()`。飞向 HUD 的小花提供视觉反馈。游戏里的数量分两处存放：`carried` 是篮中花，`level.score` 是已交付数。第三朵填满花篮时，第四朵应继续留在地图上。离开拾取点走到亭内，`on_deliver()` 才清篮并增加总分。调拾取半径、地形坡度、花篮上限后同时重测这三个环节。

## 3　改动应该落在哪里

|想改变的内容|修改位置与验证|
|---|---|
|改每局时长、出生点、固定标记|编辑 `data/modes.json` 的相应 ID，三维坐标按 `[x,y,z]`，竞速样条点按现有二维格式。确认导出包也能加载 JSON。|
|改送花位置|核对 `send.items` 和 `send.leaves`，`Send.setup` 首幕生成 4 朵，其后根据已交付加在篮数量触发下一幕。移动荷叶与部分花在 `tick()` 内同步，改初始坐标后要走一遍路线。|
|改竞速|样条、道具和检查点来自 JSON，`Race.tick` 按赛道里程 `along` 和横向偏移 `side` 推进。更改赛道后复测检查点回退、近路、水面边界与终点。|
|改潜行|`Night.tick` 处理蹲伏、石子和归巢。`Mode.seen` 处理视觉距离、角度和视线遮挡，`think_birds` 逐帧驱动巡逻。调整感知后测试贴掩体和空旷区域。|
|改弹射|环、发射台和参考角度在 JSON。`Launch.direction`、`wind_integral`、`tick` 分别控制发射方向、预览风偏和轨迹。改变重力时一起检查预览、穿环线段判定、落叶判定和十发参考解。|
|改标题或目录|`art/folio_title.png` 是透明题字，`folio_pond.webp` 是无菜单文字的背景，篇名、记录、指示菱形与页脚由 `FolioMenu.gd` 生成。设计基准 1280×720，`_fit` 居中缩放。|
|改音频|`audio/` 储存可用 WAV，`Audio.gd` 分配音效和控制声层。基础音效可由 `node tools/gen_audio.mjs <输出目录>` 生成；荷塘声层由 `python tools/gen_pond_audio.py <输出目录>` 生成，后者使用 NumPy。先输出至临时目录试听。|

## 4　角色制作与导入约定

从 `04 Blender角色源文件/milkfrog.blend` 继续编辑，贴图放在同目录。游戏中实际载入 `models/milkfrog.glb`。本次读出其单个网格有 7,318 个三角面、24 个关节和 3 个形态键，名字为 `Blink`、`JawOpen`、`Smile`。GLB 内嵌 PNG。动作名全部小写，包含 `idle`、`walk`、`run`、`jump`、`land`、`pickup`、`cheer`、`wave`、`laugh`。

1. 先复制工作母版。在正侧面看轮廓，在弯膝、摆臂、双手拾取和眨眼姿势下检查穿插。用户希望骨骼接近人的关节结构、手臂与躯干能独立运动。修改权重后应同时看静止与运动状态。
2. 导出 GLB 时选角色蒙皮网格与骨架，启用蒙皮、形态键、动画和 Actions 模式。新文件先输出到临时目录。导入工程后用 `tools/verify_model.gd` 打印动画名、骨架和网格，再替换正式资源并保留工程中已有的导入设置。
3. `Main._build_player()` 给模型子节点绕 Y 轴转 180°。检查正向行走、转身、相机跟随，再决定是否需要调整朝向。`Player.gd` 默认步速 2.0、冲刺 4.2，动画播放率由运动逻辑计算。
4. `MilkFrogGrounding.gd` 在动画混合后按脚掌接触点修正腿骨。它依赖 `Hips` 与左右 `UpperLeg / LowerLeg / Foot` 的名称。`MilkFrogPickup.gd` 让行走中拾取使用上身动作，双腿继续走。改骨名、动作曲线或拾取时长时，复测斜坡站立、移动拾取、静止拾取和庆祝返回。

## 5　持久化与兼容

`user://save.cfg` 是本机玩家成绩。保存键位于 `modes/<id>` 段，含 `best_time`、`best_score`、`finished`。历史 `best/time` 可回显为送花的 `legacy_time`。前三篇在首页显示最快秒数，弹射显示最高分。首次启动无纪录时显示横线。验收用独立测试档或 `--qa`，主控在 QA 模式不写回玩家存档。

## 6　复测范围与故障定位

- `free_play.gd` 每轮清空内存成绩，按弹射、夜潜、竞速、送花倒序模拟真实鼠标点击；还测试键盘环绕、暂停、旧成绩和未知 ID。预期最后一行 `FREE PLAY FAILURES 0`。
- `gameplay_regression.gd` 连续模拟三轮送花路线，验证负重限制与苍鹭惩罚。竞速覆盖抵达终点及三次落水。夜潜以移动到采集点触发真实碰撞，覆盖石子、归巢与三次受击。弹射使用参考角度与蓄力输入完成全部十环。预期最后一行 `QA TOTAL FAIL 0`。
- 夜潜自动测试会直接定位到收集点。改夜图通路或苍鹭巡逻路线时，需要再完整走一遍。当前测试机使用 Windows x64 和 RTX 4060 Laptop，其他硬件的帧率需要另测。
- 工程正常而导出包无法进局，先检查 `export_presets.cfg` 的 `data/*.json`、`models/milkfrog.glb` 的导入日志以及预设是否内嵌 PCK。底图或角色贴图异常时，从 `.import` 中的 `source_file` 和编辑器导入日志查起。
- 需要重拍时，先建输出目录，再运行 `Godot --path . --windowed --resolution 1280x720 --fixed-fps 60 --script res://tools/capture_chapters.gd -- <截图目录绝对路径> --qa`。首页截图另用 `-- --qa --shot=menu`，编辑器写入 `shots/menu.png`，独立版写入 `user://shots/menu.png`。

给下一位接手者：改完后请从玩家的入口重新打开程序，告诉用户哪个文件已经生效。把能复现的步骤、对应的日志和实际看到的画面一起留下。
