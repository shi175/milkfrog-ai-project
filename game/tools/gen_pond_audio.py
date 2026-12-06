import numpy as np,wave
from pathlib import Path
import sys
w=Path(sys.argv[1]);w.mkdir(parents=True,exist_ok=True)
sr=22050
r=np.random.default_rng(721)
def save(name,x):
 with wave.open(str(w/(name+'.wav')),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.int16(np.clip(x,-1,1)*32760).tobytes())
t=np.arange(sr*8)/sr;tw=2*np.pi; n=r.normal(0,.1,len(t));save('pond_water',np.convolve(n,np.ones(12)/12,'same')*(.62+.23*np.sin(tw*t/4)));save('pond_insects',.034*np.sin(tw*2310*t+2*np.sin(tw*43*t))*np.maximum(0,np.sin(tw*t*3))**4+.075*np.sin(tw*(151*t+.6*np.sin(tw*9*t)))*np.exp(-5*(t%3.99)));save('pond_tension',.24*np.sin(tw*82.375*t)*np.exp(-8*(t%.5))+.09*np.sin(tw*123.5*t)*np.exp(-6*((t+.25)%1)));save('pond_victory',sum(.16*np.sin(tw*h*t)*np.exp(-4*((t-i*.5)%4)) for i,h in enumerate([261.625,329.625,392,523.25])));u=t[:sr//2];save('bird',.27*np.sin(tw*(730*u+500*u*u))*np.sin(np.pi*u/.5)**2);save('breath',n[:len(u)]*np.sin(np.pi*u/.5)**2)
