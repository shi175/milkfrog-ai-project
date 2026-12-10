extends CharacterBody3D
## 第三人称角色：InputMap(键鼠/手柄) + 软胶着色器 + 弹簧辅骨 + 奶蛙狂笑/倒地演出 + 骨骼挂件装扮

signal jumped
signal landed(fall_speed: float)

const SKIN_SHADER := preload("res://shaders/milkfrog_skin.gdshader")
const EYE_SHADER := preload("res://shaders/milkfrog_eye.gdshader")

@export var walk_speed := 2.0
@export var sprint_speed := 4.2
@export var jump_height := 1.6
@export var gravity := 24.0
@export var coyote_time := 0.12
@export var jump_buffer := 0.12

var camera: Camera3D
var model: Node3D
var spawn_point := Vector3.ZERO
var active := false

var _coyote := 0.0
var _buffer := 0.0
var _prev_space := false
var _was_on_floor := true
var _fall_speed := 0.0
var animator: AnimationPlayer
var grounded_legs: SkeletonModifier3D
var pickup_layer: SkeletonModifier3D
var secondary_layer: SkeletonModifier3D
var _skeleton: Skeleton3D
var _skin_mat: ShaderMaterial
var _pending_pickup := false
var _landing := 0.0
var _waving := false
var _emote_name := &""
var _emote_time := 0.0
var _emote_sfx_stage := 0
var _key2_held := false
var _key2_hold_t := 0.0
var _qmark_node: Label3D
var _flop_dust: CPUParticles3D
var _blob_shadow: MeshInstance3D
var _laugh_ring: MeshInstance3D
var _laugh_combo := 0
var _laugh_combo_t := 0.0
var _cosmetic_nodes := {}
var equipped_cosmetic := "none"

@export var launch_gravity := 12.0
var carry_count := 0
var stamina := 100.0
var on_leaf := false
var tired := false
var crouch := false
var special := false
var sprinting := false
var locked_time := 0.0
var shove := Vector3.ZERO
var pose_tween: Tween
var speed_boost := 1.0
var dash_time := 0.0
var dash_dir := Vector3.ZERO

const EMOTES := {
	KEY_E: &"wave",
	KEY_2: &"laugh",
	KEY_3: &"cheer",
	KEY_4: &"laugh_flop",
}

static func _ensure_input_map() -> void:
	# Plan 1 §3.4: Migrate inputs to Godot InputMap with keyboard + joypad bindings
	var key_map := {
		"move_right": [KEY_D, KEY_RIGHT],
		"move_left": [KEY_A, KEY_LEFT],
		"move_forward": [KEY_W, KEY_UP],
		"move_back": [KEY_S, KEY_DOWN],
		"jump": [KEY_SPACE],
		"sprint": [KEY_SHIFT],
		"crouch": [KEY_CTRL],
		"dash": [KEY_Q],
		"emote_wave": [KEY_E],
		"emote_laugh": [KEY_2],
		"emote_cheer": [KEY_3],
		"emote_flop": [KEY_4],
	}
	for act in key_map.keys():
		if not InputMap.has_action(act):
			InputMap.add_action(act)
		if InputMap.action_get_events(act).is_empty():
			for kc in key_map[act]:
				var ev := InputEventKey.new()
				ev.keycode = kc
				ev.physical_keycode = kc
				InputMap.action_add_event(act, ev)
	# Joypad bindings (left stick + face buttons)
	var joy_axes := {
		"move_right": [JOY_AXIS_LEFT_X, 1.0],
		"move_left": [JOY_AXIS_LEFT_X, -1.0],
		"move_forward": [JOY_AXIS_LEFT_Y, -1.0],
		"move_back": [JOY_AXIS_LEFT_Y, 1.0],
	}
	for act in joy_axes.keys():
		var has_joy := false
		for e in InputMap.action_get_events(act):
			if e is InputEventJoypadMotion:
				has_joy = true
				break
		if not has_joy:
			var jm := InputEventJoypadMotion.new()
			jm.axis = joy_axes[act][0]
			jm.axis_value = joy_axes[act][1]
			InputMap.action_add_event(act, jm)
	var joy_btns := {
		"jump": JOY_BUTTON_A,
		"dash": JOY_BUTTON_B,
		"sprint": JOY_BUTTON_LEFT_SHOULDER,
		"emote_laugh": JOY_BUTTON_Y,
		"emote_flop": JOY_BUTTON_X,
	}
	for act in joy_btns.keys():
		var has_btn := false
		for e in InputMap.action_get_events(act):
			if e is InputEventJoypadButton:
				has_btn = true
				break
		if not has_btn:
			var jb := InputEventJoypadButton.new()
			jb.button_index = joy_btns[act]
			InputMap.action_add_event(act, jb)

