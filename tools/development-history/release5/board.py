from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
w=Path(__file__).parent;o=w.parent.parent/'outputs/奶蛙-游戏版';can=Image.new('RGB',(1100,532),'#f2f1e9');d=ImageDraw.Draw(can);ff=lambda n,b=False:ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n);d.text((24,17),'奶蛙  /  游戏版动作检查',font=ff(30,True),fill='#1d443e');d.text((25,65),'1.50 m    /    7,318 个三角面    /    24 根骨骼    /    10 个动作',font=ff(17),fill='#517269')
for j,(n,s) in enumerate([('Idle','待机'),('Walk','行走'),('Laugh','大笑'),('Cheer','通关庆祝')]):
 x=24+j*266;a=Image.open(w/'preview'/(n+'.png')).convert('RGBA');a.thumbnail((245,340),Image.Resampling.LANCZOS);can.paste(a,(x+4,119+(319-a.height)//2),a);d.line((x,448,x+240,448),fill='#bdcbbf',width=2);d.text((x,457),s,font=ff(20,True),fill='#1d443e');d.text((x,492),n.upper(),font=ff(13),fill='#547368')
can.save(o/'游戏版动作检查.jpg',quality=93)
