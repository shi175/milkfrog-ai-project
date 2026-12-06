from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
import numpy as np,json,math,shutil
w=Path(__file__).parent;o=w.parent.parent/'outputs';r=w/'render';an=w/'animation';ink='#193833';muted='#54706a';paper='#f7f5ef';rule='#d1d9cb';green='#215b52';accent='#a9bd7a';br='C:/Windows/Fonts/'
def font(n,b=False):return ImageFont.truetype(br+('msyhbd.ttc' if b else 'msyh.ttc'),n)
def en(n):return ImageFont.truetype(br+'bahnschrift.ttf',n)
def tx(d,at,s,n=18,color=ink,b=False,ef=False):d.text(at,s,font=en(n) if ef else font(n,b),fill=color,anchor='lt')
def header(d,width,tag,title,sub):
 tx(d,(30,20),'M I L K F R O G     /     '+tag,16,green,ef=True);tx(d,(30,52),title,38,ink,True);tx(d,(32,111),sub,19,muted);d.line((30,151,width-30,151),fill=rule,width=2)
def load(p):return Image.open(p).convert('RGB')
def cropim(im,crop,sz):return ImageOps.fit(im.crop(crop),sz,method=Image.Resampling.LANCZOS)
W=1248;panel=288;h=334;im=Image.new('RGB',(W,954),paper);d=ImageDraw.Draw(im);header(d,W,'MODEL STUDY   /   01','奶蛙 · 四视图对照','同一姿态、相近视角对比。上排是你提供的原图，下排是新版 Blender 模型。');views=[('正面','FRONT','front'),('侧面','PROFILE','side'),('左后侧','REAR  3/4','back'),('右前侧','FRONT  3/4','three')];
for j,(cn,eng,n) in enumerate(views):
 x=30+j*300;tx(d,(x,171),cn,21,ink,True);tx(d,(x+104,176),eng,15,muted,ef=True)
 # Top and bottom get the same crown-to-ground height; source is kept at aspect.
 a=load(w/('ref%d.png'%j));px=[178,177,177,178][j];a=cropim(a,(px-179,130,px+179,545),(panel,h));im.paste(a,(x,213));bb=load(r/(n+'.png'));bb=cropim(bb,(24,26,505,584),(panel,h));im.paste(bb,(x,561))
 if j==0:
  for y,k in [(213,'参考图'),(561,'模型')]:
   d.rectangle((x,y,x+72,y+31),fill=green);tx(d,(x+8,y+6),k,16,'white',True)
d.line((30,913,W-30,913), fill=rule,width=2);tx(d,(30,928),'造型核对  /  头眼位置、肩线、腹斑边缘与深橄榄色指趾',16,muted);im.save(o/'奶蛙-四视图对照.jpg',quality=93,subsampling=0);shutil.copyfile(o/'奶蛙-四视图对照.jpg',o/'Reference-match.jpg')
W=1252;im=Image.new('RGB',(W,774),paper);d=ImageDraw.Draw(im);header(d,W,'RIG STUDY   /   02','奶蛙 · 骨骼和蒙皮检查','45 根骨骼：41 根参与皮肤变形，另有 1 根根控制骨和 3 根表情控制骨。');labs=[('rest','01   骨架位置','肩、肘、腕与指节分开控制'),('abduct','02   单侧抬臂','单独转动上臂 72°，观察腋下'),('flex','03   抬臂并屈肘','上臂转动 52°，肘部再弯曲 90°')];
for j,(n,title,caption) in enumerate(labs):
 x=30+j*401;a=load(r/('test-'+n+'.png'));bones=json.loads((w/('bones-'+n+'.json')).read_text());overlay=Image.new('RGBA',a.size);z=ImageDraw.Draw(overlay)
 for bn,(h,t) in bones.items():
  if n!='rest' or bn in ('Lids','Jaw','Grin','Root'):continue
  col=(173,255,235,230) if bn.endswith('.L') else (255,196,145,240) if bn.endswith('.R') else (210,240,255,242);hw=1 if bn.startswith(('Finger','Thumb','Toe')) else 2.5;dx=t[0]-h[0];dy=t[1]-h[1];l=max(1,math.hypot(dx,dy));h2=(h[0]+dx*.27,h[1]+dy*.27);points=[tuple(h),(h2[0]-dy/l*hw,h2[1]+dx/l*hw),tuple(t),(h2[0]+dy/l*hw,h2[1]-dx/l*hw)];z.line((tuple(h),tuple(t)),fill=(27,66,59,180),width=int(hw*2)+2);z.polygon(points,fill=col);rad=1.5 if hw==1 else 2.2;z.ellipse((h[0]-rad,h[1]-rad,h[0]+rad,h[1]+rad),fill=col)
 a=Image.alpha_composite(a.convert('RGBA'),overlay).convert('RGB');a=cropim(a,(7,61,522,551),(390,372));im.paste(a,(x,177));tx(d,(x,571),title,24,ink,True);tx(d,(x,612),caption,16,muted)
d.rounded_rectangle((30,660,W-30,737),radius=12,fill='#e3eddf');tx(d,(48,682),'实测',20,green,True);tx(d,(119,684),'左右臂分别外展、屈肘、转腕时，腹部和对侧手臂的测试顶点最大位移均为 0。',20,ink);im.save(o/'奶蛙-蒙皮检查.jpg',quality=93,subsampling=0)
# Preview is a sequence of real evaluated frames; keep the individual clip tempos.
seq=[('Walk','行走',24,2),('LotusSway','举手摆动',76,3),('Laugh','大笑',66,3),('CheekPoint','点脸',58,3)];frames=[]
for enm,cn,end,step in seq:
 paths=sorted(an.glob(enm+'-*.png'));assert len(paths)==len(range(1,end+1,step));pages=[]
 for i,path in enumerate(paths):
  a=Image.new('RGB',(324,410),paper);dd=ImageDraw.Draw(a);tx(dd,(15,11),'M I L K F R O G   /   MOTION',12,green,ef=True);tx(dd,(15,31),cn,24,ink,True);tx(dd,(135,38),enm.upper(),14,muted,ef=True);a.paste(load(path),(21,68));dd.line((21,397,302,397),fill=rule,width=2);dd.line((21,397,21+int(281*(i+1)/len(paths)),397),fill=green,width=3);pages.append(a)
 if enm=='Walk':pages[0].save(o/'Walk.gif',save_all=True,append_images=pages[1:],duration=round(1000*step/24),loop=0,disposal=2)
 frames+=[(a,round(1000*step/24)) for a in pages]
frames[0][0].save(o/'奶蛙-动作预览.gif',save_all=True,append_images=[a for a,d in frames[1:]],duration=[t for a,t in frames],loop=0,disposal=2)