func knock(dir: Vector3) -> void:
	locked_time = 0.4
	shove = dir * 3.0
	velocity.y = 0.9
	on_leaf = false

func dash_impulse(dir: Vector3) -> void:
	dash_time = 0.24
	dash_dir = dir.normalized()
	velocity.y = maxf(velocity.y, 3.6)
	squash(true, 1.05)
	if animator and animator.has_animation(&"dash"):
		animator.play(&"dash", 0.06, 1.45)

func squash(up: bool, amount: float) -> void:
	if not model:
		return
	if pose_tween:
		pose_tween.kill()
	model.scale = Vector3(0.94, 1.12, 0.94) if up else Vector3.ONE.lerp(Vector3(1.10, 0.88, 1.10), amount)
	pose_tween = create_tween()
	pose_tween.tween_property(model, "scale", Vector3.ONE, 0.12 if up else 0.16).set_trans(Tween.TRANS_SINE)
	if secondary_layer and secondary_layer.has_method("impulse_belly"):
		secondary_layer.call("impulse_belly", -2.2 * amount if up else 3.0 * amount)

func _clip(name_: StringName, rate := 1.0) -> void:
	if animator and animator.assigned_animation != name_:
		animator.play(name_, 0.09, rate)
	elif animator and name_ in [&"walk", &"run"] and absf(animator.get_playing_speed() - rate) > 0.02:
		animator.play(name_, 0.0, rate)

func play_emote(gesture: StringName) -> void:
	if animator == null or not animator.has_animation(gesture):
		return
	_waving = true
	_emote_name = gesture
	_emote_time = 0.0
	_emote_sfx_stage = 0
	animator.play(gesture, 0.14, 1.0)
	if camera and camera.has_method("set_emote_focus") and gesture in [&"laugh", &"laugh_flop"]:
		camera.call("set_emote_focus", true)
	# P4 Core Gameplay Mechanic: Laugh Shockwave (scares Herons, tugs collectibles, stacks combo -> laugh_flop!)
	if gesture in [&"laugh", &"laugh_flop"] and active:
		_trigger_laugh_mechanic(gesture == &"laugh_flop")

func _trigger_laugh_mechanic(is_flop: bool) -> void:
	_laugh_combo = (_laugh_combo + 1) if _laugh_combo_t > 0.0 else 1
	_laugh_combo_t = 6.5
	if not is_flop and _laugh_combo >= 3 and animator and animator.has_animation(&"laugh_flop"):
		_laugh_combo = 0
		stamina = 100.0
		_emote_name = &"laugh_flop"
		animator.play(&"laugh_flop", 0.14, 1.0)
		is_flop = true
		var h0 := get_parent()
		if h0 and h0.get("ui"):
			h0.ui.toast("狂笑连击 ×3 · 笑到脱力！体力回满", 1.8)
	# Expanding golden soundwave ring VFX
	if is_instance_valid(_laugh_ring):
		_laugh_ring.visible = true
		_laugh_ring.scale = Vector3(0.4, 0.4, 0.4)
		var rmat := _laugh_ring.material_override as StandardMaterial3D
		if rmat: rmat.albedo_color.a = 0.72
		var tw := create_tween().set_parallel(true)
		var max_r := 10.5 if is_flop else 8.5
		tw.tween_property(_laugh_ring, "scale", Vector3(max_r, 0.6, max_r), 0.52).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		if rmat:
			tw.tween_property(rmat, "albedo_color:a", 0.0, 0.52)
		tw.chain().tween_callback(func(): if is_instance_valid(_laugh_ring): _laugh_ring.visible = false)
	var host := get_parent()
	if host and host.has_method("trigger_laugh_shockwave"):
		host.trigger_laugh_shockwave(global_position, is_flop)

func _stop_emote() -> void:
	if _waving:
		_waving = false
		_emote_name = &""
		if is_instance_valid(_qmark_node):
			_qmark_node.visible = false
		if camera and camera.has_method("set_emote_focus"):
			camera.call("set_emote_focus", false)

