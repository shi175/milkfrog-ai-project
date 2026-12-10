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
var ml: Node
var difficulty_mode := "auto"  # "auto" | "easy" | "normal" | "hard"
var quality_preset := 2        # 0=低, 1=中, 2=高
var lotus_seeds := 60          # 莲子货币（初始赠 60 莲子可直接体验装扮）
var unlocked_cosmetics := ["none"]
var equipped_cosmetic := "none"
var _pickup_streak := 0
var _pickup_streak_t := 0.0
var last_ml_note := ""
var last_fail_hint := ""

const COSMETIC_CATALOG := [
 {"id": "none", "name": "原初奶蛙", "cost": 0},
 {"id": "lotus_hat", "name": "青荷叶帽", "cost": 30},
 {"id": "golden_bell", "name": "鎏金铃铛", "cost": 50},
 {"id": "red_scarf", "name": "朱红围巾", "cost": 80},
]

func _ready():
 cmd_args=OS.get_cmdline_args()+OS.get_cmdline_user_args();cfg=JSON.parse_string(FileAccess.get_file_as_string("res://data/modes.json"));records.load(SAVE_PATH)
 if records.has_section_key('best','time') and not records.has_section_key('modes/send','best_time'):records.set_value('modes/send','legacy_time',records.get_value('best','time'))
 _load_meta_state()
 ml = preload("res://scripts/AdaptiveML.gd").new()
 ml.name = "AdaptiveML"
 ml.adaptive_enabled = bool(records.get_value("settings", "ai_assist", true))
 ml.diff_mult = float(records.get_value("settings", "ml_diff_mult", 1.0))
 add_child(ml)
 _build_environment();_build_ground();_build_boundary();scenery();terrain=Node3D.new();terrain.name='PondTerraces';add_child(terrain);var n=get_child_count();_build_tiers()
 for obj in get_children().slice(n):obj.reparent(terrain)
 var kit=kit_type.new();terrain.add_child(kit);kit.architecture();player=_build_player();camera=_build_camera(player);player.camera=camera;_build_audio();_build_ui()
 _apply_loaded_settings()
 player.jumped.connect(func(): audio.play('jump',-8);player.squash(true,1.));player.landed.connect(func(sp):audio.play('land',-10);player.squash(false,clampf(sp/9.,0.,1.));ripple(player.position));_on_menu();_handle_cli()

func _load_meta_state() -> void:
 difficulty_mode = str(records.get_value("settings", "difficulty", "auto"))
 quality_preset = int(records.get_value("settings", "quality", 2))
 lotus_seeds = int(records.get_value("meta", "lotus_seeds", 60))
 var u = records.get_value("meta", "unlocked_cosmetics", ["none"])
 if u is Array:
  unlocked_cosmetics = u
 equipped_cosmetic = str(records.get_value("meta", "equipped_cosmetic", "none"))

func _apply_loaded_settings() -> void:
 var vol := float(records.get_value("settings", "volume", 1.0))
 var sens := float(records.get_value("settings", "sensitivity", 0.16))
 if audio and audio.has_method("set_master_volume"):
  audio.set_master_volume(vol)
 if camera:
  camera.sensitivity = sens
 if has_method("apply_quality_preset"):
  call("apply_quality_preset", quality_preset)
 if player and player.has_method("apply_cosmetic"):
  player.apply_cosmetic(equipped_cosmetic)

func save_user_data() -> void:
 if OS.get_cmdline_user_args().has('--qa') or Array(cmd_args).any(func(x):return x.begins_with('--shot')):
  return
 records.set_value("settings", "difficulty", difficulty_mode)
 records.set_value("settings", "quality", quality_preset)
 records.set_value("settings", "volume", audio.master_volume if audio else 1.0)
 records.set_value("settings", "sensitivity", camera.sensitivity if camera else 0.16)
 records.set_value("settings", "ai_assist", ml.adaptive_enabled if ml else true)
 records.set_value("settings", "ml_diff_mult", ml.diff_mult if ml else 1.0)
 records.set_value("meta", "lotus_seeds", lotus_seeds)
 records.set_value("meta", "unlocked_cosmetics", unlocked_cosmetics)
 records.set_value("meta", "equipped_cosmetic", equipped_cosmetic)
 records.save(SAVE_PATH)

