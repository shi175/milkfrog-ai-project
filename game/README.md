# 奶蛙收集大作战

本工程使用 Godot 4.7.2、GDScript 和 Forward+。从项目管理器导入本目录的 `project.godot`，待资源导入完毕，按 F5。`main.tscn` 绑定 `scripts/PondLevel.gd`，关卡主体在运行时生成。

本版地图包括回亭斜栈桥、三道竞速灯门、三处芦荡掩护与弹射落点花靶。用 `tools/route_test.gd` 检查新增交互。

## 从源码构建

使用 Windows x86_64 版 Godot 编辑器。导出时安装与编辑器版本一致的 Windows 导出模板。本项目使用 `Windows Desktop` 预设，采用内嵌 PCK。`data/modes.json` 通过 `include_filter` 进入导出包。首次打开时，编辑器根据 `.import` 和 `.uid` 重建本地 `.godot` 缓存。

在工程根目录启动 PowerShell，将下面的路径替换为本机 Godot 控制台编辑器的实际位置。

```powershell
$godot = 'D:\_godot\Godot_v4.7.2-stable_win64_console.exe'
.\tools\project.ps1 -Godot $godot -Action Play
.\tools\project.ps1 -Godot $godot -Action Test
.\tools\project.ps1 -Godot $godot -Action Build
```

`Test` 先检查自由选关、键鼠输入与旧纪录，再运行四个玩法的回归。`Build` 生成 `build/nafrog.exe`。也可在编辑器选择「项目 → 导出 → Windows Desktop → 导出项目」。

## 目录入口

|位置|用途|
|---|---|
|`scripts/FolioMenu.gd`、`art/`|首页排版、四个可交互的篇目、当前成绩和底图|
|`scripts/Main.gd`、`scripts/UI.gd`|进入对局、暂停、回到首页、成绩持久化和 HUD|
|`modes/`、`data/modes.json`|每种玩法的规则、地图坐标、路线和目标|
|`scripts/Player.gd`、`models/`|运动控制、角色网格、骨架和导入动画|
|`scripts/PondLevel.gd`、`scripts/PondKit.gd`、`shaders/`|环境生成、场景几何和水面表现|
|`audio/`、`scripts/Audio.gd`|音源、音效播放、环境声层|
|`tools/`|构建入口、模型检查、玩法回归、实机采集和音频生成工具|

详见交付包内 `05 AI交接与验证/下一位AI请先读.md` 和 `源码导航.md`。交付时的测试日志与截图放在同一目录。