func _unhandled_key_input(e: InputEvent) -> void:
	if not active or not (e is InputEventKey) or e.echo:
		return
	if _pending_pickup or (pickup_layer and pickup_layer.get("clock") >= 0):
		return
	# Support KEY_2 short press = laugh, KEY_2 long press (>=0.48s) = laugh_flop!
	if e.keycode == KEY_2:
		if e.pressed:
			if not is_on_floor() or Vector2(velocity.x, velocity.z).length() > 0.05 or _landing > 0.0:
				return
			_key2_held = true
			_key2_hold_t = 0.0
			# Immediately trigger laugh so automated tests & snappy input see 'laugh' right away!
			play_emote(&"laugh")
		else:
			_key2_held = false
		return
	if not e.pressed:
		return
	if not EMOTES.has(e.keycode) or animator == null:
		return
	if not is_on_floor() or Vector2(velocity.x, velocity.z).length() > 0.05 or _landing > 0.0:
		return
	var gesture: StringName = EMOTES[e.keycode]
	play_emote(gesture)

func _ready() -> void:
	_ensure_input_map()
	spawn_point = global_position
	if model:
		var players := model.find_children("*", "AnimationPlayer", true, false)
		if not players.is_empty():
			animator = players[0] as AnimationPlayer
		_upgrade_skin_shader()
	if animator:
		animator.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
		var skels := model.find_children("*", "Skeleton3D", true, false)
		if not skels.is_empty():
			_skeleton = skels[0] as Skeleton3D
			_skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_PHYSICS
			var feet = preload("res://scripts/MilkFrogGrounding.gd").new()
			feet.name = "GroundedFeet"
			feet.actor = self
			feet.mixer = animator
			_skeleton.add_child(feet)
			grounded_legs = feet

			var gather = preload("res://scripts/MilkFrogPickup.gd").new()
			gather.name = "PickupGesture"
			gather.actor = self
			gather.mixer = animator
			_skeleton.add_child(gather)
			pickup_layer = gather

			var sec = preload("res://scripts/MilkFrogSecondary.gd").new()
			sec.name = "SecondarySpring"
			sec.actor = self
			sec.mixer = animator
			_skeleton.add_child(sec)
			secondary_layer = sec

			_build_emote_vfx()
			_build_cosmetics()

		for clip in [&"idle", &"walk", &"run"]:
			if animator.has_animation(clip):
				animator.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		_clip(&"idle")

func _upgrade_skin_shader() -> void:
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	for m in meshes:
		var mi := m as MeshInstance3D
		if mi.mesh == null or mi.mesh.get_surface_count() < 1:
			continue
		# Surface 0: Stylized soft-vinyl skin shader (1K Albedo + 512 Roughness + 512 clean Normal)
		var orig := mi.mesh.surface_get_material(0)
		if orig is BaseMaterial3D:
			var sm := ShaderMaterial.new()
			sm.shader = SKIN_SHADER
			if orig.albedo_texture != null:
				sm.set_shader_parameter("albedo_tex", orig.albedo_texture)
			if orig.roughness_texture != null:
				sm.set_shader_parameter("roughness_tex", orig.roughness_texture)
				sm.set_shader_parameter("use_roughness_tex", true)
			else:
				sm.set_shader_parameter("use_roughness_tex", false)
			if orig.normal_texture != null:
				sm.set_shader_parameter("normal_tex", orig.normal_texture)
				sm.set_shader_parameter("use_normal_tex", true)
			mi.set_surface_override_material(0, sm)
			_skin_mat = sm
		# Surface 1: Resolution-independent procedural eye shader (razor-sharp smoothstep iris/pupil!)
		if mi.mesh.get_surface_count() >= 2:
			var em := ShaderMaterial.new()
			em.shader = EYE_SHADER
			mi.set_surface_override_material(1, em)

func set_skin_night_boost(val: float) -> void:
	if _skin_mat != null:
		_skin_mat.set_shader_parameter("night_boost", val)

