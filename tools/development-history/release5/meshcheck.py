import bpy,bmesh,math,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector as V,Matrix,Quaternion as Q
w=Path(__file__).parent;S=bpy.context.scene;rig=bpy.data.objects['MilkFrog_Rig'];o=bpy.data.objects['MilkFrog_Surface'];me=o.data;assert set(x.type for x in S.objects)=={'MESH','ARMATURE'} and len(S.objects)==2;assert len(me.materials)==1 and len(me.color_attributes)==0 and len(o.data.shape_keys.animation_data.drivers)==0;assert next(n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').packed_file
bm=bmesh.new();bm.from_mesh(me);print('nonmanifold',sum(not e.is_manifold for e in bm.edges),'inconsistent',sum(not e.is_contiguous for e in bm.edges),'volume',bm.calc_volume(signed=True));assert all(e.is_manifold and e.is_contiguous for e in bm.edges);bm.free();assert len(me.vertices)==len(set(tuple(v.co) for v in me.vertices));assert all(len(p.vertices)==3 for p in me.polygons) and len(me.polygons)<=8000;assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in me.vertices)
assert len(rig.animation_data.nla_tracks)==len(o.data.shape_keys.animation_data.nla_tracks)==10
keys=o.data.shape_keys;print('face region weights', {o.vertex_groups[g.group].name for v in list(me.vertices)[3231:] for g in v.groups});
for owner in (rig,keys):owner.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
for k in keys.key_blocks:k.value=0
xyz=np.array([v.co[:] for v in me.vertices]);adj=[[] for v in xyz];
for e in me.edges:a,b=e.vertices;adj[a].append(b);adj[b].append(a)
def parts(mask):
 todo=set(np.flatnonzero(mask));ls=[]
 while todo:
  a=todo.pop();p=[a];stack=[a]
  while stack:
   for b in adj[stack.pop()]:
    if b in todo:todo.remove(b);p.append(b);stack.append(b)
  ls.append(p)
 return ls
ps=sorted(parts(xyz[:,2]<.911),key=lambda ids:xyz[ids,0].mean());assert len(ps)==3;allparts=parts(np.full(len(xyz),True));print('components',list(map(len,allparts)));assert len(allparts)==4
for ids in allparts:
 ss=set(ids);vol=sum(me.vertices[t.vertices[0]].co.dot(me.vertices[t.vertices[1]].co.cross(me.vertices[t.vertices[2]].co))/6 for t in me.polygons if t.vertices[0] in ss);assert vol>0,vol

def evaluated():
 bpy.context.view_layer.update();m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;v=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',v);return v.reshape(-1,3)
base=evaluated();
for side,own,opp,sg in [('Left',ps[2],ps[0],1),('Right',ps[0],ps[2],-1)]:
 for n,axis,deg in [('UpperArm',(0,1,0),-72*sg),('LowerArm',(1,0,0),-90)]:
  b=rig.pose.bones[side+n];rest=b.bone.matrix_local.to_quaternion();b.rotation_quaternion=rest.inverted()@Q(axis,math.radians(deg))@rest;d=np.linalg.norm(evaluated()-base,axis=1);print(side,n,'belly/other/moved',d[ps[1]].max(),d[opp].max(),d[own].max());assert max(d[ps[1]].max(),d[opp].max())<1e-5 and d[own].max()>.1;b.matrix_basis=Matrix.Identity(4)
print('PASS mesh / isolation',flush=True)
if 'render' in sys.argv:
 W=w/'preview';W.mkdir(exist_ok=True);S.render.engine='CYCLES';S.cycles.samples=14;S.cycles.use_denoising=True;S.render.resolution_x=410;S.render.resolution_y=480;S.render.resolution_percentage=100;S.render.film_transparent=True
 S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.85,.88,.90,1);S.world.node_tree.nodes.get('Background').inputs[1].default_value=.60;S.view_settings.view_transform='Standard';S.view_settings.exposure=-.25
 def orient(ob,aim):ob.rotation_euler=(V(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
 for name,pos,energy,sz in [('Key',(-3,-4,4),220,3.8),('Rim',(1.5,2,4),120,2.4),('Fill',(2,-3,2),80,2.8)]:
  li=bpy.data.lights.new(name,'AREA');li.energy=energy;li.shape='DISK';li.size=sz;ob=bpy.data.objects.new(name,li);S.collection.objects.link(ob);ob.location=pos;orient(ob,(0,0,.8))
 cam=bpy.data.objects.new('TempPreview',bpy.data.cameras.new('TempPreview'));S.collection.objects.link(cam);cam.data.type='ORTHO';S.camera=cam
 for name,f,az in [('Idle',0,.35),('Walk',5,1.9),('Laugh',19,.65),('Cheer',18,.45)]:
  a=bpy.data.actions[name]
  for owner in (rig,keys):
   owner.animation_data.action=a;owner.animation_data.action_slot=next(sl for sl in a.slots if sl.target_id_type==owner.id_type)
  S.frame_set(f);cam.data.ortho_scale=1.86 if name=='Cheer' else 1.77;cam.location=(az,-6,1.32);orient(cam,(0,-.045,.77));S.render.filepath=str(W/(name+'.png'));bpy.ops.render.render(write_still=True)
