S.frame_start=1;S.frame_end=77
for ad in [rig.animation_data,keys.animation_data]:ad.action=None
for name,a,fa in pairs:
    for owner,act in [(rig,a),(keys,fa)]:
        tr=owner.animation_data.nla_tracks.new();tr.name=name;st=tr.strips.new(name,1,act);st.action_slot=act.slots[0];st.extrapolation='NOTHING';tr.mute=True
active(rig)
for o in [body]+faces:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'MilkFrog.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_morph=True,export_morph_animation=True,export_frame_range=False,export_optimize_animation_size=True,export_skins=True)
for ad in (rig.animation_data,keys.animation_data):
    for tr in list(ad.nla_tracks):ad.nla_tracks.remove(tr)
for _,_,fa in pairs:bpy.data.actions.remove(fa)
for n,dr in [('Blink','Lids'),('JawOpen','Jaw'),('Smile','Grin')]:
    sk=keys.key_blocks[n];sk.value=0;fcu=sk.driver_add('value');d=fcu.driver;d.type='SCRIPTED';v=d.variables.new();v.name='a';v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path=f'pose.bones["{dr}"].location[1]';d.expression='min(1.0,max(0.0,a*25.0))'
for name,ns in [('Torso',('Root','Pelvis','Spine','Chest','Neck','Head')),('Shoulders and arms',('Collar','Forearm','Arm','Palm')),('Fingers',('Finger','Thumb')),('Legs and toes',('Thigh','Shin','Foot','Toe')),('Face controls',('Lids','Grin','Jaw'))]:
    coll=rigdata.collections.new(name)
    for b in rigdata.bones:
        if b.name.startswith(ns):coll.assign(b)
rig.show_in_front=True
rig.animation_data.action=bpy.data.actions['Idle'];S.frame_end=73;S.frame_set(1)
rig['Model version']='Portrait / 04 - continuous shoulders, isolated underarms';rig['Expression controls']='Lids, Jaw, Grin: move along local Y, 0 to 0.04 m';rig['Motion references']='Local character GIFs: overhead sway, rocking laugh and cheek point; authored from silhouettes, not motion capture.'
exec(compile((W/'studio.py').read_text(encoding='utf-8-sig'),str(W/'studio.py'),'exec'))