func get_effective_diff_mult() -> float:
 match difficulty_mode:
  "easy": return 0.82
  "normal": return 1.0
  "hard": return 1.22
  _: return ml.diff_mult if (ml and ml.adaptive_enabled) else 1.0

func get_ai_tier() -> String:
 var m := get_effective_diff_mult()
 if m <= 0.88: return "easy"
 if m >= 1.12: return "hard"
 return "medium"

func try_equip_or_buy_cosmetic(id: String) -> String:
 for item in COSMETIC_CATALOG:
  if item.id == id:
   if not (id in unlocked_cosmetics):
    if lotus_seeds < int(item.cost):
     return "莲子不足（需 %d 枚，当前 %d 枚）" % [int(item.cost), lotus_seeds]
    lotus_seeds -= int(item.cost)
    unlocked_cosmetics.append(id)
   equipped_cosmetic = id
   if player and player.has_method("apply_cosmetic"):
    player.apply_cosmetic(id)
   save_user_data()
   return "已佩戴「%s」" % item.name
 return ""

func get_total_stamps() -> Vector2i:
 var got := 0
 for id in MODE_ORDER:
  var sec: String = "modes/" + str(id)
  if records.get_value(sec, "stamp_clear", false): got += 1
  if records.get_value(sec, "stamp_fast", false): got += 1
  if records.get_value(sec, "stamp_secret", false): got += 1
 return Vector2i(got, MODE_ORDER.size() * 3)

# ==============================================================================
# P4 Core Gameplay: Laugh Shockwave (惊退苍鹭 + 震落/吸附收集物) & 9:16 Vertical Studio
# ==============================================================================
var studio_backdrop: MeshInstance3D
var in_studio := false

func trigger_laugh_shockwave(origin: Vector3, is_flop: bool) -> void:
 var radius := 11.0 if is_flop else 8.8
 var scared := 0
 var tugged := 0
 ripple(origin)
 if is_instance_valid(mode) and mode.get("birds") is Array:
  for b in mode.birds:
   var bn: Node3D = b.node
   if is_instance_valid(bn) and bn.global_position.distance_to(origin) <= radius:
    var away := (bn.global_position - origin)
    away.y = 0.0
    if away.length_squared() < 0.01: away = Vector3.FORWARD
    b.dest = bn.global_position + away.normalized() * 12.0
    b.dest.y = 2.6
    b.state = "lure"
    b.timer = 5.0
    b.cd = 5.0
    scared += 1
 for c in collectibles:
  if is_instance_valid(c) and c is Node3D and c.visible:
   var cn: Node3D = c as Node3D
   var d: float = cn.global_position.distance_to(origin)
   if d > 1.9 and d <= radius:
    var pull: Vector3 = (origin + Vector3.UP * 0.65 - cn.global_position).normalized() * minf(1.8 if is_flop else 1.3, d - 1.85)
    cn.global_position += pull
    if cn.get("base_y") != null:
     cn.set("base_y", cn.global_position.y)
    tugged += 1
 if scared > 0:
  audio.play("bird", -8.0, 1.25)
  ui.toast("狂笑声波惊退了 %d 只苍鹭！" % scared, 1.6)
 elif tugged > 0:
  ui.toast("狂笑震落并拉近了 %d 个收集物！" % tugged, 1.3)