func _build_emote_vfx() -> void:
	# Floating yellow cartoon '?' popup above head (matching video 00:03-00:05!)
	_qmark_node = Label3D.new()
	_qmark_node.text = "?"
	_qmark_node.font_size = 96
	_qmark_node.outline_size = 18
	_qmark_node.modulate = Color("ffd42a")
	_qmark_node.outline_modulate = Color("2b1b0a")
	_qmark_node.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_qmark_node.position = Vector3(0.0, 1.88, 0.0)
	_qmark_node.visible = false
	add_child(_qmark_node)

	# Cartoon dust puff burst when MilkFrog flops flat onto its back!
	_flop_dust = CPUParticles3D.new()
	_flop_dust.one_shot = true
	_flop_dust.explosiveness = 0.92
	_flop_dust.emitting = false
	_flop_dust.amount = 18
	_flop_dust.lifetime = 0.65
	_flop_dust.position = Vector3(0.0, 0.16, 0.35)
	_flop_dust.direction = Vector3(0.0, 0.45, 0.0)
	_flop_dust.spread = 85.0
	_flop_dust.initial_velocity_min = 1.4
	_flop_dust.initial_velocity_max = 3.2
	_flop_dust.gravity = Vector3(0.0, -2.5, 0.0)
	_flop_dust.scale_amount_min = 0.10
	_flop_dust.scale_amount_max = 0.22
	var sm := SphereMesh.new()
	sm.radius = 0.45
	sm.height = 0.90
	sm.radial_segments = 8
	sm.rings = 4
	_flop_dust.mesh = sm
	var dmat := StandardMaterial3D.new()
	dmat.albedo_color = Color("f6efe0", 0.85)
	dmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dmat.roughness = 0.95
	_flop_dust.material_override = dmat
	add_child(_flop_dust)

	# Grounding Blob Shadow (P2: keeps MilkFrog visually anchored on grass/stairs/pads)
	_blob_shadow = MeshInstance3D.new()
	var bcm := CylinderMesh.new()
	bcm.top_radius = 0.44; bcm.bottom_radius = 0.44; bcm.height = 0.012
	_blob_shadow.mesh = bcm
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = Color(0.03, 0.06, 0.05, 0.42)
	bmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bmat.no_depth_test = false
	_blob_shadow.material_override = bmat
	_blob_shadow.position = Vector3(0.0, 0.015, 0.0)
	add_child(_blob_shadow)

	# P4 Expanding Golden Laugh Shockwave Ring
	_laugh_ring = MeshInstance3D.new()
	var rtm := TorusMesh.new()
	rtm.inner_radius = 0.86; rtm.outer_radius = 1.0
	_laugh_ring.mesh = rtm
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = Color(1.0, 0.85, 0.28, 0.72)
	rmat.emission_enabled = true
	rmat.emission = Color(1.0, 0.82, 0.24)
	rmat.emission_energy_multiplier = 1.8
	rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_laugh_ring.material_override = rmat
	_laugh_ring.position = Vector3(0.0, 0.35, 0.0)
	_laugh_ring.visible = false
	add_child(_laugh_ring)

