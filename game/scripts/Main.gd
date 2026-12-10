extends Node3D
## 主控：状态机（菜单/游戏/暂停/结算）+ 三层关卡 + 收集物 + HUD + 音效
## 场景全部由代码生成，不依赖任何拖拽资源。

enum State { MENU, PLAY, PAUSE, RESULT }

const TOTAL := 12
const TIME_LIMIT := 110.0
const GRID_SHADER := preload("res://shaders/grid.gdshader")
const SAVE_PATH := "user://save.cfg"

const SPAWN := Vector3(0, 1.1, -31)

# 收集点：地面 4 / 一层 4 / 二层 3 / 台顶 1
const POINTS := [
 Vector3(21, 1.2, 21), Vector3(-21, 1.2, 21), Vector3(21, 1.2, -21), Vector3(-21, 1.2, -21),
 Vector3(10, 2.8, 17), Vector3(-10, 2.8, 17), Vector3(10, 2.8, -17), Vector3(-10, 2.8, -17),
 Vector3(0, 4.4, 11.75), Vector3(0, 4.4, -11.75), Vector3(11.75, 4.4, 0),
 Vector3(0, 5.7, 0),
]

var state: int = State.MENU
var score := 0
var time_left := TIME_LIMIT
var elapsed := 0.0
var won := false

var player: CharacterBody3D
var camera: Camera3D
var ui: CanvasLayer
var audio: Node
var collectibles: Array[Node] = []

var best_elapsed := -1.0
var best_rating := "--"

var cmd_args := PackedStringArray()

const kit_type=preload("res://scripts/PondKit.gd")
const MODE_ORDER := ["send", "race", "night", "launch", "hop", "catch"]
const MODES={
 "send":preload("res://modes/Send.gd"),
 "race":preload("res://modes/Race.gd"),
 "night":preload("res://modes/Night.gd"),
 "launch":preload("res://modes/Launch.gd"),
 "hop":preload("res://modes/Hop.gd"),
 "catch":preload("res://modes/Catch.gd"),
}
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
func _ready():
 cmd_args=OS.get_cmdline_args()+OS.get_cmdline_user_args();cfg=JSON.parse_string(FileAccess.get_file_as_string("res://data/modes.json"));records.load(SAVE_PATH)
 if records.has_section_key('best','time') and not records.has_section_key('modes/send','best_time'):records.set_value('modes/send','legacy_time',records.get_value('best','time'))
 _build_environment();_build_ground();_build_boundary();scenery();terrain=Node3D.new();terrain.name='PondTerraces';add_child(terrain);var n=get_child_count();_build_tiers()
 for obj in get_children().slice(n):obj.reparent(terrain)
 var kit=kit_type.new();terrain.add_child(kit);kit.architecture();player=_build_player();camera=_build_camera(player);player.camera=camera;_build_audio();_build_ui();player.jumped.connect(func(): audio.play('jump',-8);player.squash(true,1.));player.landed.connect(func(sp):audio.play('land',-10);player.squash(false,clampf(sp/9.,0.,1.));ripple(player.position));_on_menu();_handle_cli()
func scenery():pass
func lighting(_night):pass
func set_atmosphere(_mood: String):pass
func visual_tick(_dt):pass
func ripple(_p):pass
func get_next_mode_id() -> String:
 var i := MODE_ORDER.find(mode_id)
 return MODE_ORDER[(i + 1) % MODE_ORDER.size()] if i >= 0 else MODE_ORDER[0]

# ------------------------------------------------------------- 材质与几何

func _mat(color: Color, metallic := 0.2, roughness := 0.5, emission := Color(0, 0, 0), energy := 0.0) -> StandardMaterial3D:
 var m := StandardMaterial3D.new()
 m.albedo_color = color
 m.metallic = metallic
 m.roughness = roughness
 if energy > 0.0:
  m.emission_enabled = true
  m.emission = emission
  m.emission_energy_multiplier = energy
 return m

func _add_box(pos: Vector3, size: Vector3, mat: Material, rot_deg := Vector3.ZERO) -> MeshInstance3D:
 var mi := MeshInstance3D.new()
 var bm := BoxMesh.new()
 bm.size = size
 mi.mesh = bm
 mi.material_override = mat
 mi.position = pos
 mi.rotation_degrees = rot_deg
 add_child(mi)

 var sb := StaticBody3D.new()
 var cs := CollisionShape3D.new()
 var sh := BoxShape3D.new()
 sh.size = size
 cs.shape = sh
 sb.add_child(cs)
 sb.position = pos
 sb.rotation_degrees = rot_deg
 add_child(sb)
 return mi

