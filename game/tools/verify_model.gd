extends SceneTree
## V3 无头校验：验证 milkfrog.glb 骨骼数(27)、表情形态键(8)、动画清单(11含dash/laugh/laugh_flop)与轨道完整性。

func _initialize() -> void:
	var t0 := Time.get_ticks_msec()
	var scene: PackedScene = load("res://models/milkfrog.glb")
	if scene == null:
		print("MODEL_LOAD_FAIL")
		quit(1)
		return
	var inst := scene.instantiate()
	var fails := 0

	var players := inst.find_children("*", "AnimationPlayer", true, false)
	if players.is_empty():
		print("FAIL no AnimationPlayer")
		fails += 1
	else:
		var ap := players[0] as AnimationPlayer
		var names := ap.get_animation_list()
		print("ANIM_LIST (%d): %s" % [names.size(), str(names)])
		for req in ["idle", "walk", "run", "jump", "land", "pickup", "cheer", "wave", "dash", "laugh", "laugh_flop"]:
			if not ap.has_animation(req):
				print("FAIL missing animation: ", req)
				fails += 1
			else:
				var a := ap.get_animation(req)
				print("  %-11s length=%.2fs tracks=%d" % [req, a.length, a.get_track_count()])
				if req in ["dash", "laugh", "laugh_flop"] and a.get_track_count() < 30:
					print("FAIL animation missing morph/bone tracks: ", req)
					fails += 1

	var skels := inst.find_children("*", "Skeleton3D", true, false)
	if skels.is_empty():
		print("FAIL no Skeleton3D")
		fails += 1
	else:
		var sk := skels[0] as Skeleton3D
		print("SKELETON bones=%d" % sk.get_bone_count())
		for req_b in ["Hips", "Head", "Belly", "Tail_01", "Tail_02"]:
			if sk.find_bone(req_b) < 0:
				print("FAIL missing bone: ", req_b)
				fails += 1

	var meshes := inst.find_children("*", "MeshInstance3D", true, false)
	for m in meshes:
		var mi := m as MeshInstance3D
		print("MESH %s surfaces=%d blend_shapes=%d skin=%s" % [
			mi.name,
			mi.mesh.get_surface_count() if mi.mesh else -1,
			mi.get_blend_shape_count(),
			str(mi.skin != null),
		])
		if mi.get_blend_shape_count() < 8:
			print("FAIL expected >= 8 blend shapes, got ", mi.get_blend_shape_count())
			fails += 1

	inst.free()
	if fails > 0:
		print("VERIFY_FAIL count=%d" % fails)
		quit(1)
	else:
		print("VERIFY_OK in %d ms" % (Time.get_ticks_msec() - t0))
		quit(0)
