# 奶蛙收集大作战 V4.1

内蒙古大学机器学习课程综合实验项目。作者：石骐瑞（0241123148）。

基于 Blender 5.3、Godot 4.7.2 和 Python scikit-learn。包含六种玩法、角色装扮、狂笑声波、竖屏出片室与机器学习辅助交互。

## 本次更新

- 读取 35 秒奶蛙参考视频，调整面部、捂肚、抱头、后仰倒地与起身节奏。
- 修复眼睑拉伸与嘴部黄色皮肤穿插，保留独立牙齿、舌头和眼睑。
- 修复 Demo 眼睛消失：程序眼睛的中心坐标改为 glTF 导出后的 UV 坐标，恢复虹膜、瞳孔及高光。
- 狂笑 `laugh` 为 5.50 秒，笑倒 `laugh_flop` 为 7.75 秒；同步笑声、气泡和第 112 帧落地效果。
- 模型包含 27 根骨骼、8 个表情形态键、11 段动画、5 个材质表面、44,920 个三角面，GLB 约 2.07 MiB。

![Demo 睁眼核验](docs/verification/face-motion-20261210/新版Demo睁眼核验.png)

## 下载与运行

[Windows Demo 和源码发布包](https://github.com/shi175/milkfrog-ai-project/releases/tag/v4.1.0)。解压 Windows ZIP，运行 `milkfrog-demo.exe`，无需安装 Godot。

源码：使用 Godot 4.7.2 导入 `game/project.godot`；模型：使用 Blender 打开 `blender/milkfrog.blend`（贴图已打包）。WASD 移动，空格跳跃，2 狂笑，4 或长按 2 笑倒。

[实验报告 PDF](docs/机器学习实验报告.pdf) · [可编辑 Word](docs/机器学习实验报告.docx) · [动作视频](docs/verification/face-motion-20261210/奶蛙脸部与动作优化演示.mp4)

## 验证范围

本轮验证 320 个动画采样帧的有限坐标与地面高度，最低约 0.003 m；这不等于证明所有身体自碰撞均不存在。Godot 检查全部 11 段动作、动作时长、眼部 UV 中心、落地效果和结束后的操作恢复，并观察实际渲染截图。Windows 导出版本另行进行启动检查。

运行针对性检查：`godot --path game --resolution 1280x720 --script verify_face_motion.gd`。截图写入 `user://face_motion_verification/`。

[本轮验证记录](docs/verification/face-motion-20261210/)；之前的全关卡和性能数据属于历史测试，本轮未重复测量，不承诺所有场景持续 60 FPS。

## 机器学习数据说明

`ml/train_adaptive_difficulty.py` 中 2,448 条记录全部来自模拟器：2,400 条 synthetic_bot，48 条额外 synthetic_pilot。旧名称 pilot_human 是错误标签，不能视为真人试玩证据，本轮已纠正字段与报告。模型权重和指标数值未重新训练或重算。

既有逻辑回归合成留出集 AUC 0.9269、准确率 85.56%、Brier 0.0980。消融图中的“心流”“流失”属于模拟阈值统计，不能据此推断真实心理体验或真人流失。实际游戏 telemetry 接口可用于后续规范采集。

## 目录

- `blender/`：可编辑模型、GLB、贴图和历史制作脚本。
- `game/`：Godot 源码、字体、六种玩法、ML 权重及检查脚本。
- `ml/`：训练与模拟消融代码、历史指标和图表。
- `docs/`：更新后的报告、演示视频、截图及验证记录。
- `deep-learning/`：原有四次深度学习实验报告。

本项目用于课程展示；参考角色、视频及第三方素材的版权归各权利人所有，公开源码不代表取得这些素材的商业授权。
