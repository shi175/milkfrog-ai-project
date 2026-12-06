# 奶蛙收集大作战

使用 AI 辅助开发的 Godot 三维小游戏课程项目，包含荷塘送花、顺流竞速、萤火夜潜和莲蓬弹射四种玩法。四篇首次启动即可任选。

## 演示与报告

- [下载 Windows x64 Demo](https://github.com/shi175/milkfrog-ai-project/releases/tag/v1.0.1)：下载 ZIP 并解压，运行 `milkfrog-demo.exe`，无需安装 Godot。
- [阅读完整项目报告 PDF](docs/project-report.pdf)：开发过程、实现说明、画面和测试分析。
- [AI 辅助开发过程](docs/ai-development.md)、[验证与已知问题](docs/testing.md)。

![四种玩法首页](docs/verification/实机画面/00%20首页.png)

## 从这里开始

- 完整可编辑工程：[game/](game/)，使用 Godot 4.7.2 打开 `game/project.godot`，按 F5 运行。
- 角色源文件：[blender/](blender/)，保留 `.blend` 及同目录贴图；运行时模型在 `game/models/`。
- 构建与测试：[game/README.md](game/README.md)。将其中 Godot 路径替换为本机安装位置。
- 实现说明：[docs/architecture.md](docs/architecture.md)。
- AI 使用与开发记录：[docs/ai-development.md](docs/ai-development.md)。
- 测试证据：[docs/testing.md](docs/testing.md) 及 [原始日志与实机图](docs/verification/)。
- 历史制作脚本：[tools/development-history/](tools/development-history/)。这些脚本保留当时目录假设，阅读用途和路径后再运行；运行最终游戏不依赖它们。

## 操作

|玩法|目标|主要操作|
|---|---|---|
|荷塘送花|110 秒内交付 12 朵花，每篮最多 3 朵|WASD 移动，空格跳跃，回中央灯亭交花|
|顺流竞速|90 秒内抵达终点；三次落水失败|A/D 掌舵，Shift 划桨，空格跃障；灯门各加 2 秒|
|萤火夜潜|150 秒内收集并带回 8 只萤火|Ctrl 蹲伏，F 投石；每局 3 枚石子|
|莲蓬弹射|12 次发射机会，穿环并落上目标叶计分|鼠标瞄准，空格蓄力并释放，A/D 空中微调|

## 深度学习课程实验（实验一～四）

同一门课程的四次深度学习实验，报告与可运行代码单独放在 [deep-learning/](deep-learning/)：

- 实验报告：[deep-learning/reports/](deep-learning/reports/)，四份 PDF 共 45 页（A4、统一模板，含界面截图、代码分析与逐类结果）。
- 完整代码：[deep-learning/code/](deep-learning/code/)，四个实验的 `lab1.py`～`lab4.py` 与共用工具 `lab_utils.py`、语料 `corpus.txt`。
- 环境、运行命令与结果摘要：[deep-learning/README.md](deep-learning/README.md)。

## 复现与范围

最终工程包含资源、着色器、音频生成脚本及自动检查脚本。Windows 可执行文件可按工程 README 自行导出；原始 EXE 约 106 MiB，不作为源码文件提交。

本项目是生成式 AI 辅助软件开发实践。当前交付不包含机器学习训练数据、训练循环或模型权重，也不提供准确率、损失曲线等训练结果。游戏巡逻和感知行为由 GDScript 规则控制。

发布前使用 Godot 4.7.2 在隔离存档目录重跑三组测试：58 项通过，零断言失败，退出码 0。自由选关测试退出时有 30 个 ObjectDB 实例与 5 个资源未释放的告警，保留在复测日志中，未将其表述为无告警通过。

角色参考与既有美术素材的完整权利链尚未核实，本仓库不附加覆盖全部素材的开源许可证。课程展示之外的再分发或商业使用需分别确认素材授权。
