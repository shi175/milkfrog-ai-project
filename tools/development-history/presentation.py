from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
W=Path(__file__).resolve().parent;out=W.parent/'outputs';R=W/'render';fonts=Path('C:/Windows/Fonts')
def font(n,b=False):return ImageFont.truetype(str(fonts/('msyhbd.ttc' if b else 'msyh.ttc')),n)
def aligned(path,height):
    im=Image.open(path).convert('RGB');a=np.asarray(im).astype(float);mask=(a[:,:,0]-a[:,:,2]>34)&(a[:,:,1]-a[:,:,2]>18);ys,xs=np.where(mask)
    y0,y1=ys.min(),ys.max()+1;x0,x1=xs.min(),xs.max()+1;sc=height/(y1-y0);cx=(x0+x1)/2
    w=height*.704;box=(round(cx-w/2/sc),y0-5,round(cx+w/2/sc),y1+5)
    return im.crop(box).resize((int(w),height+8),Image.Resampling.LANCZOS)
fg='#293c32';mut='#66756a';paper='#f7f8f2';img=Image.new('RGB',(1490,665),paper);d=ImageDraw.Draw(img)
d.text((38,22),'奶蛙  /  正侧面对照',font=font(32,True),fill=fg);d.text((40,72),'原图与模型按头顶和脚底对齐，保持各自宽高比。',font=font(18),fill=mut)
for i,(path,label) in enumerate([(W/'ref3.png','01   参考图 · 正面'),(R/'front.png','02   模型 · 正面'),(W/'ref4.png','03   参考图 · 侧面'),(R/'side.png','04   模型 · 侧面')]):
    x=39+i*362;d.text((x,119),label,font=font(18,True),fill=fg);im=aligned(path,480);img.paste(im,(x,157))
img.save(out/'Reference-match.jpg',quality=94,subsampling=0)
base=[Image.open(p).convert('RGB') for p in sorted(R.glob('Walk_*.png'))];frames=[]
for im in base:
    canvas=Image.new('RGB',(330,390),'white');canvas.paste(im,(0,18));canvas.save if False else None
    d=ImageDraw.Draw(canvas);d.text((14,6),'奶蛙   /   原地走步',font=font(14,True),fill=fg);frames.append(canvas)
frames[0].save(out/'Walk.gif',save_all=True,append_images=frames[1:],loop=0,duration=[80,80,90]*4,disposal=2,optimize=True)
