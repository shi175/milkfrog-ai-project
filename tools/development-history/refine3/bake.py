import bpy,json,struct,numpy as np,math
from pathlib import Path
W=Path(__file__).parent;S=bpy.context.scene;rig=bpy.data.objects['MilkFrog_Rig'];ad=rig.animation_data;face=bpy.data.objects['Face • eyes and mouth'];p=W/'build/MilkFrog.glb';f=p.read_bytes();L=struct.unpack_from('<I',f,12)[0];j=json.loads(f[20:20+L]);b=bytearray(f[28+L:]);nodes=j['nodes'];bones=rig.data.bones
from mathutils import Quaternion as Q,Vector as V,Matrix as M

def local(bone,rest=True):
    obj=bone if rest else rig.pose.bones[bone.name];m=bone.matrix_local if rest else obj.matrix
    return (obj.parent.matrix_local if rest else obj.parent.matrix).inverted() @ m if obj.parent else m.copy()

def accessor(a,typ,limits=False):
    a=np.asarray(a,dtype='<f4');n=len(a);off=len(b);b.extend(a.tobytes());vi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(b)-off});idx=len(j['accessors']);ac={'bufferView':vi,'componentType':5126,'count':n,'type':typ};
    if limits:ac.update(min=[float(a.min())],max=[float(a.max())]);
    j['accessors'].append(ac);return idx

def data(a):
    v=j['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype=np.float32,count=a['count']*{'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1).copy()

def qto(q):return [q.x,q.y,q.z,q.w]
for anim in j['animations']:
    name=anim['name'];ad.action=bpy.data.actions[name];n=int(ad.action.frame_range[1]);times=np.arange(n)/S.render.fps;keys=face.data.shape_keys;out=[];sample={}
    for i in range(n):
        S.frame_set(i+1);out.append([keys.key_blocks[k].value for k in ('Blink','JawOpen','Smile')]);
        if i in (0,n//3,n-1):sample[i]={nm:local(bones[nm],False) for nm in ['Arm.L','Pelvis','Head']}
    # Compare NLA export rotations to evaluated Blender pose, relative to their own rest frames.
    errs=[]
    for ch in anim['channels']:
        path=ch['target']['path'];node=nodes[ch['target']['node']];nm=node['name'];sam=anim['samplers'][ch['sampler']]
        if path=='rotation' and nm in ('Arm.L','Head','Pelvis'):
            vals=data(j['accessors'][sam['output']]);ts=data(j['accessors'][sam['input']]).ravel();base=node.get('rotation',[0,0,0,1]);r=Q((base[3],*base[:3]));
            for i,rec in sample.items():
                k=int(np.abs(ts-(times[i]+1/S.render.fps)).argmin());v=vals[k];q=Q((v[3],*v[:3]));d=(r.inverted()@q).angle;d=min(d,2*math.pi-d);dp=(local(bones[nm]).to_quaternion().inverted()@rec[nm].to_quaternion()).angle;dp=min(dp,2*math.pi-dp);errs.append(abs(dp-d))
        if path=='weights':
            sam['input']=accessor(times,'SCALAR',True);sam['output']=accessor(np.array(out).ravel(),'SCALAR');sam['interpolation']='LINEAR'
    print('BAKE',name,'max rotation mismatch rad',round(max(errs),3),'morphs',np.array(out).max(axis=0).round(2))
    assert max(errs)<.09,f'Bone data mismatch for {name}'
shifted={}
for anim in j['animations']:
    for ch in anim['channels']:
        if ch['target']['path']=='weights':continue
        sam=anim['samplers'][ch['sampler']];i=sam['input']
        if i not in shifted:
            vals=data(j['accessors'][i]).ravel();shifted[i]=accessor(np.maximum(0,vals-1/S.render.fps),'SCALAR',True)
        sam['input']=shifted[i]
j['buffers'][0]['byteLength']=len(b);jj=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();jj+=b' '*((-len(jj))%4);b+=bytes((-len(b))%4);p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(jj)+len(b))+struct.pack('<I4s',len(jj),b'JSON')+jj+struct.pack('<I4s',len(b),b'BIN\x00')+b)

