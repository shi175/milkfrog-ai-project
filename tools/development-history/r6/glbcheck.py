import json,struct,hashlib,sys,numpy as np
from pathlib import Path
w=Path(__file__).parent
p=Path(sys.argv[1]) if len(sys.argv)>1 else w/'build/milkfrog.glb';data=p.read_bytes();s=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+s]);b=data[28+s:];acts={a['name']:a for a in g['animations']};print('GLB bytes:',len(data),'animations:',sorted(acts));assert set(acts)==set('idle walk run jump land cheer laugh wave pickup'.split());assert len(g['skins'][0]['joints'])==24 and len(g['meshes'])==len(g['materials'])==len(g['skins'])==1 and len(g['meshes'][0]['primitives'])==1
pr=g['meshes'][0]['primitives'][0];assert g['accessors'][pr['indices']]['count']//3==7318 and len(pr['targets'])==3 and 'COLOR_0' not in pr['attributes'];mat=g['materials'][0];assert 'baseColorTexture' in mat['pbrMetallicRoughness'] and mat.get('alphaMode','OPAQUE')=='OPAQUE';iv=g['bufferViews'][g['images'][0]['bufferView']];assert b[iv['byteOffset']:iv['byteOffset']+iv['byteLength']]==(w/'build/MilkFrog_Albedo.png').read_bytes();assert not g.get('cameras') and 'KHR_lights_punctual' not in g.get('extensions',{});
def get(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];assert a['componentType']==5126;return np.frombuffer(b,dtype='<f4',count=a['count']*{'SCALAR':1,'VEC4':4,'VEC3':3}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0))
def pose(a,first):
 vals={}
 for c in a['channels']:
  node=c['target']['node'];kind=c['target']['path'];sam=a['samplers'][c['sampler']];t=get(sam['input']);v=get(sam['output']).reshape(len(t),-1);vals[node,kind]=v[0 if first else -1]
 return vals
j=pose(acts['jump'],False);l=pose(acts['land'],True);errors={}
for node,prop in set(j)|set(l):
 base=g['nodes'][node].get(prop,{'rotation':[0,0,0,1],'translation':[0]*3,'scale':[1]*3,'weights':[0]*3}[prop]);x=np.array(j.get((node,prop),base));y=np.array(l.get((node,prop),base));err=np.max(abs(x-y));err=min(err,np.max(abs(x+y))) if prop=='rotation' else err;errors[g['nodes'][node]['name']+' '+prop]=float(err)
print('jump/land max component delta',max(errors.values()),sorted(errors.items(),key=lambda x:-x[1])[:4]);assert max(errors.values())<.00005
old=(w/'before/godot-demo/models/milkfrog.glb').read_bytes();k=struct.unpack_from('<I',old,12)[0];og=json.loads(old[20:20+k]);ob=old[28+k:];faces=[]
def original(a):
 c=next(c for c in a['channels'] if c['target']['path']=='weights');sp=a['samplers'][c['sampler']];ret=[]
 for k in ['input','output']:
  ac=og['accessors'][sp[k]];v=og['bufferViews'][ac['bufferView']];ret.append(np.frombuffer(ob,dtype='<f4',count=ac['count'],offset=ac.get('byteOffset',0)+v.get('byteOffset',0)))
 return ret[0],ret[1].reshape(-1,3)
for name,a in acts.items():
 for c in a['channels']:
  if c['target']['path']!='weights':continue
  sam=a['samplers'][c['sampler']];t=get(sam['input']);v=get(sam['output']).reshape(-1,3);to,vo=original(next(a for a in og['animations'] if a['name'].lower()==name));ts=np.union1d(t,to);err=max(abs(np.interp(ts,t,v[:,i])-np.interp(ts,to,vo[:,i])).max() for i in range(3));print('face',name,'max',v.max(axis=0),'vs original',err);assert err<.001;faces.append(name)
assert set(faces)==set('idle wave laugh cheer'.split());print('PASS rig=24 triangles=7318 mesh=1 material=1 shapes=3 embedded atlas=exact match')
