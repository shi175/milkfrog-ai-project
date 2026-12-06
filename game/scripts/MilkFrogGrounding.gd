extends SkeletonModifier3D
## Per-foot world-space contacts, two-bone leg solve and sole alignment. Runs
## after the animation mixer, before skinning. The capsule is never moved.
var actor: CharacterBody3D
var mixer: AnimationPlayer
var legs: Array[PackedInt32Array] = []
var contact: Array[bool] = [false,false]
var anchor: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var last_actor := Vector3.INF
var last_clip := ""
var hips := -1
# Diagnostics for the slope regression; sampled after solving, in world space.
var last_normal: Array[Vector3] = [Vector3.UP,Vector3.UP]
var last_error: Array[float] = [0.0,0.0]
var solved: Array[bool] = [false,false]
var last_ankle: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var checked_steps := 0

func _ready() -> void:
	var sk := get_skeleton()
	hips = sk.find_bone("Hips")
	for side in ["Left","Right"]:
		var ids := PackedInt32Array()
		for part in ["UpperLeg","LowerLeg","Foot"]: ids.append(sk.find_bone(side+part))
		legs.append(ids)

func release_contacts() -> void:
	contact = [false,false]
	solved = [false,false]

func cast_floor(at: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(at+Vector3.UP*.43,at+Vector3.DOWN*.58,actor.collision_mask,[actor.get_rid()])
	query.collide_with_areas = false
	return actor.get_world_3d().direct_space_state.intersect_ray(query)

func rotate_to(sk: Skeleton3D, id: int, from: Vector3, to: Vector3) -> void:
	if minf(from.length_squared(),to.length_squared())<.000001: return
	var tr := sk.get_bone_global_pose(id)
	tr.basis = Basis(Quaternion(from.normalized(),to.normalized()))*tr.basis
	sk.set_bone_global_pose(id,tr)

func _process_modification_with_delta(_dt: float) -> void:
	solved = [false,false]
	if not is_instance_valid(actor) or not is_instance_valid(mixer) or legs.size()!=2: return
	var clip := String(mixer.assigned_animation)
	if not actor.is_on_floor() or clip=="jump" or not actor.is_inside_tree():
		release_contacts();last_clip="";return
	if clip!=last_clip or actor.global_position.distance_squared_to(last_actor)>1.0: release_contacts()
	last_clip=clip; last_actor=actor.global_position
	var sk:=get_skeleton();var gait:=clip=="walk" or clip=="run"
	var phase:=0.0
	if gait: phase=fposmod(mixer.current_animation_position/maxf(mixer.current_animation_length,.001),1.0)
	var targets: Array = [null,null]
	var normals: Array[Vector3] = [Vector3.UP,Vector3.UP]
	var pelvis_drop:=0.0
	for side in 2:
		var ids:=legs[side];var ankle:=sk.get_bone_global_pose(ids[2]).origin;var aw:=sk.to_global(ankle)
		var hit:=cast_floor(aw)
		if hit.is_empty() or Vector3(hit.normal).y<.56: contact[side]=false;continue
		var u:=fposmod(phase+side*.5,1.0);var duty:=.49 if clip=="run" else .59
		var stance:=not gait or u<duty
		var n:Vector3=hit.normal;var ground:Vector3=hit.position
		# Ankles sit 8.2 cm above the sole. Preserve the swing arc rather than
		# snapping an airborne toe to the surface or a jumping frog to a ramp.
		var clearance:=.082
		if gait and not stance: clearance += .065*pow(sin(PI*(u-duty)/(1.0-duty)),2.0)
		var goal:=ground+Vector3.UP*(clearance/maxf(.7,n.y))
		if stance:
			if not contact[side]: anchor[side]=goal
			var flat:=anchor[side]-goal;flat.y=0
			# Reach limit at arcade sprint speeds. Release excess stretch instead of
			# pulling the knee backward or dragging the whole body.
			if flat.length()>.145:
				flat=flat.normalized()*.145
				anchor[side]=goal+flat
			var planted:=cast_floor(goal+flat)
			if not planted.is_empty() and Vector3(planted.normal).y>.56:
				n=planted.normal;goal=Vector3(planted.position)+Vector3.UP*(clearance/maxf(.7,n.y))
		contact[side]=stance;targets[side]=sk.to_local(goal);normals[side]=(sk.global_basis.inverse()*n).normalized();last_normal[side]=n
		var hip:=sk.get_bone_global_pose(ids[0]).origin;var knee:=sk.get_bone_global_pose(ids[1]).origin
		pelvis_drop=maxf(pelvis_drop,hip.distance_to(targets[side])-(hip.distance_to(knee)+knee.distance_to(ankle))+.006)
	if pelvis_drop>0 and hips>=0:
		var ht:=sk.get_bone_global_pose(hips);ht.origin.y-=minf(pelvis_drop*1.25,.102);sk.set_bone_global_pose(hips,ht)
	for side in 2:
		if targets[side]==null:continue
		var ids:=legs[side];var hip:=sk.get_bone_global_pose(ids[0]).origin;var knee:=sk.get_bone_global_pose(ids[1]).origin
		var ft:=sk.get_bone_global_pose(ids[2]);var ankle:=ft.origin
		var goal:Vector3=targets[side];var ray:=goal-hip
		var a:=knee.distance_to(hip);var b:=ankle.distance_to(knee);var length:=clampf(ray.length(),absf(a-b)+.0001,a+b-.0001)
		if length<.001:continue
		var axis:=ray.normalized();var bend:=knee-hip-axis*(knee-hip).dot(axis)
		if bend.length_squared()<.00002:
			var preferred:=sk.get_bone_global_rest(ids[1]).origin-sk.get_bone_global_rest(ids[0]).origin
			bend=preferred-axis*preferred.dot(axis)
		if bend.length_squared()<.000001:continue
		var along:=(a*a-b*b+length*length)/(2*length)
		var joint:=hip+axis*along+bend.normalized()*sqrt(maxf(0.0,a*a-along*along))
		rotate_to(sk,ids[0],knee-hip,joint-hip)
		var k2:=sk.get_bone_global_pose(ids[1]).origin
		rotate_to(sk,ids[1],sk.get_bone_global_pose(ids[2]).origin-k2,hip+axis*length-k2)
		var final:=sk.get_bone_global_pose(ids[2]);var rest:=sk.get_bone_global_rest(ids[2]).basis
		var sole:=(ft.basis*rest.inverse()*Vector3.UP).normalized()
		var tilt:=Quaternion(sole,normals[side]);var amt:=1.0 if contact[side] else .48
		final.basis=Basis(Quaternion.IDENTITY.slerp(tilt,amt))*ft.basis;sk.set_bone_global_pose(ids[2],final)
		last_ankle[side]=sk.to_global(final.origin);last_error[side]=absf(last_ankle[side].y-sk.to_global(goal).y);solved[side]=true;checked_steps+=1
