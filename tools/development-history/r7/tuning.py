from pathlib import Path
import json
w=Path('work/r7');g=w/'game';
def edit(n,old,new):
 p=g/n;s=p.read_text(encoding='utf-8-sig');assert old in s,old;p.write_text(s.replace(old,new),encoding='utf-8')
f=g/'data/modes.json';d=json.loads(f.read_text(encoding='utf-8'));d['send']['items'][:4]=[[-1.2,.95,-30.],[-3.4,.95,-28.5],[-4.7,.95,-26.2],[-3.6,.95,-23.4]];d['send']['items'][4]=[-4,1.3,-22];d['send']['items'][5]=[-5.5,2.4,-17.3];f.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
edit('modes/Send.gd','for i in cfg.items.size():item(i,vec(cfg.items[i]))','for i in 4:item(i,vec(cfg.items[i]))');edit('modes/Send.gd','var leaf_wave=0.','var leaf_wave=0.\nvar act=1');edit('modes/Send.gd','collected(source)','''collected(source)
 var count=level.score+carried.size()
 if count==4 and act==1:
  act=2;for i in range(4,9):item(i,vec(cfg.items[i]))
  level.ui.toast('第二幕　·　踏叶过桥',2.)
 elif count==9 and act==2:
  act=3;for i in range(9,12):item(i,vec(cfg.items[i]))
  level.ui.toast('第三幕　·　金亭最后三朵',2.)''');edit('modes/Send.gd','if i<2 and items.has(100+i)', '''if i in [0,2] and items.has(4 if i==0 else 5):
   var bud=items[4 if i==0 else 5];bud.position=b.position+Vector3.UP*.85;bud.base_y=bud.position.y
  if i<2 and items.has(100+i)''');edit('modes/Race.gd','short=false;side=0.;jump=0.','short=false;cut_used=checkpoint>entry_d;side=0.;jump=0.');edit('modes/Night.gd','for id in cfg.points:', '''for p0 in [Vector3(-4,3.8,-19),Vector3(19,3.8,-4),Vector3(4,3.8,19),Vector3(-19,3.8,4)]:lamp_light(p0)
 for id in cfg.points:''');edit('scripts/PondLevel.gd','env.volumetric_fog_density=.018','env.volumetric_fog_density=.014');edit('scripts/PondLevel.gd','env.volumetric_fog_length=72.','env.volumetric_fog_length=56.');edit('scripts/PondLevel.gd','env.fog_enabled=true;','env.fog_sun_scatter=0.;env.fog_light_energy=.42;env.fog_enabled=true;');edit('scripts/PondLevel.gd','env.adjustment_brightness=.87','env.adjustment_brightness=.88;env.adjustment_saturation=1.16');edit('scripts/PondLevel.gd','add_child(sun_ref)','''add_child(sun_ref)
 # Keep near-field colours legible; leave the rear of the grove in denser haze.
 var hollow=FogVolume.new();hollow.size=Vector3(84,13,74);hollow.position=Vector3(0,2,-13);var fm=FogMaterial.new();fm.density=-.011;fm.edge_fade=.34;hollow.material=fm;add_child(hollow)''');edit('scripts/Main.gd','camera.yaw=180;camera.pitch=-35','camera.yaw=158 if mode_id=="send" else 180;camera.pitch=-35');edit('project.godot','anti_aliasing/quality/msaa_3d=2','''anti_aliasing/quality/msaa_3d=0
scaling_3d/mode=1
scaling_3d/scale=0.67
environment/volumetric_fog/volume_size=48
environment/volumetric_fog/volume_depth=40
environment/ssao/quality=1
environment/ssao/half_size=true
lights_and_shadows/directional_shadow/size=2048
lights_and_shadows/directional_shadow/soft_shadow_filter_quality=1''');edit('scripts/FollowCamera.gd','var want := _desired_position(false)','var want := _desired_position(false)');edit('scripts/UI.gd','Color(0.06, 0.16, 0.22, 0.92)','Color("2b413b")');edit('scripts/UI.gd','Color(0.20, 0.75, 0.95, 0.85)','Color("bea789")');edit('scripts/UI.gd','Color(0.45, 0.95, 1.0)','Color("edb6ab")');edit('scripts/UI.gd','Color(0.10, 0.28, 0.36, 0.95)','Color("485c4d")')
