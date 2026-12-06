# 实现说明

## 场景和控制流程

`game/main.tscn` 加载 `scripts/PondLevel.gd`，后者继承 `Main.gd`。主控读取 `data/modes.json`，创建角色、相机、音频和界面。`FolioMenu.gd` 发出章节 ID，`select_mode()` 检查配置和模式注册表，随后初始化本局场景、计时、输入和相机。

主控负责菜单、游玩、暂停与结算。每个玩法的规则独立保存在 `modes/`。更换模式时清理临时节点，避免前一局对象影响后一局。成绩通过 `ConfigFile` 写入 `user://save.cfg`，成功后更新最快时间或最高分。

## 玩法模块

`Send.gd` 区分篮中数量和已交付数量，花篮上限为三朵，回到中央亭台才增加总分。`Race.gd` 按路线里程与横向偏移推进，并处理检查点、落水和灯门奖励。`Night.gd` 处理蹲伏、投石、携带萤火及归巢，基础模式中的视觉距离、角度和遮挡检查驱动巡逻鸟行为。`Launch.gd` 结合方向、蓄力、重力和风偏计算弹道，成功必须同时满足穿环和落叶条件。

## 角色资源

最终运行时 GLB 的交付检查记录为 7,318 个三角面、24 个关节、3 个表情形态键和 9 段动画。动作包括 idle、walk、run、jump、land、pickup、cheer、wave、laugh。Blender 源文件与外置贴图保留在 `blender/`。

模型方向在引擎中校正。`MilkFrogGrounding.gd` 在动画混合后修正下肢接地；`MilkFrogPickup.gd` 让行进拾取时上身执行动作、下身继续步态。动画速度需要与角色移动速度协调；不得只提高移速而忽略滑步现象。

## 美术与音频

`PondKit.gd` 构造亭、桥、荷叶与灯等几何对象，`shaders/` 控制水面等效果。菜单的背景和题字在 `art/`，交互标签由界面脚本创建。`Audio.gd` 管理声效与环境声层；`tools/gen_audio.mjs`、`tools/gen_pond_audio.py` 保留音源生成入口。

函数导航见 [源码导航](verification/源码导航.md)。原交接笔记保留开发背景，其中的后续开发建议是资料内容，运行前应自行审阅。