# ---------------------------------------------------------------- 环境

func _build_environment() -> void:
 var env := Environment.new()
 env.background_mode = Environment.BG_SKY

 var sky := Sky.new()
 var sky_mat := ProceduralSkyMaterial.new()
 sky_mat.sky_top_color = Color(0.03, 0.06, 0.13)
 sky_mat.sky_horizon_color = Color(0.09, 0.15, 0.23)
 sky_mat.ground_bottom_color = Color(0.02, 0.03, 0.05)
 sky_mat.ground_horizon_color = Color(0.07, 0.11, 0.17)
 sky_mat.sun_angle_max = 8.0
 sky_mat.sun_curve = 0.12
 sky.sky_material = sky_mat
 env.sky = sky

 env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
 env.ambient_light_energy = 1.15
 env.tonemap_mode = Environment.TONE_MAPPER_ACES
 env.fog_enabled = true
 env.fog_light_color = Color(0.06, 0.11, 0.17)
 env.fog_density = 0.008
 env.glow_enabled = true
 env.glow_intensity = 0.25
 env.glow_bloom = 0.08
 if "--noglow" in cmd_args:
  env.glow_enabled = false

 var we := WorldEnvironment.new()
 we.environment = env
 add_child(we)

 var sun := DirectionalLight3D.new()
 sun.rotation_degrees = Vector3(-52, -35, 0)
 sun.light_color = Color(0.72, 0.82, 1.0)
 sun.light_energy = 1.9
 sun.shadow_enabled = true
 sun.directional_shadow_max_distance = 160.0
 add_child(sun)

func _build_ground() -> void:
 var ground := MeshInstance3D.new()
 ground.name = "Ground"
 var pm := PlaneMesh.new()
 pm.size = Vector2(84, 84)
 ground.mesh = pm
 ground.position = Vector3(0, 0.01, 0)
 var mat := ShaderMaterial.new()
 mat.shader = GRID_SHADER
 ground.material_override = mat
 add_child(ground)

 _add_box(Vector3(0, -0.5, 0), Vector3(84, 1, 84), _mat(Color(0.04, 0.06, 0.09)))

func _build_boundary() -> void:
 var mat := _mat(Color(0.08, 0.11, 0.16), 0.3, 0.45, Color(0.10, 0.35, 0.55), 0.9)
 for w in [
  [Vector3(0, 3, 41), Vector3(84, 6, 1)],
  [Vector3(0, 3, -41), Vector3(84, 6, 1)],
  [Vector3(41, 3, 0), Vector3(1, 6, 84)],
  [Vector3(-41, 3, 0), Vector3(1, 6, 84)],
 ]:
  _add_box(w[0], w[1], mat)

