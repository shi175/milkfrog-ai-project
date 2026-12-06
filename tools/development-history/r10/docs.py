from pathlib import Path
import shutil, hashlib, re
from PIL import Image,ImageDraw,ImageFont
r=Path(__file__).parent.resolve();d=Path('C:/Users/石骐瑞/Desktop/奶蛙收集大作战-完整交付');w=r.parents[1]/'outputs'/d.name; out=r/'release';out.mkdir(exist_ok=True)
def doc(rel):return (d/rel).read_text('utf-8-sig')
def put(rel,data,binary=False):
 f=out/rel;f.parent.mkdir(exist_ok=True,parents=True)
 if binary:f.write_bytes(data)
 else:f.write_text(data,encoding='utf8')
 return f
verify='05 AI交接与验证/';pic=verify+'实机画面/';titles=['首页','荷塘送花','顺流竞速','萤火夜潜','莲蓬弹射'];ids=['menu','send','race','night','launch']
for i,(id,title) in enumerate(zip(ids,titles)):
 assert ('err=0' in (r/'standalone'/f'{id}.log').read_text('utf8'));put(pic+f'{i:02} {title}.png',(r/'standalone'/f'{id}.png').read_bytes(),True)
for test in ('route_test','free_play','gameplay_regression'):
 v=(r/f'{test}.log').read_text('utf8');assert not re.search(r'^FAIL |SCRIPT ERROR|ERROR:',v,re.M);put(verify+test+'.log',v)
