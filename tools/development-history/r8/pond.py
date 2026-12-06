from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
base=Path(__file__).parent
src=Image.open('C:/Windows/TEMP/codex-clipboard-c6e60a76-d0d4-4f36-94e7-a08ecc3f0ac1.png').convert('RGB')
mask=Image.new('L',src.size,0); pen=ImageDraw.Draw(mask)
def mark(x,y,r,b): pen.rectangle((x,y,r,b),fill=255)
for y in (26,693): mark(24,y-2,1256,y+2)
for x in (26,1253): mark(x-2,25,x+2,695)
mark(23,24,64,30);mark(168,109,172,438);mark(196,114,211,364)
for i in range(7):mark(100,115+49*i,140,157+49*i)
mark(686,110,782,132);mark(1102,110,1166,130);mark(670,191,684,205)
for i in range(5):
 y=156+i*83;mark(687,y-2,1166,y+2)
 if i==4:break
 mark(688,y+42,710,y+58);mark(734,y+27,847,y+62);mark(1082 if i==0 else 1116,y+40,1163,y+60)
mark(92,591,192,612);mark(91,644,381,666);mark(390,652,1016,657);mark(1015,643,1190,667)
# Fill from progressively closer neighbours; harmonic relaxation blends only removed elements.
a=np.asarray(src).astype('float32'); m=np.asarray(mask)>0
# Work on bounding patches for disconnected regions isn't necessary at this scale.
small=(320,180); res=Image.Resampling.BILINEAR
weight=np.asarray(Image.fromarray((~m).astype('float32')).resize(small,res)); val=np.stack([np.asarray(Image.fromarray(a[:,:,ch]*(~m)).resize(small,res)) for ch in range(3)],-1); covered=weight<.999
v=val/np.maximum(weight[:,:,None],.001)
for k in range(160):
 p=np.pad(v,((1,1),(1,1),(0,0)),mode='edge'); mean=.25*(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:]);v[covered]=(val+mean*(1-weight[:,:,None]))[covered]
fill=np.asarray(Image.fromarray(np.uint8(np.clip(v,0,255))).resize(src.size,Image.Resampling.BICUBIC)).astype('float32');a[m]=fill[m]; rows,cols=np.where(m)
for k in range(100):a[rows,cols]=.25*(a[rows-1,cols]+a[rows+1,cols]+a[rows,cols-1]+a[rows,cols+1])
Image.fromarray(np.uint8(np.rint(a))).save(base/'project/art/folio_pond.webp',lossless=True,method=6)