func enter_studio_mode() -> void:
 in_studio = true
 clear_mode()
 terrain.visible = false
 terrain.process_mode = Node.PROCESS_MODE_DISABLED
 set_atmosphere("morning")
 state = State.MENU
 player.active = false
 player.special = false
 player.global_position = Vector3(0.0, 0.02, 0.0)
 player.velocity = Vector3.ZERO
 player.rotation.y = 0.0
 player.set_motion_state(false, true)
 if not is_instance_valid(studio_backdrop):
  studio_backdrop = MeshInstance3D.new()
  var sm := SphereMesh.new()
  sm.radius = 18.0; sm.height = 36.0
  studio_backdrop.mesh = sm
  var mat := StandardMaterial3D.new()
  mat.albedo_color = Color(0.98, 0.98, 0.98)
  mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
  mat.cull_mode = BaseMaterial3D.CULL_FRONT
  studio_backdrop.material_override = mat
  var floor_disc := MeshInstance3D.new()
  var fm := CylinderMesh.new()
  fm.top_radius = 18.0; fm.bottom_radius = 18.0; fm.height = 0.04
  floor_disc.mesh = fm
  floor_disc.position = Vector3(0.0, -0.02, 0.0)
  var fmat := StandardMaterial3D.new()
  fmat.albedo_color = Color(0.96, 0.96, 0.96)
  fmat.roughness = 0.95
  floor_disc.material_override = fmat
  studio_backdrop.add_child(floor_disc)
  add_child(studio_backdrop)
 studio_backdrop.visible = true
 camera.cinematic = false
 camera.auto_orbit = false
 camera.set_emote_focus(false)
 camera.yaw = 180.0
 camera.pitch = -6.0
 camera.distance = 3.25
 camera.pivot_height = 0.82
 Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
 if ui and ui.has_method("show_studio"):
  ui.show_studio()

func exit_studio_mode() -> void:
 in_studio = false
 if is_instance_valid(studio_backdrop):
  studio_backdrop.visible = false
 _on_menu()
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

 # 坡道：石阶 + 朱漆/原木栏杆（保留平滑隐形斜坡碰撞体，保证走跑贴地顺滑，外观告别廉价斜板！）
 var stone_step := _mat(Color("c9bf9f"), 0.02, 0.82)
 var rail_wood := _mat(Color("8f4332"), 0.05, 0.68)
 var rail_cap := _mat(Color("d8b062"), 0.25, 0.45)

 _add_stair_ramp(Vector3(0, 0.43, 23.75), Vector3(4.6, 1.2, 8.6), Vector3(11.2, 0, 0), stone_step, rail_wood, rail_cap, 9)
 _add_stair_ramp(Vector3(0, 0.43, -23.75), Vector3(4.6, 1.2, 8.6), Vector3(-11.2, 0, 0), stone_step, rail_wood, rail_cap, 9)
 _add_stair_ramp(Vector3(23.75, 0.43, 0), Vector3(8.6, 1.2, 4.6), Vector3(0, 0, -11.2), stone_step, rail_wood, rail_cap, 9)
 _add_stair_ramp(Vector3(-23.75, 0.43, 0), Vector3(8.6, 1.2, 4.6), Vector3(0, 0, 11.2), stone_step, rail_wood, rail_cap, 9)

 # 坡道：一层 -> 二层（南北两条）
 _add_stair_ramp(Vector3(0, 2.05, 16.75), Vector3(5, 1.2, 5.2), Vector3(19.6, 0, 0), stone_step, rail_wood, rail_cap, 7)
 _add_stair_ramp(Vector3(0, 2.05, -16.75), Vector3(5, 1.2, 5.2), Vector3(-19.6, 0, 0), stone_step, rail_wood, rail_cap, 7)

 # 坡道：二层 -> 台座
 _add_stair_ramp(Vector3(-7.2, 3.5, 0), Vector3(7.2, 1.2, 5), Vector3(0, 0, 11.7), stone_step, rail_wood, rail_cap, 8)

 # 坡道：中庭（地面）-> 一层内侧（防止掉进院子出不来）
 _add_stair_ramp(Vector3(0, 0.47, 12.5), Vector3(6, 1.2, 4.4), Vector3(-20.0, 0, 0), stone_step, rail_wood, rail_cap, 6)
 _add_stair_ramp(Vector3(0, 0.47, -12.5), Vector3(6, 1.2, 4.4), Vector3(20.0, 0, 0), stone_step, rail_wood, rail_cap, 6)
 _add_stair_ramp(Vector3(12.5, 0.47, 0), Vector3(4.4, 1.2, 6), Vector3(0, 0, 20.0), stone_step, rail_wood, rail_cap, 6)
 _add_stair_ramp(Vector3(-12.5, 0.47, 0), Vector3(4.4, 1.2, 6), Vector3(0, 0, -20.0), stone_step, rail_wood, rail_cap, 6)

