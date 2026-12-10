# 测试方法与验证结果（V2.0 · 2026-12-10）

以下统计来自 2026 年 12 月 10 日在 Godot 4.7.2 无头模式（`--headless --fixed-fps 60 --audio-driver Dummy -- --qa`）下的真实复测日志（完整日志保存于 `docs/verification/`）。

| 测试脚本 / 日志 | PASS 条数 | 末尾结果 | 覆盖范围 |
| --- | ---: | --- | --- |
| `verify_model.log` | 完整校验 | `VERIFY_OK in 98 ms` | 3 套 PBR 表面、24 根骨骼、10 段动作与 27 轨面部表情 |
| `free_play.log` | 22 | `FREE PLAY FAILURES 0` | 六篇首开任选、真实鼠标点击、键盘导航、暂停、旧档兼容与无效 ID 拦截 |
| `gameplay_regression.log` | 35 | `QA TOTAL FAIL 0` | 送花三轮连续通关、竞速 343m 与三落水、夜潜潜行/投石/归巢、弹射十发满分 16 分、踏浪弹簧叶/驿站/明珠/登顶、捕星蛙跃/连击/300 分 S 级 |
| `route_test.log` | 16 | `ROUTE FAILURES 0` | 斜栈桥无跳步行、竞速灯门加时防刷、夜潜芦荡遮挡与非无敌边界、弹射落点预测与切篇清理 |

**合计**：**73 项自动化断言全部通过，0 失败，全进程退出码为 0**。同时完成 7 张 1280×720 RTX 4060 Vulkan Forward+ 实机画面采图（`docs/verification/实机画面/`）与独立 Windows x64 Demo（`milkfrog-demo.exe`）零报错导出。

## 复测入口

```powershell
cd game
.\tools\project.ps1 -Godot D:\_godot\Godot_v4.7.2-stable_win64_console.exe -Action Test
```
