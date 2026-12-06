import json,struct,numpy as np
from pathlib import Path
w=Path(__file__).parent;p=w/'build/milkfrog.glb';data=p.read_bytes();s=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+s]);b=data[28+s:];print('Materials',g['materials']);print('extras',g['meshes'][0]['extras']);print('anim',[(a['name'],len(a['channels']),[c['target']['path'] for c in a['channels']].count('weights')) for a in g['animations']]);refs=np.load(w/'referenceclips.npz');
def get(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype='<f4',count=a['count']*{'SCALAR':1,'VEC4':4,'VEC3':3}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0))
for a in g['animations']:
 for c in a['channels']:
  if c['target']['path']=='weights':
   sam=a['samplers'][c['sampler']];t=get(sam['input']);v=get(sam['output']).reshape(-1,3);ref=refs[a['name']];err=max(abs(np.interp(np.arange(len(ref))/24,t,v[:,i])-ref[:,i]).max() for i in range(3));print(a['name'],'range',t[[0,-1]],'peak',v.max(axis=0),'err',err)
