import bpy,math,json,hashlib,struct
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix as M, Euler
from math import sin,cos,pi,sqrt
w=Path(__file__).parent;out=w/'build';s=bpy.context.scene;r=bpy.data.objects['MilkFrog_Rig'];ob=bpy.data.objects['MilkFrog_Surface'];keys=ob.data.shape_keys;pb=r.pose.bones
for owner in (r,keys):owner.animation_data.action=None
for b in pb:
 for con in list(b.constraints):
  if con.type=='IK' and con.target is None:b.constraints.remove(con)
for act in list(bpy.data.actions):
 if act.name in ('CheekPoint','LotusSway'):
  for owner in (r,keys):
   for tr in list(owner.animation_data.nla_tracks):
    if any(st.action==act for st in tr.strips):owner.animation_data.nla_tracks.remove(tr)
  bpy.data.actions.remove(act);continue
 act.name=act.name.lower()
 for slot in list(act.slots):
  bag=act.layers[0].strips[0].channelbag(slot)
  if bag and len(bag.fcurves):continue
  for tr in list(keys.animation_data.nla_tracks):
   if any(st.action==act and st.action_slot==slot for st in tr.strips):keys.animation_data.nla_tracks.remove(tr)
  act.slots.remove(slot)
for owner in (r,keys):
 for tr in owner.animation_data.nla_tracks:
  st=tr.strips[0];tr.name=st.action.name;st.name=tr.name;tr.mute=True

def bag(a,kind='OBJECT'):return a.layers[0].strips[0].channelbag(next(sl for sl in a.slots if sl.target_id_type==kind))
def sample(bg,path,default,f):return [fc.evaluate(f) if (fc:=bg.fcurves.find(path,index=i)) else v for i,v in enumerate(default)]
def curve(bg,path,i,f,val):
 fc=bg.fcurves.find(path,index=i) or bg.fcurves.new(data_path=path,index=i);pt=fc.keyframe_points.insert(f,val,options={'FAST'});pt.interpolation='LINEAR';return fc
# Blend the tail of jump into the authored landing contact. Keep takeoff and apex unchanged.
j,l=(bag(bpy.data.actions[n]) for n in ('jump','land'))
for b in pb:
 for prop,default in [('rotation_quaternion',(1,0,0,0)),('location',(0,0,0))]:
  path=f'pose.bones["{b.name}"].{prop}';initial={f:sample(j,path,default,f) for f in range(12,19)};end=sample(l,path,default,0)
  if max(abs(x-y) for x,y in zip(initial[18],end))<1e-8:continue
  for i,val in enumerate(end):
   fc=j.fcurves.find(path,index=i)
   if not fc and abs(val-default[i])<1e-8 and all(abs(v[i]-val)<1e-8 for v in initial.values()):continue
   if not fc:curve(j,path,i,0,default[i])
   for f in range(12,19):
    t=(f-12)/6;h=t*t*(3-2*t);a=initial[f];value=Q(a).slerp(Q(end),h)[i] if prop.startswith('rot') else a[i]*(1-h)+end[i]*h
    fc=curve(j,path,i,f,end[i] if f==18 else value)
   fc.update()

# Keep component key times aligned after repairing the end of jump.
for dp in {fc.data_path for fc in j.fcurves}:
 fs=[fc for fc in j.fcurves if fc.data_path==dp];frames=sorted({int(k.co.x) for fc in fs for k in fc.keyframe_points});missing=[]
 for fc in fs:
  old={int(k.co.x) for k in fc.keyframe_points};missing.append([(t,fc.evaluate(t)) for t in frames if t not in old])
 for fc,add in zip(fs,missing):
  for t,v in add:fc.keyframe_points.insert(t,v,options={'FAST'}).interpolation='LINEAR'
  if add:fc.update()
# A keyed full-body reach. Feet stay at their rest contacts during the squat.
a=bpy.data.actions.new('pickup');a.use_fake_user=True;sl=a.slots.new('OBJECT',r.name);layer=a.layers.new('Flower pickup');st=layer.strips.new(type='KEYFRAME');bg=st.channelbags.new(sl);a.use_frame_range=True;a.frame_start=0;a.frame_end=28
rest={b.name:b.matrix_local.to_quaternion() for b in r.data.bones};hd={b.name:b.head_local.copy() for b in r.data.bones}
def env(x,points):
 for (i,p),(k,q) in zip(points,points[1:]):
  if x<=k:t=max(0,(x-i)/(k-i));return p+(q-p)*t*t*(3-2*t)
 return points[-1][1]