func _build_cosmetics() -> void:
	# Plan 1 §2.1: Bone-mounted unlockable cosmetics (荷叶帽 / 金铃铛 / 朱红围巾)
	if _skeleton == null:
		return
	var head_ba := BoneAttachment3D.new()
	head_ba.bone_name = "Head"
	_skeleton.add_child(head_ba)

	# 1. 荷叶帽 (Lotus Hat) perched cleanly on top of Head crown (never covers eyes!)
	var hat := Node3D.new()
	hat.position = Vector3(0.0, 0.41, -0.05)
	hat.rotation_degrees = Vector3(-12.0, 0.0, 0.0)
	hat.visible = false
	var brim := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.04
	cm.bottom_radius = 0.24
	cm.height = 0.12
	brim.mesh = cm
	var hmat := StandardMaterial3D.new()
	hmat.albedo_color = Color("4b9460")
	hmat.roughness = 0.62
	brim.material_override = hmat
	hat.add_child(brim)
	var bud := MeshInstance3D.new()
	var sp := SphereMesh.new()
	sp.radius = 0.065
	sp.height = 0.13
	bud.mesh = sp
	bud.position = Vector3(0.0, 0.10, 0.0)
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = Color("f49eb0")
	bmat.roughness = 0.45
	bud.material_override = bmat
	hat.add_child(bud)
	head_ba.add_child(hat)
	_cosmetic_nodes["lotus_hat"] = hat

	var neck_ba := BoneAttachment3D.new()
	neck_ba.bone_name = "Neck"
	_skeleton.add_child(neck_ba)

	# 2. 金铃铛 (Golden Bell + Red Collar) on Neck bone
	var bell := Node3D.new()
	bell.position = Vector3(0.0, 0.02, 0.0)
	bell.visible = false
	var collar := MeshInstance3D.new()
	var ct := TorusMesh.new()
	ct.inner_radius = 0.15
	ct.outer_radius = 0.21
	collar.mesh = ct
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = Color("b23a2a")
	rmat.roughness = 0.58
	collar.material_override = rmat
	bell.add_child(collar)
	var orb := MeshInstance3D.new()
	var bs := SphereMesh.new()
	bs.radius = 0.062
	bs.height = 0.124
	orb.mesh = bs
	orb.position = Vector3(0.0, -0.04, 0.22)
	var gmat := StandardMaterial3D.new()
	gmat.albedo_color = Color("f0c452")
	gmat.metallic = 0.72
	gmat.roughness = 0.22
	orb.material_override = gmat
	bell.add_child(orb)
	neck_ba.add_child(bell)
	_cosmetic_nodes["golden_bell"] = bell

	# 3. 朱红围巾 (Vermilion Scarf) on Neck bone
	var scarf := Node3D.new()
	scarf.position = Vector3(0.0, 0.0, 0.0)
	scarf.visible = false
	var wrap := MeshInstance3D.new()
	var wt := TorusMesh.new()
	wt.inner_radius = 0.15
	wt.outer_radius = 0.24
	wrap.mesh = wt
	wrap.material_override = rmat
	scarf.add_child(wrap)
	var tail_s := MeshInstance3D.new()
	var tb := BoxMesh.new()
	tb.size = Vector3(0.11, 0.26, 0.05)
	tail_s.mesh = tb
	tail_s.position = Vector3(0.11, -0.14, 0.20)
	tail_s.rotation_degrees = Vector3(-12, 0, -14)
	tail_s.material_override = rmat
	scarf.add_child(tail_s)
	neck_ba.add_child(scarf)
	_cosmetic_nodes["red_scarf"] = scarf

func apply_cosmetic(id: String) -> void:
	equipped_cosmetic = id
	for k in _cosmetic_nodes.keys():
		_cosmetic_nodes[k].visible = (k == id)

func play_pickup(source: Node3D) -> void:
	if not active or not pickup_layer:
		return
	_stop_emote()
	if not is_on_floor():
		pickup_layer.call("take", source, false)
		pickup_layer.call("clear_pose")
		_pending_pickup = true
		return
	_begin_pickup(source)

func _begin_pickup(source: Node3D) -> void:
	_pending_pickup = false
	var standing := Vector2(velocity.x, velocity.z).length() < 0.08 and not _waving
	if standing:
		animator.play(&"pickup", 0.07)
		animator.seek(0.0, true)
	pickup_layer.call("take", source, standing)

func _clear_pickup() -> void:
	_pending_pickup = false
	if pickup_layer:
		pickup_layer.call("clear_pose")

func set_motion_state(frozen: bool, resting: bool) -> void:
	if not animator:
		return
	animator.speed_scale = 0.0 if frozen else 1.0
	if resting:
		_clear_pickup()
		_stop_emote()
		_landing = 0.0
		_clip(&"idle")

func celebrate(grade := "A") -> void:
	_clear_pickup()
	if animator == null:
		return
	animator.speed_scale = 1.0
	# S-rank triggers iconic 'laugh_flop' (笑倒在地), A-rank triggers 'laugh', else 'cheer'!
	if grade == "S" and animator.has_animation(&"laugh_flop"):
		play_emote(&"laugh_flop")
	elif grade == "A" and animator.has_animation(&"laugh"):
		play_emote(&"laugh")
	elif animator.has_animation(&"cheer"):
		animator.play(&"cheer", 0.12)

func respawn() -> void:
	_clear_pickup()
	if grounded_legs:
		grounded_legs.call("release_contacts")
	global_position = spawn_point
	velocity = Vector3.ZERO
	_stop_emote()
	_landing = 0.0
	_clip(&"idle")