func _add_stair_ramp(pos: Vector3, size: Vector3, rot_deg: Vector3, step_mat: Material, wood_mat: Material, cap_mat: Material, steps: int) -> void:
 # Smooth invisible collider matching original ramp physics so player & MilkFrogGrounding walk smoothly
 var sb := StaticBody3D.new()
 var cs := CollisionShape3D.new()
 var sh := BoxShape3D.new()
 sh.size = size
 cs.shape = sh
 sb.add_child(cs)
 sb.position = pos
 sb.rotation_degrees = rot_deg
 add_child(sb)

 # Visual parent aligned to ramp transform
 var root := Node3D.new()
 root.position = pos
 root.rotation_degrees = rot_deg
 add_child(root)

 # Under-deck base
 var deck := MeshInstance3D.new()
 var dbm := BoxMesh.new()
 dbm.size = Vector3(size.x, size.y * 0.92, size.z)
 deck.mesh = dbm
 deck.material_override = step_mat
 deck.position = Vector3(0, -size.y * 0.04, 0)
 root.add_child(deck)

 # Stepped stone treads + vermilion wooden side railings along travel axis
 var along_z := absf(rot_deg.x) >= absf(rot_deg.z)
 var length := size.z if along_z else size.x
 var width := size.x if along_z else size.z
 var tread_len := length / float(steps)
 for i in steps:
  var frac := (float(i) + 0.5) / float(steps) - 0.5
  var tread := MeshInstance3D.new()
  var tbm := BoxMesh.new()
  tbm.size = Vector3(width * 0.94, 0.14, tread_len * 0.86) if along_z else Vector3(tread_len * 0.86, 0.14, width * 0.94)
  tread.mesh = tbm
  tread.material_override = step_mat
  tread.position = Vector3(0, size.y * 0.5 + 0.02, frac * length) if along_z else Vector3(frac * length, size.y * 0.5 + 0.02, 0)
  tread.visibility_range_end = 68.0
  root.add_child(tread)

 # Left & right side railings + corner posts
 for side in [-1.0, 1.0]:
  var rail := MeshInstance3D.new()
  var rbm := BoxMesh.new()
  rbm.size = Vector3(0.14, 0.12, length) if along_z else Vector3(length, 0.12, 0.14)
  rail.mesh = rbm
  rail.material_override = wood_mat
  var off: float = float(side) * (width * 0.5 - 0.12)
  rail.position = Vector3(off, size.y * 0.5 + 0.62, 0) if along_z else Vector3(0, size.y * 0.5 + 0.62, off)
  rail.visibility_range_end = 62.0
  root.add_child(rail)
  for p_i in 4:
   var pf := float(p_i) / 3.0 - 0.5
   var post := MeshInstance3D.new()
   var pbm := BoxMesh.new()
   pbm.size = Vector3(0.16, 0.72, 0.16)
   post.mesh = pbm
   post.material_override = wood_mat
   post.position = Vector3(off, size.y * 0.5 + 0.34, pf * (length - 0.3)) if along_z else Vector3(pf * (length - 0.3), size.y * 0.5 + 0.34, off)
   post.visibility_range_end = 56.0
   root.add_child(post)
   var cap := MeshInstance3D.new()
   var cbm := BoxMesh.new()
   cbm.size = Vector3(0.20, 0.08, 0.20)
   cap.mesh = cbm
   cap.material_override = cap_mat
   cap.position = post.position + Vector3(0, 0.38, 0)
   cap.visibility_range_end = 52.0
   root.add_child(cap)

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
 epoch+=1;stopped=false;slow_win=false;Engine.time_scale=1.;clear_mode();terrain.visible=mode_id in ['send','night','hop','catch'];terrain.process_mode=Node.PROCESS_MODE_INHERIT if terrain.visible else Node.PROCESS_MODE_DISABLED;set_atmosphere('night' if mode_id=='night' else 'sunset' if mode_id=='hop' else 'twilight' if mode_id=='catch' else 'morning');score=0;elapsed=0.;won=false;_pickup_streak=0;_pickup_streak_t=0.
 var base_tl := float(cfg[mode_id].time_limit)
 var dm := get_effective_diff_mult()
 time_left = 0.0 if base_tl <= 0.0 else clampf(base_tl / dm, base_tl * 0.78, base_tl * 1.25)
 var sp=cfg[mode_id].spawn;player.spawn_point=Vector3(sp[0],sp[1],sp[2]);player.respawn();player.rotation.y=PI;player.stamina=100.;player.locked_time=0.;player.speed_boost=1.0;player.dash_time=0.0;player.special=mode_id in ['race','launch'];player.set_motion_state(false,true);mode=MODES[mode_id].new();add_child(mode);mode.setup(self,cfg[mode_id]);camera.cinematic=false;camera.auto_orbit=false;camera.yaw=158 if mode_id in ["send","hop","catch"] else 180;camera.pitch=-35 if mode_id=="launch" else -16;camera.distance=8.5;camera.pivot_height=1.6;state=State.PLAY;intro=1.2;player.active=false;audio.start_bgm();ui.show_hud();if ui.has_method("play_ink_transition"): ui.play_ink_transition()
 if ml: ml.reset_round_coach(player.position, camera.yaw, 0)
 Input.mouse_mode=Input.MOUSE_MODE_CAPTURED;ui.toast(mode.intro_text,2.7)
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
 var cur_g: String = mode.grade() if win else "C"
 var earned_seeds := 0
 if win:
  records.set_value(sec,'best_time',minf(elapsed,records.get_value(sec,'best_time',1e7)))
  records.set_value(sec,'best_score',maxi(mode.points(),records.get_value(sec,'best_score',0)))
  var prev_g: String = str(records.get_value(sec,'best_grade',''))
  var order := {'S':4,'A':3,'B':2,'C':1,'':0}
  if order.get(cur_g,0) >= order.get(prev_g,0):
   records.set_value(sec,'best_grade',cur_g)
  # 3-stamp passport (通关 / 限时 / 秘藏) & Lotus Seed currency!
  records.set_value(sec,'stamp_clear',true)
  var base_tl := float(cfg[mode_id].time_limit)
  if cur_g in ['S','A'] or (base_tl > 0.0 and time_left >= base_tl * 0.25):
   records.set_value(sec,'stamp_fast',true)
  if mode.has_method("has_secret_stamp") and mode.has_secret_stamp():
   records.set_value(sec,'stamp_secret',true)
  earned_seeds = 30 if cur_g == 'S' else 20 if cur_g == 'A' else 12
  lotus_seeds += earned_seeds
 else:
  earned_seeds = 4
  lotus_seeds += earned_seeds

 var is_qa := OS.get_cmdline_user_args().has('--qa') or Array(cmd_args).any(func(x):return x.begins_with('--shot'))
 var n_falls: int = mode.get_falls() if mode.has_method("get_falls") else 0
 var max_seg_f: int = mode.get_max_seg_fails() if mode.has_method("get_max_seg_fails") else 0
 last_ml_note = ml.record_and_adapt(mode_id, elapsed, float(cfg[mode_id].time_limit), mode.points(), mode.hits, n_falls, max_seg_f, win, difficulty_mode, is_qa) if ml else ""
 last_fail_hint = mode.failure_hint() if (not win and mode.has_method("failure_hint")) else ""
 save_user_data()

 audio.finish(win);ui.hud_root.hide();camera.shake(.18)
 if win:
  slow_win=true;Engine.time_scale=.35;camera.distance=3.35;camera.pitch=-9.;camera.pivot_height=.88;player.rotation.y=deg_to_rad(camera.yaw)+PI;player.celebrate(cur_g);var tw=create_tween().set_ignore_time_scale(true);tw.tween_property(camera,'yaw',camera.yaw+30.,1.35);mode.finale();await get_tree().create_timer(.6,true,false,true).timeout
  if tok!=epoch:return
  slow_win=false;Engine.time_scale=1.;await get_tree().create_timer(.8,true,false,true).timeout
  if tok!=epoch:return
 else:audio.play('lose',-5)
 var sub_line := ('用时 %.1f 秒　·　%s 级　·　莲子 +%d' % [elapsed, cur_g, earned_seeds]) if win else last_fail_hint
 if last_ml_note != "":
  sub_line += "\n" + last_ml_note
 ui.show_result('挑战完成' if win else '本局结束',mode.summary(),sub_line,win)

