keys=obj.data.shape_keys; keys.animation_data_create();ad=rig.animation_data;S.render.fps=24
pose=rig.pose.bones
# A distinct victory beat: crouch, rise, raise both arms, pump twice, settle.
neutral={n:[1.,0.,0.,0.] for n in mp.values()};samples['Cheer']=[]
def interp(t,pts):
 for (a,x),(b,y) in zip(pts,pts[1:]):
  if t<=b:
   u=max(0,(t-a)/(b-a));return x+(y-x)*u*u*(3-2*u)
 return pts[-1][1]
for f in range(55):
 t=f/54;e=interp(t,[(0,0),(.13,-.11),(.34,1),(.48,.79),(.62,1),(.74,.82),(.83,.96),(1,0)]);c=interp(t,[(0,0),(.115,1),(.32,0),(.9,0),(1,0)]);q=neutral.copy();
 def aim(n,xyz):
  rest=rig.data.bones[n].matrix_local.to_quaternion();q[n]=list(rest.inverted()@Euler(tuple(math.radians(v) for v in xyz)).to_quaternion()@rest)
 for side,sg in [('Left',1),('Right',-1)]:
  aim(side+'Shoulder',(0,-sg*20*e,0));aim(side+'UpperArm',(-9*e,-sg*97*e,0));aim(side+'LowerArm',(-11*e,-sg*24*e,0));aim(side+'Hand',(0,sg*9*e,0));aim(side+'UpperLeg',(-11*c,0,0));aim(side+'LowerLeg',(24*c,0,0));aim(side+'Foot',(-13*c,0,0))
 aim('Chest',(3*c-2*e,2*sin(2*pi*t)*e,0));aim('Head',(-4*e,0,3*sin(t*pi*2)*e));hip=rig.data.bones['Hips'].matrix_local.to_quaternion().inverted()@V((0,0,-.025*c));samples['Cheer'].append((q,list(hip),[max(0,c*.63),0.,max(0,e*.7)]))
# One Action with separate armature and Key slots. Recursively simplify sampled
# curves with bounded quaternion / translation / expression residuals.
def reduce_rows(a,tol):
 a=np.array(a,float);keep={0,len(a)-1};pending=[(0,len(a)-1)]
 while pending:
  lo,hi=pending.pop()
  if hi-lo<2:continue
  lerp=np.linspace(a[lo],a[hi],hi-lo+1);err=np.linalg.norm(a[lo:hi+1]-lerp,axis=1);i=int(np.argmax(err));
  if err[i]>tol and 0<i<hi-lo:mid=lo+i;keep.add(mid);pending.extend([(lo,mid),(mid,hi)])
 return sorted(keep)
stats={};acts={};facenames=('Blink','JawOpen','Smile')
for name,rows in samples.items():
 N=len(rows)-1;a=bpy.data.actions.new(name);a.use_fake_user=True;ra=a.slots.new('OBJECT',rig.name);ka=a.slots.new('KEY',keys.name);layer=a.layers.new('Performance');strip=layer.strips.new(type='KEYFRAME');rb=strip.channelbags.new(ra);kb=strip.channelbags.new(ka)
 def channel(bag,path,arr,default,tol):
  arr=np.array(arr,float)
  if np.max(abs(arr-np.array(default)))<tol*.12:return
  keep=reduce_rows(arr,tol)
  for j in range(arr.shape[1]):
   if np.max(abs(arr[:,j]-default[j]))<tol*.12:continue
   fc=bag.fcurves.new(data_path=path,index=j);fc.keyframe_points.add(len(keep));fc.keyframe_points.foreach_set('co',np.array([(k,arr[k,j]) for k in keep],dtype='f').ravel());
   for pt in fc.keyframe_points:pt.interpolation='LINEAR'
   fc.update()
 for n in mp.values():
  if n=='Root':continue
  vals=np.array([p[n] for p,l,s in rows]);
  for i in range(1,len(vals)):
   if vals[i]@vals[i-1]<0:vals[i]*=-1
  channel(rb,f'pose.bones["{n}"].rotation_quaternion',vals,[1,0,0,0],.0018)
 channel(rb,'pose.bones["Hips"].location',[np.array(l)*scl for p,l,s in rows],[0,0,0],.0004)
 for j,sk in enumerate(facenames):channel(kb,f'key_blocks["{sk}"].value',[[s[j]] for p,l,s in rows],[0],.004)
 a.use_frame_range=True;a.frame_start=0;a.frame_end=N;acts[name]=(a,ra,ka);stats[name]=[N,len(rb.fcurves)+len(kb.fcurves),sum(len(f.keyframe_points) for bag in [rb,kb] for f in bag.fcurves)];
 for owner,slot in ((rig,ra),(keys,ka)):
  track=owner.animation_data.nla_tracks.new();track.name=name;st=track.strips.new(name,0,a);st.action_slot=slot;st.extrapolation='NOTHING';track.mute=True
