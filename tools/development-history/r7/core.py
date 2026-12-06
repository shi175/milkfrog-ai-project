from pathlib import Path
w=Path('work/r7');g=w/'game';base=w/'base';
def read(n):return (base/n).read_text(encoding='utf-8-sig')
def put(n,s):(g/n).write_text(s,encoding='utf-8')
f='scripts/PondLevel.gd';s=read(f);s=s[:s.index('func _build_pillars()')]+s[s.index('func _build_player()'):];i=s.index('func _build_collectibles()');s=s[:i]+s[s.index('# A shallow',i):];s=s.replace('var rng', '''var water_mat:ShaderMaterial
var waves:=PackedVector4Array()
var wave_i:=0
var wave_t:=0.
var wave_cd:=0.
var sun_ref:DirectionalLight3D
var env_ref:Environment
var birdroot:Node3D
var sky_birds:Array=[]
var garden:Array=[]
var rng''');i=s.index('env.ambient_light_color');j=s.index('func _build_ground()',i);s=s[:i]+'''env_ref=env
	env.ambient_light_color=Color("cfe3ff");env.ambient_light_energy=.22;env.tonemap_mode=Environment.TONE_MAPPER_ACES;env.tonemap_exposure=.95
	env.fog_enabled=true;env.fog_light_color=Color("bcd8e8");env.fog_density=.006;env.fog_aerial_perspective=.65
	env.volumetric_fog_enabled=true;env.volumetric_fog_density=.018;env.volumetric_fog_albedo=Color("f2f6ff");env.volumetric_fog_anisotropy=.45;env.volumetric_fog_length=72.
	env.glow_enabled=true;env.glow_intensity=.55;env.glow_bloom=.10;env.glow_hdr_threshold=1.05;env.ssao_enabled=true;env.ssao_radius=1.4;env.ssao_intensity=1.6
	env.ssr_enabled=true;env.ssr_max_steps=56;env.ssr_fade_in=.15;env.ssr_fade_out=2.;env.ssr_depth_tolerance=.35
	var we=WorldEnvironment.new();we.environment=env;add_child(we)
	sun_ref=DirectionalLight3D.new();sun_ref.rotation_degrees=Vector3(-22,-38,0);sun_ref.light_color=Color("ffd9a8");sun_ref.light_energy=2.4;sun_ref.light_angular_distance=1.2;sun_ref.shadow_enabled=true;sun_ref.directional_shadow_max_distance=60;sun_ref.shadow_blur=1.2;sun_ref.light_volumetric_fog_energy=1.8;add_child(sun_ref)

'''+s[j:];s=s.replace('m.shader = WATER','m.shader = WATER\n\twater_mat=m;waves.resize(8);m.set_shader_parameter("rings",waves)');s=s.replace('_spawn_shore()\n','''_spawn_shore()
	var bed=PlaneMesh.new();bed.size=Vector2(184,184);bed.subdivide_width=70;bed.subdivide_depth=70
	var ar=bed.get_mesh_arrays();var vs:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
	for i in vs.size():
		var q=Vector2(vs[i].x,vs[i].z);var near=clampf((q.distance_to(Vector2(0,-31))-3.)/12.,0.,1.);vs[i].y=-.085-near*(1.15+.7*sin(q.x*.12)*cos(q.y*.13))
	ar[Mesh.ARRAY_VERTEX]=vs;var sea=ArrayMesh.new();sea.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar);var mi=MeshInstance3D.new();mi.mesh=sea;mi.material_override=pigment("9d9972");add_child(mi)
''',1);s+='''
func scenery():
 var kit=kit_type.new();add_child(kit);kit.shore();kit.flush();leaf_mesh=pad_geometry()
 for i in 74:
  var ang=i*2.39996;var rad=sqrt((i+.5)/74.)*39.;var at=Vector3(cos(ang)*rad,.015,sin(ang)*rad);var leaf=piece(self,leaf_mesh,at,Vector3(1.1,.20,.94),["68976f","80a370","629075"][i%3]);leaf.rotation.y=ang
  if i%7==0:
   var parent=Node3D.new();add_child(parent);parent.position=at;garden.append(parent)
   for j in 9:
    var a=j*TAU/9.;var v=Vector3(cos(a),0,sin(a));var pet=kit.piece(parent,'ell',v*.30+Vector3.UP*.23,Vector3(.32,.68,.26),'edb9ad' if j%2 else 'dda0a3');pet.quaternion=Quaternion(Vector3.UP,(v+Vector3.UP*.8).normalized());
   kit.piece(parent,'ell',Vector3.UP*.37,Vector3(.28,.20,.28),'e9be72')
 birdroot=Node3D.new();add_child(birdroot)
 for i in 12:
  var b=Node3D.new();birdroot.add_child(b);sky_birds.append(b)
  for side in [-1,1]:kit.piece(b,'ell',Vector3(side*.4,0,0),Vector3(.92,.10,.26),'!657e82')
func ripple(at:Vector3):
 waves[wave_i]=Vector4(at.x,at.z,wave_t,1.);wave_i=(wave_i+1)%8;water_mat.set_shader_parameter('rings',waves)
func visual_tick(dt):
 wave_t+=dt;wave_cd-=dt;water_mat.set_shader_parameter('clock',wave_t)
 if wave_cd<=0. and player and player.position.y<.28 and Vector2(player.velocity.x,player.velocity.z).length()>.3:
  wave_cd=.12;var feet=player.grounded_legs;ripple(feet.last_ankle[wave_i%2] if feet and feet.solved[wave_i%2] else player.position)
 for i in sky_birds.size():
  var a=wave_t*.072+(i/4)*2.1;var b=sky_birds[i];b.position=Vector3(54*cos(a)+(i%4)*1.6,14+sin(a*3)+(i%3)*.65,50*sin(a)+(i%4)*1.25);b.rotation.y=-a;b.get_child(0).rotation.z=sin(wave_t*TAU/.4+i)*.32;b.get_child(1).rotation.z=-b.get_child(0).rotation.z
func lighting(night):
 env_ref.ambient_light_energy=.05 if night else .22;env_ref.fog_light_color=Color('233656') if night else Color('bcd8e8');env_ref.sky.sky_material.sky_top_color=Color('0a1837') if night else Color('83cce6');env_ref.sky.sky_material.sky_horizon_color=Color('314369') if night else Color('e8f4dc');sun_ref.light_color=Color('94add3') if night else Color('ffd9a8');sun_ref.light_energy=.34 if night else 2.4;water_mat.set_shader_parameter('night',1. if night else 0.)
 for l in player.find_children('*','OmniLight3D',true,false):l.visible=not night
''';put(f,s);f='scripts/Main.gd';s=read(f);a=s.index('func _ready()');b=s.index('# -------------------------------------------------------------',a);s=s[:a]+'''const kit_type=preload("res://scripts/PondKit.gd")
const MODES={"send":preload("res://modes/Send.gd"),"race":preload("res://modes/Race.gd"),"night":preload("res://modes/Night.gd"),"launch":preload("res://modes/Launch.gd")}
var cfg:Dictionary
var records:=ConfigFile.new()
var mode
var mode_id="send"
var terrain:Node3D
var intro=0.
var epoch=0
var stopped=false
var slow_win=false
var stage_name=""
func unlocked(id):return cfg[id].unlock=="" or records.get_value("modes/"+cfg[id].unlock,"finished",false)
func _ready():
 cmd_args=OS.get_cmdline_args()+OS.get_cmdline_user_args();cfg=JSON.parse_string(FileAccess.get_file_as_string("res://data/modes.json"));records.load(SAVE_PATH)
 if records.has_section_key('best','time') and not records.has_section_key('modes/send','best_time'):records.set_value('modes/send','legacy_time',records.get_value('best','time'))
 _build_environment();_build_ground();_build_boundary();scenery();terrain=Node3D.new();terrain.name='PondTerraces';add_child(terrain);var n=get_child_count();_build_tiers()
 for obj in get_children().slice(n):obj.reparent(terrain)
 var kit=kit_type.new();terrain.add_child(kit);kit.architecture();player=_build_player();camera=_build_camera(player);player.camera=camera;_build_audio();_build_ui();player.jumped.connect(func(): audio.play('jump',-8);player.squash(true,1.));player.landed.connect(func(sp):audio.play('land',-10);player.squash(false,clampf(sp/9.,0.,1.));ripple(player.position));_on_menu();_handle_cli()
func scenery():pass
func lighting(_night):pass
func visual_tick(_dt):pass
func ripple(_p):pass

'''+s[b:];a=s.index('func _build_collectibles()');b=s.index('func _build_audio()',a);s=s[:a]+s[b:];a=s.index('var _pre_cheer_lens');b=s.index('func _unhandled_input',a);s=s[:a]+'''func _on_start():select_mode(mode_id)
func select_mode(id):
 if not cfg.has(id) or not unlocked(id):return
 mode_id=id;_start_round()
func _start_round():
 epoch+=1;stopped=false;slow_win=false;Engine.time_scale=1.;clear_mode();terrain.visible=mode_id in ['send','night'];terrain.process_mode=Node.PROCESS_MODE_INHERIT if terrain.visible else Node.PROCESS_MODE_DISABLED;lighting(mode_id=='night');score=0;elapsed=0.;won=false;time_left=float(cfg[mode_id].time_limit);var sp=cfg[mode_id].spawn;player.spawn_point=Vector3(sp[0],sp[1],sp[2]);player.respawn();player.rotation.y=PI;player.stamina=100.;player.locked_time=0.;player.special=mode_id in ['race','launch'];player.set_motion_state(false,true);mode=MODES[mode_id].new();add_child(mode);mode.setup(self,cfg[mode_id]);camera.cinematic=false;camera.auto_orbit=false;camera.yaw=180;camera.pitch=-16;camera.distance=8.5;camera.pivot_height=1.6;state=State.PLAY;intro=1.2;player.active=false;audio.start_bgm();ui.show_hud();Input.mouse_mode=Input.MOUSE_MODE_CAPTURED;ui.toast(mode.intro_text,2.7)
func clear_mode():
 if is_instance_valid(mode):remove_child(mode);mode.queue_free()
 mode=null;collectibles.clear();player.carry_count=0;player.crouch=false;player.special=false
func _on_restart():_start_round()
func _on_menu():
 epoch+=1;slow_win=false;stopped=false;Engine.time_scale=1.;clear_mode();state=State.MENU;terrain.show();terrain.process_mode=Node.PROCESS_MODE_INHERIT;lighting(false);camera.cinematic=true;player.active=false;player.set_motion_state(false,true);Input.mouse_mode=Input.MOUSE_MODE_VISIBLE;audio.stop_bgm();ui.show_menu('')
func _on_resume():state=State.PLAY;player.active=intro<=0.;player.set_motion_state(false,false);ui.show_hud();Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
func _apply_state(s):
 if s==State.PAUSE:state=s;player.active=false;player.set_motion_state(true,false);ui.show_pause();Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
 elif s==State.PLAY:_on_resume()
 elif s==State.MENU:_on_menu()
func _end_round(win):
 if state!=State.PLAY:return
 won=win;state=State.RESULT;var tok=epoch;player.active=false;player.set_motion_state(false,true);Input.mouse_mode=Input.MOUSE_MODE_VISIBLE;var sec='modes/'+mode_id;records.set_value(sec,'finished',true)
 if win:
  records.set_value(sec,'best_time',minf(elapsed,records.get_value(sec,'best_time',1e7)));records.set_value(sec,'best_score',maxi(mode.points(),records.get_value(sec,'best_score',0)))
 if not OS.get_cmdline_user_args().has('--qa') and not cmd_args.any(func(x):return x.begins_with('--shot')):records.save(SAVE_PATH)
 audio.finish(win);ui.hud_root.hide();camera.shake(.18)
 if win:
  slow_win=true;Engine.time_scale=.35;camera.distance=3.35;camera.pitch=-9.;camera.pivot_height=.88;player.rotation.y=deg_to_rad(camera.yaw)+PI;player.celebrate();var tw=create_tween().set_ignore_time_scale(true);tw.tween_property(camera,'yaw',camera.yaw+30.,1.35);mode.finale();await get_tree().create_timer(.6,true,false,true).timeout
  if tok!=epoch:return
  slow_win=false;Engine.time_scale=1.;await get_tree().create_timer(.8,true,false,true).timeout
  if tok!=epoch:return
 else:audio.play('lose',-5)
 ui.show_result('挑战完成' if win else '本局结束',mode.summary(),('用时 %.1f 秒　·　%s' % [elapsed,mode.grade()]) if win else '调整路线，再来一局',win)
func hitstop():
 if stopped or slow_win:return
 stopped=true;var tok=epoch;Engine.time_scale=.05;await get_tree().create_timer(.06,true,false,true).timeout
 if tok!=epoch:return
 stopped=false
 if not slow_win:Engine.time_scale=1.
func feedback(at):audio.play('pickup',-5);camera.shake(.10);ui.fly(camera.unproject_position(at));hitstop()
func _physics_process(dt):
 if state!=State.PLAY or not mode:return
 if intro>0.:
  intro-=dt;camera.distance=lerpf(6.5,8.5,maxf(0.,intro)/1.2)
  if intro<=0.:player.active=true;mode.begin()
  return
 elapsed+=dt
 if cfg[mode_id].time_limit>0:time_left=maxf(0.,time_left-dt)
 mode.tick(dt)
 if state==State.PLAY and cfg[mode_id].time_limit>0 and time_left<=0.:_end_round(false)
func _process(dt):
 if state!=State.PAUSE:visual_tick(dt)
 if state==State.PLAY and mode:ui.draw_mode(mode,time_left,player.stamina);audio.mix_layers(time_left>0. and time_left<30.,camera.position.y,dt);camera.set_sprinting(player.sprinting)
''' +s[b:s.index('func _process(delta: float)',b)]+s[s.index('func _handle_cli()'):];s=s.replace('await get_tree().create_timer(0.3).timeout\n\t\tawait _shot("res://shots/result.png")','await get_tree().create_timer(1.7,true,false,true).timeout\n\t\tawait _shot("res://shots/result.png")');put(f,s)

