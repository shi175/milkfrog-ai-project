# 测试方法与结果解释

以下统计读取交付包中的原始日志。下表为历史基准；发布前另完成一次隔离存档复测，结果见下文。

|日志|PASS 行数|末尾结果|
|---|---:|---|
|free_play.log|16|FREE PLAY FAILURES 0|
|gameplay_regression.log|26|QA TOTAL FAIL 0|
|route_test.log|16|ROUTE FAILURES 0|

完整日志位于 `verification/`。free_play 检查空存档、旧存档、鼠标和键盘进入四篇、暂停及无效 ID；gameplay_regression 检查四个玩法的规则、边界和参考弹射；route_test 检查桥面、灯门奖励、芦荡掩护与落点提示。

已有开发报告记录：送花自动输入三次约为 98.5、100.5、100.9 秒；竞速约为 71.7 秒；弹射十次参考解穿环落叶获得 16 分。这些数值属于当时配置的自动检查结果，不能当作玩家平均成绩或帧率性能测试。

夜潜的采集回归通过定位采集点触发实际碰撞并归巢，不等价于玩家从起点完整潜行。路线改变后需要追加人工游玩，观察可达性和难度。模型与画面的视觉质量也需要单独查看。

复测入口：在 `game/` 中执行 `tools/project.ps1 -Godot <本机Godot控制台路径> -Action Test`。导出前复测菜单、四篇、暂停和重新开始，之后在独立 EXE 中再次验证资源和存档。

## 发布前复测

使用仓库中的 `game/tools/project.ps1 -Action Test` 和 Godot 4.7.2 控制台编辑器，设置独立 APPDATA 与 LOCALAPPDATA 后完成资源导入和三组检查。日志见 [publish-retest.log](verification/publish-retest.log)。

结果：16 项自由选关、26 项玩法回归、16 项路线检查，共 58 条 PASS，三个失败计数均为 0，进程退出码为 0。

已知问题：自由选关测试退出时引擎报告 30 个 ObjectDB 实例泄漏和 5 个资源仍在使用。此结果证明所执行断言通过，不代表资源生命周期完全无问题；后续应使用 verbose 定位测试退出时未释放的引用。本次未修改原始玩法源码，也没有把无头测试当成新一次可视化试玩。
