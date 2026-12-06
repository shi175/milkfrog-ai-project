import bpy,bmesh,numpy as np,math,json,sys
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix,Euler
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi,sqrt
W=Path(__file__).parent;O=W/'build';S=bpy.context.scene
rig=next(o for o in S.objects if o.type=='ARMATURE');body=next(o for o in S.objects if o.name.endswith('| skin'));oldface=next(o for o in S.objects if o.name.startswith('Face'));ad=rig.animation_data
if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
mp={n:n for n in ('Root','Spine','Chest','Neck','Head')};mp['Pelvis']='Hips'
for sd,F in [('.L','Left'),('.R','Right')]:
 for a,b in [('Collar','Shoulder'),('Arm','UpperArm'),('Forearm','LowerArm'),('Palm','Hand'),('Finger0','IndexProximal'),('Thigh','UpperLeg'),('Shin','LowerLeg'),('Foot','Foot'),('Toe1','Toes')]:mp[a+sd]=F+b
samples={};original={}
for a in list(bpy.data.actions):
 original[a.name]=a;ad.action=a;N=int(a.frame_range[1]-a.frame_range[0]);frames={'Walk':18,'Run':12}.get(a.name,N);rows=[]
 for k in range(frames+1):
  f=a.frame_range[0]+k*N/frames;S.frame_set(int(f),subframe=f-int(f));ps={mp[n]:list(rig.pose.bones[n].rotation_quaternion) for n in mp};loc=list(rig.pose.bones['Pelvis'].location);sk=[oldface.data.shape_keys.key_blocks[n].value for n in ('Blink','JawOpen','Smile')];rows.append((ps,loc,sk))
 samples[a.name]=rows
ad.action=None;S.frame_set(0)
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
for obj in list(S.objects):
 if obj not in (body,rig):bpy.data.objects.remove(obj,do_unlink=True)
for a in original.values():bpy.data.actions.remove(a)
for m in list(body.modifiers):body.modifiers.remove(m)
active(body);dec=body.modifiers.new('Runtime silhouette','DECIMATE');dec.ratio=.092;dec.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=dec.name);me=body.data;me.calc_loop_triangles();co=[v.co.copy() for v in me.vertices];nbody=len(co);scl=1.5/(max(v.z for v in co)-min(v.z for v in co));baseZ=min(v.z for v in co);print('SCALE',scl,'rest base',baseZ)
# Bake foot-level coordinates into the vertex/bone data rather than scene transforms.
def scalept(v):return (V(v)-V((0,0,baseZ)))*scl
def remap(n):
 if n in mp:return mp[n]
 old,side=n.split('.');p='Left' if side=='L' else 'Right';return p+('Toes' if old.startswith('Toe') else 'IndexProximal' if old=='Finger0Tip' else 'Hand')
def normalized(d):
 v=sorted(((n,w) for n,w in d.items() if w>.0001),key=lambda q:-q[1])[:4];tot=sum(q for n,q in v);return {n:q/tot for n,q in v}
weights=[]
for v in me.vertices:
 d={}
 for g in v.groups:
  n=remap(body.vertex_groups[g.group].name);d[n]=d.get(n,0)+g.weight
 weights.append(normalized(d))
tris=[];uvlist=[];uv=me.uv_layers.active;surface_verts=list(co)
for t in me.loop_triangles:
 vs=tuple(t.vertices);us=[tuple(uv.data[l].uv) for l in t.loops];mid=np.mean([v[0] for v in us]);coords=[]
 if mid>.819:
  leg=mid>.924
  for vi,(_,v) in zip(vs,us):
   x,y,z=co[vi];cx=(.19 if leg else np.interp(z,[.55,.70,.9,1.10,1.3],[.475,.50,.47,.38,.28]));cy=(-.022 if leg else -.06);ang=math.atan2(y-cy,abs(x)-cx)/(2*pi)+.5;u=(.932 if leg else .832)+(.052 if leg else .070)*ang;coords.append((u*.75,v))
 else:coords=[(u*.75,v) for u,v in us]
 tris.append(vs);uvlist.append(coords)
