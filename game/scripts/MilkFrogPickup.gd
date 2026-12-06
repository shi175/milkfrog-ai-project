extends SkeletonModifier3D
## Uses the authored pickup rotation tracks on the upper body while the legs keep
## their walk/run animation. On a standing pickup the main mixer plays the full clip.
var actor: CharacterBody3D
var mixer: AnimationPlayer
var clip: Animation
var tracks: Dictionary = {}
var clock := -1.0
var full := false
var held: Node3D
var fingers := PackedInt32Array()

func _ready() -> void:
	clip=mixer.get_animation(&"pickup")
	var sk:=get_skeleton()
	for i in clip.get_track_count():
		var path:=clip.track_get_path(i)
		if clip.track_get_type(i)!=Animation.TYPE_ROTATION_3D or path.get_subname_count()!=1: continue
		var bone_name:=String(path.get_subname(0))
		if bone_name in ["Root","Hips"] or "Leg" in bone_name or "Foot" in bone_name or "Toes" in bone_name: continue
		var id:=sk.find_bone(bone_name)
		if id>=0: tracks[id]=i
	for side in ["Left","Right"]: fingers.append(sk.find_bone(side+"IndexProximal"))
	held=Node3D.new();held.name="HeldLotus";actor.add_child(held);held.hide()

func take(source:Node3D, stationary:bool) -> void:
	if not is_instance_valid(held):return
	if held.get_child_count()==0:
		# Only the actual collectible's visible flower pieces; share meshes and
		# materials, not its collision, scripts, particle burst or game state.
		for child in source.get_children():
			if not child is MeshInstance3D or not child.visible: continue
			var piece:=MeshInstance3D.new();piece.mesh=child.mesh;piece.material_override=child.material_override
			piece.transform=child.transform;held.add_child(piece)
	full=stationary;clock=0.;held.hide()

func clear_pose() -> void:
	clock=-1.;full=false
	if is_instance_valid(held):held.hide()

func _process_modification_with_delta(delta:float) -> void:
	if clock<0 or not is_instance_valid(mixer):return
	if mixer.speed_scale==0.:return
	if not actor.active or not actor.is_on_floor():clear_pose();return
	var sk:=get_skeleton()
	if full:
		if mixer.assigned_animation!=&"pickup" or not mixer.is_playing():clear_pose();return
		clock=mixer.current_animation_position
	else:
		clock+=maxf(0.,delta)
		if clock>=clip.length:clear_pose();return
		var blend:=smoothstep(0.,.12,clock)*(1.-smoothstep(.97,clip.length,clock))
		for id:int in tracks:
			var target:=clip.rotation_track_interpolate(tracks[id],clock)
			sk.set_bone_pose_rotation(id,sk.get_bone_pose_rotation(id).slerp(target,blend))
	var size:=smoothstep(.38,.48,clock)*(1.-smoothstep(.93,1.08,clock))
	held.visible=size>.01
	if held.visible:
		var mid:Vector3=(sk.get_bone_global_pose(fingers[0]).origin+sk.get_bone_global_pose(fingers[1]).origin)*.5
		held.global_position=sk.to_global(mid)+Vector3.UP*.046-actor.global_basis.z*.018
		held.scale=Vector3.ONE*(size*.39)
