from pathlib import Path
import json
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
def edges(file, size):
    im = np.asarray(Image.open(file).convert('RGB').resize(size,Image.Resampling.LANCZOS)).astype(float)
    mask = (im[:,:,0]-im[:,:,2]>32) & (im[:,:,1]-im[:,:,2]>16)
    rows=[]
    for row in mask:
        a=np.flatnonzero(row)
        rows.append((a[0],a[-1]) if len(a) else (np.nan,np.nan))
    return np.array(rows)

front=edges(here/'ref3.png',(556,601))
side=edges(here/'ref4.png',(506,645))
# Measured torso (not the arm silhouette) below the shoulder overlap.
body=np.array([(150,93),(165,101),(184,104),(205,101),(220,102),(237,110),(260,121),(282,129),(307,134),(332,136),(352,135),(373,131),(393,123),(407,114),(420,103),(431,84),(441,63),(447,40),(449,15),(450,0)])
rows=[]
for yy in np.arange(15.15,450.01,.75):
    k=int(round(yy)); sy=int(round(10+(yy-15)*630/579))
    if yy<150: rx=(front[k,1]-front[k,0])*.5
    else: rx=np.interp(yy,body[:,0],body[:,1])
    if 128<yy<166:
        q=(yy-128)/38;q=q*q*(3-2*q)
        rx=(front[k,1]-front[k,0])*.5*(1-q)+np.interp(yy,body[:,0],body[:,1])*q
    a,b=side[sy]
    if yy>409:
        # Near the seat the legs obscure the lower arc in both photographs.
        u=(yy-409)/41; a0,b0=side[439]; mid=(a0+b0)/2-1
        a=mid-(mid-a0)*np.sqrt(max(0,1-u*u)); b=mid+(b0-mid)*np.sqrt(max(0,1-u*u))
    if np.isfinite([rx,a,b]).all(): rows.append([(594-yy)/326,rx/326,((a+b)*.5-280)/355,(b-a)*.5/355])
rows+=[[579/326,0,(234-280)/355,0],[(594-450)/326,0,((side[439].mean())-280)/355,0]]
rows.sort()
a=np.array(rows);kernel=np.array([1,4,7,10,12,10,7,4,1],float);kernel/=kernel.sum()
for j in (1,2,3):
    sm=np.convolve(np.pad(a[:,j],4,mode='edge'),kernel,'valid');a[4:-4,j]=sm[4:-4]
rows=a.tolist()
with open(here/'profile.json','w') as f: json.dump(rows,f)

# Frontal planar atlas: left cell is the trunk, right is a neutral swatch.
v,u=np.mgrid[0:768,0:1024];z=(1-(v+.5)/768)*1.80;x=((u+.5)/512-.5)*1.14
def ss(a,b,v):
    t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def blend(a,b,t):return a+(b-a)*t[:,:,None]
base=blend(np.array([234,169,30]),np.array([252,210,61]),ss(.62,1.76,z));zz=(z-.955)/.299
r=np.sqrt((x/(.372*np.maximum(.3,1-.23*zz)))**2+zz**2)
col=blend(base,np.array([249,217,137]),(1-ss(.989,1.017,r))*(u<512));Image.fromarray(col.astype('uint8')).save(here/'skin.png')
