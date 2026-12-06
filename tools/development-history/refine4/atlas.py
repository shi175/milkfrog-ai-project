from pathlib import Path
import numpy as np
from PIL import Image
from math import pi
import json
W=Path(__file__).parent
p=np.array(json.loads((W/'profile.json').read_text()));H=1024;B=1536;Y,X=np.mgrid[0:H,0:B];v=(Y+.5)/H;u=(X+.5)/B;z=(1-v)*1.80
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,x):return np.array(a)+(np.array(b)-np.array(a))*x[...,None]
base=mix([228,168,45],[248,215,78],sm(.50,1.74,z));bel=mix([230,195,121],[249,227,163],sm(.68,1.26,z));t=(u/.76-.5)*(2*pi);radius=np.interp(z,p[:,0],p[:,1]);zz=(z-.965)/.296;rw=.379*(1-.22*zz);x=radius*np.sin(t)
f=np.sqrt((x/np.maximum(.08,rw))**2+zz**2);mask=(1-sm(.936,1.074,f))*(1-sm(1.47,1.8,np.abs(t)))*(u<.76)
col=mix(base,bel,mask);arm=u>.82;leg=u>.92
sw=sm(.657,.815,z);sw=np.where(leg,sm(.095,.207,z),sw);dark=mix([68,63,29],[117,98,43],sm(.065,.19,z)*leg+sm(.55,.71,z)*(~leg));col=np.where(arm[:,:,None],mix(dark,base,sw),col)
Image.fromarray(np.uint8(np.clip(col,0,255))).save(W/'skin.png')
