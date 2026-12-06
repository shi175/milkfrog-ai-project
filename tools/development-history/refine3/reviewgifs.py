from pathlib import Path
from PIL import Image,ImageDraw
r=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace/nafrog'); gifs=sorted(r.rglob('*.gif'));out=Image.new('RGB',(960,len(gifs)*107),'#eee');d=ImageDraw.Draw(out)
for i,p in enumerate(gifs):
 im=Image.open(p); n=im.n_frames; print(i,n,im.size,im.info.get('duration'),p.name)
 for j in range(8):
  im.seek(min(n-1,int(j*n/8)));v=im.convert('RGB');v.thumbnail((112,105));out.paste(v,(32+j*116,i*107))
 d.text((4,i*107+32),str(i),fill='black')
out.save('work/refine3/gifs.jpg')
