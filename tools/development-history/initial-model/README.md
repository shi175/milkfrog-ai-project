# 奶蛙建模 v2 —— 骨架 + 动画 + 配色对齐参考图

按桌面 `奶蛙图片` 里的四视图（正 / 左 / 背 / 右），用**纯 Python 代码**建的低模角色，
v2 起带骨架和 6 段动画，直接给 `godot-demo` 用。

```
blender/
├── build_frog.py            建模 + 绑骨 + K 动画 + 导出 + 渲染，一次跑完
├── milkfrog.blend           生成物（可在 Blender 里继续改）
├── milkfrog.glb             生成物（Godot 用）
├── render/                  四视图 + 关键姿势检查图
├── build_frog_v1_backup.py  v1 原脚本（无骨骼，留作对照）
├── milkfrog_v1_backup.blend v1 原场景
├── debug_axes.py            量骨骼旋转方向的工具（见下文"坑"）
├── inspect_glb.py           解析 glb，打印骨骼/动画/材质清单
├── tune_light.py            单独调灯光曝光
├── sample_colors.py         采样渲染图的关键区域颜色
├── montage.py               把多张图拼成一张检查板
└── make_compare.py          生成 output/nafrog_compare.png 对比板
```

## 跑一遍

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$root = "D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace"

# 建模 + 绑骨 + 导出 + 四视图 + 姿势检查（约 2 分钟，Cycles CPU 24 采样）
& $b --background --python "$root\blender\build_frog.py" -- "$root\blender\milkfrog.glb" "$root\blender\render" poses

# 只要模型（不渲染）
& $b --background --python "$root\blender\build_frog.py" -- "$root\blender\milkfrog.glb" ""
```

改完记得把 `milkfrog.glb` 复制到 `godot-demo/models/`，并清掉 Godot 的导入缓存
（`.godot/imported/milkfrog.glb-*`），否则会继续用旧模型。

## 配色（对比参考图逐个取样定的）

| 部位 | 颜色 | 说明 |
|---|---|---|
| 身体 | `#F5C21B` | 参考图主体取样 `#F0CC3C / #E4C030`，这里取偏橙一档，渲染后正好落在这个区间 |
| 肚皮 | `#F7E7C8` | 奶白偏暖 |
| 手腕脚踝过渡 | `#9A7530` | 新增材质 `Frog_LimbMid`，做黄→棕的中间带 |
| 手掌脚掌 | `#4A3A22` | 深棕（v1 是墨绿 `#5C5630`） |
| 眼白 / 虹膜 / 瞳孔 | `#FCF9F0` / `#7FB04A` / `#14120E` | 未改，参考图里就是这个绿 |
| 嘴线 | `#2A2418` | 未改 |

渲染端另有两处调整，否则颜色对不上：
- `view_transform = "Standard"`（默认 AgX 会把高饱和黄压成奶白）
- `exposure = -0.95`、三盏面光 280 / 100 / 120（原 700 / 320 / 380 直接过曝）
- 实测输出 `#F8C830 / #F0C030`，与参考图 `#F0CC3C` 基本一致

## 骨架

16 根骨骼，`root → hips → spine → head`，四肢挂在 spine / hips 上：

```
root
└ hips ── spine ── head
   │        ├ arm_L ── forearm_L ── hand_L
   │        └ arm_R ── forearm_R ── hand_R
   ├ thigh_L ── shin_L ── foot_L
   └ thigh_R ── shin_R ── foot_R
```

**没有用自动权重**（`ARMATURE_AUTO`）：这模型是十几个独立壳体 join 起来的，
热扩散求解很容易失败。改成建每个部件时就写顶点组：

| 部件 | 权重 |
|---|---|
| 身体 / 肚皮 | 按 z 在 hips(0.92↓) / spine(0.92–1.30) / head(1.30↑) 之间 smoothstep 过渡 |
| 手臂管 | 肩根 55% 留给 spine（抬手不裂缝），其余按管上参数 t 分给 arm / forearm |
| 手 / 手指 | hand 100% |
| 腿管 | 腿根 50% 留给 hips，其余分给 thigh / shin |
| 脚 / 脚趾 | foot 100% |
| 眼睛 / 嘴 | head 100% |