for owner in (rig,keys):owner.animation_data.action=None
for b in pose:b.matrix_basis=Matrix.Identity(4)
for k in keys.key_blocks:k.value=0
S.frame_start=0;S.frame_end=72;S.frame_set(0);active(rig);obj.select_set(True);bpy.context.view_layer.update()
print('ACTIONS',stats,flush=True)
# No studio nodes exist in the source; also explicitly export just the character.
bpy.ops.export_scene.gltf(filepath=str(O/'milkfrog.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_anim_single_armature=False,export_merge_animation='ACTION',export_morph=True,export_morph_animation=True,export_frame_range=False,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_skins=True)
# Optional targetless two-bone IK for posing in Blender. Kept off for clip
# playback/export; the game uses the floor-aware solver, not Blender constraints.
for side in ('Left','Right'):
    ik=pose[side+'LowerLeg'].constraints.new('IK');ik.name='Pose IK / enable for editing';ik.chain_count=2;ik.use_tail=True;ik.use_stretch=False;ik.mute=True
for owner,slot in ((rig,acts['Idle'][1]),(keys,acts['Idle'][2])):
 owner.animation_data.action=acts['Idle'][0];owner.animation_data.action_slot=slot
S.frame_set(0);active(rig);rig['Model version']='Game / 05';rig['Expression controls']='Native morphs only: Blink, JawOpen, Smile';rig['IK']='Ground probes and two-bone solving are applied at runtime. Animation library is in-place.';rig.show_in_front=True
for txt in list(bpy.data.texts):bpy.data.texts.remove(txt)
t=bpy.data.texts.new('奶蛙 · 游戏版');t.write('游戏版 / 1.50 m。此场景只包含角色网格和骨架。\n10 个 Action，每个动作在 NLA 均有同名轨；导出 GLB 使用 Actions（按 Action 合并）。表情和骨骼在同一 Action 的不同槽，无驱动骨。\n骨骼检查工作区可查看姿态；两侧 LowerLeg 各有默认关闭的双骨 IK 约束，编辑时可手动启用。双脚的地面追踪在 Godot 运行时工作，不会烘焙场景坡度。\n')
for sc in bpy.data.screens:
 for ar in sc.areas:
  if ar.type=='VIEW_3D':ar.spaces.active.region_3d.view_distance=2.85;ar.spaces.active.region_3d.view_location=(0,0,.74)
for c in list(bpy.data.collections):
 if not len(c.all_objects):bpy.data.collections.remove(c)
for mat0 in list(bpy.data.materials):
 if mat0!=mat and not mat0.users:bpy.data.materials.remove(mat0)
bpy.data.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'milkfrog.blend'),compress=True);(W/'stats.json').write_text(json.dumps({'triangles':len(tris),'vertices':len(co),'height':1.5,'bones':len(mp),'clips':stats}));np.savez(W/'referenceclips.npz',**{name:np.array([sk for p,l,sk in rows]) for name,rows in samples.items()})