func hitstop():
 if stopped or slow_win:return
 stopped=true;var tok=epoch;Engine.time_scale=.05;await get_tree().create_timer(.06,true,false,true).timeout
 if tok!=epoch:return
 stopped=false
 if not slow_win:Engine.time_scale=1.

func feedback(at):
 _pickup_streak = (_pickup_streak + 1) if _pickup_streak_t > 0.0 else 1
 _pickup_streak_t = 6.0
 if audio.has_method("play_pickup_combo"):
  audio.play_pickup_combo(_pickup_streak - 1)
 else:
  audio.play('pickup',-5)
 camera.shake(.10)
 if camera.has_method("pickup_fov_punch"):
  camera.pickup_fov_punch()
 ui.fly(camera.unproject_position(at))
 ui.flash_pickup()
 hitstop()

func _physics_process(dt):
 if state!=State.PLAY or not mode:return
 _pickup_streak_t = maxf(0.0, _pickup_streak_t - dt)
 if intro>0.:
  intro-=dt;camera.distance=lerpf(6.5,8.5,maxf(0.,intro)/1.2)
  if intro<=0.:player.active=true;mode.begin()
  return
 elapsed+=dt
 if cfg[mode_id].time_limit>0:time_left=maxf(0.,time_left-dt)
 mode.tick(dt)
 if ml and ml.adaptive_enabled:
  var seg_f: int = mode.get_max_seg_fails() if mode.has_method("get_max_seg_fails") else 0
  var dyn_hint: String = str(ml.tick_hint_coach(dt, mode_id, player.position, camera.yaw, score, seg_f))
  if dyn_hint != "":
   ui.toast(dyn_hint, 2.4)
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
 elif MODES.has(mode) or mode in ["laugh", "laugh_flop"]:
  if MODES.has(mode):
   await stage_chapter_photo(mode)
  else:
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
   player.position=Vector3(12.0,7.8,-7.4);camera.yaw=128.;camera.pitch=-16.;camera.distance=7.2
  'catch':
   player.position=Vector3(-6.0,2.2,-17.0);camera.yaw=155.;camera.pitch=-18.;camera.distance=7.4
  'laugh':
   select_mode('send')
   await get_tree().create_timer(1.5).timeout
   player.apply_cosmetic("lotus_hat")
   player.position=Vector3(0.0,0.02,-29.2);player.velocity=Vector3.ZERO;player.rotation.y=0.0;camera.yaw=180.0;camera.pitch=-8.0;camera.distance=3.2;camera.pivot_height=0.95
   await get_tree().create_timer(0.15).timeout
   player.play_emote(&"laugh")
   await get_tree().create_timer(1.85).timeout
   return
  'laugh_flop':
   select_mode('send')
   await get_tree().create_timer(1.5).timeout
   player.apply_cosmetic("golden_bell")
   player.position=Vector3(0.0,0.02,-29.2);player.velocity=Vector3.ZERO;player.rotation.y=0.0;camera.yaw=148.0;camera.pitch=-14.0;camera.distance=3.4;camera.pivot_height=0.65
   await get_tree().create_timer(0.15).timeout
   player.play_emote(&"laugh_flop")
   await get_tree().create_timer(3.65).timeout
   return
  'studio':
   enter_studio_mode()
   await get_tree().create_timer(0.35).timeout
   player.play_emote(&"laugh")
   await get_tree().create_timer(1.75).timeout
   return
 await get_tree().create_timer(.84).timeout

func _shot(path: String) -> void:
 await RenderingServer.frame_post_draw
 var img := get_viewport().get_texture().get_image()
 if OS.has_feature("template"):path=path.replace("res://shots/","user://shots/")
 DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
 var err := img.save_png(ProjectSettings.globalize_path(path))
 print("SHOT ", path, " err=", err)