func _build_tiers() -> void:
 var body := _mat(Color("698d70"), 0.0, 0.86)
 var edge := _mat(Color("d9d4a0"), 0.0, 0.77)

 # 一层：顶面 1.6，外 22 内 14
 _add_box(Vector3(0, 1.4, 17), Vector3(44, 0.4, 6), body)
 _add_box(Vector3(0, 1.4, -17), Vector3(44, 0.4, 6), body)
 _add_box(Vector3(17, 1.4, 0), Vector3(6, 0.4, 44), body)
 _add_box(Vector3(-17, 1.4, 0), Vector3(6, 0.4, 44), body)

 # 二层：顶面 3.2，外 14.5 内 9
 _add_box(Vector3(0, 3.0, 11.75), Vector3(29, 0.4, 5.5), body)
 _add_box(Vector3(0, 3.0, -11.75), Vector3(29, 0.4, 5.5), body)
 _add_box(Vector3(11.75, 3.0, 0), Vector3(5.5, 0.4, 29), body)
 _add_box(Vector3(-11.75, 3.0, 0), Vector3(5.5, 0.4, 29), body)

 # 台座：顶面 4.5
 var ped := MeshInstance3D.new()
 var cm := CylinderMesh.new()
 cm.top_radius = 4.2
 cm.bottom_radius = 4.6
 cm.height = 1.3
 ped.mesh = cm
 ped.material_override = body
 ped.position = Vector3(0, 3.85, 0)
 add_child(ped)

 var sb := StaticBody3D.new()
 var cs := CollisionShape3D.new()
 var cyl := CylinderShape3D.new()
 cyl.radius = 4.4
 cyl.height = 1.3
 cs.shape = cyl
 sb.add_child(cs)
 sb.position = Vector3(0, 3.85, 0)
 add_child(sb)

 # 发光边条：帮助分辨层级
 for r in [19.9, 14.1]:
  var y := 1.62 if r > 15.0 else 3.22
  _add_box(Vector3(0, y, r), Vector3(40, 0.06, 0.18), edge)
  _add_box(Vector3(0, y, -r), Vector3(40, 0.06, 0.18), edge)
  _add_box(Vector3(r, y, 0), Vector3(0.18, 0.06, 40), edge)
  _add_box(Vector3(-r, y, 0), Vector3(0.18, 0.06, 40), edge)

 # 坡道：地面 -> 一层（四个方向）
 var ramp := _mat(Color("b59871"), 0.08, 0.72)
 _add_box(Vector3(0, 0.43, 23.75), Vector3(4.6, 1.2, 8.6), ramp, Vector3(11.2, 0, 0))
 _add_box(Vector3(0, 0.43, -23.75), Vector3(4.6, 1.2, 8.6), ramp, Vector3(-11.2, 0, 0))
 _add_box(Vector3(23.75, 0.43, 0), Vector3(8.6, 1.2, 4.6), ramp, Vector3(0, 0, -11.2))
 _add_box(Vector3(-23.75, 0.43, 0), Vector3(8.6, 1.2, 4.6), ramp, Vector3(0, 0, 11.2))

 # 坡道：一层 -> 二层（南北两条）
 _add_box(Vector3(0, 2.05, 16.75), Vector3(5, 1.2, 5.2), ramp, Vector3(19.6, 0, 0))
 _add_box(Vector3(0, 2.05, -16.75), Vector3(5, 1.2, 5.2), ramp, Vector3(-19.6, 0, 0))

 # 坡道：二层 -> 台座
 _add_box(Vector3(-7.2, 3.5, 0), Vector3(7.2, 1.2, 5), ramp, Vector3(0, 0, 11.7))

 # 坡道：中庭（地面）-> 一层内侧（防止掉进院子出不来）
 _add_box(Vector3(0, 0.47, 12.5), Vector3(6, 1.2, 4.4), ramp, Vector3(-20.0, 0, 0))
 _add_box(Vector3(0, 0.47, -12.5), Vector3(6, 1.2, 4.4), ramp, Vector3(20.0, 0, 0))
 _add_box(Vector3(12.5, 0.47, 0), Vector3(4.4, 1.2, 6), ramp, Vector3(0, 0, 20.0))
 _add_box(Vector3(-12.5, 0.47, 0), Vector3(4.4, 1.2, 6), ramp, Vector3(0, 0, -20.0))

func _build_pillars() -> void:
 var body := _mat(Color(0.07, 0.09, 0.13), 0.55, 0.5)
 var cap := _mat(Color(0.05, 0.30, 0.45), 0.2, 0.2, Color(0.15, 0.85, 1.10), 1.3)

 var ring := 8
 for i in ring:
  var a := float(i) / float(ring) * TAU + deg_to_rad(22.5)
  var p := Vector3(cos(a), 0.0, sin(a)) * 30.0
  _add_box(p + Vector3(0, 3.0, 0), Vector3(1.3, 6.0, 1.3), body)
  _add_box(p + Vector3(0, 6.15, 0), Vector3(1.45, 0.30, 1.45), cap)

func _build_beacon() -> void:
 # 台顶上方一颗小的漂浮光球（不要做成直冲镜头的光柱）
 var m := MeshInstance3D.new()
 var sm := SphereMesh.new()
 sm.radius = 0.35
 sm.height = 0.7
 m.mesh = sm
 m.material_override = _mat(Color(0.3, 0.95, 1.0), 0.0, 0.05, Color(0.35, 0.95, 1.0), 2.0)
 m.position = Vector3(0, 7.2, 0)
 add_child(m)

 var lt := OmniLight3D.new()
 lt.light_color = Color(0.45, 0.95, 1.0)
 lt.light_energy = 0.9
 lt.omni_range = 14.0
 lt.position = Vector3(0, 6.6, 0)
 add_child(lt)

# ---------------------------------------------------------------- 玩家 / 相机

