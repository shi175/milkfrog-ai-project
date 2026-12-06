from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
import shutil,json,hashlib,zipfile,re
import numpy as np
w=Path('work/r7');out=Path('outputs/荷塘游记-玩法与视觉升级');root=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace/godot-demo');screens=out/'实机画面';screens.mkdir(exist_ok=True)
for n,src in {'模式选择':w/'game/shots/menu.png','荷塘送花':w/'game/shots/play.png','顺流竞速':w/'vis/race.png','萤火夜潜':w/'vis/night.png','莲蓬弹射':w/'vis/launch.png','结算':w/'game/shots/result.png','独立版启动验证':w.parent/'appdata/Godot/app_userdata/奶蛙收集大作战/shots/play.png'}.items():shutil.copyfile(src,screens/(n+'.png'))
canvas=Image.new('RGB',(1304,858),'#233730');draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24);small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
for i,(a,b) in enumerate([('荷塘送花','将花篮送回亭内'),('顺流竞速','驾叶过桥，绕障冲线'),('萤火夜潜','避开苍鹭，送萤归巢'),('莲蓬弹射','调整仰角与初速，穿环落叶')]):
 x=8+(i%2)*648;y=8+(i//2)*424;canvas.paste(Image.open(screens/(a+'.png')).convert('RGB').resize((640,360),Image.Resampling.LANCZOS),(x,y));draw.text((x+6,y+370),a,font=font,fill='#f5efe0');draw.text((x+133,y+378),b,font=small,fill='#c2ccba')
canvas.save(out/'四种玩法实机.jpg',quality=92)
get=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();manifest=json.loads((out/'部署清单.json').read_text(encoding='utf-8'));assert all(get(Path(f['path']))==f['sha256'] for f in manifest['changed']);assert all(get(root/n)==h for n,h in manifest['protected'].items());assert get(root/'build/nafrog.exe')==get(out/'奶蛙收集大作战.exe');assert not zipfile.ZipFile(out/'更新前备份.zip').testzip();assert not zipfile.ZipFile(out/'Godot工程源码.zip').testzip()
logs=['live-test.log','live-edge.log','live-nightwalk.log','live-orbitbench.log','persist-write-validation.log','persist-read-validation.log','export.log','live-shots.log'];
with zipfile.ZipFile(out/'回归记录.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in logs:z.write(w/n,n)
 for n in ['test.gd','edge.gd','nightwalk.gd','orbitbench.gd','persist.gd']:z.write(w/n,'tests/'+n)
for n in ('live-test.log','live-edge.log'):assert 'QA TOTAL FAIL 0' in (w/n).read_text(encoding='utf-8-sig');assert 'SCRIPT ERROR:' not in (w/n).read_text(encoding='utf-8-sig')
from PIL import ImageStat
av=lambda p:float(np.asarray(Image.open(p).convert('L')).mean());old=av(w/'image1.png');now=av(screens/'荷塘送花.png');print('luma',old,now)
notes=f'''# 奶蛙收集大作战 · 游玩与验收

桌面「奶蛙 Demo」打开已部署的工程。关闭先前的游戏窗口再双击快捷方式，出现四张模式卡片即可开始。独立 Windows x86-64 程序可直接双击。两种启动方式使用相同的游戏名称和存档位置，适用于同一 Windows 用户。

## 四种模式

| 模式 | 操作与目标 | 本机实测 |
|---|---|---|
| 荷塘送花 | WASD 移动，Shift 冲刺，空格跳跃。携带 1–3 朵后回到中央飞檐亭的金灯处自动上交。Ctrl 在浅水搜寻隐藏金莲。 | 连续三局送达 12/12，分别用时 95.2、99.2、98.5 秒。测试使用正常移动、冲刺和跳跃输入。 |
| 顺流竞速 | A/D 掌舵，Shift 划水，空格跳障。在岔口按 W 进入跳石近路。 | 343.07 米曲线，12 个控制点，5 个检查点，6 个加速环，12 个障碍。连续输入 71.7 秒抵达终点。检查点重生、近路成功与落水失败均通过。 |
| 萤火夜潜 | Ctrl 蹲伏，F 投石。身上萤火越多，苍鹭发现你的距离越远。把八只萤火送进中央亭内。 | 连续输入实跑 85.0 秒，带回 8/8，只受击两次。遮挡物后停留 10 秒的视线测试通过。 |
| 莲蓬弹射 | 鼠标控制水平角与仰角，按住空格蓄力，松开发射，空中可按一次 A/D 微调。看风向、金环和预计落点。 | 表 24 的十组角度和初速依次穿环并落叶，10 发得到 16 分，余 2 次。 |

每个模式结束一局即解锁下一张卡片，暂停或中途返回不会解锁。Esc 暂停，结算页可重试或返回模式选择。独立临时用户配置下已验证关掉程序再启动后分别读回 A、B 记录、C 解锁及 D 锁定状态。

## 实际工程值

- Godot 4.7.2，Forward+。步行 2.0 m/s、冲刺 4.2 m/s，走跑动作播放 2.15× 与 2.50×。携带后走速 1.84 m/s。体力上限 100，冲刺每秒消耗 30，平地恢复 25，荷叶上恢复 40。
- 主模式基础 110 秒，三幕按 4、5、3 朵开放。连采窗口 8 秒，单次最多奖励 6 秒。苍鹭命中扣 6 秒、掉落一朵。正式上交与三朵隐藏金莲分别记数。隐藏每朵在 A/B/C 判定中加 2.5 个百分点。
- 新增木廊桥、双层飞檐亭、石灯笼、可载人的六片荷叶、近岸花叶与芦苇、四角垂柳、远山和飞鸟。水面用深度、两层连续噪声、动态涟漪和屏幕空间反射。日间环境光 0.22，夜间 0.05。暖色主光角度为（−22°，−38°，0°）。
- 混合音轨包括常态、限时紧张、胜利、虫鸣蛙鸣与水声。拾取以花瓣、飞向 HUD 的花符、短暂停顿和拾取动作反馈。结算播放庆祝并绕拍。
- 当前工程角色使用 24 骨、7,318 个三角面、9 个动作和 3 个形态键。主模型、两张角色贴图、足部解算和原拾取蒙皮脚本均通过部署前后 SHA-256 一致性核对。
- 独立程序共 { (out/'奶蛙收集大作战.exe').stat().st_size:,} 字节，内嵌游戏包。直接启动导出的 EXE 已输出游玩截图。工程修改清单含 40 个文件的实际绝对路径、写入时间与哈希，见《部署清单.json》。

## 规格取舍与验收边界

- 文档基线写 75 秒、5.5/9.5 m/s，接手时原 Demo 已是 110 秒、1.8/3.4 m/s。本轮以当前文件接续开发，沿用既有动作名称和贴图。第 12 章提及的角色重雕属于独立美术环节。
- 规格一处写 1.5 秒满蓄力、6–14 m/s，另一处写每秒增加 8 m/s。采用 1.5 秒从 6 线性增长到 14 m/s。第 7.2.2 节允许跌水用同高程急流表现，当前采用该实现并附加两条泡沫带。三幕按采集进度自然推进，时间窗用于路线设计。
- 按表 15 保留了 8 秒内完成且零掉落的 S 级门槛。实测正常路线约 95–99 秒，实际游玩可争取 A 级。候选节奏模式 E 按第 7.5 节另行排期。
- 采用体积雾长度 56 米、密度 0.014、散射色 859db2、各向异性 0.28，日照对体积雾贡献 0.32。高密度暖雾曾遮住远处亭子的轮廓。现有画面仍采用程序化低模美术。两束独立体积照明已设置，出生画面中能否清晰分辨两束光，以及灯笼倒影的辨识度，保留为目视验收项。规格书原截图与新版截图的 8 位灰度平均值分别为 {old:.1f} 与 {now:.1f}，机位和 HUD 有差异。
- 本机 RTX 4060 Laptop GPU，1920×1080 窗口，3D 内部缩放 0.83，HUD 按输出分辨率绘制。在原工程主模式环视 30.0 秒，关闭垂直同步，平均渲染帧时间 2.78 ms、P95 5.16 ms、平均 GPU 时间 2.62 ms。测量范围为该机位环视，显示器实际刷新率与其他电脑的表现取决于硬件。此前原始质量测试约 44.3 ms/帧。

## 交付与恢复

《实机画面》含四模式、模式选择、结算和独立版截图。《回归记录.zip》保存自动测试脚本、引擎输出和性能记录；《Godot工程源码.zip》可解压后用 Godot 4.7.2 打开 project.godot。《更新前备份.zip》保留原脚本、配置及原 Windows 程序，恢复步骤写在压缩包内。
''';(out/'游玩与验收.md').write_text(notes,encoding='utf-8-sig');print('delivered',out.resolve())
