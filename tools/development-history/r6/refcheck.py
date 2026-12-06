from pathlib import Path
f=Path('work/r6/glbcheck.py');s=f.read_text(encoding='utf-8-sig').replace("refs=np.load(w.parent/'release5/referenceclips.npz');faces=[]", """old=(w/'before/godot-demo/models/milkfrog.glb').read_bytes();k=struct.unpack_from('<I',old,12)[0];og=json.loads(old[20:20+k]);ob=old[28+k:];faces=[]
def original(a):
 c=next(c for c in a['channels'] if c['target']['path']=='weights');sp=a['samplers'][c['sampler']];ret=[]
 for k in ['input','output']:
  ac=og['accessors'][sp[k]];v=og['bufferViews'][ac['bufferView']];ret.append(np.frombuffer(ob,dtype='<f4',count=ac['count'],offset=ac.get('byteOffset',0)+v.get('byteOffset',0)))
 return ret[0],ret[1].reshape(-1,3)""").replace("ref=refs[name.title()];err=max(abs(np.interp(np.arange(len(ref))/24,t,v[:,i])-ref[:,i]).max() for i in range(3))", "to,vo=original(next(a for a in og['animations'] if a['name'].lower()==name));ts=np.union1d(t,to);err=max(abs(np.interp(ts,t,v[:,i])-np.interp(ts,to,vo[:,i])).max() for i in range(3))");f.write_text(s,encoding='utf-8')