bvh=BVHTree.FromPolygons(co,tris,all_triangles=True);targets=[list(co) for _ in range(3)]
def surface(x,z):
 hit,no,idx,dist=bvh.ray_cast(V((x,-2,z)),V((0,1,0)),4);assert hit is not None,(x,z)
 a,b,c=(co[v] for v in tris[idx]);u=b-a;v=c-a;q=hit-a;den=u.dot(u)*v.dot(v)-u.dot(v)**2;bb=(q.dot(u)*v.dot(v)-q.dot(v)*u.dot(v))/den;cc=(q.dot(v)*u.dot(u)-q.dot(u)*u.dot(v))/den;d={}
 for j,h in zip(tris[idx],(1-bb-cc,bb,cc)):
  for n,m in weights[j].items():d[n]=d.get(n,0)+m*max(0,h)
 return hit.y,normalized(d)
def vp(x,z,off):return V((x,surface(x,z)[0]-off,z))
# Decimation interpolates groups at collapsed edges. Re-establish geodesic
# separation below the armpit after reducing topology (never by world X alone).
adj=[[] for v in co]
for t in tris:
 for i,j in zip(t,(t[1],t[2],t[0])):adj[i].append(j);adj[j].append(i)
todo={i for i,v in enumerate(co) if scalept(v).z<.915};lower=[]
while todo:
 a=todo.pop();part=[a];stack=[a]
 while stack:
  for j in adj[stack.pop()]:
   if j in todo:todo.remove(j);part.append(j);stack.append(j)
 mean=np.mean([co[i].x for i in part]);sd='Left' if mean>.25 else 'Right' if mean<-.25 else '';lower.append(len(part))
 for i in part:
  def limb(n):return any(k in n for k in ('UpperArm','LowerArm','Hand','Index','Shoulder'))
  weights[i]=normalized({n:v for n,v in weights[i].items() if (limb(n) and n.startswith(sd) if sd else not limb(n))})
assert len(lower)==3
uvpt={}
def vert(p,uv,blend=None):
 i=len(co);co.append(p);weights.append(surface(p.x,p.z)[1]);uvpt[i]=(uv[0]/2048,1-uv[1]/1024)
 for j in range(3):targets[j].append(blend[j] if blend else p)
 return i
def tri(a,b,c):tris.append((a,b,c));uvlist.append([uvpt[a],uvpt[b],uvpt[c]])
for side in [-1,1]:
 cx=.108*side;cz=1.655;N=28
 def eye(u,v):
  lx=u*.046;lz=v*.053;x=cx+lx-lz*.26*side;z=cz+lz;r=min(1.,u*u+v*v);p=vp(x,z,.0025+.021*(1-r));xb=cx+lx*1.04;zb=cz-.008+.012*(1-(lx/.048)**2)+lz*.058;return vert(p,(1590+128+111*u*side,70+128-111*v),[vp(xb,zb,.003+.002*(1-r)),p,p])
 center=eye(0,0);prev=[]
 for ring in range(1,5):
  rr=ring/4;row=[eye(rr*cos(i*2*pi/N),rr*sin(i*2*pi/N)) for i in range(N)]
  for i in range(N):
   j=(i+1)%N
   if not prev:tri(center,row[i],row[j])
   else:tri(prev[i],row[i],row[j]);tri(prev[i],row[j],prev[j])
  prev=row
 cb=vert(vp(cx,cz,-.024),(1718,198))
 for i in range(N):tri(cb,prev[(i+1)%N],prev[i])
