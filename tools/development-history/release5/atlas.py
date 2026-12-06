from pathlib import Path
import numpy as np
from PIL import Image
w=Path(__file__).parent;a=Image.new('RGB',(2048,1024),(237,187,59));a.paste(Image.open(w/'before/godot-demo/models/milkfrog_skin.png').convert('RGB'),(0,0));
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,t):return np.array(a)+(np.array(b)-np.array(a))*t[...,None]
def rgb(s):return np.array(tuple(bytes.fromhex(s)))
y,x=np.mgrid[0:256,0:256];u=(x-127.5)/111;v=(127.5-y)/111;r=(u*u+v*v)**.5;c=mix(rgb('adc974'),rgb('82a84e'),sm(.23,.89,r));c=mix(c,rgb('61783d'),sm(.86,.95,r));c=mix(c,rgb('e3cd69'),sm(.933,1,r));d=(((u-.12)/.55)**2+((v+.07)/.56)**2)**.5;c=mix(rgb('0c160e'),c,sm(.93,1.04,d));g=(((u+.031)/.091)**2+((v-.12)/.10)**2)**.5;c=mix(c,rgb('a6b492'),.62*(1-sm(.61,1.13,g)));a.paste(Image.fromarray(np.uint8(c)),(1590,70));y,x=np.mgrid[0:256,0:448];u=np.clip((x-8)/(431)*2-1,-1,1);v=np.clip((y-8)/239,0,1);t=.20+.018*np.cos(u*np.pi*5);c=mix(rgb('331619'),rgb('571e23'),sm(.36,.86,v));c=mix(c,rgb('f4e3ba'),(1-sm(.68,.92,abs(u)))*(1-sm(t-.013,t+.02,v))*sm(.003,.060,v));c=mix(c,rgb('ba635d'),sm(.74+.12*u*u,.83+.14*u*u,v)*(1-sm(.63,.91,abs(u))));c=mix(c,rgb('553422'),np.maximum(1-sm(.006,.035,v),sm(.966,1,v)));a.paste(Image.fromarray(np.uint8(c)),(1560,536));a.save(w/'build/MilkFrog_Albedo.png')
