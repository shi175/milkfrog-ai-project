# 实现说明（V2.0）

## 场景与主控架构

`game/main.tscn` 挂载 `scripts/PondLevel.gd`（继承 `Main.gd`）。主控读取 `data/modes.json` 配置并初始化角色、相机、音频与界面；六篇玩法通过 `MODES` 字典按需实例化，切篇或回首页时调用 `clear_mode()` 释放全部局内临时节点。玩家最佳成绩与评级（`best_time`、`best_score`、`best_grade`、`finished`）写入 `user://save.cfg`，六篇首开全部开放。

## 宏大荷塘环境与着色器

- `PondKit.gd`：通过 `MultiMeshInstance3D` 批处理生成三层重檐金顶莲心阁、四座桥头荷塘牌坊、四角临水水榭亭、翠竹林、垂柳与太湖石；利用 `SurfaceTool` 程序化构建双层 40 座桂林式喀斯特群峰与悬崖飞瀑。
- `PondLevel.gd`：管理四重实时大气（`morning`、`sunset`、`twilight`、`night`），并驱动水下 14 尾锦鲤群、16 盏漂浮河灯、14 只天际白鹤与 55 枚金色花瓣光尘。
- `shaders/morning.gdshader`：支持晨曦、暮色霞光、华灯初上与带闪烁星河/满月的星月夜空。
- `shaders/pond.gdshader`：基于整数格点哈希噪声实现实时涟漪、深度折射与屏幕空间倒影。

## 六大玩法模块

- `modes/Mode.gd`：共享收集物、苍鹭巡逻/警觉/追击/诱饵状态机与结算接口。
- `modes/Send.gd`：花篮 3 朵容量上限、斜栈桥回亭、移动荷叶与 3 朵秘藏金莲。
- `modes/Race.gd`：343 米样条水道、三道防刷青灯门、石墩近路与三落水失败边界。
- `modes/Night.gd`：青灯芦荡蹲伏遮挡、投石引鹭与携光侦察半径扩张。
- `modes/Launch.gd`：仰角/蓄力/风偏积分弹道预览、线段穿环判定与连中加分。
- `modes/Hop.gd`：14 片螺旋巨荷跳台（含金色弹簧叶、移动叶与 2 座空中驿站检查点）、10 颗晨露明珠（+2s 与轻身提速）及 17.8 米高空金冠天莲。
- `modes/Catch.gd`：华灯夜宴街机挑战，动态刷新祈福河灯、弧线跃水锦鲤与五彩灵珠（6 秒疾风提速+磁吸），支持连击倍率与 `Q`/右键蛙跃疾冲。

## 奶蛙 V2.0 角色资源

`blender/milkfrog.blend`（4K PBR）与运行时 `game/models/milkfrog.glb`（2K PBR）均为 **43,908 三角面、3 套独立 PBR 材质槽（Skin / Eye / Mouth）、24 关节骨架、3 表情形态键（Blink / JawOpen / Smile）及 10 段动作**（含新增 `dash`）。`MilkFrogGrounding.gd` 负责动画混合后的两节腿骨斜坡接地 IK，`MilkFrogPickup.gd` 负责行进间上身拾取动作叠加。