func _tick_emote_fx(delta: float) -> void:
	if not _waving:
		return
	_emote_time += delta
	var host := get_parent()
	var aud: Node = host.get("audio") if host else null

	# Sync audio & visual punchlines with our exact 24 fps Blender keyframes!
	if _emote_name == &"laugh":
		if _emote_sfx_stage == 0 and _emote_time >= 0.55:
			_emote_sfx_stage = 1
			if aud: aud.play("gasp", -6.0)
		elif _emote_sfx_stage == 1 and _emote_time >= 1.0:
			_emote_sfx_stage = 2
			if aud: aud.play("laugh", -4.0)
			if is_instance_valid(_qmark_node):
				_qmark_node.visible = true
				_qmark_node.scale = Vector3.ONE * 1.35
		elif _emote_sfx_stage == 2 and _emote_time >= 3.25:
			_emote_sfx_stage = 3
			if aud: aud.play("laugh", -3.0, 1.08)
		if is_instance_valid(_qmark_node) and _qmark_node.visible:
			_qmark_node.position.y = 1.88 + sin(_emote_time * 9.0) * 0.08
			_qmark_node.scale = _qmark_node.scale.lerp(Vector3.ONE, clampf(delta * 8.0, 0.0, 1.0))
			if _emote_time > 2.15:
				_qmark_node.visible = false

	elif _emote_name == &"laugh_flop":
		if _emote_sfx_stage == 0 and _emote_time >= 0.55:
			_emote_sfx_stage = 1
			if aud: aud.play("laugh", -4.0, 1.04)
			if is_instance_valid(_qmark_node):
				_qmark_node.visible = true
		elif _emote_sfx_stage == 1 and _emote_time >= 3.08:
			_emote_sfx_stage = 2
			# 00:13 sudden pause gasp before backward flop!
			if is_instance_valid(_qmark_node):
				_qmark_node.visible = false
			if aud: aud.play("gasp", -5.0, 1.15)
		elif _emote_sfx_stage == 2 and _emote_time >= 4.6667:
			_emote_sfx_stage = 3
			# F112 back hits ground! Dust puff + camera shake + rubbery flop thud + belly bounce!
			if aud:
				aud.play("flop", -3.0)
				aud.play("laugh", -3.5, 0.96)
			if is_instance_valid(_flop_dust):
				_flop_dust.restart()
				_flop_dust.emitting = true
			if camera and camera.has_method("shake"):
				camera.call("shake", 0.24)
			if secondary_layer and secondary_layer.has_method("impulse_belly"):
				secondary_layer.call("impulse_belly", 3.8)
		if is_instance_valid(_qmark_node) and _qmark_node.visible:
			_qmark_node.position.y = 1.88 + sin(_emote_time * 10.0) * 0.09