# Clear, readable real frame contact sheet.
poster=Image.new('RGB',(1496,1004),'#172b27');draw=ImageDraw.Draw(poster)
def font(sz):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
draw.text((40,17),'荷塘游记   /   四篇路线更新',font=font(33),fill='#f3e7c9');draw.text((1255,34),'2026.12.06',font=font(21),fill='#cbbd91')
for i,s in enumerate(ids[1:]):
 x=40+720*(i%2);y=86+450*(i//2);im=Image.open(r/'standalone'/f'{s}.png').resize((696,392),Image.Resampling.LANCZOS);poster.paste(im,(x,y));draw.text((x+1,y+401),f'0{i+1}   {titles[i+1]}   /   '+['斜栈桥回亭','青灯门抢时','芦荡隐蔽','花靶瞄准'][i],font=font(22),fill='#e8dbbd')
poster.save(out/'新版地图与玩法实机.jpg',quality=92,optimize=True)
report='02 项目报告/项目报告.html';h=doc(report)
reps=[('2026.12.05','2026.12.06'),('四篇荷塘游记，自由开局','荷塘游记：四篇路线更新'),('连采回补时间，苍鹭撞击会使花掉落并扣时。','新增斜栈桥连接荷叶末端与亭台。沿暖灯上坡，携花时可看距亭米数。'),('落水回到检查点，第三次落水结束本局。','主航道增设三道青灯门，从双灯之间通过各加两秒；漏门可以继续走。'),('携带数量越多，苍鹭的侦察距离越远。','青灯标出三处芦荡，在草丛内蹲伏可解除苍鹭警觉。已经开始的追击仍然有效。'),('每连续三次成功加两分，满连击为十六分。','目标叶显示同心花靶，预览环随落点偏差变色。每连续三次成功加两分。'),('选关检查通过 16 项，玩法回归通过 26 项。','16 项选关检查、26 项玩法回归和 16 项新版路线专项检查均通过。'),('95.2、99.2、98.5','98.5、100.5、100.9'),('报告首页截图取自该 EXE。','首页及四篇截图均取自该 EXE。'),('送花要区分篮中花与已交付数。竞速要区分障碍碰撞与落水，两者处罚各自计算。','斜栈桥有连续实体桥面，不需跳跃；竞速灯门可选，已得过奖励的门不能重复刷时。'),('弹射时，可同时参考空中采样点和落点预览环。','弹射时，绿色预览只表示预测落点在叶心 0.9 米内，仍需实际穿环。')];
for a,b in reps:
 assert a in h,a;h=h.replace(a,b)
put(report,h)
notes='''# 地图与玩法更新 · 2026-12-06

**版本识别**：送花出生点前是暖灯，拿起花后下方显示距亭米数；竞速 HUD 同时显示灯门与落水次数。四篇仍可自由进入，存档格式未改。

|篇目|新增可玩的内容|制作与约束|
|---|---|---|
|送花|最后一段荷叶与中央亭台之间新增可行走的斜栈桥；携花时亮起交付光环。|`send.return_bridge` 两点表示桥面的上表面。`RouteKit.footbridge` 共用同一局部基底生成木板和连续碰撞面；warm posts 和木栏是装饰。|
|竞速|主航道三处左右交错的青灯门。穿对门加 2 秒，错过不扣时，回档经过同一扇门不重复加。|`race.current_gates` 键值为归一化赛程和横向符号。`Race.cross_gates` 判里程跨越和横向偏差，走捷径不算跨门。|
|夜潜|三处青灯芦荡。圈内按住 Ctrl 蹲伏可躲过侦察、解除警觉；已经冲来的苍鹭仍需躲避或以 F 引开。|`night.refuges` 定义草丛中心；XZ 半径 2.45 米，高差容忍 0.85 米。`Night.seen` 只覆写视线检测，无全局无敌状态。点光照亮青灯近处，不投动态阴影。|
|弹射|当前目标叶显示同心花靶。预估距叶心不超过 0.9 米时落点环变绿；穿环后未踩中会显示偏差。|`Launch.tick` 从已有弹道预览计算水平误差。瞄准提示本身不加分，真实计分仍要求穿环并落叶。|

**复测**：在源码工程中执行 `tools/project.ps1 -Godot <编辑器路径> -Action Test`。`route_test.gd` 模拟不跳跃走过斜栈桥、竞速对门/错门/重复门、步行进入西侧芦荡及不同侦察状态，并核对弹射落点提示。完整战局测试保留在 `gameplay_regression.gd`。夜潜采齐八只的自动用例包含定位操作，不代表人工连续跑完整条潜行路线。

**拍摄**：独立程序追加 `--windowed --resolution 1280x720 --fixed-fps 60 -- --qa --shot=send` 可复拍斜栈桥。把 send 换成 race、night、launch 或 menu 可复拍其他场景。带截图参数的诊断运行不写入玩家存档，图片输出到 `user://shots/`。
'''
put(verify+'地图与玩法更新.md',notes)
for rel,marker,addition in [('00 先读我.txt','现在就玩','本版：12 月 6 日地图与玩法更新。送花走暖灯斜栈桥；竞速穿青灯门每门加 2 秒；夜潜可蹲入芦荡解除警觉；弹射用同心花靶判断落点。\n\n'),(verify+'下一位AI请先读.md','## 1','本版地图与玩法变更及调参入口请先读同目录的《地图与玩法更新.md》。新增专项测试 `tools/route_test.gd` 已接入 Test。\n\n'),('03 Godot完整工程/README.md','## 从源码构建','本版地图包括回亭斜栈桥、三道竞速灯门、三处芦荡掩护与弹射落点花靶。用 `tools/route_test.gd` 检查新增交互。\n\n')]:
 t=doc(rel);assert marker in t;put(rel,t.replace(marker,addition+marker,1))
nav=doc(verify+'源码导航.md');rxt=r'^## ((?:scripts|modes)/[^　\n]+\.gd)　([^\n]+)';rows=re.findall(rxt,nav,re.M);rows.append(('scripts/RouteKit.gd','可行走斜栈桥、芦荡、暖灯和青灯门的批量几何生成'));txt=nav.split('## ')[0]
for rel,role in rows:
 lines=(r/'project'/rel).read_text('utf8').splitlines();func=[(i+1,re.match(r'^(?:static )?func (\w+)',s)[1]) for i,s in enumerate(lines) if re.match(r'^(?:static )?func (\w+)',s)];txt+='## '+rel+'　'+role+'\n\n'+'、'.join(f'`{n}`（{i}）' for i,n in func)+'\n\n'
assert len(rows)>=17;put(verify+'源码导航.md',txt)