func _build_player() -> CharacterBody3D:
 var p := CharacterBody3D.new()
 p.name = "Player"
 p.position = SPAWN
 p.rotation_degrees.y = 180.0
 p.set_script(load("res://scripts/Player.gd"))

 var col := CollisionShape3D.new()
 var cap := CapsuleShape3D.new()
 cap.radius = 0.32
 cap.height = 1.50
 col.shape = cap
 col.position = Vector3(0, 0.75, 0)
 p.add_child(col)

 var model_scene: PackedScene = load("res://models/milkfrog.glb")
 if model_scene != null:
  var model: Node3D = model_scene.instantiate()
  model.name = "MilkFrog"
  model.rotation_degrees.y = 180.0
  p.add_child(model)
  p.set("model", model)
 else:
  var bm := MeshInstance3D.new()
  var capsule := CapsuleMesh.new()
  capsule.radius = 0.32
  capsule.height = 1.50
  bm.mesh = capsule
  bm.material_override = _mat(Color(0.85, 0.9, 0.95), 0.1, 0.3)
  bm.position = Vector3(0, 0.75, 0)
  p.add_child(bm)

 var fill := OmniLight3D.new()
 fill.light_color = Color(1.0, 0.94, 0.82)
 fill.light_energy = 2.4
 fill.omni_range = 8.0
 fill.position = Vector3(0.3, 2.2, 0.9)
 fill.shadow_enabled = false
 p.add_child(fill)

 var front := OmniLight3D.new()
 front.light_color = Color(1.0, 0.96, 0.88)
 front.light_energy = 1.3
 front.omni_range = 4.5
 front.position = Vector3(0, 1.5, -1.1)
 front.shadow_enabled = false
 p.add_child(front)

 add_child(p)
 return p

func _build_camera(target: Node3D) -> Camera3D:
 var cam := Camera3D.new()
 cam.name = "Camera3D"
 cam.fov = 62.0
 cam.far = 600.0
 cam.set_script(load("res://scripts/FollowCamera.gd"))
 cam.set("target", target)
 add_child(cam)
 cam.global_position = target.global_position + Vector3(0, 3.0, 7.0)
 return cam

# ---------------------------------------------------------------- 收集物

func _build_audio() -> void:
 audio = Node.new()
 audio.name = "Audio"
 audio.set_script(load("res://scripts/Audio.gd"))
 add_child(audio)

func _build_ui() -> void:
 ui = CanvasLayer.new()
 ui.name = "UI"
 ui.set_script(load("res://scripts/UI.gd"))
 add_child(ui)

 ui.start_pressed.connect(_on_start)
 ui.resume_pressed.connect(_on_resume)
 ui.restart_pressed.connect(_on_restart)
 ui.menu_pressed.connect(_on_menu)

# ---------------------------------------------------------------- 状态机

func _on_start():select_mode(mode_id)
## 所有已注册的玩法都可直接进入。存档仅用于显示成绩，入口也校验配置与实现是否成对存在。
func select_mode(id: String) -> void:
 if not cfg.has(id) or not MODES.has(id):
  return
 mode_id = id
 _start_round()
func _start_round():
 epoch+=1;stopped=false;slow_win=false;Engine.time_scale=1.;clear_mode();terrain.visible=mode_id in ['send','night','hop','catch'];terrain.process_mode=Node.PROCESS_MODE_INHERIT if terrain.visible else Node.PROCESS_MODE_DISABLED;set_atmosphere('night' if mode_id=='night' else 'sunset' if mode_id=='hop' else 'twilight' if mode_id=='catch' else 'morning');score=0;elapsed=0.;won=false;time_left=float(cfg[mode_id].time_limit);var sp=cfg[mode_id].spawn;player.spawn_point=Vector3(sp[0],sp[1],sp[2]);player.respawn();player.rotation.y=PI;player.stamina=100.;player.locked_time=0.;player.speed_boost=1.0;player.dash_time=0.0;player.special=mode_id in ['race','launch'];player.set_motion_state(false,true);mode=MODES[mode_id].new();add_child(mode);mode.setup(self,cfg[mode_id]);camera.cinematic=false;camera.auto_orbit=false;camera.yaw=158 if mode_id in ["send","hop","catch"] else 180;camera.pitch=-35 if mode_id=="launch" else -16;camera.distance=8.5;camera.pivot_height=1.6;state=State.PLAY;intro=1.2;player.active=false;audio.start_bgm();ui.show_hud();Input.mouse_mode=Input.MOUSE_MODE_CAPTURED;ui.toast(mode.intro_text,2.7)
