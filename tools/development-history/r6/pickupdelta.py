import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from glbcheck import acts,get,g,np
a=acts['pickup'];
for c in a['channels']:
 if c['target']['path']!='rotation':continue
 sp=a['samplers'][c['sampler']];t=get(sp['input']);v=get(sp['output']).reshape(-1,4);angles=np.degrees(2*np.arccos(np.clip(abs((v[1:]*v[:-1]).sum(1)),0,1)));print(g['nodes'][c['target']['node']]['name'], 'max angular speed deg/frame', round(max(angles/(np.diff(t)*24)),1),'first_last',np.round(angles[[0,-1]],1))
