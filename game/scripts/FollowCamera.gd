extends Camera3D
## 第三人称环绕相机：鼠标转视角、防穿墙、阻尼跟随、震屏、冲刺/拾取 FOV、表情特写镜头、菜单环绕

@export var target: Node3D
@export var pivot_height := 1.95
@export var distance := 7.2
@export var sensitivity := 0.16
@export var min_distance := 1.6
@export var base_fov := 62.0

var yaw := 0.0
var pitch := -15.0
var locked := true
var auto_orbit := false

# 菜单电影镜头
var cinematic := false
var cine_center := Vector3(0, 2.0, 0)
var cine_radius := 40.0
var cine_height := 22.0
var cine_angle := -0.9

# 表情近景镜头（Plan 1 §6 + Plan 2 §3.4）
var emote_focus := false
var _emote_blend := 0.0

var lift := 0.0
var tier := 0
var _shake := 0.0
var _sprint := 0.0
var _pickup_fov := 0.0
var _fov_tw: Tween

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	fov = base_fov
	if target != null:
		yaw = rad_to_deg(-target.global_rotation.y)
		global_position = _desired_position(true)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and locked and not cinematic:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP or event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			var step := -0.75 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 0.75
			distance = clampf(distance + step, 2.8, 8.7)
			pivot_height = lerpf(1.02, 1.95, clampf((distance - 2.8) / 4.4, 0.0, 1.0))
	if event is InputEventMouseMotion and locked and not auto_orbit:
		yaw -= event.relative.x * sensitivity
		pitch = clampf(pitch - event.relative.y * sensitivity, -72.0, 26.0)
		if get_parent().mode_id == "launch" and not cinematic:
			pitch = clampf(pitch, -50.0, -20.0)

func shake(amount: float) -> void:
	_shake = maxf(_shake, amount)

func set_sprinting(on: bool) -> void:
	if on:
		_sprint = 1.0

func pickup_fov_punch() -> void:
	# Plan 1 §2.4: +3 deg FOV punch with 0.12s spring back
	if _fov_tw:
		_fov_tw.kill()
	_pickup_fov = 3.2
	_fov_tw = create_tween()
	_fov_tw.tween_property(self, "_pickup_fov", 0.0, 0.14).set_trans(Tween.TRANS_SINE)

func set_emote_focus(on: bool) -> void:
	emote_focus = on

func _process(delta: float) -> void:
	if target == null:
		return

	if cinematic:
		cine_angle += 0.13 * delta
		global_position = cine_center + Vector3(cos(cine_angle), 0.0, sin(cine_angle)) * cine_radius + Vector3.UP * cine_height
		look_at(cine_center + Vector3.UP * 1.0, Vector3.UP)
		return

	if auto_orbit:
		yaw += 9.0 * delta

	_emote_blend = move_toward(_emote_blend, 1.0 if emote_focus else 0.0, delta * 3.8)

	var new_tier := clampi(floori((target.position.y + 0.1) / 1.6), 0, 3)
	if target.is_on_floor() and new_tier != tier:
		lift = 1.2
		tier = new_tier
	lift = move_toward(lift, 0.0, delta * 2.4)

	var want := _desired_position(false)
	var k := 1.0 - exp(-14.0 * get_process_delta_time())
	global_position = global_position.lerp(want, k)

	var cur_piv_h := lerpf(pivot_height + lift, 0.90, _emote_blend)
	var pivot := target.global_position + Vector3.UP * cur_piv_h
	if _shake > 0.001:
		var off := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * _shake * 0.35
		global_position += off
		_shake = move_toward(_shake, 0.0, delta * 2.4)

	if global_position.distance_to(pivot) > 0.05:
		look_at(pivot, Vector3.UP)

	var want_fov := base_fov + 8.0 * _sprint + _pickup_fov - (4.0 if target.get("carry_count") == 3 else 0.0) - 10.0 * _emote_blend
	fov = lerp(fov, want_fov, 1.0 - exp(-9.0 * delta))
	_sprint = move_toward(_sprint, 0.0, delta * 1.6)

func _desired_position(_snap: bool) -> Vector3:
	var cur_piv_h := lerpf(pivot_height + lift, 0.90, _emote_blend)
	var cur_pitch := lerpf(pitch, -6.0, _emote_blend)
	var pivot := target.global_position + Vector3.UP * cur_piv_h
	var rot := Basis.from_euler(Vector3(deg_to_rad(cur_pitch), deg_to_rad(yaw), 0.0))
	var back := rot * Vector3.BACK

	var base_d := distance - (0.6 if target.get("carry_count") == 3 else 0.0)
	var d := lerpf(base_d, 2.45, _emote_blend)
	var space := get_world_3d().direct_space_state
	var query := PhysicsRayQueryParameters3D.create(pivot, pivot + back * d)
	query.exclude = [target.get_rid()]
	var hit := space.intersect_ray(query)
	if hit.size() > 0:
		d = clampf(pivot.distance_to(hit.position) - 0.4, 0.18, d)

	return pivot + back * d
