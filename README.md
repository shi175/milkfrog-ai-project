# 奶蛙收集大作战 · Grand Lotus Edition V2.0

使用生成式 AI 辅助开发的 Godot 4.7.2 三维国风荷塘小游戏课程项目，包含**荷塘送花、顺流竞速、萤火夜潜、莲蓬弹射、青荷踏浪、锦鲤戏莲**六大首开任选玩法。

## V2.0 核心升级亮点

- **精细化 3D 奶蛙模型（Blender 5.3）**：Catmull-Clark 曲面细分至 **43,908 三角面**（21,962 顶点），拆分 **3 套独立 PBR 材质槽**（`MilkFrog_Skin` 丝绒肤质、`MilkFrog_Eye` 湿润清漆翡翠眼眸、`MilkFrog_Mouth` 缎面口腔），配套 **4K 源文件 / 2K 运行时 Albedo + Roughness + Normal 贴图**，完整保留 **24 关节骨架、3 表情形态键（Blink / JawOpen / Smile）及 10 段动作**（新增 `dash` 蛙跃前冲）。
- **壮观古风荷塘山水世界**：升级为**三层重檐金顶莲心阁**、四座桥头朱红**荷塘牌坊**、四角临水**水榭亭**与翠竹林、双层 40 座桂林式**喀斯特群峰**与悬崖飞瀑，加入水下巡游**锦鲤群**、漂浮河灯、白鹤群与飘落花瓣粒子。
- **四重实时大气氛围**：天空与水体着色器支持**晨曦金雾、霞光暮色、华灯初上、星月夜幕**（含闪烁星河与满月）。
- **六篇玩法首开任选**：保留并升级原有四篇，新增垂直巨荷弹跃攀登《青荷踏浪》与华灯夜宴街机连击《锦鲤戏莲》（支持 `Q`/右键蛙跃疾冲、连击倍增与疾风磁吸）。
- **实时 3D 绘卷界面**：主菜单直接呈现旋转 3D 荷塘全景 + 烫金双线框 + 朱红篆印 + 玩法简介卡；局内翡翠玻璃 HUD 内置进度条与可显隐按键提示栏（`H`）；结算弹窗带烫金 `S/A/B/C` 评级印章与一键“下一篇游记”。
- **73 项自动化回归零失败**：`verify_model` + `free_play`（22 PASS）+ `gameplay_regression`（35 PASS）+ `route_test`（16 PASS）全部通过。

## 目录结构

- 完整可编辑工程：[game/](game/) — 使用 Godot 4.7.2 打开 `game/project.godot` 按 F5 运行。
- 角色源文件：[blender/](blender/) — 含 4K 源文件 `milkfrog.blend`、PBR 贴图、自动化精修脚本及四视图渲染；运行时 GLB 位于 `game/models/`。
- 文档与验证：[docs/architecture.md](docs/architecture.md)、[docs/ai-development.md](docs/ai-development.md)、[docs/testing.md](docs/testing.md) 及 [实机画面与日志](docs/verification/)。
- 历史制作脚本：[tools/development-history/](tools/development-history/)。

## 六篇玩法与操作

| 篇目 | 氛围 | 目标 | 主要操作 |
| --- | --- | --- | --- |
| 01 荷塘送花 | 晨曦金雾 | 110 秒内交付 12 朵荷花（每篮 3 朵） | WASD 移动，Space 跳跃，Shift 冲刺，回三层莲心阁交花 |
| 02 顺流竞速 | 晨曦金雾 | 90 秒驾舟抵达 343 米终点（三次落水失败） | A/D 掌舵，Shift 划桨，Space 跃障，W 近路；青灯门各 +2 秒 |
| 03 萤火夜潜 | 星月夜幕 | 150 秒带回 8 只萤火 | Ctrl 芦荡隐蔽，F 投石引开苍鹭（3 枚石子） |
| 04 莲蓬弹射 | 晨曦金雾 | 12 次机会穿 10 环并落目标叶心（满分 16） | 鼠标瞄准，按住 Space 蓄力释放，A/D 空中微调 |
| 05 青荷踏浪 | 霞光暮色 | 95 秒沿 14 片螺旋巨荷登顶摘取金冠天莲 | WASD 移动，Space 跳跃，踩金色弹簧叶自动高跃，采晨露明珠 +2s |
| 06 锦鲤戏莲 | 华灯初上 | 90 秒连采河灯/跃水锦鲤/五彩灵珠（180 通关 / 300 S 级） | WASD 移动，Q / 右键蛙跃疾冲，连击最高 ×3 倍 |

## 复测命令

在 `game/` 目录执行：

```powershell
.\tools\project.ps1 -Godot <本机Godot控制台路径> -Action Test
```

## 范围说明

本项目为生成式 AI 辅助软件与三维内容工程实践，不包含自训练神经网络权重或损失曲线；巡逻、感知与玩法规则均由 GDScript 实现。
