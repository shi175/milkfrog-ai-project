extends SkeletonModifier3D
## Per-foot world-space contacts, two-bone leg solve and sole alignment.
## V3: Smooth ik_blend fade-out for NO_GROUNDING_ANIMS (jump, dash, laugh_flop)
## so leg IK never fights airborne/back-flop animations!
const NO_GROUNDING_ANIMS := ["jump", "dash", "laugh_flop"]

var actor: CharacterBody3D
var mixer: AnimationPlayer
var legs: Array[PackedInt32Array] = []
var contact: Array[bool] = [false, false]
var anchor: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var last_actor := Vector3.INF
var last_clip := ""
var hips := -1
var ik_blend := 1.0

# Diagnostics for the slope regression; sampled after solving, in world space.
var last_normal: Array[Vector3] = [Vector3.UP, Vector3.UP]
var last_error: Array[float] = [0.0, 0.0]
var solved: Array[bool] = [false, false]
var last_ankle: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var checked_steps := 0

func _ready() -> void:
	var sk := get_skeleton()
	hips = sk.find_bone("Hips")
	for side in ["Left", "Right"]:
		var ids := PackedInt32Array()
		for part in ["UpperLeg", "LowerLeg", "Foot"]:
			ids.append(sk.find_bone(side + part))
		legs.append(ids)

func release_contacts() -> void:
	contact = [false, false]
	solved = [false, false]

func cast_floor(at: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.43, at + Vector3.DOWN * 0.58, actor.collision_mask, [actor.get_rid()])
	query.collide_with_areas = false
	return actor.get_world_3d().direct_space_state.intersect_ray(query)

func rotate_to(sk: Skeleton3D, id: int, from: Vector3, to: Vector3, weight := 1.0) -> void:
	if minf(from.length_squared(), to.length_squared()) < 0.000001:
		return
	var tr := sk.get_bone_global_pose(id)
	var delta_q := Quaternion.IDENTITY.slerp(Quaternion(from.normalized(), to.normalized()), weight)
	tr.basis = Basis(delta_q) * tr.basis
	sk.set_bone_global_pose(id, tr)

func _process_modification_with_delta(dt: float) -> void:
	solved = [false, false]
	if not is_instance_valid(actor) or not is_instance_valid(mixer) or legs.size() != 2:
		return
	var clip := String(mixer.assigned_animation)
	var excluded := (not actor.is_on_floor()) or (clip in NO_GROUNDING_ANIMS) or (not actor.is_inside_tree())
	var target_blend := 0.0 if excluded else 1.0
	var rate := 12.0 if excluded else 6.6  # fast release, ~0.15s smooth return
	ik_blend = move_toward(ik_blend, target_blend, maxf(dt, 0.016) * rate)
	if excluded or ik_blend < 0.02:
		release_contacts()
		last_clip = ""
		return
	if clip != last_clip or actor.global_position.distance_squared_to(last_actor) > 1.0:
		release_contacts()
	last_clip = clip
	last_actor = actor.global_position

	var sk := get_skeleton()
	var gait := clip == "walk" or clip == "run"
	var phase := 0.0
	if gait:
		phase = fposmod(mixer.current_animation_position / maxf(mixer.current_animation_length, 0.001), 1.0)
	var targets: Array = [null, null]
	var normals: Array[Vector3] = [Vector3.UP, Vector3.UP]
	var pelvis_drop := 0.0
	for side in 2:
		var ids := legs[side]
		var ankle := sk.get_bone_global_pose(ids[2]).origin
		var aw := sk.to_global(ankle)
		var hit := cast_floor(aw)
		if hit.is_empty() or Vector3(hit.normal).y < 0.56:
			contact[side] = false
			continue
		var u := fposmod(phase + side * 0.5, 1.0)
		var duty := 0.49 if clip == "run" else 0.59
		var stance := not gait or u < duty
		var n: Vector3 = hit.normal
		var ground: Vector3 = hit.position
		var clearance := 0.082
		if gait and not stance:
			clearance += 0.065 * pow(sin(PI * (u - duty) / (1.0 - duty)), 2.0)
		var goal := ground + Vector3.UP * (clearance / maxf(0.7, n.y))
		if stance:
			if not contact[side]:
				anchor[side] = goal
			var flat := anchor[side] - goal
			flat.y = 0
			if flat.length() > 0.145:
				flat = flat.normalized() * 0.145
				anchor[side] = goal + flat
			var planted := cast_floor(goal + flat)
			if not planted.is_empty() and Vector3(planted.normal).y > 0.56:
				n = planted.normal
				goal = Vector3(planted.position) + Vector3.UP * (clearance / maxf(0.7, n.y))
		contact[side] = stance
		targets[side] = sk.to_local(goal)
		normals[side] = (sk.global_basis.inverse() * n).normalized()
		last_normal[side] = n
		var hip := sk.get_bone_global_pose(ids[0]).origin
		var knee := sk.get_bone_global_pose(ids[1]).origin
		pelvis_drop = maxf(pelvis_drop, hip.distance_to(targets[side]) - (hip.distance_to(knee) + knee.distance_to(ankle)) + 0.006)
	if pelvis_drop > 0 and hips >= 0:
		var ht := sk.get_bone_global_pose(hips)
		ht.origin.y -= minf(pelvis_drop * 1.25, 0.102) * ik_blend
		sk.set_bone_global_pose(hips, ht)
	for side in 2:
		if targets[side] == null:
			continue
		var ids := legs[side]
		var hip := sk.get_bone_global_pose(ids[0]).origin
		var knee := sk.get_bone_global_pose(ids[1]).origin
		var ft := sk.get_bone_global_pose(ids[2])
		var ankle := ft.origin
		var goal: Vector3 = targets[side]
		var ray := goal - hip
		var a := knee.distance_to(hip)
		var b := ankle.distance_to(knee)
		var length := clampf(ray.length(), absf(a - b) + 0.0001, a + b - 0.0001)
		if length < 0.001:
			continue
		var axis := ray.normalized()
		var bend := knee - hip - axis * (knee - hip).dot(axis)
		if bend.length_squared() < 0.00002:
			var preferred := sk.get_bone_global_rest(ids[1]).origin - sk.get_bone_global_rest(ids[0]).origin
			bend = preferred - axis * preferred.dot(axis)
		if bend.length_squared() < 0.000001:
			continue
		var along := (a * a - b * b + length * length) / (2.0 * length)
		var joint := hip + axis * along + bend.normalized() * sqrt(maxf(0.0, a * a - along * along))
		rotate_to(sk, ids[0], knee - hip, joint - hip, ik_blend)
		var k2 := sk.get_bone_global_pose(ids[1]).origin
		rotate_to(sk, ids[1], sk.get_bone_global_pose(ids[2]).origin - k2, hip + axis * length - k2, ik_blend)
		var final := sk.get_bone_global_pose(ids[2])
		var rest := sk.get_bone_global_rest(ids[2]).basis
		var sole := (ft.basis * rest.inverse() * Vector3.UP).normalized()
		var tilt := Quaternion(sole, normals[side])
		var amt := (1.0 if contact[side] else 0.48) * ik_blend
		final.basis = Basis(Quaternion.IDENTITY.slerp(tilt, amt)) * ft.basis
		sk.set_bone_global_pose(ids[2], final)
		last_ankle[side] = sk.to_global(final.origin)
		last_error[side] = absf(last_ankle[side].y - sk.to_global(goal).y)
		solved[side] = true
		checked_steps += 1