func clear_mode():
 if is_instance_valid(mode):remove_child(mode);mode.queue_free()
 mode=null;collectibles.clear();player.carry_count=0;player.crouch=false;player.special=false;player.on_leaf=false;player.speed_boost=1.0;player.dash_time=0.0;player.set_collision_mask_value(2,false);player.set_platform_floor_layers(4294967295)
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
  records.set_value(sec,'best_time',minf(elapsed,records.get_value(sec,'best_time',1e7)))
  records.set_value(sec,'best_score',maxi(mode.points(),records.get_value(sec,'best_score',0)))
  var cur_g: String = mode.grade()
  var prev_g: String = str(records.get_value(sec,'best_grade',''))
  var order := {'S':4,'A':3,'B':2,'C':1,'':0}
  if order.get(cur_g,0) >= order.get(prev_g,0):
   records.set_value(sec,'best_grade',cur_g)
 if not OS.get_cmdline_user_args().has('--qa') and not Array(cmd_args).any(func(x):return x.begins_with('--shot')):records.save(SAVE_PATH)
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
func _unhandled_input(event: InputEvent) -> void:
 if not (event is InputEventKey) or not event.pressed or event.echo:
  return
 var k: int = event.keycode
 match state:
  State.PLAY:
   if k == KEY_ESCAPE:
    _apply_state(State.PAUSE)
  State.PAUSE:
   if k == KEY_ESCAPE:
    _on_resume()
   elif k == KEY_R:
    _on_restart()
  State.RESULT:
   if k == KEY_R:
    _on_restart()
   elif k == KEY_ESCAPE:
    _on_menu()

func _handle_cli() -> void:
 var mode := ""
 for a in cmd_args:
  if a.begins_with("--shot"):
   mode = "play"
   if "=" in a:
    mode = a.split("=")[1]
 if mode == "":
  return

 await get_tree().create_timer(0.6).timeout

 if mode == "menu":
  await _shot("res://shots/menu.png")
 elif MODES.has(mode):
  await stage_chapter_photo(mode)
  await _shot("res://shots/" + mode + ".png")
 elif mode == "result":
  _start_round()
  await get_tree().create_timer(0.4).timeout
  score = TOTAL
  elapsed=86.;time_left = 24.0
  _end_round(true)
  await get_tree().create_timer(1.7,true,false,true).timeout
  await _shot("res://shots/result.png")
 elif mode == "overhead":
  _start_round()
  await get_tree().create_timer(0.3).timeout
  camera.set_process(false)
  camera.global_position = Vector3(0, 58, 92)
  camera.look_at(Vector3(0, 2, 0), Vector3.UP)
  await get_tree().create_timer(0.2).timeout
  await _shot("res://shots/overhead.png")
 else:
  _start_round()
  await get_tree().create_timer(3.2).timeout
  await _shot("res://shots/play.png")

 audio.stop_bgm();var drain=Time.get_ticks_msec()+350
 while Time.get_ticks_msec()<drain:await get_tree().process_frame
 var tree=get_tree();queue_free();await tree.process_frame;await tree.process_frame;tree.quit()

## Only called by screenshot utilities. Ordinary sessions always spawn at the configured start.
func stage_chapter_photo(id: String) -> void:
 select_mode(id)
 await get_tree().create_timer(2.85).timeout
 match id:
  'send':
   player.position=Vector3(-5.65,3.54,-9.6);camera.yaw=201.;camera.pitch=-22.;camera.distance=6.2
  'race':
   mode.along=mode.current_gates[0].d-14.
  'night':
   player.position=mode.refuge_centers[0];camera.yaw=45.;camera.pitch=-21.;camera.distance=6.0
   var crouch:=InputEventKey.new();crouch.physical_keycode=KEY_CTRL;crouch.keycode=KEY_CTRL;crouch.pressed=true;Input.parse_input_event(crouch);Input.flush_buffered_events()
  'launch':
   camera.yaw=173.;camera.pitch=-32.
   var press:=InputEventKey.new();press.physical_keycode=KEY_SPACE;press.keycode=KEY_SPACE;press.pressed=true;Input.parse_input_event(press);Input.flush_buffered_events()
  'hop':
   player.position=Vector3(14.6,9.2,-2.5);camera.yaw=125.;camera.pitch=-14.;camera.distance=7.2
  'catch':
   player.position=Vector3(-6.0,2.2,-17.0);camera.yaw=155.;camera.pitch=-18.;camera.distance=7.4
 await get_tree().create_timer(.84).timeout

func _shot(path: String) -> void:
 await RenderingServer.frame_post_draw
 var img := get_viewport().get_texture().get_image()
 if OS.has_feature("template"):path=path.replace("res://shots/","user://shots/")
 DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
 var err := img.save_png(ProjectSettings.globalize_path(path))
 print("SHOT ", path, " err=", err)