samples=[]
for f in range(29):
 rot={};pdelta=V((0,0,0));
 def local(n,angles):rot[n]=Euler(tuple(math.radians(v) for v in angles)).to_quaternion()
 def world(n):
  b=pb[n];return (world(b.parent.name) if b.parent else Q())@rot.get(n,Q())
 def at(n):
  if n=='Hips':return hd[n]+pdelta
  b=pb[n];return at(b.parent.name)+world(b.parent.name)@(hd[n]-hd[b.parent.name]) if b.parent else hd[n]
 def absolute(n,q):rot[n]=world(pb[n].parent.name).inverted()@q
 def chain(n,m,e,goal,pole):
  start=at(n);aa=hd[m]-hd[n];bb=hd[e]-hd[m];di=(goal-start).normalized();d=min(aa.length+bb.length-.00008,max(abs(aa.length-bb.length)+.0001,(goal-start).length));orth=(pole-di*di.dot(pole)).normalized();v=(aa.length**2-bb.length**2+d*d)/(2*d);k=start+di*v+orth*sqrt(max(0,aa.length**2-v*v));en=start+di*d;q0=aa.rotation_difference(k-start);q1=(q0@bb).rotation_difference(en-k)@q0;absolute(n,q0);absolute(m,q1);return q1
 crouch=env(f,[(0,0),(3,.18),(10,1),(14,.93),(21,.12),(26,0),(28,0)]);reach=env(f,[(0,0),(3,.08),(10,1),(15,1),(22,1),(28,0)]);cup=env(f,[(0,0),(10,0),(15,.25),(21,1),(24,1),(28,1)]);pdelta=V((0,.038*crouch,-.122*crouch));local('Hips',(6*crouch,0,0));local('Spine',(13*crouch,0,0));local('Chest',(14*crouch,0,0));local('Neck',(4*crouch,0,0));local('Head',(4*crouch-5*reach*cup,0,0))
 for sign,sd in ((1,'Left'),(-1,'Right')):
  chain(sd+'UpperLeg',sd+'LowerLeg',sd+'Foot',hd[sd+'Foot'],V((sign*.1,-1,0)));absolute(sd+'Foot',Q());local(sd+'Shoulder',(4*crouch,0,sign*-4*reach));palm=sd+'Hand';deep=V((sign*.165,-.405,.385+.025*sign));lift=V((sign*.14,-.477,.85+.009*sign));goal=hd[palm].lerp(deep.lerp(lift,cup),reach);q=chain(sd+'UpperArm',sd+'LowerArm',palm,goal,V((sign,.08,-.16)));axis=(r.data.bones[palm].tail_local-hd[palm]).normalized();aim=V((-sign*(.7+.2*cup),-.23,-.33+.94*cup)).normalized();swing=(q@axis).rotation_difference(aim);absolute(palm,Q().slerp(swing,reach)@q);local(sd+'IndexProximal',(0,sign*(6+12*cup)*reach,0))
 if f in (0,28):rot={};pdelta=V((0,0,0))
 samples.append(({n:list(rest[n].inverted()@rot.get(n,Q())@rest[n]) for n in rest},list(rest['Hips'].inverted()@pdelta)))
for n in rest:
 vals=[d[n] for d,v in samples];base=(1,0,0,0)
 for i in range(4):
  if max(abs(q[i]-base[i]) for q in vals)<.00015:continue
  for f,q in enumerate(vals):fc=curve(bg,f'pose.bones["{n}"].rotation_quaternion',i,f,q[i]);
  fc.update()
for i in range(3):
 if max(abs(v[i]) for d,v in samples)<1e-6:continue
 for f,(_,v) in enumerate(samples):fc=curve(bg,'pose.bones["Hips"].location',i,f,v[i]);
 fc.update()
tr=r.animation_data.nla_tracks.new();tr.name=a.name;st=tr.strips.new(a.name,0,a);st.action_slot=sl;st.extrapolation='NOTHING';tr.mute=True
for b in pb:b.matrix_basis=M.Identity(4)
for k in keys.key_blocks:k.value=0
m=ob.data.materials[0];image=next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE');imname='MilkFrog_Albedo.png';data=bytes(image.packed_file.data);(out/imname).write_bytes(data);image.filepath='//'+imname;image.alpha_mode='NONE';
for pf in image.packed_files:pf.filepath='//'+imname
bs=m.node_tree.nodes.get('Principled BSDF');alpha=bs.inputs['Alpha'];assert not alpha.is_linked;alpha.default_value=1.0;m.diffuse_color=(*m.diffuse_color[:3],1);s.frame_set(0);bpy.ops.object.select_all(action='DESELECT');r.select_set(True);ob.select_set(True);bpy.context.view_layer.objects.active=r
r['Model version']='Game / 06';r['IK']='Terrain IK runs in Godot; no empty Blender constraints.'
t=bpy.data.texts.get('奶蛙 · 游戏版');t.clear();t.write('游戏版 / 1.50 m。保留原网格、UV、绑定及贴图。贴图同时内嵌和旁置。\n9 个小写动作。导出 GLB 请选择 Actions（按 Action 合并）。脸只用形态键，静态脸的动作没有空槽。\n步行 1.8 m/s，冲刺 3.4 m/s。碰到花自动拾取，最后一朵由通关庆祝接管。双脚由 Godot 运行时贴地。\n')
s.frame_set(0);bpy.ops.export_scene.gltf(filepath=str(out/'milkfrog.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_anim_single_armature=False,export_merge_animation='ACTION',export_morph=True,export_morph_animation=True,export_frame_range=False,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_skins=True)
for owner,kind in ((r,'OBJECT'),(keys,'KEY')):
 ac=bpy.data.actions['idle'];owner.animation_data.action=ac;owner.animation_data.action_slot=next(sl for sl in ac.slots if sl.target_id_type==kind)
s.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'milkfrog.blend'),compress=True,relative_remap=False)