# Closed lip shell with noncoincident corners and explicit oral-cavity UVs.
nx=22;ny=8;rows=[]
for j in range(ny+1):
 v=j/ny;row=[]
 for i in range(nx+1):
  u=2*i/nx-1;rad=.042+.958*max(0,1-u*u)**.58;rv=.22*v+.78*np.clip((v-.25)/.47,0,1);p=vp(.071*u,1.555+.0031*(1-u*u)+(.5-rv)*.0085*rad,.0036+.001*rad);jaw=vp(.123*u,1.501+.034*u*u+(.5-v)*.184*rad,.006);grin=vp(.091*u,1.554+.030*u*u+(.5-rv)*.011*rad,.004);row.append(vert(p,(1568+(u+1)*215.5,544+239*v),[p,jaw,grin]))
 rows.append(row)
for j in range(ny):
 for i in range(nx):
  a,b=rows[j][i:i+2];d,c=rows[j+1][i:i+2];tri(a,d,c);tri(a,c,b)
loop=rows[0]+[row[-1] for row in rows[1:]]+list(reversed(rows[-1][:-1]))+[row[0] for row in reversed(rows[1:-1])];back=vert(vp(0,1.555,-.023),(1775,651))
for i in range(len(loop)):tri(back,loop[i],loop[(i+1)%len(loop)])
# Add a small, smoothly fading neck contribution on BOTH the lower muzzle
# and its supporting head skin. Eye sockets remain head-locked.
for i,p in enumerate(co):
 if p.z>1.46 and p.z<1.60 and p.y<-.15:
  h=np.clip((1.60-p.z)/.15,0,1);y=np.clip((-.15-p.y)/.09,0,1);w=.12*h*h*(3-2*h)*y
  d={n:v*(1-w) for n,v in weights[i].items()};d['Neck']=d.get('Neck',0)+w;weights[i]=normalized(d)
# Build one object, one material and one skin. Each eye/lip shell is independently closed.
fmesh=bpy.data.meshes.new('MilkFrog_GameMesh');fmesh.from_pydata([scalept(p) for p in co],[],tris);fmesh.update();assert not fmesh.validate();obj=bpy.data.objects.new('MilkFrog_Surface',fmesh);S.collection.objects.link(obj);uv=fmesh.uv_layers.new(name='AlbedoUV');
for p,us in zip(fmesh.polygons,uvlist):
 p.use_smooth=True
 for li,u in zip(p.loop_indices,us):uv.data[li].uv=u
obj.shape_key_add(name='Basis');
for name,vs in zip(['Blink','JawOpen','Smile'],targets):
 k=obj.shape_key_add(name=name);k.data.foreach_set('co',np.array([scalept(v) for v in vs],dtype='f').ravel())
mat=bpy.data.materials.new('MilkFrog_Painted');mat.use_nodes=True;mat.use_backface_culling=True;mat.diffuse_color=(.93,.69,.19,1);bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(1,1,1,1);bs.inputs['Roughness'].default_value=.67;bs.inputs['Specular IOR Level'].default_value=.20;tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(O/'MilkFrog_Albedo.png'));tex.image.pack();tex.image.filepath='//MilkFrog_Albedo.png';mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);fmesh.materials.append(mat)
for n in mp.values():
 if n!='Root':obj.vertex_groups.new(name=n)
for i,wd in enumerate(weights):
 for n,val in wd.items():obj.vertex_groups[n].add([i],val,'REPLACE')
bpy.data.objects.remove(body,do_unlink=True);active(rig);bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
for b in list(eb):
 if b.name not in mp:eb.remove(b)
for old,new in mp.items():
 b=eb[old];b.use_connect=False
for old,new in mp.items():
 b=eb[old];h,t=b.head.copy(),b.tail.copy();b.head=scalept(h);b.tail=scalept(t);b.name=new
bpy.ops.object.mode_set(mode='OBJECT');obj.parent=rig;mod=obj.modifiers.new('Skin','ARMATURE');mod.object=rig;rig.name='MilkFrog_Rig';rig.data.name='MilkFrog_Humanoid';
print('GEOM',nbody,len(co),len(tris),'BONES',len(rig.data.bones));exec(compile((W/'actions.py').read_text(encoding='utf-8-sig'),str(W/'actions.py'),'exec'))