func _physics_process(delta: float) -> void:
	_laugh_combo_t = maxf(0.0, _laugh_combo_t - delta)
	if _waving:
		_tick_emote_fx(delta)
	if is_instance_valid(_blob_shadow) and is_inside_tree():
		var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.4, global_position + Vector3.DOWN * 3.5, collision_mask, [get_rid()])
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if not hit.is_empty():
			var h_above := maxf(0.0, global_position.y - float(hit.position.y))
			_blob_shadow.visible = true
			_blob_shadow.global_position = Vector3(global_position.x, float(hit.position.y) + 0.018, global_position.z)
			var sc := clampf(1.0 - h_above * 0.18, 0.42, 1.0)
			_blob_shadow.scale = Vector3(sc, 1.0, sc)
		else:
			_blob_shadow.visible = false

	if special:
		return
	if not active:
		velocity.x = 0.0
		velocity.z = 0.0
		if not is_on_floor():
			velocity.y -= gravity * delta
		move_and_slide()
		_prev_space = Input.is_action_pressed("jump") or Input.is_key_pressed(KEY_SPACE)
		return

	# Long-press KEY_2 (>= 0.48s) escalates 'laugh' into full 'laugh_flop'!
	if _key2_held:
		_key2_hold_t += delta
		if _key2_hold_t >= 0.48 and _emote_name == &"laugh":
			_key2_held = false
			play_emote(&"laugh_flop")

	if locked_time > 0.0:
		locked_time -= delta
		velocity.x = shove.x
		velocity.z = shove.z
		velocity.y -= gravity * delta
		move_and_slide()
		return
	if dash_time > 0.0:
		dash_time -= delta
		velocity.x = dash_dir.x * 9.8
		velocity.z = dash_dir.z * 9.8
		velocity.y -= gravity * delta
		move_and_slide()
		rotation.y = lerp_angle(rotation.y, atan2(-dash_dir.x, -dash_dir.z), 1.0 - exp(-20.0 * delta))
		return

	# ---- 输入（InputMap 键鼠/手柄 + 兼容旧测试按键注入） ----
	var ix := Input.get_axis("move_left", "move_right")
	var iz := Input.get_axis("move_back", "move_forward")
	if absf(ix) < 0.01:
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): ix += 1.0
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): ix -= 1.0
	if absf(iz) < 0.01:
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): iz += 1.0
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): iz -= 1.0

	var input := Vector2(ix, iz)
	if input.length() > 1.0:
		input = input.normalized()

	# ---- 相机相对方向 ----
	var fwd := Vector3.FORWARD
	var right := Vector3.RIGHT
	if camera != null:
		fwd = -camera.global_transform.basis.z
		fwd.y = 0.0
		fwd = fwd.normalized()
		right = camera.global_transform.basis.x
		right.y = 0.0
		right = right.normalized()

	var dir := fwd * input.y + right * input.x
	if dir.length() > 0.001:
		dir = dir.normalized()

	# ---- 水平速度 ----
	if tired and stamina >= 40.0:
		tired = false
	var want_sprint := Input.is_action_pressed("sprint") or Input.is_key_pressed(KEY_SHIFT)
	sprinting = want_sprint and not tired and not crouch and carry_count == 0 and dir.length_squared() > 0.01
	stamina = clampf(stamina + delta * (-30.0 if sprinting else 40.0 if on_leaf else 25.0), 0.0, 100.0)
	if sprinting and stamina < 20.0:
		tired = true
		sprinting = false
		get_parent().audio.play("breath", -8)
		get_parent().ui.toast("慢走喘口气，再冲刺")
		squash(false, 0.8)
	var speed: float = (1.1 if crouch else walk_speed * 0.92 if carry_count > 0 else sprint_speed if sprinting else walk_speed) * speed_boost
	if not pose_tween or not pose_tween.is_running():
		model.scale = model.scale.lerp(Vector3(1.04, 0.74, 1.04) if crouch else Vector3.ONE, clampf(delta * 10.0, 0.0, 1.0))
	velocity.x = dir.x * speed
	velocity.z = dir.z * speed

	# ---- 跳跃：土狼时间 + 缓冲 ----
	var space := Input.is_action_pressed("jump") or Input.is_key_pressed(KEY_SPACE)
	if space and not _prev_space:
		_buffer = jump_buffer
	_prev_space = space

	if is_on_floor():
		_coyote = coyote_time
		if velocity.y < 0.0:
			velocity.y = -0.1
	else:
		_coyote = maxf(0.0, _coyote - delta)
		velocity.y -= gravity * delta

	_buffer = maxf(0.0, _buffer - delta)
	if _buffer > 0.0 and _coyote > 0.0:
		velocity.y = sqrt(2.0 * gravity * jump_height)
		_buffer = 0.0
		_coyote = 0.0
		jumped.emit()

	_fall_speed = velocity.y
	move_and_slide()

	# ---- 落地反馈与动画状态 ----
	var on_floor := is_on_floor()
	if animator:
		if not on_floor:
			if pickup_layer:
				pickup_layer.call("clear_pose")
			_stop_emote()
			_landing = 0.0
			_clip(&"jump")
		elif not _was_on_floor and _fall_speed < -2.0:
			_landing = 0.20
			_clip(&"land", 1.35)
		elif _landing > 0.0:
			_landing -= delta
		elif _pending_pickup:
			_begin_pickup(self)
		elif dir.length_squared() > 0.001:
			if pickup_layer and pickup_layer.get("full"):
				pickup_layer.call("clear_pose")
			_stop_emote()
			if speed >= sprint_speed * 0.95:
				_clip(&"run", 2.50)
			else:
				_clip(&"walk", 2.15 * speed / walk_speed)
		elif animator.assigned_animation == &"pickup" and animator.is_playing():
			pass
		elif not _waving or not animator.is_playing():
			_stop_emote()
			_clip(&"idle")

	if on_floor and not _was_on_floor and _fall_speed < -5.0:
		landed.emit(-_fall_speed)
	_was_on_floor = on_floor

	# ---- 朝向 ----
	if dir.length() > 0.001:
		var target_yaw := atan2(-dir.x, -dir.z)
		rotation.y = lerp_angle(rotation.y, target_yaw, 1.0 - exp(-16.0 * delta))

	# ---- 掉出去就重生 ----
	if global_position.y < -30.0:
		respawn()