## 动画（24 fps）

| Action | 帧 | 时长 | 内容 |
|---|---|---|---|
| `Idle` | 1–61 | 2.54 s | 呼吸起伏 + 轻微点头 |
| `Walk` | 1–25 | 1.04 s | 24 帧循环，迈步 + 反向摆臂 + 身体起伏 |
| `Run` | 1–19 | 0.79 s | 18 帧循环，摆幅更大、身体前倾 11° |
| `Jump` | 1–25 | 1.04 s | 蹲 → 起 → 收腿 → 伸腿 |
| `Land` | 1–17 | 0.71 s | 压扁（hips 缩放）再回弹 |
| `Wave` | 1–49 | 2.04 s | 右臂抬起挥三下 |

名字必须和 `godot-demo/scripts/Player.gd` 里 `_clip(&"Idle")` 这些调用**完全一致**，
否则 `animator.get_animation("Idle")` 会返回 null 直接报错。

## 关键参数在哪

| 想改 | 常量 |
|---|---|
| 身材（胖瘦/高矮/曲线） | `BODY_PROFILE` |
| 肚皮大小/位置/贴合厚度 | `BELLY_Z` / `BELLY_DTH` / `BELLY_DZ` / `BELLY_LIFT` |
| 眼睛位置/大小 | `EYE_X` / `EYE_Y` / `EYE_Z` / `EYE_R` |
| 嘴巴高度 | `MOUTH_Z` |
| 配色 | `C_BODY` / `C_BELLY` / `C_LIMB_MID` / `C_LIMB` / `C_IRIS` / `C_PUPIL` |
| 四肢粗细 | 各 `tube_geo` 调用的 `radii` 列表 |
| 四肢变色位置 | `ARM_BAND_T` / `LEG_BAND_T` |
| 骨骼位置 | `BONES` 列表（name, head, tail, parent, connected） |

## 踩过的坑

- **Blender 界面是中文**：脚本里一律按 `n.type == "BSDF_PRINCIPLED"` 找节点，不能按名字找。
- **骨骼旋转方向不能靠猜**：bone 的局部轴和世界轴不一致，`debug_axes.py` 会打印
  "绕世界 X/Y/Z 转 45° 后骨尾跑到哪"。实测右臂要绕世界 **+Y** 才是向外抬起（第一版写反了，
  挥手动作用了 -Y，手臂直接穿进身体里）。
- **Action slot**：Blender 4.4+ 的 action 有 slot，新建 action 后显式建 slot 更稳。
- **glTF 导出多动画**：`export_animation_mode="ACTIONS"`，6 个 action 各自成为一个动画；
  action 要 `use_fake_user = True`，否则可能被清掉。
- **`export_apply=True` 不会把 armature 修改器烘掉**（glTF 导出器只应用非骨骼修改器），可以放心用。
- 保存 `.blend` 时 Blender 会尝试写 `%USERPROFILE%\.thumbnails`，在受限沙箱里会报一条
  `OpenImageIO write failed`，不影响模型和导出。

## 对照参考图：这次**没动**的东西

这些地方 v1 就跟参考图对得上，v2 原样保留，避免"改坏了"：

- **身材曲线**：梨形、最宽处在 z≈0.86、总高 1.8 m、头身比 1:1.6 —— 四视图叠上去基本重合。
- **眼睛的位置、间距、大小**（`EYE_X=0.163, EYE_Z=1.607, EYE_R=0.097`），虹膜的绿也不对不上。
- **肚皮的椭圆形状与位置**（中心 z=0.95，半张角 0.88），只把贴片厚度从 13 mm 收到 8 mm，
  免得侧面看像贴了块板。
- **嘴巴的弧度与粗细**、**腿的粗细**、**96 段环向分辨率**。
- 朝向（-Y）、脚底贴地 z=0、单位米。

真要改形体，别动这些常量，改 `BODY_PROFILE` 和 `BELLY_*` 就够了。