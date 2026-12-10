extends SkeletonModifier3D
## Procedural secondary-motion spring physics for MilkFrog V3:
##   - Belly spring jiggle (stiffness 0.6, damping 0.3 per Plan 1 §5.5) on landing/stopping
##   - Tail_01 / Tail_02 lively wag while moving or laughing
##   - Subtle Head gaze tracking toward the nearest collectible within 9 m (Plan 1 §5.4)

var actor: CharacterBody3D
var mixer: AnimationPlayer

var belly_id := -1
var tail1_id := -1
var tail2_id := -1
var head_id := -1

var _belly_pos := 0.0
var _belly_vel := 0.0
var _prev_vel := Vector3.ZERO
var _tail_phase := 0.0
var _gaze_yaw := 0.0
var _gaze_pitch := 0.0

func _ready() -> void:
	var sk := get_skeleton()
	belly_id = sk.find_bone("Belly")
	tail1_id = sk.find_bone("Tail_01")
	tail2_id = sk.find_bone("Tail_02")
	head_id = sk.find_bone("Head")

func impulse_belly(strength: float) -> void:
	_belly_vel += clampf(strength, -4.5, 4.5)

func _process_modification_with_delta(dt: float) -> void:
	if not is_instance_valid(actor) or dt <= 0.0:
		return
	var sk := get_skeleton()
	var clip := String(mixer.assigned_animation) if is_instance_valid(mixer) else ""

	# 1. Belly spring-damper jiggle (stiffness=0.6 scaled to angular freq, damping=0.3)
	var accel := (actor.velocity - _prev_vel) / maxf(dt, 0.016)
	_prev_vel = actor.velocity
	_belly_vel += clampf(-accel.y * 0.028 - Vector2(accel.x, accel.z).length() * 0.008, -1.8, 1.8)
	var stiffness := 68.0  # crisp plush bounce (~0.6 normalized)
	var damping := 6.5     # smooth settle (~0.3 normalized)
	_belly_vel += (-stiffness * _belly_pos - damping * _belly_vel) * dt
	_belly_pos = clampf(_belly_pos + _belly_vel * dt, -0.14, 0.14)

	if belly_id >= 0:
		var bt := sk.get_bone_pose(belly_id)
		var sx := 1.0 - _belly_pos * 0.65
		var sy := 1.0 + _belly_pos * 0.85
		bt.basis = bt.basis.scaled(Vector3(sx, sy, sx))
		sk.set_bone_pose(belly_id, bt)

	# 2. Tail secondary wag while moving or laughing
	var hspeed := Vector2(actor.velocity.x, actor.velocity.z).length()
	var wag_freq := 11.0 if clip in ["laugh", "laugh_flop", "cheer"] else (5.0 + hspeed * 2.2)
	var wag_amp := 0.24 if clip in ["laugh", "laugh_flop"] else (0.04 + clampf(hspeed / 4.2, 0.0, 1.0) * 0.18)
	_tail_phase += dt * wag_freq
	if tail1_id >= 0:
		var t1 := sk.get_bone_pose(tail1_id)
		t1.basis = t1.basis * Basis(Vector3.UP, sin(_tail_phase) * wag_amp)
		sk.set_bone_pose(tail1_id, t1)
	if tail2_id >= 0:
		var t2 := sk.get_bone_pose(tail2_id)
		t2.basis = t2.basis * Basis(Vector3.UP, sin(_tail_phase - 0.7) * wag_amp * 1.25)
		sk.set_bone_pose(tail2_id, t2)

	# 3. Subtle Head gaze toward nearest collectible during idle/walk/run
	if head_id >= 0 and clip in ["idle", "walk", "run"] and actor.get_parent() != null:
		var target_yaw := 0.0
		var target_pitch := 0.0
		var host := actor.get_parent()
		if host.get("collectibles") is Array:
			var best_d := 9.0
			var best_p := Vector3.ZERO
			var found := false
			for c in host.collectibles:
				if is_instance_valid(c) and c is Node3D and c.visible:
					var d := actor.global_position.distance_to(c.global_position)
					if d > 0.8 and d < best_d:
						best_d = d
						best_p = c.global_position
						found = true
			if found:
				var local_dir: Vector3 = (actor.global_transform.basis.inverse() * (best_p - (actor.global_position + Vector3.UP * 1.3))).normalized()
				target_yaw = clampf(atan2(-local_dir.x, -local_dir.z), -0.42, 0.42)
				target_pitch = clampf(asin(clampf(local_dir.y, -0.5, 0.5)), -0.22, 0.26)
		var k := 1.0 - exp(-6.5 * dt)
		_gaze_yaw = lerpf(_gaze_yaw, target_yaw, k)
		_gaze_pitch = lerpf(_gaze_pitch, target_pitch, k)
		var ht := sk.get_bone_pose(head_id)
		ht.basis = ht.basis * Basis.from_euler(Vector3(_gaze_pitch * 0.5, _gaze_yaw * 0.65, 0.0))
		sk.set_bone_pose(head_id, ht)
