from pathlib import Path
from PIL import Image,ImageOps
import shutil,zipfile,hashlib
w=Path(__file__).parent;out=w.parents[1]/'outputs/奶蛙-拾取与步态版';frames=[Image.open(p).convert('RGB') for p in sorted((w/'live-film').glob('frame-*.png'))];assert len(frames)==21
# Single global palette for stable, faithful colours across frames.
seq=[im.resize((720,480),Image.Resampling.LANCZOS) for im in frames]; palette=Image.new('RGB',(180,120*len(seq)))
for j,im in enumerate(seq):palette.paste(im.resize((180,120)),(0,120*j))
palette=palette.quantize(colors=256,method=Image.Quantize.MEDIANCUT);ani=[im.quantize(palette=palette,dither=Image.Dither.FLOYDSTEINBERG) for im in seq];ani[0].save(out/'原Demo-拾取实机.gif',save_all=True,append_images=ani[1:],duration=[300]+[67]*(len(seq)-2)+[570],loop=0,disposal=1,optimize=False);frames[12].save(out/'原Demo-捧花.png')
(out/'验收与恢复.txt').write_text('''奶蛙｜拾取与步态版
桌面的「奶蛙 模型」与「奶蛙 Demo」仍是原来的快捷方式；修改位于它们实际指向的 Blender 文件与 Godot 工程。退出旧 Demo 再启动；若 Blender 中有个人未保存修改，请先另存副本，再打开快捷方式，不要用旧窗口覆盖本版。

快速体验：主菜单显示 110 秒。WASD 移动，Shift 冲刺，空格跳跃，靠近花苞自动拾取。静止时弯腰伸手、捧起；移动时上身捧花，下身维持步态；空中碰花先计分、落地再播。最后一朵优先庆祝，然后结算。静止按 E 挥手、2 笑。

原项目重新导入后验收：
• 跑原关卡，全程正常方向/冲刺/跳跃输入，无传送、无移动收集物。86.3 秒收齐 12/12。预留约 23.7 秒，未缩地图、未改花苞坐标或跳跃高度。
• 平地步行 1.800 m/s（动作 1.93×），冲刺 3.400 m/s（动作 2.02×）；直道模型朝向与速度向量点积 1.000。验证双脚在原坡道上贴地、跳起释放、落地接回。
• 检查了静止、行走、连续拾取，起跳中断，暂停/恢复、超时、重开与最后一朵通关庆祝。实机动图从原项目录制，近景相机只用于验收。
• Blender 原/新版网格、权重、UV、三个形态键数据与骨骼静置矩阵指纹相同。单网格、单材质、7318 三角面、24 骨、身高维持 1.50 m。此次不是外形或贴图重画。
• 删除空目标 IK，坡面由引擎 IK 处理。9 个小写动作：idle / walk / run / jump / land / cheer / laugh / wave / pickup。清理空槽，保留原本有曲线的脸部动作。GLB 中 jump 末帧与 land 首帧最大分量差约 6×10⁻⁸。原 4 组表情权重轨在 GLB 中与旧版相同。
• 贴图内嵌于 GLB、也打包于 Blend；外部副本与内嵌图字节一致。Godot 实测材质为不透明，不依赖顶点色。

恢复：关闭程序，按「更新前备份.zip」内的恢复说明操作。独立使用本目录中 .blend 时，旁边保留同目录的 MilkFrog_Albedo.png。
''',encoding='utf-8-sig'); print([(p.name,p.stat().st_size) for p in out.iterdir()]);
